"""Reproducible local/CI release assembly. No release or remote writes."""
import argparse, hashlib, json, shutil, urllib.request, zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()

def checked_download(record,cache):
    name=record.get("filename") or record["url"].rsplit("/",1)[-1]
    dst=cache/name
    if dst.is_file() and dst.stat().st_size==record["size"] and sha(dst)==record["sha256"]:
        return dst
    tmp=dst.with_suffix(dst.suffix+".tmp")
    h=hashlib.sha256();count=0
    with urllib.request.urlopen(record["url"],timeout=90) as r,tmp.open("wb") as f:
        for block in iter(lambda:r.read(1024*1024),b""):
            count+=len(block)
            if count>record["size"]:raise ValueError("size limit exceeded")
            h.update(block);f.write(block)
    if count!=record["size"] or h.hexdigest()!=record["sha256"]:
        raise ValueError("Dependency integrity failure: "+name)
    tmp.replace(dst)
    return dst

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--exe",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    args=p.parse_args()
    exe=args.exe.resolve()
    assert exe.read_bytes()[:2]==b"MZ"
    out=args.out.resolve()
    cache=args.cache.resolve()
    cache.mkdir(parents=True,exist_ok=True)
    if out.exists():raise SystemExit("Use a NEW output directory")
    out.mkdir(parents=True)
    deps=json.loads((HERE/"DEPENDENCIES.json").read_text())
    base=checked_download(deps["baseline"],cache)
    with zipfile.ZipFile(base) as z:
        assert z.testzip() is None
        for item in z.infolist():
            if not item.filename.startswith("Neulbom/"):raise ValueError("unexpected base path")
            if item.filename.startswith("Neulbom/.github/"):continue
            z.extract(item,out)
    app=out/"Neulbom"
    for source in HERE.parent.glob("neulbom_*"):
        if source.suffix not in (".py",".txt"):continue
        shutil.copyfile(source,app/source.name)
    shutil.copyfile(exe,app/"Neulbom.exe")
    shutil.copytree(HERE/"launcher",app/"launcher_source")
    for name in ["verify_windows_trial.py","04_VERIFY_TRIAL.cmd","graceful_smoke.gd","verify_rc_windows.ps1","README_BUILD_KO.txt","TEST_RESULT.txt","DEPENDENCIES.json"]:
        shutil.copyfile(HERE/name,app/name)
    for name in ["README.md","START_KO.txt","RELEASE_NOTES.md","RELEASE_VERSION"]:
        shutil.copyfile(HERE.parent/name,app/name)
    engine=checked_download(deps["godot"],cache)
    store=app/"games7"/"portable";store.mkdir(exist_ok=True)
    with zipfile.ZipFile(engine) as z:
        names={"Godot_v4.8-stable_win64.exe","Godot_v4.8-stable_win64_console.exe"}
        assert set(z.namelist())==names
        for name in names:
            f=Path(z.extract(name,store))
            dest=f.with_suffix(".sha256") if "_console" in name else f.with_name(name+".sha256")
            dest.write_text(sha(f))
    # License texts from the exact Godot 4.8 tag, retained beside the binaries.
    for name in ["LICENSE.txt","COPYRIGHT.txt"]:
        shutil.copyfile(HERE/"godot_licenses"/name,store/("GODOT_"+name))
    vendor=app/"runtime"/"windows-x64"/"vendor";vendor.mkdir(exist_ok=True)
    for rec in deps["wheels"]:
        wheel=checked_download(rec,cache)
        with zipfile.ZipFile(wheel) as z:
            for item in z.infolist():
                path=Path(item.filename)
                assert not path.is_absolute() and ".." not in path.parts and "\\" not in item.filename
                assert ".data" not in item.filename and not (vendor/path).exists()
                z.extract(item,vendor)
    pth=app/"runtime"/"windows-x64"/"python314._pth"
    assert b"vendor" not in pth.read_bytes()
    pth.write_bytes(pth.read_bytes().rstrip(b"\r\n")+b"\r\nvendor\r\n")
    for source in app.glob("neulbom_*.py"):
        b=source.read_bytes();compile(b,source.name,"exec")
        assert b==source.with_suffix(".txt").read_bytes()
    assert len(list(app.glob("neulbom_*.py")))==13
    with zipfile.ZipFile(base) as z:
        for name in z.namelist():
            if name.endswith((".html",".css")):
                assert (out/name).read_bytes()==z.read(name)
    manifest={"release":"40.5","files":{f.relative_to(app).as_posix():sha(f) for f in sorted(app.rglob("*")) if f.is_file() and f.name!="TRIAL_MANIFEST.json"}}
    (app/"TRIAL_MANIFEST.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    dest=out/"Neulbom_40.5_Win64.zip"
    with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for f in sorted(app.rglob("*")):
            if f.is_file():z.write(f,f.relative_to(out))
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for name,expected in manifest["files"].items():
            assert hashlib.sha256(z.read("Neulbom/"+name)).hexdigest()==expected
    # Linux/source edition: preserve code, TXT mirrors, original game source assets, TV and docs;
    # omit Windows executables/runtime. No installed media tools or Linux binary are implied.
    src=out/"Neulbom_40.5_Source_TXT.zip"
    with zipfile.ZipFile(src,"w",zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for f in sorted(app.rglob("*")):
            if not f.is_file():continue
            rel=f.relative_to(app)
            if rel.parts[0]=="runtime" or rel.parts[:2]==("games7","portable") or f.suffix.lower()==".exe" or rel.name=="TRIAL_MANIFEST.json":continue
            z.write(f,f.relative_to(out))
    with zipfile.ZipFile(src) as z:assert z.testzip() is None
    shutil.copyfile(exe,out/"Neulbom.exe")
    files=[dest,src,out/"Neulbom.exe"]
    (out/"SHA256SUMS.txt").write_text("".join(f"{sha(f)}  {f.name}\n" for f in files),encoding="ascii")
    print("CANDIDATE_ZIP_PASS",len(manifest["files"]),dest.stat().st_size,sha(dest))

if __name__=="__main__":main()
