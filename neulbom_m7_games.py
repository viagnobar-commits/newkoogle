"""늘봄 모듈 7. 로컬 PC에서만 합팩을 시작한다."""
import hashlib
import tempfile
import zipfile
import os
import shutil
import subprocess
import threading
from pathlib import Path

_lock = threading.Lock()
_child = None


def running():
    return _child is not None and _child.poll() is None


def stop():
    with _lock:
        if running():
            _child.terminate()
            try:
                _child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                return False
            return True
        return False


def allowed(request):
    host = request.headers.get("Host", "").lower()
    return (request.client_address[0] in ("127.0.0.1", "::1")
            and host in {f"{name}:{request.server.server_port}" for name in ("localhost", "127.0.0.1")}
            and request.headers.get("Origin") == "http://" + host
            and request.headers.get("X-Neulbom") == "games")


VERSION = "4.8"
PACK = "4.4"
def runtime(base):
    folder = Path(base).resolve() / "games7"
    name = "HapPack.exe" if os.name == "nt" else "HapPack.x86_64"
    archive = folder / (name + ".zip")
    if not archive.exists() and not archive.with_suffix(".sha256").exists():
        return None
    if not archive.exists() or not archive.with_suffix(".sha256").exists():
        raise ValueError("실행 패키지 또는 검사 파일이 없습니다. 배포본을 다시 풀어 주세요.")
    if hashlib.sha256(archive.read_bytes()).hexdigest() != archive.with_suffix(".sha256").read_text().strip():
        raise ValueError("실행 패키지가 손상되었습니다. 배포본을 다시 받아 주세요.")
    target = folder / "runtime"
    target.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for item in (name, "HapPack.pck"):
            dest = target / item
            data = z.read(item)
            if not dest.is_file() or dest.read_bytes() != data:
                with tempfile.TemporaryDirectory(dir=target) as tmp:
                    f = Path(tmp) / item
                    f.write_bytes(data)
                    f.replace(dest)
    exe = target / name
    if os.name != "nt":
        exe.chmod(0o755)
    return exe


def start(base, download=False):
    global _child
    folder = Path(base) / "games7"
    project = folder / "happack_10in1_v44"
    with _lock:
        if _child is not None and _child.poll() is None:
            return "합팩이 이미 열려 있습니다."
        try:
            exe = runtime(base)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            return "모듈 7 점검 필요 · " + str(exc)
        if exe:
            cmd = [str(exe)]
        elif (folder / "HapPack.exe").is_file() and os.name == "nt":
            cmd = [str(folder / "HapPack.exe")]
        else:
            package = folder / "HapPack_10in1_v4.4_SAM.zip"
            if not project.exists() and package.is_file():
                if hashlib.sha256(package.read_bytes()).hexdigest() != "41e1a9fcac6c0e6d0569ac8274a78e0475bd3876ac5817194ea01ef594678bfc":
                    return "합팩 ZIP이 변경되었거나 손상되었습니다. 원본을 다시 받아 주세요."
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    with zipfile.ZipFile(package) as archive:
                        archive.extractall(tmp)
                    (Path(tmp) / project.name).rename(project)
            if not (project / "project.godot").is_file():
                return "games7 폴더에 합팩 ZIP을 풀어 주세요. 설치 방법은 games7/README.md에 있습니다."
            try:
                engine = os.getenv("NEULBOM_GODOT") or portable(folder, download)
            except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
                return "Godot 준비 실패 · " + str(exc)
            if not engine:
                for tool in ("godot4","godot"):
                    path = shutil.which(tool)
                    if path and subprocess.run([path, "--version"], timeout=10, capture_output=True).stdout.startswith(b"4.8."):
                        engine = path
                        break
            if not engine:
                engine = next((str(p) for p in sorted(folder.glob("Godot*exe"))
                               if "console" not in p.name.lower()), None)
            if not engine or not Path(engine).is_file():
                return "Godot 준비 필요 · Windows 또는 Linux x86-64에서 공식 Godot 4.8을 사용할 수 있습니다."
            cmd = [engine, "--path", str(project)]
            if not (project / ".godot" / "imported").is_dir():
                subprocess.run(cmd + ["--headless", "--import"], check=True, timeout=120)
        _child = subprocess.Popen(cmd, cwd=exe.parent if exe else folder, env={**os.environ,"NEULBOM_ART":str((folder/"art").resolve())})
        try:
            _child.wait(timeout=0.4)
            return "합팩이 바로 종료되었습니다. Godot 4.8에서 프로젝트를 확인하세요."
        except subprocess.TimeoutExpired:
            return "합팩을 실행했습니다. 게임 창에서 F2로 셈을 불러 보세요."


def portable(folder, download):
    import json
    import urllib.request
    import platform
    import sys
    if platform.machine().lower() not in ("amd64","x86_64") or sys.platform not in ("win32","linux"):
        return None
    name = "Godot_v4.8-stable_" + ("win64.exe" if os.name == "nt" else "linux.x86_64")
    store = folder / "portable"
    exe = store / name
    digest = store / (name + ".sha256")
    if exe.is_file() and digest.is_file():
        if hashlib.sha256(exe.read_bytes()).hexdigest() == digest.read_text().strip():
            if os.name != "nt":
                exe.chmod(0o755)
            return str(exe.resolve())
    if not download:
        return None
    store.mkdir(exist_ok=True)
    with urllib.request.urlopen("https://api.github.com/repos/godotengine/godot-builds/releases/tags/4.8-stable",timeout=25) as response:
        assets = json.load(response)["assets"]
    asset = next((a for a in assets if a["name"] == name + ".zip"),None)
    if not asset or not (asset.get("digest") or "").startswith("sha256:"):
        raise ValueError("공식 파일 검증 정보가 없습니다.")
    url = "https://github.com/godotengine/godot-builds/releases/download/4.8-stable/" + name + ".zip"
    with tempfile.TemporaryDirectory(dir=store) as temp:
        archive = Path(temp) / "engine.zip"
        with urllib.request.urlopen(url,timeout=90) as response, archive.open("wb") as fp:
            shutil.copyfileobj(response, fp)
        if "sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest() != asset["digest"]:
            raise ValueError("공식 파일과 일치하지 않습니다.")
        with zipfile.ZipFile(archive) as z:
            f = Path(z.extract(name, temp))
        if os.name != "nt":
            f.chmod(0o755)
        checksum = hashlib.sha256(f.read_bytes()).hexdigest()
        f.replace(exe)
        digest.write_text(checksum)
    return str(exe.resolve())
