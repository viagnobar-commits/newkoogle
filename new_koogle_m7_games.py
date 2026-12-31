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


def start(base):
    global _child
    folder = Path(base) / "games7"
    project = folder / "happack_6in1_godot4"
    with _lock:
        if _child is not None and _child.poll() is None:
            return "합팩이 이미 열려 있습니다."
        if (folder / "HapPack.exe").is_file() and os.name == "nt":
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
                return "Godot 4.8 실행 파일을 games7에 넣거나 NEULBOM_GODOT에 전체 경로를 지정하세요."
            cmd = [engine, "--path", str(project)]
            if not (project / ".godot" / "imported").is_dir():
                subprocess.run(cmd + ["--headless", "--import"], check=True, timeout=120)
        _child = subprocess.Popen(cmd, cwd=folder)
        try:
            _child.wait(timeout=0.4)
            return "합팩이 바로 종료되었습니다. Godot 4.8에서 프로젝트를 확인하세요."
        except subprocess.TimeoutExpired:
            return "합팩을 실행했습니다. 게임 창에서 F2로 셈을 불러 보세요."
