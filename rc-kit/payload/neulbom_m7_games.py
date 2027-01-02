"""늘봄 모듈 7. 로컬 PC에서만 합팩을 시작한다."""
import hashlib
import stat
import re
from pathlib import PurePosixPath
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
            try:
                _child.terminate()
                _child.wait(timeout=3)
            except (subprocess.TimeoutExpired, OSError):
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
PACK_SHA256 = "41e1a9fcac6c0e6d0569ac8274a78e0475bd3876ac5817194ea01ef594678bfc"
MAX_ARCHIVE = 512 * 1024 * 1024


def sha_file(path, limit=MAX_ARCHIVE):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("파일 형식 또는 크기 오류: " + path.name)
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            total += len(block)
            if total > limit:
                raise ValueError("파일 크기 한도 초과")
            h.update(block)
    return h.hexdigest()


def check_members(archive):
    members = archive.infolist()
    if len(members) > 4096 or sum(i.file_size for i in members) > MAX_ARCHIVE:
        raise ValueError("ZIP 압축 해제 한도 초과")
    seen = set()
    for i in members:
        name = i.filename
        # ZipInfo on Windows normalizes backslashes before exposing filename;
        # orig_filename preserves the raw decoded name. Reject normalization,
        # including NUL truncation, instead of validating only the sanitized alias.
        raw_name = i.orig_filename
        if raw_name != name or "\\" in raw_name or "\x00" in raw_name:
            raise ValueError("안전하지 않은 ZIP 원본 경로")
        parts = PurePosixPath(name).parts
        mode = stat.S_IFMT(i.external_attr >> 16)
        if (not parts or name.startswith("/") or "\\" in name or
                any(x in ("..", ".") or ":" in x or x.endswith((".", " ")) for x in parts)
                or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
                or name.rstrip("/").casefold() in seen):
            raise ValueError("안전하지 않은 ZIP 항목")
        seen.add(name.rstrip("/").casefold())
    return members


def ensure_project(folder):
    project = folder / "happack_10in1_v44"
    if project.is_symlink():
        raise ValueError("합팩 프로젝트 링크는 허용하지 않습니다.")
    package = folder / "HapPack_10in1_v4.4_SAM.zip"
    if not project.exists() and package.is_file():
        if sha_file(package) != PACK_SHA256:
            raise ValueError("합팩 ZIP이 변경되었거나 손상되었습니다. 원본을 다시 받아 주세요.")
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            with zipfile.ZipFile(package) as archive:
                members = check_members(archive)
                if any(PurePosixPath(i.filename).parts[0] != project.name for i in members):
                    raise ValueError("합팩 ZIP 구조 오류")
                archive.extractall(tmp, members)
            verified = Path(tmp) / project.name
            if not (verified / "project.godot").is_file():
                raise ValueError("project.godot 누락")
            verified.rename(project)
    if not (project / "project.godot").is_file():
        raise ValueError("games7 폴더에 합팩 ZIP을 넣어 주세요. 설치 방법: games7/README.md")
    return project


def runtime(base):
    folder = Path(base).resolve() / "games7"
    name = "HapPack.exe" if os.name == "nt" else "HapPack.x86_64"
    archive = folder / (name + ".zip")
    checksum = archive.with_suffix(".sha256")
    if not archive.exists() and not checksum.exists():
        return None
    if not archive.exists() or checksum.is_symlink() or not checksum.is_file() or checksum.stat().st_size > 256:
        raise ValueError("실행 패키지 또는 검사 파일이 없습니다.")
    if sha_file(archive) != checksum.read_text().strip():
        raise ValueError("실행 패키지가 손상되었습니다. 배포본을 다시 받아 주세요.")
    target = folder / "runtime"
    if target.is_symlink():
        raise ValueError("실행 폴더 링크는 허용하지 않습니다.")
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        with zipfile.ZipFile(archive) as z:
            check_members(z)
            for item in (name, "HapPack.pck"):
                with z.open(item) as src, (Path(tmp) / item).open("wb") as dest:
                    shutil.copyfileobj(src, dest)
        for item in (name, "HapPack.pck"):
            dest = target / item
            if dest.is_symlink():
                raise ValueError("실행 파일 링크는 허용하지 않습니다.")
            f = Path(tmp) / item
            if not dest.is_file() or sha_file(dest) != sha_file(f):
                f.replace(dest)
    exe = target / name
    if os.name != "nt":
        exe.chmod(0o755)
    return exe


