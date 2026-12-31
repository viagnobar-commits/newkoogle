"""늘 봄 모듈 7. 로컬 PC에서만 합팩을 시작한다."""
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


def allowed(request):
    host = request.headers.get("Host", "").lower()
    return (request.client_address[0] in ("127.0.0.1", "::1")
            and host in {f"{name}:{request.server.server_port}" for name in ("localhost", "127.0.0.1")}
            and request.headers.get("Origin") == "http://" + host
            and request.headers.get("X-Neulbom") == "games")


VERSION = "4.8"
PACK = "4.3"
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


def start(base):
    global _child
    folder = Path(base) / "games7"
    project = folder / "happack_6in1_godot4"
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
            package = folder / "HapPack_10in1_v4.3_SAM.zip"
            if not project.exists() and package.is_file():
                if hashlib.sha256(package.read_bytes()).hexdigest() != "760ccc428643df9a1699bc924e467aa809ce028fd1e3ef62f7399e06bccf4979":
                    return "합팩 ZIP이 변경되었거나 손상되었습니다. 원본을 다시 받아 주세요."
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    with zipfile.ZipFile(package) as archive:
                        archive.extractall(tmp)
                    (Path(tmp) / project.name).rename(project)
            if not (project / "project.godot").is_file():
                return "games7 폴더에 합팩 ZIP을 풀어 주세요. 설치 방법은 games7/README.md에 있습니다."
            engine = os.getenv("NEULBOM_GODOT") or shutil.which("godot4") or shutil.which("godot")
            if not engine:
                engine = next((str(p) for p in sorted(folder.glob("Godot*exe"))
                               if "console" not in p.name.lower()), None)
            if not engine or not Path(engine).is_file():
                return "소스판입니다. 내장판 ZIP을 이용하거나 games7에 Godot 4.8 실행 파일을 넣으세요."
            cmd = [engine, "--path", str(project)]
            if not (project / ".godot" / "imported").is_dir():
                subprocess.run(cmd + ["--headless", "--import"], check=True, timeout=120)
        _child = subprocess.Popen(cmd, cwd=exe.parent if exe else folder)
        try:
            _child.wait(timeout=0.4)
            return "합팩이 바로 종료되었습니다. Godot 4.8에서 프로젝트를 확인하세요."
        except subprocess.TimeoutExpired:
            return "합팩을 실행했습니다. 게임 창에서 F2로 셈을 불러 보세요."
