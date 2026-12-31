"""Build only reviewed, explicitly listed client assets from the checked-out commit."""
import base64, hashlib, json, re, sys, zipfile
from pathlib import Path
from neulbom_updates import CLIENT_VERSION

version=Path("RELEASE_VERSION").read_text().strip()
if not re.fullmatch(r"[0-9]{1,3}[.][0-9]{1,3}(?:[.][0-9]{1,3})?",version) or version!=CLIENT_VERSION:
    raise ValueError("Release version mismatch")
if "v"+version not in Path("RELEASE_NOTES.md").read_text(encoding="utf8"):
    raise ValueError("Release notes missing")
pins=json.loads(Path("publisher_keys.json").read_text())
for kind,folder in [("rates","rates"),("settings","updates")]:
    if len(base64.b64decode(pins[kind],validate=True))!=32 or pins[kind]!=(Path(folder)/"publisher.pub").read_text().strip():
        raise ValueError("Publisher key mismatch")
if pins["settings"]==pins["rates"]:
    raise ValueError("Separate keys required")
manifest="""
00_START_WINDOWS.cmd
01_INSTALL_MEDIA.cmd
02_FORCE_BUNDLED.cmd
03_DIAGNOSE.cmd
NK_CHECK.cmd
NK_CORE.cmd
NK_EMBEDDED.cmd
NK_START.cmd
START_NEULBOM.py
neulbom_core.py
neulbom_hub.py
neulbom_launcher.py
neulbom_m1_portal.py
neulbom_m2_tv.py
neulbom_m3_care.py
neulbom_m4_music.py
neulbom_m5_security.py
neulbom_m6_updater.py
neulbom_m7_games.py
nk_dependencies.py
nk_windows_quickstart.py
tv_m2/config.json
tv_m2/core/__init__.py
tv_m2/core/config.py
tv_m2/core/epg.py
tv_m2/core/news_ticker.py
tv_m2/core/presets.py
tv_m2/core/proxy.py
tv_m2/core/safeio.py
tv_m2/core/state.py
tv_m2/core/stream_resolver.py
tv_m2/core/subscriptions.py
tv_m2/core/transcoder.py
tv_m2/presets.json
tv_m2/server.py
tv_m2/subscriptions.json
tv_m2/version.json
tv_m2/web/__init__.py
tv_m2/web/remote_page.py
tv_m2/web/subscribe_page.py
tv_m2/web/tv_page.py
neulbom_help.py
updates/help.json
neulbom_updates.py
export_update.py
updates/catalog.json
neulbom_rates.py
rates/catalog.json
requirements.txt
publisher_keys.json
""".split()
files={}
for name in manifest:
    b=Path(name).read_bytes().replace(b"\r\n",b"\n")
    files[name]=b.replace(b"\n",b"\r\n") if name.endswith(".cmd") else b
src="""# -*- coding: utf-8 -*-
# NEULBOM v@@VER@@ | Windows x64 | 중앙 허브 및 모듈 1~7
# 이 파일의 TXT와 PY는 동일합니다. Python 3.10 이상에서 PY 파일을 실행하세요.
# --extract-only 옵션은 원본 소스와 설정을 새 폴더에 풀기만 합니다.
# 기본 실행은 최초에만 폴더를 만들고 이후에는 같은 폴더의 설정과 데이터를 사용합니다.
# Windows 실행파일은 별도 ZIP입니다. Python 소스 실행 전 python -m pip install cryptography 를 실행하세요.
from pathlib import Path
import argparse
import subprocess
import sys

FILES = {}
"""
for k,b in files.items():
 if k.endswith('.py'):compile(b,k,'exec')
 v=b.decode().replace('\r\n','\n')
 assert "'''" not in v
 src+=f"\n# ===== {k} =====\nFILES[{k!r}] = r'''\n{v}\n'''[1:-1]"+(".replace('\\n','\\r\\n')" if k.endswith('.cmd') else "")+"\n"
src+="\nimport base64\nGAME = "+repr(base64.b64encode(Path("games7/HapPack_10in1_v4.3_SAM.zip").read_bytes()).decode())+"\n"
src+='''
def main():
    parser = argparse.ArgumentParser(description="NEULBOM v@@VER@@")
    parser.add_argument("--extract-only", action="store_true")
    args = parser.parse_args()
    dest = Path(__file__).resolve().parent / "NEULBOM_v@@FOLDER@@_Source"
    if not dest.exists():
        dest.mkdir()
        (dest / "games7").mkdir()
        (dest / "games7" / "HapPack_10in1_v4.3_SAM.zip").write_bytes(base64.b64decode(GAME))
        for name, data in FILES.items():
            path = dest / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as f:
                f.write(data.encode("utf-8"))
    else:
        for name,data in FILES.items():
            path = dest / name
            if not path.is_file() or (name.endswith(".py") and path.read_bytes()!=data.encode("utf-8")):
                raise SystemExit(f"기존 파일을 보존하기 위해 중단했습니다. 다른 폴더에서 실행하세요. {name}")
    print(dest, flush=True)
    if not args.extract_only:
        return subprocess.call([sys.executable, "-X", "utf8", "nk_windows_quickstart.py", "--core-only"], cwd=dest)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
'''
src=src.replace('@@VER@@',version).replace('@@FOLDER@@',version.replace('.','_'))
ns={'__name__':'test'}
exec(compile(src,'combined','exec'),ns)
assert files=={k:v.encode() for k,v in ns['FILES'].items()}
out=Path("release")
out.mkdir(exist_ok=True)
for ext in ("py","txt"):
    (out/f"NEULBOM_v{version}_All_Source.{ext}").write_bytes(src.encode())
if sys.argv[1:]==["--source-only"]:
    sys.exit(0)
modules=["hub","launcher","m1_portal","m2_tv","m3_care","m4_music","m5_security","m6_updater"]
package=out/f"NEULBOM_Windows_v{version}.zip"
with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as z:
    for module in modules:
        exe=Path("dist")/("neulbom_"+module+".exe")
        if not exe.is_file() or exe.stat().st_size<100000:
            raise ValueError(exe)
        with exe.open("rb") as f:
            if f.read(2)!=b"MZ":
                raise ValueError(exe)
        z.write(exe,exe.name)
    for name in manifest:
        if name.startswith(("tv_m2/","neulbom_","nk_")) or name=="publisher_keys.json":
            z.writestr(name,files[name])
    for name in ["games7/HapPack_10in1_v4.3_SAM.zip","games7/README.md"]:
        z.write(name)
    for path in Path("games7").glob("HapPack.exe.*"):
        z.write(path)
    for path in Path("games7").glob("GODOT-*.txt"):
        z.write(path)
    for name in ["README.md","RELEASE_NOTES.md"]:
        z.write(name)
with zipfile.ZipFile(package) as z:
    if z.testzip() is not None:
        raise ValueError("Damaged ZIP")
assets=sorted(out.glob("NEULBOM_*"))
if len(assets)!=3:
    raise ValueError("Unexpected assets")
(out/"SHA256SUMS.txt").write_bytes("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in assets).encode())