def is_supported_engine(engine):
    if not engine or not Path(engine).is_file():
        return False
    path = Path(engine)
    # Windows GUI build may not attach to subprocess stdout. Use its
    # console companion for the version probe when present.
    probe = path.with_name(path.stem + "_console.exe")
    if os.name == "nt" and path.suffix.lower() == ".exe" and probe.is_file():
        path = probe
    try:
        result = subprocess.run([str(path), "--version"], timeout=10, capture_output=True)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and bool(re.match(rb"^4\.8(?:\.\d+)?\.stable(?:\.|$)", result.stdout.strip()))


def start(base, download=False):
    global _child
    folder = Path(base).resolve() / "games7"
    with _lock:
        if running():
            return "합팩이 이미 열려 있습니다."
        try:
            exe = runtime(base)
            if exe:
                cmd = [str(exe)]
            else:
                project = ensure_project(folder)
                explicit = os.getenv("NEULBOM_GODOT")
                if explicit and not is_supported_engine(explicit):
                    raise ValueError("NEULBOM_GODOT에 공식 Godot 4.8 안정판 실행 파일을 지정하세요.")
                engine = explicit or portable(folder, False)
                if engine and not is_supported_engine(engine):
                    engine = None
                if not engine:
                    candidates = [shutil.which(t) for t in ("godot4", "godot")]
                    candidates += [str(p) for p in sorted(folder.glob("Godot*exe"))
                                   if "console" not in p.name.lower()]
                    engine = next((p for p in candidates if is_supported_engine(p)), None)
                if not engine and download:
                    candidate = portable(folder, True)
                    if is_supported_engine(candidate):
                        engine = candidate
                if not engine:
                    return "Godot 준비 필요 · Windows 또는 Linux x86-64에서 공식 Godot 4.8 안정판을 사용할 수 있습니다."
                cmd = [str(Path(engine).resolve()), "--path", str(project)]
                if not (project / ".godot" / "imported").is_dir():
                    subprocess.run(cmd + ["--headless", "--import"], check=True, timeout=120)
            _child = subprocess.Popen(cmd, cwd=exe.parent if exe else folder,
                                      env={**os.environ,"NEULBOM_ART":str((folder/"art").resolve())})
            try:
                code = _child.wait(timeout=0.4)
                return f"합팩이 바로 종료되었습니다(코드 {code}). Godot 4.8 프로젝트를 확인하세요."
            except subprocess.TimeoutExpired:
                return "합팩을 실행했습니다. 게임 창에서 F2로 셈을 불러 보세요."
        except (OSError, ValueError, RuntimeError, KeyError, zipfile.BadZipFile,
                subprocess.SubprocessError) as exc:
            return "모듈 7 점검 필요 · " + str(exc)


def portable(folder, download):
    import json
    import urllib.request
    import platform
    import sys
    if platform.machine().lower() not in ("amd64","x86_64") or sys.platform not in ("win32","linux"):
        return None
    name = "Godot_v4.8-stable_" + ("win64.exe" if os.name == "nt" else "linux.x86_64")
    store = folder / "portable"
    if store.is_symlink():
        raise ValueError("Godot 저장 폴더 링크는 허용하지 않습니다.")
    exe = store / name
    companion = store / (Path(name).stem + "_console.exe")
    companion_digest = companion.with_suffix(".sha256")
    digest = store / (name + ".sha256")
    if exe.is_file() and digest.is_file():
        console_ok = (os.name != "nt" or not companion.exists() or
                      (not companion_digest.is_symlink() and companion_digest.is_file()
                       and companion_digest.stat().st_size <= 256
                       and sha_file(companion) == companion_digest.read_text().strip()))
        if console_ok and not digest.is_symlink() and digest.stat().st_size <= 256 and sha_file(exe) == digest.read_text().strip():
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
            total = 0
            for block in iter(lambda: response.read(1024 * 1024), b""):
                total += len(block)
                if total > MAX_ARCHIVE:
                    raise ValueError("다운로드 크기 한도 초과")
                fp.write(block)
        if "sha256:" + sha_file(archive) != asset["digest"]:
            raise ValueError("공식 파일과 일치하지 않습니다.")
        with zipfile.ZipFile(archive) as z:
            check_members(z)
            f = Path(z.extract(name, temp))
            if os.name == "nt" and companion.name in z.namelist():
                f_console = Path(z.extract(companion.name, temp))
                console_sha = sha_file(f_console)
                f_console.replace(companion)
                tmp_sha = Path(temp) / "console.sha256"
                tmp_sha.write_text(console_sha)
                tmp_sha.replace(companion_digest)
        if os.name != "nt":
            f.chmod(0o755)
        checksum = sha_file(f)
        f.replace(exe)
        tmp_sha = Path(temp) / "engine.sha256"
        tmp_sha.write_text(checksum)
        tmp_sha.replace(digest)
    return str(exe.resolve())
