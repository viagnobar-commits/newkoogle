"""Build portable game runtimes from the official Godot Linux editor and templates."""
import hashlib, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
root = Path(__file__).resolve().parent
editor, tpz = map(lambda p: Path(p).resolve(), sys.argv[1:3])
assert subprocess.check_output([editor, "--version"], text=True).startswith("4.8.stable.")
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    src = root / "HapPack_10in1_v4.3_SAM.zip"
    assert hashlib.sha256(src.read_bytes()).hexdigest() == "0e5bc4a4bce8df5978dea1a6801f6553377c5d7029e8a9abe75002ae2dd07a1b"
    with zipfile.ZipFile(src) as z:
        z.extractall(work)
    project = work / "happack_6in1_godot4"
    def run(*args):
        subprocess.run([editor, "--headless", "--path", project, *args], check=True, timeout=240)
    run("--import")
    with zipfile.ZipFile(tpz) as templates:
        for platform, name, binary in [("Linux","HapPack.x86_64","linux_release.x86_64"),("Windows Desktop","HapPack.exe","windows_release_x86_64.exe")]:
            pack = work / "HapPack.pck"
            pack.unlink(missing_ok=True)
            run("--export-pack", platform, pack)
            exe = work / name
            exe.write_bytes(templates.read("templates/" + binary))
            if platform == "Linux":
                exe.chmod(0o755)
                result = subprocess.run([exe,"--headless","--quit-after","60"],cwd=work,timeout=45,check=True,capture_output=True,text=True)
                print(result.stderr)
                if any(x in result.stderr for x in ("SCRIPT ERROR", "Failed loading", "Failed to load", "Parse Error", "Error opening file")):
                    raise RuntimeError("Game startup failed")
            archive = root / (name + ".zip")
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                z.write(exe, name)
                z.write(pack, pack.name)
            archive.with_suffix(".sha256").write_text(hashlib.sha256(archive.read_bytes()).hexdigest())
