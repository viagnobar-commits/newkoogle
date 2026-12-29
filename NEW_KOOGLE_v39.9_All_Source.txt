# -*- coding: utf-8 -*-
# NEW KOOGLE v39.9 | Windows x64 | 중앙 허브 및 모듈 1~6
# 이 파일의 TXT와 PY는 동일합니다. Python 3.10 이상에서 PY 파일을 실행하세요.
# 서명 검증 준비: python -m pip install cryptography
# --extract-only 옵션은 원본 소스와 설정을 새 폴더에 풀기만 합니다.
# 기본 실행은 최초에만 폴더를 만들고 이후에는 같은 폴더의 설정과 데이터를 사용합니다.
# EXE 및 내장 Python은 Windows 실행용 ZIP에만 포함됩니다.
from pathlib import Path
import argparse
import subprocess
import sys

FILES = {}

# ===== 00_START_WINDOWS.cmd =====
FILES['00_START_WINDOWS.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" 

'''[1:-1].replace('\n','\r\n')

# ===== 01_INSTALL_MEDIA.cmd =====
FILES['01_INSTALL_MEDIA.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" --install-only

'''[1:-1].replace('\n','\r\n')

# ===== 02_FORCE_BUNDLED.cmd =====
FILES['02_FORCE_BUNDLED.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" --embedded

'''[1:-1].replace('\n','\r\n')

# ===== 03_DIAGNOSE.cmd =====
FILES['03_DIAGNOSE.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" --check

'''[1:-1].replace('\n','\r\n')

# ===== NK_CHECK.cmd =====
FILES['NK_CHECK.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" --check

'''[1:-1].replace('\n','\r\n')

# ===== NK_CORE.cmd =====
FILES['NK_CORE.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" --core-only

'''[1:-1].replace('\n','\r\n')

# ===== NK_EMBEDDED.cmd =====
FILES['NK_EMBEDDED.cmd'] = r'''
@echo off
call "%~dp0NK_START.cmd" --embedded --core-only

'''[1:-1].replace('\n','\r\n')

# ===== NK_START.cmd =====
FILES['NK_START.cmd'] = r'''
@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || goto extract
if not exist "new_koogle_hub.py" goto extract
if not exist "nk_windows_quickstart.py" goto extract
title NEW KOOGLE - Safe Start R1
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "NK_LAN_MODE="
set "NK_START_LOG=%~dp0NEW_KOOGLE_START_LOG.txt"
> "%NK_START_LOG%" echo NEW KOOGLE Safe Start R1 - Windows - %DATE% %TIME%
if errorlevel 1 goto writable
echo [START] NEW KOOGLE Safe Start R1
echo [LOG] "%NK_START_LOG%"
set "PYEXE="
set "FORCE="
set "MODE=--core-only"
set "NO_BROWSER="
:args
if "%~1"=="" goto select
if /i "%~1"=="--embedded" set "FORCE=1"
if /i "%~1"=="--check" set "MODE=--check"
if /i "%~1"=="--core-only" set "MODE=--core-only"
if /i "%~1"=="--install-only" set "MODE=--install-only"
if /i "%~1"=="--no-browser" set "NO_BROWSER=--no-browser"
shift
goto args
:select
if defined FORCE goto bundled
if defined NK_PYTHON_EXE call :candidate "%NK_PYTHON_EXE%"
if defined PYEXE goto installed
for %%V in (315 314 313 312 311 310) do if not defined PYEXE call :candidate "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
for %%V in (315 314 313 312 311 310) do if not defined PYEXE call :candidate "%ProgramFiles%\Python%%V\python.exe"
for %%P in (python.exe) do if not defined PYEXE call :candidate "%%~$PATH:P"
if defined PYEXE goto installed
:bundled
set "NK_PYTHON_MODE=bundled"
call :candidate "%~dp0runtime\windows-x64\python.exe"
if not defined PYEXE goto no_python
goto run
:installed
set "NK_PYTHON_MODE=installed"
:run
echo [PYTHON] %NK_PYTHON_MODE% "%PYEXE%"
>>"%NK_START_LOG%" echo [PYTHON] %NK_PYTHON_MODE% "%PYEXE%"
if /i "%MODE%"=="--install-only" goto media
"%PYEXE%" -X utf8 -u "%~dp0nk_windows_quickstart.py" %MODE% %NO_BROWSER%
set "RC=%ERRORLEVEL%"
goto finish
:media
echo [MEDIA] Only missing tools will be offered for installation.
"%PYEXE%" -X utf8 -u "%~dp0nk_dependencies.py" --install-only
set "RC=%ERRORLEVEL%"
goto finish
:finish
>>"%NK_START_LOG%" echo [EXIT] %RC%
echo.
echo Exit code: %RC%
echo Log: "%NK_START_LOG%"
if not "%RC%"=="0" echo If startup failed, send the error messages from this log.
pause
exit /b %RC%
:candidate
if "%~1"=="" exit /b 0
if not exist "%~1" exit /b 0
rem Avoid Windows Store alias / installer stubs.
set "CANDIDATE=%~f1"
if /i not "%CANDIDATE:\Microsoft\WindowsApps\=%"=="%CANDIDATE%" exit /b 0
echo [CHECK PYTHON] "%~1"
>>"%NK_START_LOG%" echo [CHECK PYTHON] "%~1"
"%~1" -E -X utf8 -c "import sys,sqlite3,ssl,ctypes,zlib,hashlib,concurrent.futures,xml.etree.ElementTree; print(sys.version); sys.exit(0 if sys.version_info >= (3,10) else 1)" >>"%NK_START_LOG%" 2>&1
set "PRC=%ERRORLEVEL%"
>>"%NK_START_LOG%" echo [PYTHON PROBE EXIT] %PRC%
if "%PRC%"=="0" set "PYEXE=%~f1"
exit /b 0
:no_python
echo [ERROR] No working Python 3.10+ found, including bundled Python.
echo Read "%NK_START_LOG%" for details.
>>"%NK_START_LOG%" echo [ERROR] Both Python selection paths failed.
pause
exit /b 1
:extract
echo [ERROR] Required files not found. Extract ALL files from the ZIP first.
pause
exit /b 1
:writable
echo [ERROR] Unable to write the startup log. Extract to a writable folder, e.g. Documents.
pause
exit /b 1

'''[1:-1].replace('\n','\r\n')

# ===== START_KOOGLE.py =====
FILES['START_KOOGLE.py'] = r'''
# -*- coding: utf-8 -*-
"""Optional common OS dispatcher for PCs with a working Python installation."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

BASE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description="NEW KOOGLE v39.6 OS auto-detection")
    modes=p.add_mutually_exclusive_group()
    for flag in ("check","core-only","install-only"):
        modes.add_argument("--"+flag,action="store_true")
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--embedded",action="store_true")
    a=p.parse_args()
    options=[flag for flag in ("--check","--core-only","--install-only","--no-browser","--embedded")
             if getattr(a,flag[2:].replace("-","_"))]
    env=os.environ.copy()
    if sys.platform=="win32":
        root=Path(env.get("SystemRoot",r"C:\Windows"))
        cmd=[str(root/"System32"/"cmd.exe"),"/D","/C","NK_START.cmd",*options]
        print("Windows detected: WinGet for media packages.",flush=True)
    elif sys.platform.startswith("linux"):
        cmd=["/bin/bash",str(BASE/"NK_START.sh"),*options]
        print("Linux detected: APT/DNF selected by distribution.",flush=True)
    else:
        print(f"Unsupported OS: {sys.platform}; no installation performed.",flush=True)
        return 2
    if not a.embedded:
        # The Python already used to start this dispatcher becomes the first candidate.
        env["NK_PYTHON_EXE"]=sys.executable
    return subprocess.call(cmd,cwd=str(BASE),env=env)

if __name__=="__main__":
    sys.exit(main())

'''[1:-1]

# ===== new_koogle_core.py =====
FILES['new_koogle_core.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 공통 코어 & 철통 보안 엔진 (new_koogle_core.py, v2.0.0)
================================================================================
- 로컬 호스트(127.0.0.1) 및 선택형 같은 Wi-Fi(--lan) 실행 · 외부 인터넷 노출 차단
- 로그인 없는 공개 실행판 (개인정보·이메일·인증 해시 미포함)
- ENC1(HMAC-SHA256 인증 암호화) 금고 · SSRF(사설망/리다이렉트) 차단 · HTML 이스케이프
- 주간(7일) / 월간(30일) 최신 웹 문서·링크 업데이트 철칙 추적
================================================================================
"""

import hashlib
import hmac
import html
import http.client
import ipaddress
import json
import os
import secrets
import shutil
import smtplib
import socket
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request
from email.message import EmailMessage
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()

NEW_KOOGLE_VERSION = "2.2.1-final"
VAULT_KEY_PATH = BASE_DIR / "new_koogle_vault.key"
UPDATE_LOG_PATH = BASE_DIR / "new_koogle_update_policy.json"
BACKUP_DIR = BASE_DIR / "new_koogle_backups"
STAGING_DIR = BASE_DIR / "new_koogle_staging"

PORTS = {
    "hub": 8890,
    "m1": 8891,
    "m2": 8892,
    "m3": 8893,
    "m4": 8894,
    "m5": 8895,
    "m6": 8896,
}

MODULE_REGISTRY = [
    {"id": "hub", "no": 0, "name": "뉴 쿠글 중앙 허브", "file": "new_koogle_hub.py", "port": 8890},
    {"id": "m1", "no": 1, "name": "모듈 1 · 통합검색·웹문서·논리연산", "file": "new_koogle_m1_portal.py", "port": 8891},
    {"id": "m2", "no": 2, "name": "모듈 2 · 스마트 TV (On-Demand)", "file": "new_koogle_m2_tv.py", "port": 8892, "on_demand": True},
    {"id": "m3", "no": 3, "name": "모듈 3 · 재가요양센터 통합관리", "file": "new_koogle_m3_care.py", "port": 8893},
    {"id": "m4", "no": 4, "name": "모듈 4 · AI 음악 (0원 무료 + Lyria)", "file": "new_koogle_m4_music.py", "port": 8894},
    {"id": "m5", "no": 5, "name": "모듈 5 · 철통 보안·백신·무결성", "file": "new_koogle_m5_security.py", "port": 8895},
    {"id": "m6", "no": 6, "name": "모듈 6 · 전체 모듈 업데이트·버전 관리", "file": "new_koogle_m6_updater.py", "port": 8896},
]


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def atomic_write_json(path: Path, obj) -> None:
    raw = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
    atomic_write_bytes(path, raw)


def read_json_safe(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def ensure_vault_key() -> bytes:
    if VAULT_KEY_PATH.exists():
        raw = VAULT_KEY_PATH.read_bytes()
        if len(raw) >= 32:
            return raw[:32]
    key = secrets.token_bytes(32)
    atomic_write_bytes(VAULT_KEY_PATH, key)
    return key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    cnt = 0
    while len(out) < length:
        out.extend(hashlib.sha256(enc_key + nonce + cnt.to_bytes(4, "big")).digest())
        cnt += 1
    return bytes(out[:length])


def vault_encrypt(plain: str) -> str:
    """ENC1: 인증 암호화 (암호화 키 + MAC 키 분리 + HMAC-SHA256 무결성 검증)."""
    if not plain:
        return ""
    if plain.startswith("ENC1:"):
        return plain
    master = ensure_vault_key()
    enc_k = hashlib.sha256(master + b":enc").digest()
    mac_k = hashlib.sha256(master + b":mac").digest()
    nonce = secrets.token_bytes(16)
    pt = plain.encode("utf-8")
    ks = _keystream(enc_k, nonce, len(pt))
    ct = bytes(a ^ b for a, b in zip(pt, ks))
    tag = hmac.new(mac_k, nonce + ct, hashlib.sha256).digest()[:16]
    return "ENC1:" + (nonce + tag + ct).hex()


def vault_decrypt(token: str) -> str:
    if not token:
        return ""
    if not token.startswith("ENC1:"):
        return token
    try:
        raw = bytes.fromhex(token[5:])
        if len(raw) < 32:
            return ""
        nonce, tag, ct = raw[:16], raw[16:32], raw[32:]
        master = ensure_vault_key()
        enc_k = hashlib.sha256(master + b":enc").digest()
        mac_k = hashlib.sha256(master + b":mac").digest()
        expected = hmac.new(mac_k, nonce + ct, hashlib.sha256).digest()[:16]
        if not hmac.compare_digest(tag, expected):
            return ""
        ks = _keystream(enc_k, nonce, len(ct))
        pt = bytes(a ^ b for a, b in zip(ct, ks))
        return pt.decode("utf-8")
    except Exception:
        return ""


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """리다이렉트 대상 URL도 SSRF 사설망 차단을 통과해야만 허용."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        abs_url = urllib.parse.urljoin(req.full_url, newurl)
        ok, err = is_safe_public_url(abs_url)
        if not ok:
            raise urllib.error.URLError(f"차단된 리다이렉트 대상: {err}")
        return super().redirect_request(req, fp, code, msg, headers, abs_url)


def safe_fetch_url_bytes(url: str, timeout: int = 12, max_bytes: int = 1_500_000) -> bytes:
    ok, err = is_safe_public_url(url)
    if not ok:
        raise ValueError(err)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": "NewKOOGLE-Personal/2.0"})
    with opener.open(req, timeout=timeout) as r:
        return r.read(max_bytes)


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """SSRF 방어: http/https 스킴 및 사설/루프백/링크로컬 IP 차단."""
    try:
        u = urllib.parse.urlsplit((url or "").strip())
        if u.scheme not in ("http", "https"):
            return False, "http 또는 https URL만 허용됩니다."
        if u.username is not None or u.password is not None:
            return False, "URL 인증정보 차단"
        host = (u.hostname or "").strip().lower()
        if not host or host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return False, "로컬 호스트 주소는 수집할 수 없습니다."
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_global or ip.is_multicast:
                return False, "사설망 또는 예약된 IP 주소는 차단됩니다."
        except ValueError:
            try:
                resolved = socket.getaddrinfo(host, None)
                if not resolved:
                    return False, "DNS 결과 없음"
                for item in resolved:
                    ip = ipaddress.ip_address(item[4][0].split("%")[0])
                    if not ip.is_global or ip.is_multicast:
                        return False, "사설망으로 해석되는 도메인은 차단됩니다."
            except Exception:
                return False, "DNS 확인 실패: 차단"
        return True, ""
    except Exception as e:
        return False, f"잘못된 URL 형식: {e}"


def get_update_policy_status() -> dict:
    """주간(7일) / 월간(30일) 최신 웹 문서 업데이트 철칙 상태 반환."""
    now = time.time()
    pol = read_json_safe(UPDATE_LOG_PATH, {
        "last_update_ts": now,
        "last_update_str": time.strftime("%Y-%m-%d %H:%M:%S"),
        "weekly_days": 7,
        "monthly_days": 30,
        "history": [{"ver": NEW_KOOGLE_VERSION, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "뉴 쿠글 v2.0.0 전체 감사·보완"}],
    })
    if not UPDATE_LOG_PATH.exists():
        atomic_write_json(UPDATE_LOG_PATH, pol)
    elapsed_days = max(0.0, (now - float(pol.get("last_update_ts") or now)) / 86400.0)
    w_rem = round(7.0 - elapsed_days, 1)
    m_rem = round(30.0 - elapsed_days, 1)
    level = "ok"
    if m_rem <= 0:
        level = "overdue_month"
    elif w_rem <= 0:
        level = "due_week"
    return {
        "last_update_str": pol.get("last_update_str", "-"),
        "weekly_remaining_days": w_rem,
        "monthly_remaining_days": m_rem,
        "level": level,
        "history": (pol.get("history") or [])[:12],
    }


def record_update_event(ver: str, note: str, source_urls: list[str] | None = None) -> dict:
    now = time.time()
    pol = read_json_safe(UPDATE_LOG_PATH, {"history": []})
    hist = pol.get("history") or []
    hist.insert(0, {
        "ver": ver,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "note": note,
        "sources": source_urls or [],
    })
    pol.update({
        "last_update_ts": now,
        "last_update_str": time.strftime("%Y-%m-%d %H:%M:%S"),
        "weekly_days": 7,
        "monthly_days": 30,
        "history": hist[:30],
    })
    atomic_write_json(UPDATE_LOG_PATH, pol)
    return get_update_policy_status()


def sha256_file(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stop_local_port(port: int) -> bool:
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2.0)
        hdrs = {"Content-Type": "application/json", "Host": f"127.0.0.1:{port}"}
        conn.request("POST", "/api/shutdown", body=b"{}", headers=hdrs)
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status == 200
    except Exception:
        return False


def probe_new_koogle_hub(port: int) -> bool:
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1.5)
        conn.request("GET", "/api/hub/state", headers={"Host": f"127.0.0.1:{port}"})
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status in (200, 401)
    except Exception:
        return False


def backup_all_data(reason: str = "auto", keep: int = 10) -> dict:
    """SQLite DB 온라인 백업 + JSON 상태 파일 안전 스냅샷 + 오래된 임시파일 정리."""
    snap_root = BACKUP_DIR / "data_snapshots"
    snap_root.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_reason = "".join(c for c in (reason or "auto") if c.isalnum() or c in ("_", "-"))[:20] or "auto"
    dest = snap_root / f"{stamp}_{safe_reason}"
    dest.mkdir(parents=True, exist_ok=True)

    backed_files = []
    # 1) SQLite DB 온라인 백업 (실행 중에도 손상 없이 일관된 스냅샷 생성)
    for db_p in sorted(BASE_DIR.glob("*.sqlite3")):
        try:
            src_conn = sqlite3.connect(str(db_p), timeout=5.0)
            dst_conn = sqlite3.connect(str(dest / db_p.name))
            with dst_conn:
                src_conn.backup(dst_conn)
            dst_conn.close()
            src_conn.close()
            backed_files.append(db_p.name)
        except Exception:
            try:
                (dest / db_p.name).write_bytes(db_p.read_bytes())
                backed_files.append(db_p.name)
            except Exception:
                pass

    # 2) JSON 상태·정책·무결성 파일, tv_m2 설정/구독 및 볼트 키 백업
    tv_dir = BASE_DIR / "tv_m2"
    if tv_dir.is_dir():
        for tv_name in ("config.json", "subscriptions.json", "player_state.json"):
            tp = tv_dir / tv_name
            if tp.is_file():
                try:
                    (dest / f"tv_m2_{tv_name}").write_bytes(tp.read_bytes())
                    backed_files.append(f"tv_m2/{tv_name}")
                except Exception:
                    pass
    for jf in sorted(BASE_DIR.glob("new_koogle_*.json")):
        try:
            (dest / jf.name).write_bytes(jf.read_bytes())
            backed_files.append(jf.name)
        except Exception:
            pass
    if VAULT_KEY_PATH.exists():
        try:
            (dest / VAULT_KEY_PATH.name).write_bytes(VAULT_KEY_PATH.read_bytes())
            backed_files.append(VAULT_KEY_PATH.name)
        except Exception:
            pass

    # 3) 빈 스냅샷이면 정리, 아니면 최근 keep개만 유지
    if not backed_files:
        try:
            dest.rmdir()
        except Exception:
            pass
    else:
        snaps = sorted([d for d in snap_root.iterdir() if d.is_dir()], key=lambda d: d.name)
        for old_d in snaps[:-max(1, int(keep))]:
            shutil.rmtree(old_d, ignore_errors=True)

    # 4) 1시간 이상 지난 잔여 .tmp 임시파일 정리
    cleaned_tmp = 0
    now = time.time()
    for tmp_p in BASE_DIR.glob("*.tmp"):
        try:
            if (now - tmp_p.stat().st_mtime) > 3600:
                tmp_p.unlink()
                cleaned_tmp += 1
        except Exception:
            pass

    return {
        "ok": True,
        "count": len(backed_files),
        "files": backed_files,
        "dir": str(dest) if backed_files else "",
        "cleaned_tmp": cleaned_tmp,
        "message": f"데이터 {len(backed_files)}개 안전 백업 완료 (임시파일 {cleaned_tmp}개 정리)",
    }


def is_lan_mode() -> bool:
    return (os.environ.get("NK_LAN_MODE") == "1") or ("--lan" in sys.argv)


def get_bind_host() -> str:
    return "" if is_lan_mode() else "127.0.0.1"


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.3)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return "127.0.0.1"


def _is_private_or_loopback_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address((ip_str or "").split("%")[0].strip())
        return bool(ip.is_private or ip.is_loopback)
    except Exception:
        return False


def check_localhost_request(handler) -> bool:
    host_only = (handler.headers.get("Host") or "").split(":")[0].strip().lower()
    client_ip = (handler.client_address[0] if handler.client_address else "").strip()
    if not is_lan_mode():
        return host_only in ("localhost", "127.0.0.1", "") and client_ip in ("127.0.0.1", "::1")
    if not _is_private_or_loopback_ip(client_ip):
        return False
    if host_only in ("localhost", "127.0.0.1", ""):
        return True
    return _is_private_or_loopback_ip(host_only) or host_only.endswith(".local")


def read_json_body(handler, max_bytes: int = 8_000_000) -> dict:
    ln = int(handler.headers.get("Content-Length") or 0)
    if ln < 0 or ln > max_bytes:
        raise ValueError(f"요청 본문 크기 초과 ({ln} bytes)")
    if ln == 0:
        return {}
    return json.loads(handler.rfile.read(ln).decode("utf-8"))


def make_sqlite_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


COMMON_CSS = """
:root{--bg:#070d1a;--panel:#0e172c;--panel2:#13203d;--line:#22345e;--txt:#e6eefc;--muted:#93a7cc;--blue:#4f8cff;--green:#22c55e;--amber:#f59e0b;--red:#ef4444}
*{box-sizing:border-box}
body{margin:0;font-family:'Malgun Gothic','Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--txt);font-size:13.5px}
.wrap{max-width:1360px;margin:0 auto;padding:14px}
.topbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin-bottom:12px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:12px}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.grid-2{display:grid;grid-template-columns:1.15fr .85fr;gap:12px}
@media(max-width:980px){.grid-2{grid-template-columns:1fr}}
button,input,select,textarea{background:#091124;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font:inherit}
button{cursor:pointer;background:var(--panel2)}
button:hover{border-color:var(--blue)}
button.primary{background:#1f5eff;border-color:#3b76ff;font-weight:700}
button.green{background:#15803d;border-color:#22c55e;font-weight:700}
button.danger{background:#991b1b;border-color:#ef4444;font-weight:700}
.badge{font-size:11.5px;padding:3px 9px;border-radius:999px;background:#162442;border:1px solid var(--line);display:inline-flex;align-items:center;gap:4px}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left}
.chat-feed{height:220px;overflow:auto;background:#060c18;border:1px solid var(--line);border-radius:8px;padding:8px;display:flex;flex-direction:column;gap:6px}
.msg{padding:7px 10px;border-radius:8px;white-space:pre-wrap;font-size:12.5px;line-height:1.45}
.msg.user{align-self:flex-end;background:#1d3b72}
.msg.bot{align-self:flex-start;background:#13203b;border:1px solid var(--line)}
.modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.68);display:flex;align-items:center;justify-content:center;z-index:100}
.modal-bg[hidden]{display:none}
.modal-win{width:min(680px,95vw);max-height:88vh;overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}
.toast{position:fixed;right:14px;bottom:14px;background:#142342;border:1px solid var(--blue);padding:9px 13px;border-radius:9px;z-index:9999}
"""

COMMON_TIP_AND_HELP_JS = """
function esc(s){return String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function toast(m){const d=document.createElement('div');d.className='toast';d.textContent=m;document.body.append(d);setTimeout(()=>d.remove(),2800);}
async function apiJson(u,o){
  const opts=Object.assign({},o||{});
  const hdr=Object.assign({},opts.headers||{});
  opts.headers=hdr;
  const r=await fetch(u,opts),d=await r.json();
  if(!r.ok||d.ok===false)throw Error(d.error||d.message||'요청 실패');
  return d;
}
"""

def inject_help_and_tip(html_text: str, module_title: str, help_lines: list[str]) -> str:
    from new_koogle_help import render
    if 'name="viewport"' not in html_text:
        html_text = html_text.replace("<head>", '<head><meta name="viewport" content="width=device-width, initial-scale=1">', 1)
    key = "hub" if "중앙 허브" in module_title else "m"+module_title.split()[1]
    return render(html_text,key,help_lines if key in ("m1","m4","m5") else [])

'''[1:-1]

# ===== new_koogle_hub.py =====
FILES['new_koogle_hub.py'] = r'''
# -*- coding: utf-8 -*-
"""뉴 쿠글 (New KOOGLE) · 중앙 허브 (new_koogle_hub.py, 포트 8890, v2.0.0-final)"""

import argparse
import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import new_koogle_core as core
import new_koogle_updates as updates
import new_koogle_launcher as launcher

HUB_VERSION = "39.9-test"
DEFAULT_PORT = core.PORTS["hub"]
STATE_PATH = core.BASE_DIR / "new_koogle_hub_state.json"
LOCK = threading.Lock()
SERVER_REF = {"server": None}


def _load_state() -> dict:
    st = {"auto_start_all": False, "win_startup": False, "version": HUB_VERSION}
    st.update(core.read_json_safe(STATE_PATH, {}))
    return st


def _save_state(st: dict) -> None:
    core.atomic_write_json(STATE_PATH, st)


def start_all_modules() -> dict:
    with LOCK:
        st = _load_state()
        st["auto_start_all"] = True
        _save_state(st)
    auto_mods = [m for m in core.MODULE_REGISTRY if m["no"] > 0 and not m.get("on_demand")]
    ok_n = sum(1 for m in auto_mods if launcher.launch_one(m["id"], m["file"], m["port"]))
    return {"ok": ok_n == len(auto_mods), "started": ok_n, "message": f"기본 모듈 {ok_n}개 실행 완료 (모듈 2 스마트 TV는 탭 클릭 시 필요 실행)"}


def stop_all_modules(clear_auto: bool = True) -> dict:
    if clear_auto:
        with LOCK:
            st = _load_state()
            st["auto_start_all"] = False
            _save_state(st)
    stopped = 0
    for m in core.MODULE_REGISTRY:
        if m["no"] > 0:
            p = launcher.pop_proc(m["id"])
            if p and p.poll() is None:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()
                stopped += 1
    return {"ok": True, "stopped": stopped, "message": f"실행 중인 모듈 {stopped}개를 안전 종료했습니다."}


def start_one_module(mod_id: str) -> dict:
    import socket, time
    target = next((m for m in core.MODULE_REGISTRY if m["id"] == mod_id and m["no"] > 0), None)
    if not target:
        return {"ok": False, "error": "알 수 없는 모듈입니다."}
    if not launcher.is_running(mod_id):
        ok = launcher.launch_one(target["id"], target["file"], target["port"])
        if not ok:
            return {"ok": False, "error": f"{target['name']} 실행에 실패했습니다."}
        deadline = time.time() + updates.setting("hub")
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", target["port"]), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            return {"ok": False, "error":"시작 확인 시간 초과 · 포트를 확인하세요."}
    return {"ok": True, "module": target}


def create_desktop_shortcut() -> dict:
    if os.name != "nt":
        return {"ok": False, "error": "바탕화면 바로가기 아이콘 생성은 Windows PC에서 동작합니다."}
    desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
    if not desktop.exists():
        desktop = Path.home()
    hub_exe = core.BASE_DIR / "new_koogle_hub.exe"
    if hub_exe.exists():
        target, args = str(hub_exe), ""
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        target = str(pyw if pyw.exists() else sys.executable)
        args = f'"{Path(__file__).resolve()}"'
    lnk = desktop / "뉴 쿠글 (New KOOGLE).lnk"
    ps_cmd = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(" + json.dumps(str(lnk)) + ");"
        "$s.TargetPath=" + json.dumps(target) + ";"
        "$s.Arguments=" + json.dumps(args) + ";"
        "$s.WorkingDirectory=" + json.dumps(str(core.BASE_DIR)) + ";"
        "$s.Description='뉴 쿠글 개인 전용 통합 허브';$s.Save()"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=8)
        if r.returncode == 0 and lnk.exists():
            return {"ok": True, "message": "바탕화면에 [뉴 쿠글 (New KOOGLE)] 아이콘을 생성했습니다."}
    except Exception:
        pass
    bat = desktop / "뉴 쿠글 (New KOOGLE).bat"
    bat.write_text(f'@echo off\ncd /d "{core.BASE_DIR}"\nstart "" {json.dumps(target)} {args}\n', encoding="utf-8")
    return {"ok": True, "message": "바탕화면에 [뉴 쿠글 (New KOOGLE).bat] 실행 아이콘을 생성했습니다."}


def toggle_win_startup(enable: bool) -> dict:
    with LOCK:
        st = _load_state()
        st["win_startup"] = bool(enable)
        _save_state(st)
    if os.name != "nt":
        return {"ok": True, "win_startup": bool(enable), "message": f"시작 프로그램 옵션 저장됨 (현재 OS는 Windows가 아니므로 수동 실행: {'ON' if enable else 'OFF'})"}
    startup_dir = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    bat = startup_dir / "NewKOOGLE_AutoStart.bat"
    if enable:
        startup_dir.mkdir(parents=True, exist_ok=True)
        hub_exe = core.BASE_DIR / "new_koogle_hub.exe"
        cmd = f'"{hub_exe}"' if hub_exe.exists() else f'"{sys.executable}" "{Path(__file__).resolve()}"'
        bat.write_text(f'@echo off\ncd /d "{core.BASE_DIR}"\nstart "" {cmd}\n', encoding="utf-8")
        return {"ok": True, "win_startup": True, "message": "Windows 시작 프로그램에 등록되었습니다."}
    if bat.exists():
        bat.unlink()
    return {"ok": True, "win_startup": False, "message": "Windows 시작 프로그램 등록을 해제했습니다."}


HTML_HUB = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 중앙 허브</title>
<style>{core.COMMON_CSS}
.tabbar{{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0;align-items:center}}
.tabbtn{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px}}
.tabbtn.active{{background:#2563eb;color:#fff;border-color:#3b82f6;font-weight:700}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🏠 뉴 쿠글 (New KOOGLE) 중앙 허브 (v{HUB_VERSION})</strong>
<span id="pol-badge" class="badge">주간/월간: -</span>
<span id="lan-badge" class="badge" title="PC 단독(127.0.0.1) 또는 같은 Wi-Fi 모바일 브라우저 접속 주소">--lan 상태</span></div>
<div class="row">
<button type="button" class="primary" onclick="startAll()" title="한 번 켜두면 다음 실행 시에도 자동 전체 실행됩니다.">▶ 전체 실행</button>
<button type="button" class="danger" onclick="stopAll()">⏹ 전체 중지</button>
<button type="button" onclick="chkAll()">🧪 종합 점검</button>
<button type="button" onclick="exportTxt()">📄 .TXT 동기화</button>
<button type="button" onclick="backupData()" title="SQLite DB와 상태 JSON을 손상 없이 스냅샷 백업하고 임시파일을 정리합니다.">💾 데이터 백업·정리</button>
<button type="button" onclick="mkShortcut()" title="Windows 바탕화면에 원클릭 실행 아이콘 생성">📌 바탕화면 아이콘</button>
<label class="badge" title="PC 켤 때 자동 실행 여부 (선택)"><input id="win-start" type="checkbox" onchange="setStartup(this.checked)"> 부팅 자동실행</label>
<button type="button" class="green" onclick="openManual()" title="전 모듈 사용설명서 보기 · 화면 편집 · A4 인쇄/PDF 저장">📖 사용설명서</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false" title="중앙 허브 빠른 도움말 (F1)">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>
<div id="ws-tabs" class="tabbar"><button type="button" id="tab-home" class="tabbtn active" onclick="showHome()">🏠 허브 목록</button></div>
<div id="hub-home" class="panel"><table><tr><th>모듈</th><th>포트</th><th>상태</th><th>열기 (단일 창)</th></tr><tbody id="mod-rows"></tbody></table></div>
<div id="ws-view" class="panel" hidden style="padding:8px">
<div class="row" style="justify-content:space-between;margin-bottom:8px">
<div class="row"><strong id="ws-title">모듈</strong><span id="ws-port" class="badge"></span></div>
<div class="row"><button type="button" onclick="reloadMod()">🔄 새로고침</button><button type="button" class="primary" onclick="showHome()">🏠 허브 목록으로</button></div>
</div>
<iframe id="mod-frame" allow="autoplay; fullscreen" title="뉴 쿠글 모듈 창" style="width:100%;height:calc(100vh - 205px);min-height:560px;border:1px solid #2c3e5e;border-radius:10px;background:#0b1220"></iframe>
</div>
</div>
<script>{core.COMMON_TIP_AND_HELP_JS}
let ACTIVE_MOD_ID='';
let LAST_MODS=[];
function renderTabs(){{
  const bar=document.getElementById('ws-tabs');
  const homeBtn=`<button type="button" id="tab-home" class="tabbtn ${{ACTIVE_MOD_ID===''?'active':''}}" onclick="showHome()">🏠 허브 목록</button>`;
  const modBtns=(LAST_MODS||[]).map(m=>`<button type="button" class="tabbtn ${{ACTIVE_MOD_ID===m.id?'active':''}}" onclick="openMod('${{m.id}}',${{m.port}},'${{esc(m.name)}}')">${{m.running?'🟢':'⚪'}} ${{esc(m.name)}}</button>`).join('');
  bar.innerHTML=homeBtn+modBtns;
}}
function showHome(){{
  ACTIVE_MOD_ID='';
  document.getElementById('hub-home').hidden=false;
  document.getElementById('ws-view').hidden=true;
  renderTabs();
loadState();
}}
async function openMod(id,port,name){{
  try{{
    const r=await apiJson('/api/hub/open_module',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{id}})}});
    ACTIVE_MOD_ID=id;
    document.getElementById('hub-home').hidden=true;
    document.getElementById('ws-view').hidden=false;
    document.getElementById('ws-title').textContent=name||r.module.name;
    document.getElementById('ws-port').textContent=location.hostname+':'+port;
    const fr=document.getElementById('mod-frame');
    const targetUrl=location.protocol+'//'+location.hostname+':'+port+'/';
    if(id==='m2'||fr.getAttribute('data-mod')!==id||!fr.src){{fr.src=targetUrl;fr.setAttribute('data-mod',id);}}
    renderTabs();
    loadState();
  }}catch(e){{toast(e.message);}}
}}
function reloadMod(){{const fr=document.getElementById('mod-frame');if(fr.src)fr.src=fr.src;}}
function openManual(){{window.open('/manual','_blank','noopener');}}
async function loadState(){{const d=await apiJson('/api/hub/state');LAST_MODS=d.modules||[];document.getElementById('pol-badge').textContent=`주간 D-${{d.policy.weekly_remaining_days}} · 월간 D-${{d.policy.monthly_remaining_days}}`;const lb=document.getElementById('lan-badge');if(lb){{if(d.lan_mode){{lb.textContent=`📱 모바일 Wi-Fi: ${{d.lan_url}}`;lb.style.color='#4ade80';}}else{{lb.textContent='🔒 PC 단독(127.0.0.1)';lb.style.color='#93c5fd';}}}}document.getElementById('win-start').checked=Boolean(d.win_startup);document.getElementById('mod-rows').innerHTML=LAST_MODS.map(m=>`<tr><td><b>${{esc(m.name)}}</b></td><td>${{m.port}}</td><td>${{m.running?'🟢 실행 중':'⚪ 대기'}}</td><td><button type="button" class="primary" onclick="openMod('${{m.id}}',${{m.port}},'${{esc(m.name)}}')">열기</button></td></tr>`
).join('');renderTabs();}}
async function startAll(){{const d=await apiJson('/api/hub/start_all',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.message);loadState();}}
async function stopAll(){{const d=await apiJson('/api/hub/stop_all',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.message);showHome();}}
async function chkAll(){{const d=await apiJson('/api/hub/check',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.ok?'전 모듈 문법·무결성 통과!':'일부 모듈 점검 필요');}}
async function exportTxt(){{const d=await apiJson('/api/hub/export_txt',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(`.TXT 사본 ${{d.count}}개 동기화 완료`);}}
async function backupData(){{const d=await apiJson('/api/hub/backup_data',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.message||`데이터 ${{d.count}}개 백업 완료`);}}
async function mkShortcut(){{try{{const d=await apiJson('/api/hub/shortcut',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.message);}}catch(e){{toast(e.message);}}}}
async function setStartup(en){{try{{const d=await apiJson('/api/hub/startup',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{enable:en}})}});toast(d.message);}}catch(e){{toast(e.message);}}}}
loadState().catch(e=>toast('목록 조회 실패 '+e.message));
</script></body></html>"""


MANUAL_HTML = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>뉴 쿠글 (New KOOGLE) 통합 사용설명서 · 편집/인쇄 매뉴얼</title>
<style>
  :root{--bg:#f8fafc;--card:#ffffff;--ink:#0f172a;--muted:#475569;--line:#cbd5e1;--blue:#1d4ed8;--green:#15803d;--amber:#b45309}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:'Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif;line-height:1.65;font-size:14px}
  .toolbar{position:sticky;top:0;z-index:50;background:#0f172a;color:#f8fafc;padding:10px 18px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;box-shadow:0 4px 12px rgba(0,0,0,.18)}
  .toolbar .grp{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
  .btn{border:1px solid #475569;background:#1e293b;color:#f8fafc;border-radius:8px;padding:7px 13px;font-size:13px;font-weight:600;cursor:pointer}
  .btn:hover{background:#334155}
  .btn.pri{background:#2563eb;border-color:#60a5fa}
  .btn.pri:hover{background:#1d4ed8}
  .btn.grn{background:#16a34a;border-color:#4ade80}
  .btn.grn:hover{background:#15803d}
  .btn.on{background:#d97706;border-color:#fbbf24}
  .badge{font-size:12px;padding:3px 9px;border-radius:999px;background:#1e293b;border:1px solid #475569;color:#cbd5e1}
  .sheet{max-width:960px;margin:22px auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:34px 38px;box-shadow:0 6px 24px rgba(15,23,42,.06)}
  .sheet.editing{outline:2px dashed #f59e0b;background:#fffbeb}
  h1{margin:0 0 6px 0;font-size:24px;color:#0f172a;border-bottom:3px solid var(--blue);padding-bottom:10px}
  h2{margin:24px 0 8px 0;font-size:17px;color:var(--blue);border-left:4px solid var(--blue);padding-left:10px;page-break-after:avoid}
  h3{margin:14px 0 6px 0;font-size:14.5px;color:#1e293b}
  p,li{margin:4px 0}
  ul,ol{padding-left:20px;margin:6px 0}
  table{width:100%;border-collapse:collapse;margin:10px 0;font-size:13px}
  th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
  th{background:#f1f5f9;font-weight:700}
  code,pre{font-family:ui-monospace,Consolas,monospace;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:6px;padding:1px 5px;font-size:12.5px}
  pre{padding:10px 12px;overflow-x:auto}
  .note-box{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:10px 14px;margin:10px 0;font-size:13px}
  @media print{
    body{background:#fff;font-size:11.5pt}
    .toolbar{display:none !important}
    .sheet{margin:0;border:none;box-shadow:none;padding:0;max-width:100%}
    h2{page-break-after:avoid}
    table,pre,.note-box{page-break-inside:avoid}
  }
</style>
</head>
<body>
<div class="toolbar">
  <div class="grp">
    <strong>📖 뉴 쿠글 (New KOOGLE) 통합 사용설명서</strong>
    <span id="edit-stat" class="badge">읽기 모드</span>
  </div>
  <div class="grp">
    <button type="button" id="btn-edit" class="btn" onclick="toggleEdit()">✏️ 화면 편집 켜기</button>
    <button type="button" class="btn grn" onclick="saveManual()">💾 편집 내용 저장</button>
    <button type="button" class="btn" onclick="resetManual()">↩ 기본 매뉴얼 복원</button>
    <button type="button" class="btn pri" onclick="window.print()">🖨️ 인쇄 / PDF 저장</button>
  </div>
</div>

<main id="manual-body" class="sheet">
  <h1>뉴 쿠글 (New KOOGLE) 통합 사용설명서</h1>
  <p style="color:#475569"><b>개인 전용 로컬 통합 시스템</b> · 0원 무료 기본 동작 · 로그인 없음 · PC 단독(127.0.0.1) 및 같은 Wi-Fi 모바일(--lan) 지원</p>

  <div class="note-box">
    <b>💡 이 매뉴얼 사용법:</b> 상단 <b>[✏️ 화면 편집 켜기]</b>를 누르면 본문을 메모장처럼 직접 수정할 수 있고, <b>[💾 편집 내용 저장]</b>으로 브라우저에 보관할 수 있습니다. <b>[🖨️ 인쇄 / PDF 저장]</b>을 누르면 상단 도구줄 없이 깔끔한 A4 문서로 인쇄됩니다.
  </div>

  <h2>1. 전체 구성 및 포트 안내</h2>
  <table>
    <tr><th>모듈명</th><th>포트</th><th>핵심 역할</th></tr>
    <tr><td><b>중앙 허브</b> (<code>new_koogle_hub.py</code>)</td><td>8890</td><td>단일 통합 창에서 전 모듈 실행·전환·점검·.TXT 동기화·사용설명서 열기</td></tr>
    <tr><td><b>모듈 1 · 통합 포털</b> (<code>new_koogle_m1_portal.py</code>)</td><td>8891</td><td>병렬 웹 검색, 한글 키워드 다이렉트 수집, 5슬롯(A~E) 논리연산, 대화창 자동 설명</td></tr>
    <tr><td><b>모듈 2 · 스마트 TV</b> (<code>new_koogle_m2_tv.py</code>)</td><td>8892</td><td>실시간 HLS·유튜브 뉴스 TV 시청, 채널 구독 관리 (탭 클릭 시 On-Demand 로컬 실행)</td></tr>
    <tr><td><b>모듈 3 · 재가요양센터</b> (<code>new_koogle_m3_care.py</code>)</td><td>8893</td><td>제공일별 수가·한도 계산, 26개 평가지표, 서식 날짜 사슬 검증</td></tr>
    <tr><td><b>모듈 4 · AI 음악 스튜디오</b> (<code>new_koogle_m4_music.py</code>)</td><td>8894</td><td>한국 가요 12장르 작사·작곡(0원 WAV/MIDI), 오프라인·온라인 플레이어, 차와 음악</td></tr>
    <tr><td><b>모듈 5 · 철통 보안</b> (<code>new_koogle_m5_security.py</code>)</td><td>8895</td><td>YARA 패턴·샤논 엔트로피·헤더 위장 검사, URL 피싱/SSRF 차단, SHA-256 무결성 감시</td></tr>
    <tr><td><b>모듈 6 · 업데이트 &amp; 롤백</b> (<code>new_koogle_m6_updater.py</code>)</td><td>8896</td><td>공식 자료·수가·도움말 확인 및 업데이트 추적, .TXT 일괄 동기화, 원클릭 직전 백업 롤백</td></tr>
  </table>
  <p><small>※ 모듈 2는 스마트 TV(On-Demand, 로컬 127.0.0.1:8892 전용)로 동작하며, 허브 전체 실행 시에는 트래픽 절약을 위해 자동 시작하지 않고 탭을 누를 때 실행됩니다.</small></p>

  <h2>2. 실행 방법 (PC 단독 &amp; 안드로이드 모바일 Wi-Fi)</h2>
  <ul>
    <li><b>리눅스 민트 (PC 단독 127.0.0.1)</b>: 터미널에서 <code>./new_koogle_start.sh</code> 실행</li>
    <li>TV와 수동 업데이트는 PC에서 사용하세요. 로그인 없는 시험판에 개인정보를 입력하지 마세요.</li>
    <li>Windows 소스판은 Python과 requirements.txt의 패키지를 설치하고 00_START_WINDOWS.cmd를 실행합니다. EXE 묶음은 압축을 모두 푼 뒤 new_koogle_hub.exe를 실행합니다.</li>
    <li>로컬 실행 권장: 로그인 없이 바로 실행됩니다. 외부 인터넷에 직접 노출하지 마세요.</li>
  </ul>

  <h2>3. 모듈별 상세 사용법</h2>

  <h3>🔍 모듈 1 · 통합 포털 (8891)</h3>
  <ul>
    <li><b>통합 검색</b>: 검색창에 키워드 입력 시 위키백과(한/영)·Google/Bing/Yahoo·Google뉴스·DuckDuckGo를 병렬 검색하고 관련도+최신성 순으로 정렬합니다. <code>@슬롯</code>, <code>@히스토리</code>, <code>@감시</code> 스코프 검색도 지원합니다.</li>
    <li><b>URL &amp; 한글 다이렉트 수집·색인</b>: <code>🌐 웹 문서 수집·색인</code> 칸에 웹 주소(<code>https://...</code>, 한글 도메인/경로 포함)뿐만 아니라 <b>한글 키워드</b>를 바로 입력해도 최신 문서 최대 3건을 찾아 즉시 본문 수집·색인합니다.</li>
    <li><b>5슬롯(A~E) 논리연산 &amp; 대화창 자동 설명</b>: 검색 결과 체크박스(☑)로 슬롯에 고정한 뒤 <code>AND / OR / NOT / EOR / EAND / NAND / NOR</code> 연산을 실행합니다. 대화창에 단어 하나 또는 긴 질문을 입력하면 최상위 최신 자료를 읽어 핵심 설명·분야별 정리·출처를 답변합니다.</li>
    <li><b>요약 엔진 &amp; 번역</b>: 기본 <b>0원 로컬 TextRank</b>로 동작하며, 필요 시 PC 내 무료 <b>Ollama</b> 또는 선택형 <b>Gemini API(gemini-3.5-flash-lite)</b>를 고를 수 있습니다. 상단 <b>[🌐 번역 안내]</b>로 기기 내 무료 한글 번역 방법을 확인합니다.</li>
  </ul>

  <h3>📺 모듈 2 · 스마트 TV (8892)</h3>
  <p>모듈 2를 직접 열고 편성표에서 채널을 선택합니다. TV 화면과 리모컨, 채널 구독 페이지마다 F1 안내가 있습니다. 개인 구독은 채널 목록 갱신과 분리됩니다.</p>
  <h3>🏥 모듈 3 · 재가요양센터 통합 관리 (8893)</h3>
  <ul>
    <li>수가 계산은 제공일 기준입니다. 2026년 내장 예시 외에는 서명된 해당 연도 표가 필요합니다. 모듈 6에서 갱신 상태를 확인하세요.</li>
    <li><b>평가·서식·의무일정</b>: 고시 제2025-209호 26개 평가지표(0점 위험 필터), 반기·분기·연간 의무일정 체크, 5단계 법정서식 날짜 사슬 오류 검증을 제공합니다.</li>
    <li><b>수급자·직원 관리</b>: 요양보호사 처우개선(선임수당·장기근속·취약지역), 격년제 보수교육, 종결 1년 후 폐기예정일, 10년 감사 이력, 긴급 대직 추천 및 자연어 명령창을 지원합니다.</li>
  </ul>

  <h3>🎵 모듈 4 · AI 음악 스튜디오 &amp; 차와 음악 (8894)</h3>
  <ul>
    <li><b>한국 가요 12장르 작사·작곡</b>: 발라드·K-Pop댄스·트로트·세미트로트·한국록·K-힙합·K-R&amp;B·인디포크·시티팝·7080·국악크로스오버·로파이카페 중 선택하면 장르에 맞는 가사를 작사하고, 음계·리듬·포먼트 보컬이 반영된 <b>0원 WAV/MIDI</b>를 즉시 생성합니다. (선택형 구글 <code>lyria-4</code>/<code>lyria-3.5</code> 캐시·예산 가드 지원)</li>
    <li><b>💿 오프라인 플레이어</b>: 내 PC 음악 파일/폴더(MP3·WAV·FLAC·OGG 등)를 바로 열거나 폴더 경로를 스캔·저장해 연속·셔플·반복·구간 이동으로 감상합니다.</li>
    <li><b>🌐 온라인 플레이어 &amp; 🍵 차와 음악</b>: 실시간 라디오 스트림·국내 지상파 라디오(KBS·MBC·SBS·EBS) 바로가기·유튜브 테마 감상실과 <b>티타임 자동 정지 타이머(15/30/60분)</b>를 제공합니다.</li>
  </ul>

  <h3>🛡 모듈 5 · 철통 보안 (8895) &amp; 🔄 모듈 6 · 업데이트/롤백 (8896)</h3>
  <ul>
    <li><b>모듈 5</b>: URL 피싱/SSRF 안전 검사, 정적 YARA·엔트로피·실행 헤더 위장 탐지, 전 모듈 SHA-256 무결성 기준선 비교를 수행합니다.</li>
    <li>모듈 6의 전체 확인은 공식 자료, 수가, 설정 및 도움말을 조회합니다. 서명된 안내가 적용되면 열린 페이지를 새로고침하세요. 개인 편집 내용은 그대로 유지됩니다.</li>
  </ul>
</main>

<script>
const KEY='nk_manual_html_v1';
const bodyEl=document.getElementById('manual-body');
const statEl=document.getElementById('edit-stat');
const btnEdit=document.getElementById('btn-edit');
const DEFAULT_HTML=bodyEl.innerHTML;
let EDITING=false;

(function init(){
  try{
    const saved=localStorage.getItem(KEY);
    if(saved && saved.trim().length>50){
      bodyEl.innerHTML=saved;
      statEl.textContent='사용자 편집본 불러옴';
    }
  }catch(e){}
})();

function toggleEdit(){
  EDITING=!EDITING;
  bodyEl.contentEditable=EDITING?'true':'false';
  bodyEl.classList.toggle('editing',EDITING);
  btnEdit.classList.toggle('on',EDITING);
  btnEdit.textContent=EDITING?'✅ 편집 완료':'✏️ 화면 편집 켜기';
  statEl.textContent=EDITING?'편집 중 (자유롭게 수정하세요)':'읽기 모드';
}
function saveManual(){
  try{
    localStorage.setItem(KEY,bodyEl.innerHTML);
    statEl.textContent='💾 저장 완료 ('+new Date().toLocaleTimeString()+')';
  }catch(e){alert('저장 실패: '+e.message);}
}
function resetManual(){
  if(!confirm('편집한 내용을 지우고 기본 매뉴얼로 되돌릴까요?'))return;
  localStorage.removeItem(KEY);
  bodyEl.innerHTML=DEFAULT_HTML;
  if(EDITING)toggleEdit();
  statEl.textContent='기본 매뉴얼 복원됨';
}
</script>
</body>
</html>
"""


class HubHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        if p == "/manual":
            from new_koogle_help import render
            return self._reply(200, render(MANUAL_HTML,"manual"), "text/html")
        if p == "/":
            page = core.inject_help_and_tip(HTML_HUB, "뉴 쿠글 중앙 허브", [
                "로컬 PC(127.0.0.1) 및 같은 Wi-Fi(--lan)에서 바로 실행하는 뉴 쿠글 통합 허브입니다.",
                "▶ 전체 실행을 한 번 누르면 이후 허브를 켤 때 등록된 모듈(1·3·4·5·6)을 자동으로 함께 실행합니다.",
                "각 모듈의 [열기] 버튼이나 상단 탭을 누르면 새 창을 띄우지 않고 현재 허브 창 안에서 바로 전환됩니다.",
                "📖 사용설명서 버튼을 누르면 전 모듈 매뉴얼을 새 탭에서 열고 화면 편집·저장·A4 인쇄할 수 있습니다.",
                "📱 --lan 모드(new_koogle_start_mobile.sh)로 실행하면 같은 Wi-Fi 안드로이드 스마트폰에서도 접속할 수 있습니다.",
                "📌 바탕화면 아이콘으로 원클릭 실행하며, 재실행 시 기존 서버를 안전 종료하고 데이터를 자동 백업합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/hub/state":
            st = _load_state()
            mods = [{**m, "running": launcher.is_running(m["id"])} for m in core.MODULE_REGISTRY if m["no"] > 0]
            return self._json(200, {"ok": True, **st, "modules": mods, "policy": core.get_update_policy_status()})
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/hub/start_all":
                return self._json(200, start_all_modules())
            if p == "/api/hub/open_module":
                r = start_one_module(str(body.get("id") or ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/hub/stop_all":
                return self._json(200, stop_all_modules(clear_auto=True))
            if p == "/api/hub/check":
                return self._json(200, {"ok": launcher.check_all()})
            if p == "/api/hub/export_txt":
                return self._json(200, {"ok": True, "count": launcher.export_txt()})
            if p == "/api/hub/backup_data":
                return self._json(200, core.backup_all_data("manual"))
            if p == "/api/hub/shortcut":
                r = create_desktop_shortcut()
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/hub/startup":
                return self._json(200, toggle_win_startup(bool(body.get("enable"))))
            if p == "/api/shutdown":
                stop_all_modules(clear_auto=False)
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def open_hub_page(port: int) -> None:
    try:
        webbrowser.open("http://" + "127.0.0.1:" + str(port) + "/", new=2)
    except Exception:
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 중앙 허브")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--no-browser", action="store_true", help="브라우저 자동 열기 생략")
    ap.add_argument("--lan", action="store_true", help="같은 Wi-Fi 내 스마트폰 브라우저 원격 접속 허용")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    import socket, time
    # 시작 전 기존 DB·상태 데이터 안전 백업 및 임시파일 정리
    bk = core.backup_all_data("startup")
    if bk.get("count"):
        print(f"[DATA SAFE] {bk['message']}")

    watch_ports = [args.port] + [m["port"] for m in core.MODULE_REGISTRY if m["no"] > 0]
    busy_ports = []
    for port in watch_ports:
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1', port)) == 0:
                busy_ports.append(port)

    if busy_ports:
        print(f"[RESTART] 기존 뉴 쿠글 포트({busy_ports}) 안전 종료 중...")
        for port in busy_ports:
            core.stop_local_port(port)
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            still_busy = []
            for port in busy_ports:
                with socket.socket() as probe:
                    if probe.connect_ex(('127.0.0.1', port)) == 0:
                        still_busy.append(port)
            if not still_busy:
                busy_ports = []
                break
            time.sleep(0.2)
            busy_ports = still_busy

    if busy_ports:
        if args.port in busy_ports and core.probe_new_koogle_hub(args.port):
            print(f"New KOOGLE Hub already running on port {args.port}. Opening browser...")
            if not args.no_browser:
                open_hub_page(args.port)
            return
        print(f"Port {busy_ports[0]} already in use by another program. Close it and retry.")
        sys.exit(1)
    core.ensure_vault_key()
    st = _load_state()
    try:
        bind_h = core.get_bind_host()
        srv = ThreadingHTTPServer((bind_h, args.port), HubHandler)
    except OSError:
        print(f"New KOOGLE Hub already running on port {args.port}")
        if not args.no_browser:
            open_hub_page(args.port)
        return
    if not args.no_browser:
        threading.Timer(0.8, open_hub_page, args=(args.port,)).start()
    SERVER_REF["server"] = srv
    print(f"New KOOGLE Hub v{HUB_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    if core.is_lan_mode():
        print(f"Mobile Wi-Fi URL: http://{core.get_lan_ip()}:{args.port}/")
    try:
        start_all_modules()
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_all_modules(clear_auto=False)
        srv.server_close()


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== new_koogle_launcher.py =====
FILES['new_koogle_launcher.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 원클릭 통합 실행기 (new_koogle_launcher.py)
================================================================================
- .TXT 사본만 있어도 .PY로 자동 복원
- --check : 전 모듈 문법 & 무결성 사전 점검
- --all   : 중앙 허브 + 등록 모듈(1·3·4·5·6) 일괄 실행
- --txt   : 전 모듈 .TXT 사본 일괄 생성/동기화
================================================================================
"""

import argparse
import py_compile
import os
import subprocess
import sys
import socket
import time
import threading
from pathlib import Path

BASE_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
            else Path(__file__).resolve().parent)
START_TIMEOUT = 45 if getattr(sys, "frozen", False) else 15
FILES = [
    "new_koogle_core.py",
    "new_koogle_rates.py",
    "new_koogle_updates.py",
    "new_koogle_help.py",
    "new_koogle_hub.py",
    "new_koogle_m1_portal.py",
    "new_koogle_m2_tv.py",
    "new_koogle_m3_care.py",
    "new_koogle_m4_music.py",
    "new_koogle_m5_security.py",
    "new_koogle_m6_updater.py",
    "new_koogle_launcher.py",
]
PROCS: dict[str, subprocess.Popen] = {}
PROC_LOCK = threading.RLock()


def restore_from_txt() -> int:
    restored = 0
    for fn in FILES:
        py_p = BASE_DIR / fn
        txt_p = py_p.with_suffix(".txt")
        if not py_p.exists() and txt_p.exists():
            py_p.write_bytes(txt_p.read_bytes())
            restored += 1
    return restored


def export_txt() -> int:
    cnt = 0
    for fn in FILES:
        py_p = BASE_DIR / fn
        if py_p.exists():
            py_p.with_suffix(".txt").write_bytes(py_p.read_bytes())
            cnt += 1
    return cnt


def is_running(mod_id: str) -> bool:
    p = PROCS.get(mod_id)
    return bool(p and p.poll() is None)


def launch_one(mod_id: str, py_name: str, port: int) -> bool:
    with PROC_LOCK:
        return _launch_one(mod_id, py_name, port)

def _launch_one(mod_id: str, py_name: str, port: int) -> bool:
    if is_running(mod_id):
        return True
    py_p = BASE_DIR / py_name
    txt_p = py_p.with_suffix(".txt")
    if not py_p.exists() and txt_p.exists():
        py_p.write_bytes(txt_p.read_bytes())
    exe_p = BASE_DIR / f"{Path(py_name).stem}.exe"
    lan_on = ("--lan" in sys.argv) or (os.environ.get("NK_LAN_MODE") == "1")
    extra = ["--lan"] if lan_on else []
    if exe_p.exists():
        cmd = [str(exe_p), "--port", str(port), *extra]
    elif py_p.exists() and not getattr(sys, "frozen", False):
        cmd = [sys.executable, str(py_p), "--port", str(port), *extra]
    else:
        return False
    env = os.environ.copy()
    if getattr(sys, "frozen", False):
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    if lan_on:
        env["NK_LAN_MODE"] = "1"
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            print(f"[BUSY] {mod_id}: {port}", flush=True)
            return False
    try:
        proc = subprocess.Popen(cmd, cwd=str(BASE_DIR), env=env)
    except OSError as exc:
        print(f"[ERROR] {mod_id}: {exc}", flush=True)
        return False
    PROCS[mod_id] = proc
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline and proc.poll() is None:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=.2):
                return proc.poll() is None
        except OSError:
            time.sleep(.1)
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(timeout=3)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
    PROCS.pop(mod_id, None)
    return False


def pop_proc(mod_id: str):
    return PROCS.pop(mod_id, None)


def check_all() -> bool:
    restore_from_txt()
    ok_all = True
    for fn in FILES:
        p = BASE_DIR / fn
        if not p.exists():
            print(f"[MISSING] {fn}")
            ok_all = False
            continue
        try:
            py_compile.compile(str(p), doraise=True)
            print(f"[OK] {fn}")
        except Exception as e:
            print(f"[ERR] {fn}: {e}")
            ok_all = False
    return ok_all


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 통합 실행기")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--txt", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--lan", action="store_true")
    args = ap.parse_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    if args.txt:
        print(f"Exported {export_txt()} .txt files")
        return
    if args.check:
        sys.exit(0 if check_all() else 1)
    restore_from_txt()
    hub_exe = BASE_DIR / "new_koogle_hub.exe"
    if getattr(sys, "frozen", False) and not hub_exe.is_file():
        raise SystemExit("new_koogle_hub.exe missing")
    cmd = [str(hub_exe)] if hub_exe.exists() else [sys.executable, str(BASE_DIR / "new_koogle_hub.py")]
    if args.lan:
        cmd.append("--lan")
    env = os.environ.copy()
    if getattr(sys, "frozen", False):
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen(cmd, cwd=str(BASE_DIR), env=env)
    print("New KOOGLE Hub started.")


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== new_koogle_m1_portal.py =====
FILES['new_koogle_m1_portal.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 1 · 통합검색 · 웹 문서 수집 · 5슬롯 논리연산 (new_koogle_m1_portal.py, 포트 8891)
================================================================================
- 개인 전용 로컬 호스트(127.0.0.1:8891) 단독 실행
- k19.py 통합 결과 창(탭1 기본 사이트 검색 Google/Yahoo/Edge · 탭2 검색결과 12건 P1~ 페이지네이션) 복원
- 크로니엄(Chromium) Omnibox 스코프 검색(@슬롯 · @히스토리 · @감시) 및 URL 사전검사
- SQLite FTS5 + BM25 고속 색인 · 5슬롯(A~E) 담기/비우기 & 자카드 유사도 상세 해설 · 모듈 5 보안 연계
- 사설망(SSRF) 차단 공개 웹 문서/링크 수집 · 주간(7일)/월간(30일) 감시 링크 자동 갱신
================================================================================
"""

import argparse
import gzip
import hashlib
import html as html_lib
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import urllib.error
import unicodedata
import email.utils
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import new_koogle_core as core
import new_koogle_updates as updates

M1_VERSION = "2.5.7-v39.4"
DEFAULT_PORT = core.PORTS["m1"]
STATE_PATH = core.BASE_DIR / "new_koogle_m1_state.json"
DB_PATH = core.BASE_DIR / "new_koogle_m1.sqlite3"
LOCK = threading.Lock()
SERVER_REF = {"server": None}

DEFAULT_WATCH_LINKS = [
    {"title": "Python 공식 문서 (3.12)", "url": "https://docs.python.org/3/", "category": "개발"},
    {"title": "SQLite FTS5 공식 문서", "url": "https://www.sqlite.org/fts5.html", "category": "데이터베이스"},
    {"title": "Chromium Design Documents", "url": "https://www.chromium.org/developers/design-documents/", "category": "브라우저"},
]


def _init_db() -> None:
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS docs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, url TEXT UNIQUE, body TEXT,
                fetched_at TEXT, sha256 TEXT
            )"""
        )
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(title, body, content='docs', content_rowid='id')")
        conn.commit()


def _default_state() -> dict:
    return {
        "default_site": "google",
        "cse_url": "",
        "recent_queries": [],
        "slots": {k: {"title": "", "url": "", "text": "", "updated_at": ""} for k in ("A", "B", "C", "D", "E")},
        "last_results": [],
        "last_related_results": [],
        "last_engine_note": "",
        "last_search_scope": "",
        "last_query": "",
        "watch_links": DEFAULT_WATCH_LINKS,
        "chat_history": [],
        "ai_mode": "local_only",
        "ollama_model": "gemma3:4b",
        "gemini_model": "gemini-3.5-flash-lite",
        "gemini_api_key_enc": "",
    }


def _load_state() -> dict:
    st = _default_state()
    saved = core.read_json_safe(STATE_PATH, {})
    for k, v in saved.items():
        st[k] = v
    if "slots" not in st or not isinstance(st["slots"], dict):
        st["slots"] = _default_state()["slots"]
    for k in ("A", "B", "C", "D", "E"):
        st["slots"].setdefault(k, {"title": "", "url": "", "text": "", "updated_at": ""})
    return st


def _save_state(st: dict) -> None:
    core.atomic_write_json(STATE_PATH, st)


def reset_startup_workspace() -> None:
    """Reset transient workspace only; preserve a private recovery snapshot."""
    with LOCK:
        if STATE_PATH.exists():
            # Fail closed on unreadable state instead of overwriting it.
            saved = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if not isinstance(saved, dict):
                raise ValueError("Invalid workspace state")
        st = _load_state()
        defaults = _default_state()
        keys = ("slots", "last_results", "last_related_results", "last_engine_note", "last_search_scope", "last_query", "chat_history")
        if any(st.get(k) != defaults[k] for k in keys):
            backup = STATE_PATH.with_name(STATE_PATH.stem + "_workspace_backup.json")
            core.atomic_write_json(backup, {k: st.get(k) for k in keys})
            for k in keys:
                st[k] = defaults[k]
            _save_state(st)


_DANGEROUS_EXTS = (".exe", ".bat", ".cmd", ".scr", ".vbs", ".ps1", ".msi", ".dll", ".hta")


_JS_NOISE_RE = re.compile(
    r'(?:"use strict"|\'use strict\'|DotsSplashUi|default_DotsSplash|function\s*\(|'
    r'\bvar\s+window\s*=|\btypeof\s+[a-zA-Z_$]|Copyright\s+Google\s+LLC|'
    r'All\s+Rights\s+Reserved|window\.__|document\.createElement|'
    r'\breturn\s+function\b|=>\s*\{|\}\s*\)\s*\(\s*this\s*\))',
    re.I,
)


def _is_js_noise(text: str) -> bool:
    s = (text or "").strip()
    if not s:
        return False
    if _JS_NOISE_RE.search(s):
        return True
    # 기호({}, ;, =, ()) 비율이 비정상적으로 높으면 코드/스크립트 조각으로 간주
    sym_cnt = sum(s.count(c) for c in "{};=()")
    if len(s) >= 25 and sym_cnt >= 6 and (sym_cnt / len(s)) > 0.12:
        return True
    return False


def _strip_html(raw_html: str) -> tuple[str, str]:
    """크로니엄 렌더러 격리 참고: 위험 태그·미완결 스크립트·네비게이션·주석을 제거한 순수 텍스트만 추출."""
    m_t = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.I | re.S)
    title = html_lib.unescape(re.sub(r"\s+", " ", m_t.group(1)).strip()) if m_t else "제목 없음"
    cleaned = re.sub(r"<!--.*?-->", " ", raw_html, flags=re.S)
    cleaned = re.sub(
        r"<(script|style|noscript|iframe|object|embed|svg|form|nav|header|footer|aside)[^>]*>.*?</\1>",
        " ",
        cleaned,
        flags=re.I | re.S,
    )
    # 대용량 페이지가 중간에 잘려 닫는 태그(</script> 등)가 없는 미완결 스크립트/스타일 블록도 끝까지 제거
    cleaned = re.sub(r"<(script|style|noscript|svg)[^>]*>.*", " ", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"<(meta|link|base|input)[^>]*>", " ", cleaned, flags=re.I)
    cleaned = re.sub(r"(?:javascript|vbscript|data:text/html)\s*:", " ", cleaned, flags=re.I)
    # <article> 또는 <main> 본문이 충분하면 메뉴 잡음을 줄이기 위해 본문 영역 우선
    m_art = re.search(r"<article[^>]*>(.*?)</article>", cleaned, flags=re.I | re.S)
    if not m_art:
        m_art = re.search(r"<main[^>]*>(.*?)</main>", cleaned, flags=re.I | re.S)
    target_html = m_art.group(1) if m_art else cleaned
    target_html = re.sub(r"</?(p|div|li|br|h[1-6]|tr)[^>]*>", "\n", target_html, flags=re.I)
    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", target_html))
    lines = []
    for ln in text.splitlines():
        ln2 = re.sub(r"[ \t]+", " ", ln).strip()
        if ln2 and not _is_js_noise(ln2):
            lines.append(ln2)
    text = "\n".join(lines).strip()
    if len(text) < 120 and m_art:
        fallback_raw = re.sub(r"</?(p|div|li|br|h[1-6]|tr)[^>]*>", "\n", cleaned, flags=re.I)
        fallback_txt = html_lib.unescape(re.sub(r"<[^>]+>", " ", fallback_raw))
        fb_lines = [re.sub(r"[ \t]+", " ", x).strip() for x in fallback_txt.splitlines()]
        text = "\n".join(x for x in fb_lines if x and not _is_js_noise(x)).strip()
    return title[:180], text[:45000]


def _fetch_clean_web_text(url: str, timeout: int = 8) -> tuple[str, str]:
    """위키백과 공식 Extracts API 우선 사용 및 일반 웹페이지 정제 추출."""
    u_sp = urlsplit(url)
    host_l = (u_sp.hostname or "").lower()
    # Google News RSS 리디렉션 페이지는 JS 껍데기뿐이므로 HTML 스크래핑 생략
    if host_l == "news.google.com" or host_l.endswith(".news.google.com"):
        return "", ""
    # 위키백과 문서: 네비게이션/표 잡음 없이 공식 API로 도입부+본문 추출
    m_wiki = re.match(r"^([a-z]{2,3})\.wikipedia\.org$", host_l)
    if m_wiki and (u_sp.path or "").startswith("/wiki/"):
        lang = m_wiki.group(1)
        page_title = urllib.parse.unquote((u_sp.path or "")[6:]).replace("_", " ").strip()
        if page_title:
            try:
                api_u = urllib.parse.urlunsplit((
                    "https", f"{lang}.wikipedia.org", "/w/api.php",
                    urllib.parse.urlencode({
                        "action": "query",
                        "prop": "extracts",
                        "explaintext": 1,
                        "exsectionformat": "plain",
                        "titles": page_title,
                        "format": "json",
                        "utf8": 1,
                    }), "",
                ))
                req = urllib.request.Request(api_u, headers={"User-Agent": "NewKOOGLE-Desktop/2.4 (local-search)"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read(800_000).decode("utf-8", errors="ignore"))
                pages = (data.get("query") or {}).get("pages") or {}
                for _, pinfo in pages.items():
                    ext = (pinfo.get("extract") or "").strip()
                    tit = (pinfo.get("title") or page_title).strip()
                    if ext:
                        return tit[:180], ext[:45000]
            except Exception:
                pass
    raw = _decode_web_bytes(core.safe_fetch_url_bytes(url, timeout=timeout, max_bytes=1_500_000))
    return _strip_html(raw)


def _safe_browsing_precheck(url: str) -> dict:
    """Chromium Safe Browsing 스타일 URL 해시 프리픽스 + 피싱·위험 확장자 사전 검사."""
    ok_u, err_u = core.is_safe_public_url(url)
    prefix = hashlib.sha256((url or "").strip().encode("utf-8")).hexdigest()[:8]
    if not ok_u:
        return {"ok": False, "level": "차단", "reason": err_u, "prefix": prefix}
    u = urlsplit(url)
    host = (u.hostname or "").lower()
    path_l = (u.path or "").lower()
    warns = []
    if "@" in u.netloc:
        warns.append("사용자정보(@) 포함 위장 URL 주의")
    if "xn--" in host:
        warns.append("Punycode(xn--) IDN 유사도메인 주의")
    if host.count("-") >= 4:
        warns.append("다중 하이픈 의심 도메인 주의")
    if u.port and u.port not in (80, 443):
        warns.append(f"비표준 포트(:{u.port}) 주의")
    if any(path_l.endswith(ext) for ext in _DANGEROUS_EXTS):
        return {
            "ok": False,
            "level": "차단",
            "reason": "실행·스크립트 파일 직접 수집 차단",
            "prefix": prefix,
        }
    return {"ok": True, "level": "주의" if warns else "안전", "warnings": warns, "prefix": prefix}


def _decode_web_bytes(raw_bytes: bytes, content_type: str = "") -> str:
    data = raw_bytes or b""
    if data[:2] == b"\x1f\x8b":
        try:
            data = gzip.decompress(data)
        except Exception:
            pass
    enc = ""
    m_ct = re.search(r"charset\s*=\s*['\"]?([A-Za-z0-9_\-]+)", content_type or "", flags=re.I)
    if m_ct:
        enc = m_ct.group(1).strip().lower()
    if not enc:
        head = data[:4096].decode("ascii", errors="ignore")
        m_meta = re.search(r"charset\s*=\s*['\"]?([A-Za-z0-9_\-]+)", head, flags=re.I)
        if m_meta:
            enc = m_meta.group(1).strip().lower()
    if enc in ("ks_c_5601-1987", "ksc5601", "euc-kr", "euckr"):
        enc = "cp949"
    candidates = ([enc] if enc else []) + ["utf-8", "cp949", "latin-1"]
    for c in candidates:
        try:
            return data.decode(c)
        except Exception:
            continue
    return data.decode("utf-8", errors="ignore")


def _looks_like_url(raw: str) -> bool:
    s = (raw or "").strip()
    if not s or " " in s or "\t" in s:
        return False
    if s.lower().startswith(("http://", "https://")):
        return True
    # 스킴 없이 입력된 도메인/한글 도메인/경로 판별 (예: naver.com, 한글.한국, ko.wikipedia.org/wiki/이재명)
    host_part = s.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    return bool(re.match(r"^[A-Za-z0-9가-힣\-]+(?:\.[A-Za-z0-9가-힣\-]+)+(?::\d{1,5})?$", host_part))


def _normalize_public_url(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if not s.lower().startswith(("http://", "https://")):
        s = "https://" + s
    try:
        sp = urlsplit(s)
        host = (sp.hostname or "").strip()
        if not host:
            return s
        try:
            ascii_host = host.encode("idna").decode("ascii")
        except Exception:
            ascii_host = host
        netloc = ascii_host
        if sp.port:
            netloc = f"{ascii_host}:{sp.port}"
        if sp.username:
            auth = urllib.parse.quote(sp.username, safe="")
            if sp.password:
                auth += ":" + urllib.parse.quote(sp.password, safe="")
            netloc = f"{auth}@{netloc}"
        path = urllib.parse.quote(urllib.parse.unquote(sp.path or ""), safe="/%:@&=+$,;-._~!*()'[]")
        query = urllib.parse.quote(urllib.parse.unquote(sp.query or ""), safe="=&+%:@/$,;-._~!*()'[]?")
        frag = urllib.parse.quote(urllib.parse.unquote(sp.fragment or ""), safe="-._~")
        return urllib.parse.urlunsplit((sp.scheme.lower(), netloc, path, query, frag))
    except Exception:
        return s


def fetch_and_index_url(url: str) -> dict:
    url = _normalize_public_url(url)
    pre = _safe_browsing_precheck(url)
    if not pre.get("ok"):
        return {"ok": False, "error": pre.get("reason", "허용되지 않는 URL")}
    try:
        title, body = _fetch_clean_web_text(url, timeout=12)
        if not body:
            return {"ok": False, "error": "본문 텍스트를 추출하지 못했습니다."}
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        with core.make_sqlite_conn(DB_PATH) as conn:
            old = conn.execute("SELECT id, sha256 FROM docs WHERE url=?", (url,)).fetchone()
            changed = (not old) or (old["sha256"] != digest)
            if old:
                conn.execute("UPDATE docs SET title=?, body=?, fetched_at=?, sha256=? WHERE id=?", (title, body, now, digest, old["id"]))
                conn.execute("INSERT INTO docs_fts(docs_fts, rowid, title, body) VALUES('delete', ?, ?, ?)", (old["id"], title, body))
                conn.execute("INSERT INTO docs_fts(rowid, title, body) VALUES(?, ?, ?)", (old["id"], title, body))
            else:
                cur = conn.execute("INSERT INTO docs(title,url,body,fetched_at,sha256) VALUES(?,?,?,?,?)", (title, url, body, now, digest))
                conn.execute("INSERT INTO docs_fts(rowid, title, body) VALUES(?, ?, ?)", (cur.lastrowid, title, body))
            conn.commit()
        return {
            "ok": True,
            "title": title,
            "url": url,
            "changed": changed,
            "chars": len(body),
            "preview": body[:320],
            "body": body,
            "safety": pre,
        }
    except Exception as e:
        return {"ok": False, "error": f"수집 실패: {e}"}


def collect_public_web_input(raw_input: str) -> dict:
    """URL(한글 도메인/경로 포함) 또는 한글 키워드를 입력받아 다이렉트로 공개 웹 문서를 수집·색인합니다."""
    raw = (raw_input or "").strip()
    if not raw:
        return {"ok": False, "error": "수집할 공개 웹 URL 또는 한글 검색어를 입력하세요."}
    if _looks_like_url(raw):
        return fetch_and_index_url(raw)

    with LOCK:
        st = _load_state()
        active_site = (st.get("default_site") or "google").lower()

    rows, engine_note = search_public_web(raw, limit=12, site=active_site)
    if not rows:
        return {"ok": False, "error": f"'{raw}'에 대한 공개 웹 문서를 찾지 못했습니다. ({engine_note})"}

    readable = [r for r in rows if "news.google.com" not in (r.get("url") or "").lower()]
    targets = (readable or rows)[:3]

    from concurrent.futures import ThreadPoolExecutor
    collected = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(fetch_and_index_url, t["url"]) for t in targets if t.get("url")]
        for fut in futs:
            try:
                res = fut.result(timeout=10)
                if res.get("ok"):
                    collected.append(res)
            except Exception:
                pass

    with LOCK:
        st = _load_state()
        rq = [x for x in st.get("recent_queries", []) if x != raw]
        st["recent_queries"] = ([raw] + rq)[:20]
        st["last_results"] = rows[:60]
        st["last_related_results"] = []
        st["last_engine_note"] = engine_note
        st["last_search_scope"] = "keyword_direct"
        st["last_query"] = raw
        _save_state(st)

    total_chars = sum(int(c.get("chars") or 0) for c in collected)
    first_title = (collected[0].get("title") if collected else rows[0].get("title")) or raw
    if collected:
        msg = f"🌐 '{raw}' 다이렉트 수집·색인 완료 ({len(collected)}건, 총 {total_chars}자)"
    else:
        msg = f"🔍 '{raw}' 공개 웹 {len(rows)}건 연결 완료 (목록에서 개별 링크를 확인해 주세요)"
    return {
        "ok": True,
        "mode": "keyword_direct",
        "query": raw,
        "title": first_title,
        "chars": total_chars,
        "collected_count": len(collected),
        "rows": rows[:60],
        "engine_note": engine_note,
        "message": msg,
    }


def _recency_score(fetched_at: str) -> float:
    """발행일/수집일 기반 최신성 가산점 (최근 기사일수록 최상위 배치)."""
    s = (fetched_at or "").strip()
    if not s or s in ("-", "실시간 웹", "실시간 크롤링"):
        return 2.0 if "실시간" in s else 0.0
    dt = None
    try:
        dt = email.utils.parsedate_to_datetime(s)
    except Exception:
        pass
    if dt is None:
        m = re.search(r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})", s)
        if m:
            try:
                dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc)
            except Exception:
                dt = None
    if dt is None:
        return 0.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0)
    if age_days <= 7:
        return 12.0
    if age_days <= 30:
        return 8.0
    if age_days <= 90:
        return 5.0
    if age_days <= 365:
        return 2.5
    return 0.5


def _hqp_score_row(query: str, row: dict) -> float:
    """크로니엄 HQP(HistoryQuickProvider) 스타일 제목·URL·본문·전체구문 가중 점수화."""
    q_l = (query or "").strip().lower()
    if not q_l:
        return 0.0
    tit = (row.get("title") or "").lower()
    url = (row.get("url") or "").lower()
    snip = (row.get("snippet") or "").lower()
    score = 0.0
    if q_l in tit:
        score += 6.0
    if q_l in url:
        score += 3.5
    if q_l in snip:
        score += 2.0
    toks = [t for t in re.findall(r"[가-힣A-Za-z0-9]{1,}", q_l)]
    matched = 0
    for t in toks:
        hit = False
        if t in tit:
            score += 4.0
            hit = True
        if t in url:
            score += 2.0
            hit = True
        if t in snip:
            score += 1.0
            hit = True
        if hit:
            matched += 1
    if toks and matched == len(toks):
        score += 5.0
    return score


def search_local_fts(query: str, limit: int = 36) -> list[dict]:
    q = re.sub(r"[^\w가-힣\s]", " ", (query or "").strip())
    if not q:
        with core.make_sqlite_conn(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT id, title, url, substr(body,1,260) AS snippet, fetched_at FROM docs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
    tokens = [t for t in q.split() if len(t) >= 1][:8]
    fts_and = " AND ".join(f'"{t}"' for t in tokens)
    fts_or = " OR ".join(f'"{t}"' for t in tokens)
    merged: dict[int, dict] = {}
    with core.make_sqlite_conn(DB_PATH) as conn:
        for fq in (fts_and, fts_or):
            if not fq:
                continue
            try:
                rows = conn.execute(
                    "SELECT d.id, d.title, d.url, substr(d.body,1,260) AS snippet, d.fetched_at "
                    "FROM docs_fts JOIN docs d ON docs_fts.rowid = d.id WHERE docs_fts MATCH ? ORDER BY bm25(docs_fts) LIMIT ?",
                    (fq, limit),
                ).fetchall()
                for r in rows:
                    d = dict(r)
                    merged.setdefault(d["id"], d)
            except Exception:
                pass
        if not merged and tokens:
            rows = conn.execute(
                "SELECT id, title, url, substr(body,1,260) AS snippet, fetched_at FROM docs WHERE body LIKE ? OR title LIKE ? OR url LIKE ? LIMIT ?",
                (f"%{tokens[0]}%", f"%{tokens[0]}%", f"%{tokens[0]}%", limit),
            ).fetchall()
            for r in rows:
                d = dict(r)
                merged.setdefault(d["id"], d)
    ranked = sorted(merged.values(), key=lambda x: _hqp_score_row(query, x), reverse=True)
    return ranked[:limit]


def _unwrap_yahoo_url(href: str) -> str:
    u = html_lib.unescape((href or "").strip())
    m = re.search(r"/RU=([^/]+)/RK=", u)
    if m:
        try:
            return urllib.parse.unquote(m.group(1))
        except Exception:
            pass
    return u


def _clean_tag_text(raw_html: str) -> str:
    txt = raw_html or ""
    for _ in range(2):
        txt = re.sub(r"<[^>]+>", " ", txt)
        txt = html_lib.unescape(txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _parse_bing_html(raw_html: str, limit: int = 12) -> list[dict]:
    items = []
    blocks = re.findall(r'<li[^>]*class="[^"]*b_algo[^"]*"[^>]*>(.*?)</li>', raw_html, flags=re.I | re.S)
    for blk in blocks:
        m_a = re.search(r'<h2[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, flags=re.I | re.S)
        if not m_a:
            continue
        url = html_lib.unescape(m_a.group(1)).strip()
        title = _clean_tag_text(m_a.group(2))
        m_p = re.search(r"<p[^>]*>(.*?)</p>", blk, flags=re.I | re.S)
        snip = _clean_tag_text(m_p.group(1)) if m_p else ""
        if url.startswith(("http://", "https://")) and title:
            items.append({"source": "Edge/Bing", "title": title, "url": url, "snippet": snip})
        if len(items) >= limit:
            break
    return items


def _parse_yahoo_html(raw_html: str, limit: int = 12) -> list[dict]:
    items = []
    blocks = re.findall(r'<div[^>]*class="[^"]*\balgo\b[^"]*"[^>]*>(.*?)</div>\s*</div>', raw_html, flags=re.I | re.S)
    if not blocks:
        blocks = re.findall(r'<li[^>]*>.*?<h3[^>]*class="[^"]*title[^"]*"[^>]*>.*?</li>', raw_html, flags=re.I | re.S)
    for blk in blocks:
        m_a = re.search(r'<h3[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, flags=re.I | re.S)
        if not m_a:
            continue
        url = _unwrap_yahoo_url(m_a.group(1))
        title = _clean_tag_text(m_a.group(2))
        m_p = re.search(r'<p[^>]*class="[^"]*fz-ms[^"]*"[^>]*>(.*?)</p>', blk, flags=re.I | re.S)
        if not m_p:
            m_p = re.search(r"<p[^>]*>(.*?)</p>", blk, flags=re.I | re.S)
        snip = _clean_tag_text(m_p.group(1)) if m_p else ""
        if url.startswith(("http://", "https://")) and title:
            items.append({"source": "Yahoo", "title": title, "url": url, "snippet": snip})
        if len(items) >= limit:
            break
    return items


def _parse_ddg_html(raw_html: str, limit: int = 12) -> list[dict]:
    items = []
    links = re.findall(r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw_html, flags=re.I | re.S)
    snips = re.findall(r'<a[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</a>', raw_html, flags=re.I | re.S)
    for idx, (href, tit_html) in enumerate(links):
        u = html_lib.unescape(href).strip()
        if u.startswith("//"):
            u = "https:" + u
        m_uddg = re.search(r"[?&]uddg=([^&]+)", u)
        if m_uddg:
            u = urllib.parse.unquote(m_uddg.group(1))
        title = _clean_tag_text(tit_html)
        snip = _clean_tag_text(snips[idx]) if idx < len(snips) else ""
        if u.startswith(("http://", "https://")) and title:
            items.append({"source": "DuckDuckGo", "title": title, "url": u, "snippet": snip})
        if len(items) >= limit:
            break
    return items

def _parse_rss_xml(raw_xml: str, source_label: str, limit: int = 12) -> list[dict]:
    import xml.etree.ElementTree as ET
    items = []
    if not raw_xml or "<" not in raw_xml:
        return items
    try:
        root = ET.fromstring(raw_xml.strip())
    except Exception:
        return items
    for item in root.findall(".//item"):
        title = _clean_tag_text(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        desc = _clean_tag_text(item.findtext("description") or "")
        pub = (item.findtext("pubDate") or "").strip()[:25]
        if link.startswith(("http://", "https://")) and title:
            items.append({
                "source": source_label,
                "title": title[:180],
                "url": link,
                "snippet": desc[:260] or f"{source_label} 검색 결과",
                "fetched_at": pub or "실시간 웹",
            })
        if len(items) >= limit:
            break
    return items


_NL_Q_FILLERS = {
    "미치는", "미치", "대한", "관한", "관련", "어떻게", "무엇", "무엇인가", "무엇인가요",
    "인가요", "할까요", "있나요", "있을까", "있을까요", "알려줘", "설명해줘",
    "설명", "이유", "왜", "얼마나", "어때", "어떻", "정도", "등의", "같은",
    "것을", "것이", "하는", "되는", "된다", "올라간다", "올라가는지", "인하여",
    "통해", "따른", "위해", "대해",
}


def _extract_search_keywords(query: str) -> tuple[str, str]:
    """자연어 질문에서 검색엔진·위키백과용 핵심 키워드 쿼리(전체 키워드, 3어절 핵심)를 추출."""
    raw = re.sub(r"[?!.,~()\[\]{}]+", " ", (query or "").strip())
    raw = re.sub(r"\s+", " ", raw).strip()
    if not raw:
        return "", ""
    parts = raw.split()
    cleaned = []
    for w in parts:
        wl = w.lower()
        # 흔한 서술형 어미/조사 제거
        wl = re.sub(r"(인가요|할까요|있나요|있을까|입니까|합니까|는다|한다|된다|입니다)$", "", wl)
        if wl.endswith("적") and len(wl) >= 3: wl = wl[:-1]
        m_j = _KO_JOSA_RE.match(wl)
        if m_j:
            wl = m_j.group(1)
        if len(wl) < 2 or wl in _NL_Q_FILLERS or wl in _STOPWORDS_KO_EN:
            continue
        if wl not in cleaned:
            cleaned.append(wl)
    if not cleaned:
        return raw, raw
    full_kw = " ".join(cleaned[:7])
    short_kw = " ".join(cleaned[:3])
    return full_kw, short_kw


from concurrent.futures import wait as _wait_web
_WEB_POOL = ThreadPoolExecutor(max_workers=10, thread_name_prefix="web")


def search_public_web(query: str, limit: int = 20, site: str = "google", literal: bool = False, deadline=None) -> tuple[list[dict], str]:
    """선택 사이트(Edge/Yahoo/Google) + 위키백과 + Google뉴스 + DDG 병렬 검색."""
    q_raw = (query or "").strip()
    if not q_raw:
        return [], ""
    kw_q, short_q = (q_raw, q_raw) if literal else _extract_search_keywords(q_raw)
    q = kw_q or q_raw
    q_wiki = short_q or q
    browser_headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    api_headers = {
        "User-Agent": "NewKOOGLE-Desktop/2.3 (local-search) Python-urllib",
        "Accept": "application/json, application/xml, text/xml, */*",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    def _fetch_text(u: str, hdrs: dict, timeout: int = 5) -> str:
        req = urllib.request.Request(u, headers=hdrs)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ct = resp.headers.get("Content-Type", "")
            raw_b = resp.read(1_200_000)
            if (resp.headers.get("Content-Encoding", "") or "").lower() == "gzip" and raw_b[:2] == b"\x1f\x8b":
                try:
                    raw_b = gzip.decompress(raw_b)
                except Exception:
                    pass
            return _decode_web_bytes(raw_b, ct)

    sel = (site or "google").lower()

    def _job_wiki_ko():
        rows = []
        api_u = urllib.parse.urlunsplit((
            "https", "ko.wikipedia.org", "/w/api.php",
            urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q_wiki, "srlimit": 3, "format": "json", "utf8": 1}), "",
        ))
        data_kw = json.loads(_fetch_text(api_u, api_headers, 5))
        kw_titles = [str(it.get("title") or "").strip() for it in (data_kw.get("query", {}).get("search") or []) if str(it.get("title") or "").strip()]
        ext_map = {}
        if kw_titles:
            try:
                ext_u = urllib.parse.urlunsplit((
                    "https", "ko.wikipedia.org", "/w/api.php",
                    urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "titles": "|".join(kw_titles), "format": "json", "utf8": 1}), "",
                ))
                ext_data = json.loads(_fetch_text(ext_u, api_headers, 4))
                for _, pinfo in ((ext_data.get("query") or {}).get("pages") or {}).items():
                    pt = str(pinfo.get("title") or "").strip()
                    pe = re.sub(r"\s+", " ", str(pinfo.get("extract") or "")).strip()
                    if pt and pe:
                        ext_map[pt] = pe
            except Exception:
                pass
        for item in (data_kw.get("query", {}).get("search") or []):
            tit = str(item.get("title") or "").strip()
            if not tit:
                continue
            snip = ext_map.get(tit) or _clean_tag_text(str(item.get("snippet") or ""))
            page_u = "https://ko.wikipedia.org/wiki/" + urllib.parse.quote(tit.replace(" ", "_"))
            rows.append({"source": "위키백과", "title": tit, "url": page_u, "snippet": snip, "fetched_at": "실시간 웹"})
        return "위키백과", rows

    def _job_site():
        if sel == "yahoo":
            u_y = urllib.parse.urlunsplit(("https", "search.yahoo.com", "/search", urllib.parse.urlencode({"p": q}), ""))
            rows_y = _parse_yahoo_html(_fetch_text(u_y, browser_headers, 5), limit)
            for it in rows_y:
                it["fetched_at"] = "실시간 크롤링"
            return "Yahoo", rows_y
        u_b = urllib.parse.urlunsplit(("https", "www.bing.com", "/search", urllib.parse.urlencode({"q": q, "setlang": "ko"}), ""))
        rows_b = _parse_bing_html(_fetch_text(u_b, browser_headers, 5), limit)
        lbl = "Edge/Bing" if sel == "edge" else "Bing웹"
        for it in rows_b:
            it["source"] = lbl
            it["fetched_at"] = "실시간 크롤링"
        if not rows_b:
            u_br = urllib.parse.urlunsplit(("https", "www.bing.com", "/search", urllib.parse.urlencode({"q": q, "format": "rss", "setlang": "ko"}), ""))
            rows_b = _parse_rss_xml(_fetch_text(u_br, browser_headers, 5), "Bing RSS", limit)
            lbl = "BingRSS"
        return lbl, rows_b

    def _job_gnews():
        u_gn = urllib.parse.urlunsplit((
            "https", "news.google.com", "/rss/search",
            urllib.parse.urlencode({"q": q, "hl": "ko", "gl": "KR", "ceid": "KR:ko"}), "",
        ))
        return "Google뉴스", _parse_rss_xml(_fetch_text(u_gn, api_headers, 5), "Google뉴스", 8)

    def _job_ddg():
        u_d = urllib.parse.urlunsplit(("https", "html.duckduckgo.com", "/html/", urllib.parse.urlencode({"q": q}), ""))
        rows_d = _parse_ddg_html(_fetch_text(u_d, browser_headers, 5), 8)
        for it in rows_d:
            it["fetched_at"] = "실시간 크롤링"
        return "DuckDuckGo", rows_d

    def _job_wiki_en():
        api_u = urllib.parse.urlunsplit((
            "https", "en.wikipedia.org", "/w/api.php",
            urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q_wiki, "srlimit": 4, "format": "json", "utf8": 1}), "",
        ))
        data = json.loads(_fetch_text(api_u, api_headers, 5))
        rows = []
        for item in (data.get("query", {}).get("search") or []):
            tit = str(item.get("title") or "").strip()
            if not tit:
                continue
            snip = _clean_tag_text(str(item.get("snippet") or ""))
            page_u = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(tit.replace(" ", "_"))
            rows.append({"source": "Wikipedia", "title": tit, "url": page_u, "snippet": snip, "fetched_at": "실시간 웹"})
        return "Wikipedia", rows

    jobs = [("wiki_ko", _job_wiki_ko), ("site", _job_site), ("gnews", _job_gnews), ("ddg", _job_ddg), ("wiki_en", _job_wiki_en)]
    buckets = {}
    errs = []
    if deadline is None:
        deadline = time.monotonic() + updates.setting("m1")
    if time.monotonic() >= deadline:
        return [], "웹 검색 대기 시간 초과"
    futs = {_WEB_POOL.submit(fn): key for key, fn in jobs}
    done, pending = _wait_web(futs, timeout=max(0, deadline-time.monotonic()))
    for fut in pending:
        fut.cancel()
    for fut in done:
        try:
            lbl, rows = fut.result()
            buckets[futs[fut]] = (lbl, rows or [])
        except Exception as e:
            errs.append(f"{futs[fut]}:{type(e).__name__}")

    out: list[dict] = []
    seen: set[str] = set()
    used_sources: list[str] = []
    for key in ("wiki_ko", "site", "gnews", "ddg", "wiki_en"):
        lbl, rows = buckets.get(key, ("", []))
        added = 0
        for it in rows:
            u = (it.get("url") or "").strip()
            if not u or not u.startswith(("http://", "https://")) or u in seen:
                continue
            seen.add(u)
            out.append({
                "source": it.get("source") or lbl,
                "title": (it.get("title") or u)[:180],
                "url": u,
                "snippet": (it.get("snippet") or "웹 검색 결과입니다. [🌐 본문 수집]으로 로컬 색인할 수 있습니다.")[:260],
                "fetched_at": it.get("fetched_at") or "실시간 웹",
            })
            added += 1
            if len(out) >= limit:
                break
        if added:
            used_sources.append(f"{lbl} {added}건")
        if len(out) >= limit:
            break

    ranked_out = sorted(
        out,
        key=lambda r: _hqp_score_row(q, r) + _recency_score(r.get("fetched_at", "")),
        reverse=True,
    )
    note = " · ".join(used_sources) if used_sources else ("웹 결과 없음 (" + ", ".join(errs[:3]) + ")" if errs else "웹 결과 없음")
    if pending:
        note += f" · 웹 검색 시간 초과 {len(pending)}개 출처"
    return ranked_out[:limit], note


# v39.2: explicit boolean search. This is separate from the legacy FTS
# relevance search and does not change existing slot storage or layout.
_LOGIC_OPS = re.compile(r"(?<!\w)(AND|OR|NOT|그리고|및|또는|혹은|제외)(?!\w)", re.I)
_LOGIC_ALIASES = {"그리고": "AND", "및": "AND", "또는": "OR", "혹은": "OR", "제외": "NOT"}
_LOGIC_TOKEN = re.compile(r'"[^"]*"|[()]|(?<!\w)(?:AND|OR|NOT|그리고|및|또는|혹은|제외)(?!\w)|"', re.I)


def _logic_tokens(query: str) -> list[tuple[str, str]]:
    tokens = []
    pos = 0
    for match in _LOGIC_TOKEN.finditer(query):
        before = query[pos:match.start()].strip()
        if before:
            tokens.append(("TERM", before))
        value = match.group()
        if value == '"':
            tokens.append(("BADQUOTE", value))
        elif value.startswith('"'):
            tokens.append(("TERM", value[1:-1]))
        elif value in ("(", ")"):
            tokens.append((value, value))
        else:
            op = _LOGIC_ALIASES.get(value, value.upper())
            tokens.append((op, op))
        pos = match.end()
    rest = query[pos:].strip()
    if rest:
        tokens.append(("TERM", rest))
    return tokens


def _logic_text(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text or "")).casefold()).strip()


def parse_logic_query(query: str, required: bool = False):
    """Return a small expression tree, or None for ordinary search.
    NOT binds most tightly, then AND / binary NOT, then OR.
    Every disjunct must have a positive search anchor; no negative-only search.
    """
    query = str(query or "").strip()
    # Preserve existing scopes, URL inputs and ordinary natural language.
    if not required and (query.startswith("@") or query.startswith(("http://", "https://"))):
        return None
    if not _LOGIC_OPS.search(query):
        if required:
            raise ValueError("AND/OR/NOT 또는 그리고/또는/제외 연산자를 입력하세요.")
        return None
    if len(query) > 300:
        raise ValueError("논리식은 300자, 피연산자 최대 4개까지 입력할 수 있습니다.")
    tokens = _logic_tokens(query)
    if not any(k in ("AND", "OR", "NOT") for k, _ in tokens):
        if required:
            raise ValueError("AND/OR/NOT 또는 그리고/또는/제외 연산자를 입력하세요.")
        return None
    if len(tokens) > 32:
        raise ValueError("논리식은 300자, 피연산자 최대 4개까지 입력할 수 있습니다.")
    i = 0
    count = 0

    def peek():
        return tokens[i][0] if i < len(tokens) else "END"

    def take():
        nonlocal i
        token = tokens[i]
        i += 1
        return token

    def atom():
        nonlocal count
        kind = peek()
        if kind == "NOT":
            take()
            return ("NOT", atom())
        if kind == "(":
            take()
            expr = expr_or()
            if peek() != ")":
                raise ValueError("괄호의 짝을 확인하세요.")
            take()
            return expr
        if kind == "TERM":
            term = take()[1].strip()
            if not term:
                raise ValueError("빈 검색어는 사용할 수 없습니다.")
            count += 1
            if count > 4:
                raise ValueError("논리 검색은 피연산자 최대 4개까지 사용할 수 있습니다.")
            return ("TERM", term)
        raise ValueError("검색어·연산자·괄호의 순서를 확인하세요.")

    def expr_and():
        left = atom()
        while peek() in ("AND", "NOT"):
            op = take()[0]
            right = atom()
            left = ("AND", left, ("NOT", right) if op == "NOT" else right)
        return left

    def expr_or():
        left = expr_and()
        while peek() == "OR":
            take()
            left = ("OR", left, expr_and())
        return left

    tree = expr_or()
    if peek() != "END":
        raise ValueError("연산자 누락, 따옴표 또는 괄호를 확인하세요.")

    def anchored(node, negated=False):
        # Push NOT down using De Morgan's laws for the anchor check.
        if node[0] == "TERM":
            return not negated
        if node[0] == "NOT":
            return anchored(node[1], not negated)
        a, b = anchored(node[1], negated), anchored(node[2], negated)
        return (a or b) if (node[0] == "AND") != negated else (a and b)

    if not anchored(tree):
        raise ValueError("제외(NOT)만으로 검색할 수 없습니다. 각 OR 조건에 포함할 검색어를 넣으세요.")
    return tree


def _logic_match(tree, matches):
    if tree[0] == "TERM":
        return bool(matches(tree[1]))
    if tree[0] == "NOT":
        return not _logic_match(tree[1], matches)
    if tree[0] == "AND":
        return _logic_match(tree[1], matches) and _logic_match(tree[2], matches)
    return _logic_match(tree[1], matches) or _logic_match(tree[2], matches)


def _logic_terms(tree, positive_only=False, negated=False):
    if tree[0] == "TERM":
        return [tree[1]] if not positive_only or not negated else []
    if tree[0] == "NOT":
        return _logic_terms(tree[1], positive_only, not negated)
    return _logic_terms(tree[1], positive_only, negated) + _logic_terms(tree[2], positive_only, negated)


def _logic_label(tree):
    if tree[0] == "TERM":
        return '"' + tree[1] + '"'
    if tree[0] == "NOT":
        return "NOT " + _logic_label(tree[1])
    return "(" + _logic_label(tree[1]) + " " + tree[0] + " " + _logic_label(tree[2]) + ")"


def search_logic_local(tree, limit=24):
    """Check the full stored body, not just the 260-character display snippet."""
    terms = {t: _logic_text(t) for t in _logic_terms(tree)}
    with core.make_sqlite_conn(DB_PATH) as conn:
        def match_row(title, body):
            text = _logic_text((title or "") + " " + (body or ""))
            return int(_logic_match(tree, lambda t: terms[t] in text))
        conn.create_function("nk_logic_match", 2, match_row)
        rows = conn.execute(
            "SELECT id, title, url, substr(body,1,260) AS snippet, fetched_at "
            "FROM docs WHERE nk_logic_match(title,body)=1 ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [{"source": "로컬 본문·논리", **dict(r)} for r in rows]


def _logic_web_queries(tree):
    """Use positive terms from each OR branch together for better recall.
    Never send excluded terms as retrieval seeds. At most four requests.
    """
    def branches(node, negated=False):
        kind = node[0]
        if kind == "TERM":
            return [[]] if negated else [[node[1]]]
        if kind == "NOT":
            return branches(node[1], not negated)
        a, b = branches(node[1], negated), branches(node[2], negated)
        if (kind == "AND") != negated:
            return [x + y for x in a for y in b]
        return a + b
    groups = [list(dict.fromkeys(group)) for group in branches(tree) if group]
    grouped = [" ".join(group) for group in groups]
    # Try shorter keyword pairs before broad single terms.
    pairs = [a + " " + b for group in groups if len(group) > 2
             for i, a in enumerate(group) for b in group[i+1:]]
    positive = _logic_terms(tree, positive_only=True)
    return list(dict.fromkeys(grouped + pairs + positive))[:4]


def _logic_negative_terms(tree, negated=False):
    if tree[0] == "TERM":
        return [tree[1]] if negated else []
    if tree[0] == "NOT":
        return _logic_negative_terms(tree[1], not negated)
    return _logic_negative_terms(tree[1], negated) + _logic_negative_terms(tree[2], negated)


def _logic_evidence(tree):
    positives = list(dict.fromkeys(_logic_terms(tree, positive_only=True)))
    negatives = list(dict.fromkeys(_logic_negative_terms(tree)))
    norms = {t: _logic_text(t) for t in _logic_terms(tree)}
    return positives, negatives, norms


def _related_evidence(tree, text, evidence):
    positives, negatives, norms = evidence
    matches = lambda t: bool(norms[t]) and norms[t] in text
    # Partial results are NOT Boolean matches. Conservatively suppress all
    # explicit excluded terms, even where a different OR branch allows them.
    if _logic_match(tree, matches) or any(matches(t) for t in negatives):
        return []
    return [t for t in positives if matches(t)]


def search_logic_web(tree, site, limit=24, include_related=False):
    """Strict and related rows are separate; related rows never count as matches."""
    terms, negatives, norms = evidence = _logic_evidence(tree)
    queries = _logic_web_queries(tree)
    candidates, partial = {}, {}
    rejected_partial = set()
    notes = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        deadline = time.monotonic() + updates.setting("m1")
        futures = {term: executor.submit(search_public_web, term, 20, site, True, deadline) for term in queries}
        for term in queries:
            try:
                rows, note = futures[term].result()
                notes.append(f"{term}: {note or '응답 없음'}")
                for row in rows:
                    text = _logic_text((row.get("title") or "") + " " + (row.get("snippet") or ""))
                    url = str(row.get("url") or "")
                    if not url.startswith(("http://", "https://")):
                        continue
                    source = row.get("source") or "웹"
                    if _logic_match(tree, lambda t: norms[t] in text):
                        candidates.setdefault(url, {**row, "source": source + "·논리(제목/요약)"})
                    elif include_related:
                        if any(norms[t] in text for t in negatives):
                            rejected_partial.add(url)
                            continue
                        hits = _related_evidence(tree, text, evidence)
                        if hits:
                            entry = {**row, "source": source + "·관련(제목/요약)",
                                     "matched_terms": hits, "match_total": len(terms)}
                            if url not in partial or len(hits) > len(partial[url]["matched_terms"]):
                                partial[url] = entry
            except Exception as exc:
                notes.append(f"{term}: {type(exc).__name__}")
    rows = list(candidates.values())
    rows.sort(key=lambda r: sum(_hqp_score_row(t, r) for t in terms), reverse=True)
    note = " | ".join(notes)
    if not include_related:
        return rows[:limit], note
    related = [r for url, r in partial.items() if url not in candidates and url not in rejected_partial]
    related.sort(key=lambda r: (len(r["matched_terms"]), sum(_hqp_score_row(t, r) for t in r["matched_terms"])), reverse=True)
    return rows[:limit], note, related[:limit]


def search_related_local(tree, limit=12):
    """Only used when there are no strict matches; compare full local documents."""
    evidence = _logic_evidence(tree)
    with core.make_sqlite_conn(DB_PATH) as conn:
        def related_hits(title, body):
            txt = _logic_text((title or "") + " " + (body or ""))
            return json.dumps(_related_evidence(tree, txt, evidence), ensure_ascii=False)
        conn.create_function("nk_related_hits", 2, related_hits)
        rows = conn.execute(
            "SELECT id,title,url,substr(body,1,260) AS snippet,fetched_at, "
            "nk_related_hits(title,body) AS matched_json FROM docs WHERE matched_json!='[]' "
            "ORDER BY id DESC LIMIT 100"
        ).fetchall()
    related = []
    for r in rows:
        row = dict(r)
        hits = json.loads(row.pop("matched_json"))
        related.append({"source": "로컬 관련(본문)", **row, "matched_terms": hits,
                        "match_total": len(evidence[0])})
    related.sort(key=lambda r: len(r["matched_terms"]), reverse=True)
    return related[:limit]


def search_explicit_logic(tree, active_site, site_only):
    local_rows = search_logic_local(tree, 12 if site_only else 24)
    web_rows, web_note, partial_web = search_logic_web(tree, active_site, include_related=True)
    if web_rows:
        # Local documents can have been collected earlier; if we have them,
        # apply the same full-text condition instead of accepting a snippet.
        urls = [r["url"] for r in web_rows]
        placeholders = ",".join("?" for _ in urls)
        norms = {t: _logic_text(t) for t in _logic_terms(tree)}
        rejected = set()
        with core.make_sqlite_conn(DB_PATH) as conn:
            for r in conn.execute(
                f"SELECT url,title,body FROM docs WHERE url IN ({placeholders})", urls
            ):
                txt = _logic_text((r["title"] or "") + " " + (r["body"] or ""))
                if not _logic_match(tree, lambda t: norms[t] in txt):
                    rejected.add(r["url"])
        web_rows = [r for r in web_rows if r["url"] not in rejected]
    combined = web_rows + local_rows if site_only else local_rows + web_rows
    # Prefer full-body evidence even when the web view is selected.
    local_by_url = {r["url"]: r for r in local_rows}
    result = {}
    for r in combined:
        url = r["url"]
        result.setdefault(url, local_by_url.get(url, r))
    note = (f"논리식 {_logic_label(tree)} | 로컬: 수집된 제목·전체 본문 검사, "
            "웹: 제공된 제목·요약문만 검사(본문의 제외어/누락 여부 미확인). "
            f"웹 후보 {len(web_rows)}건 | {web_note}")
    related = []
    if not result:
        local_partial = search_related_local(tree)
        # Full stored text takes priority over a potentially stale snippet.
        urls = [r["url"] for r in partial_web]
        stored = set()
        if urls:
            placeholders = ",".join("?" for _ in urls)
            with core.make_sqlite_conn(DB_PATH) as conn:
                stored = {r["url"] for r in conn.execute(
                    f"SELECT url FROM docs WHERE url IN ({placeholders})", urls)}
        related_by_url = {}
        for r in local_partial + [r for r in partial_web if r["url"] not in stored]:
            related_by_url.setdefault(r["url"], r)
        related = sorted(related_by_url.values(), key=lambda r: len(r["matched_terms"]), reverse=True)[:12]
        note += f" | 정확 일치 0건 · 관련(부분 일치) {len(related)}건"
    return list(result.values()), note, related

def evaluate_multi_slot_logic(tree):
    ids = list(dict.fromkeys(t.upper() for t in _logic_terms(tree)))
    if any(k not in ("A", "B", "C", "D", "E") for k in ids):
        return "슬롯 논리식은 A~E 중 최대 4개 피연산자를 사용하세요."
    with LOCK:
        slots = _load_state()["slots"]
    words = {}
    all_tokens = []
    for k in ids:
        slot = slots.get(k, {})
        tokens = _tokenize_list(slot.get("text") or "")
        if not tokens:
            return f"슬롯 {k}의 본문 핵심어가 비어 있습니다. 먼저 문서를 담아 주세요."
        words[k] = set(tokens)
        all_tokens.extend(tokens)
    universe = set(all_tokens)
    selected = {w for w in universe if _logic_match(tree, lambda t: w in words[t.upper()])}
    top = _ranked_terms(all_tokens, selected, limit=30)
    sources = "\n".join(f"• {k}: {slots[k].get('title') or '문서'} ({slots[k].get('url') or 'URL 없음'})" for k in ids)
    return (f"논리식 {_logic_label(tree)}\n"
            f"핵심어 집합 연산: {len(selected)}개\n"
            f"주요 핵심어: {', '.join(top) or '(없음)'}\n"
            f"참조 슬롯:\n{sources}\n※ 키워드 집합 연산이며 문서의 사실 검증이나 의미적 동일성을 보장하지 않습니다.")



def search_unified(query: str, site: str = "", site_only: bool = False) -> dict:
    """로컬 FTS5 + 선택 사이트 크롤링 + 크로니엄 Omnibox 스코프(@슬롯/@히스토리/@감시) 통합 검색."""
    q_raw = (query or "").strip()
    try:
        logic_tree = parse_logic_query(q_raw)
    except ValueError as exc:
        return {"ok": False, "error": str(exc), "rows": []}
    results: list[dict] = []
    related_results: list[dict] = []
    scope = "local_fts"
    engine_note = ""

    with LOCK:
        st_snap = _load_state()
        active_site = (site or st_snap.get("default_site") or "google").lower()
        if q_raw:
            rq = [x for x in st_snap.get("recent_queries", []) if x != q_raw]
            st_snap["recent_queries"] = ([q_raw] + rq)[:20]
            _save_state(st_snap)

    if logic_tree is not None:
        scope = "logic_search"
        results, engine_note, related_results = search_explicit_logic(logic_tree, active_site, site_only)
    elif q_raw.startswith("@슬롯") or q_raw.lower().startswith("@slot"):
        scope = "slot_scope"
        sub = re.sub(r"^@(슬롯|slot)\s*", "", q_raw, flags=re.I).strip().lower()
        for k in ("A", "B", "C", "D", "E"):
            s = st_snap["slots"].get(k, {})
            txt = (s.get("text") or "").strip()
            tit = (s.get("title") or "").strip()
            if not txt and not tit:
                continue
            if not sub or all(tok in (tit + " " + txt).lower() for tok in sub.split()):
                results.append({
                    "source": f"슬롯 {k}",
                    "title": tit or f"슬롯 {k} 문서",
                    "url": s.get("url") or f"slot://{k}",
                    "snippet": txt[:260] or "(내용 없음)",
                    "fetched_at": s.get("updated_at") or "-",
                })
    elif q_raw.startswith("@히스토리") or q_raw.lower().startswith("@history"):
        scope = "history_scope"
        sub = re.sub(r"^@(히스토리|history)\s*", "", q_raw, flags=re.I).strip().lower()
        for hq in st_snap.get("recent_queries", []):
            if not sub or sub in hq.lower():
                results.append({
                    "source": "검색 히스토리",
                    "title": f"최근 검색어: {hq}",
                    "url": f"history://{hq}",
                    "snippet": f"클릭/수집 없이 바로 재검색 가능한 기록 ({hq})",
                    "fetched_at": "최근 기록",
                })
        for r in search_local_fts(sub, limit=24):
            results.append({"source": "수집 이력", **r})
    elif q_raw.startswith("@감시"):
        scope = "watch_scope"
        sub = re.sub(r"^@감시\s*", "", q_raw).strip().lower()
        for lk in st_snap.get("watch_links", []):
            if not sub or sub in (lk["title"] + " " + lk["url"]).lower():
                results.append({
                    "source": f"감시[{lk.get('category', '일반')}]",
                    "title": lk["title"],
                    "url": lk["url"],
                    "snippet": f"정기 감시 대상 웹 링크 ({lk['url']})",
                    "fetched_at": "감시 중",
                })
    else:
        seen_urls: set[str] = set()
        if site_only and q_raw:
            scope = f"site_{active_site}"
            web_rows, engine_note = search_public_web(q_raw, limit=20, site=active_site)
            for wr in web_rows:
                if wr["url"] not in seen_urls:
                    results.append(wr)
                    seen_urls.add(wr["url"])
            for r in search_local_fts(q_raw, limit=12):
                if r.get("url") not in seen_urls:
                    results.append({"source": "로컬 FTS5", **r})
                    seen_urls.add(r.get("url"))
        else:
            for r in search_local_fts(q_raw, limit=24):
                results.append({"source": "로컬 FTS5", **r})
                seen_urls.add(r.get("url"))
            if q_raw:
                ql = q_raw.lower()
                for lk in st_snap.get("watch_links", []):
                    if lk["url"] not in seen_urls and (ql in lk["title"].lower() or ql in lk["url"].lower()):
                        results.append({
                            "source": "감시 링크",
                            "title": lk["title"],
                            "url": lk["url"],
                            "snippet": "아직 수집 전인 감시 링크입니다. [🌐 본문 수집]으로 색인할 수 있습니다.",
                            "fetched_at": "-",
                        })
                        seen_urls.add(lk["url"])
                web_rows, engine_note = search_public_web(q_raw, limit=16, site=active_site)
                for wr in web_rows:
                    if wr["url"] not in seen_urls:
                        results.append(wr)
                        seen_urls.add(wr["url"])

    if q_raw and scope in ("local_fts", f"site_{active_site}"):
        kw_rank, _ = _extract_search_keywords(q_raw)
        rk = kw_rank or q_raw
        results.sort(
            key=lambda r: _hqp_score_row(rk, r) + _recency_score(r.get("fetched_at", "")),
            reverse=True,
        )
    with LOCK:
        st_save = _load_state()
        st_save["last_results"] = results[:60]
        st_save["last_related_results"] = related_results
        st_save["last_engine_note"] = engine_note
        st_save["last_search_scope"] = scope
        st_save["last_query"] = q_raw
        _save_state(st_save)

    return {"ok": True, "scope": scope, "site": active_site, "engine_note": engine_note, "query": q_raw, "count": len(results), "rows": results[:60], "related_rows": related_results}

_STOPWORDS_KO_EN = {
    "있는", "없는", "하는", "되는", "이다", "입니다", "습니다", "있습니다", "없습니다", "한다", "된다", "했다", "됐다",
    "대한", "대해", "위해", "위한", "통해", "통한", "관련", "경우", "때문", "것으로", "것이", "것은", "것을", "것도",
    "수집", "검색", "결과", "문서", "페이지", "위키백과", "백과사전", "우리", "모두의", "바로가기", "메뉴", "본문",
    "그리고", "하지만", "그러나", "또한", "또는", "및", "등이", "등을", "등의", "등은", "에서", "으로", "에게", "부터",
    "까지", "보다", "처럼", "같이", "이번", "지난", "올해", "최근", "오늘", "현재", "기자", "뉴스", "무단", "전재",
    "배포", "금지", "저작권", "로그인", "회원가입", "전체", "기사", "내용", "입력", "확인", "보기", "더보기",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "have", "has", "not", "but",
    "http", "https", "www", "com", "html", "org", "wiki",
    "return", "function", "var", "let", "const", "null", "void", "throw", "typeof",
    "undefined", "true", "false", "window", "document", "strict", "copyright", "google", "llc", "reserved",
}


_KO_JOSA_RE = re.compile(r"^([가-힣]{2,})(?:에서는|에서도|으로는|으로도|으로서|으로서의|에게서|에서|으로|부터|까지|처럼|보다|라고|이란|이라는|이며|이고|이나|이고도|에게|한테|은|는|이|가|을|를|의|에|로|과|와|도|만)$")


def _tokenize_list(text: str) -> list[str]:
    toks = []
    for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", text or ""):
        wl = w.lower()
        m_j = _KO_JOSA_RE.match(wl)
        if m_j:
            wl = m_j.group(1)
        if len(wl) < 2 or wl.isdigit() or wl in _STOPWORDS_KO_EN:
            continue
        toks.append(wl)
    return toks


def _tokenize(text: str) -> set[str]:
    return set(_tokenize_list(text))


def _ranked_terms(tokens_pool: list[str], allowed: set[str], limit: int = 30) -> list[str]:
    from collections import Counter
    if not allowed:
        return []
    cnt = Counter(t for t in tokens_pool if t in allowed)
    return [w for w, _ in cnt.most_common(limit)]





def _pick_key_sentences(text: str, focus_terms: list[str], max_sent: int = 2) -> list[str]:
    sents = _split_sentences(text)
    if not sents:
        t = re.sub(r"\s+", " ", (text or "").strip())
        return [t[:160]] if t else []
    focus = [f.lower() for f in focus_terms[:18] if f]
    scored = []
    seen = set()
    for idx, s in enumerate(sents[:45]):
        sl = s.lower()
        if sl in seen:
            continue
        seen.add(sl)
        hits = sum(1 for f in focus if f in sl)
        pos_bonus = 0.6 if idx < 3 else (0.3 if idx < 8 else 0.0)
        len_bonus = 0.2 if 30 <= len(s) <= 150 else 0.0
        scored.append((hits * 2.0 + pos_bonus + len_bonus, idx, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen = [x[2] for x in scored[:max_sent]]
    return chosen



_TOPIC_RULES = [
    ("📉 수출·산업·무역 파급", ("수출", "수입", "관세", "반도체", "자동차", "철강", "배터리", "제조", "무역", "흑자", "적자", "공급망", "기업", "산업", "타격", "경쟁력")),
    ("💸 세수·재정·국민 세금 부담", ("세금", "세수", "재정", "증세", "감세", "법인세", "소득세", "부가세", "보조금", "지원금", "예산", "국채", "적자재정", "납세", "조세", "세입")),
    ("🛒 물가·환율·민생 체감", ("물가", "인플레이션", "환율", "달러", "원화", "금리", "소비", "가계", "생활비", "실질소득", "서민", "경기", "성장률", "고용")),
    ("🏛️ 정치·정책·통상 대응", ("정치", "정부", "대통령", "국회", "의원", "정당", "여당", "야당", "민주당", "국민의힘", "정책", "법안", "행정", "협상", "대응", "FTA", "방위비", "보복")),
    ("🌐 외교·안보·국제 동향", ("외교", "정상", "회담", "미국", "중국", "일본", "러시아", "유럽", "국제", "안보", "국방", "동맹", "유엔", "해외", "트럼프")),
]

_CAUSAL_MARKERS = (
    "인해", "인하여", "따라", "영향", "파급", "우려", "부담", "인상", "증가", "감소",
    "하락", "상승", "타격", "위축", "악화", "개선", "때문", "결과", "전망", "가능성",
    "세수", "세금", "물가", "환율", "수출", "비용",
)


def _pick_question_sentences(text: str, q_terms: list[str], top_n: int = 4) -> list[str]:
    """질문 키워드 + 인과·파급 표현 + TextRank를 결합해 가장 설명력 있는 문장 추출."""
    sents = _split_sentences(text)
    if not sents:
        return []
    if len(sents) <= top_n:
        return sents
    q_low = [t.lower() for t in q_terms if len(t) >= 2]
    tr_pick = set(_textrank_sentences(text, top_n=min(6, len(sents))))
    scored = []
    for idx, s in enumerate(sents[:50]):
        sl = s.lower()
        q_hits = sum(1 for t in q_low if t in sl)
        c_hits = sum(1 for m in _CAUSAL_MARKERS if m in sl)
        tr_bonus = 1.5 if s in tr_pick else 0.0
        lead_bonus = 1.0 if idx == 0 else (0.4 if idx <= 2 else 0.0)
        score = q_hits * 2.5 + min(c_hits, 4) * 1.2 + tr_bonus + lead_bonus
        scored.append((score, idx, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen = sorted(scored[:top_n], key=lambda x: x[1])
    return [x[2] for x in chosen]


def _split_sentences(text: str) -> list[str]:
    raw_sents = re.split(r"(?<=[.!?])\s+|(?<=다\\.)\s+|(?<=요\\.)\s+|\n+", (text or "").strip())
    out = []
    seen = set()
    for s in raw_sents:
        s2 = re.sub(r"\s+", " ", s).strip(" -•·\t\r\n")
        if len(s2) < 15 or len(s2) > 280 or _is_js_noise(s2):
            continue
        if s2 not in seen:
            seen.add(s2)
            out.append(s2)
    return out


def _textrank_sentences(text: str, top_n: int = 4) -> list[str]:
    sents = _split_sentences(text)
    if len(sents) <= top_n:
        return sents
    sents = sents[:45]
    tok_sets = [set(_tokenize_list(s)) for s in sents]
    n = len(sents)
    adj = [[0.0] * n for _ in range(n)]
    for i in range(n):
        if not tok_sets[i]:
            continue
        for j in range(i + 1, n):
            if not tok_sets[j]:
                continue
            inter = len(tok_sets[i] & tok_sets[j])
            if inter:
                sim = inter / ((len(tok_sets[i]) ** 0.5) * (len(tok_sets[j]) ** 0.5) + 1e-6)
                adj[i][j] = sim
                adj[j][i] = sim
    scores = [1.0] * n
    d = 0.85
    for _ in range(12):
        nxt = [1.0 - d] * n
        for i in range(n):
            row_sum = sum(adj[i])
            if row_sum <= 0:
                continue
            for j in range(n):
                if adj[i][j] > 0:
                    nxt[j] += d * scores[i] * (adj[i][j] / row_sum)
        scores = nxt
    # 도입부 첫 문장(핵심 정의·소속·직위)은 항상 우선 확보 후 TextRank 상위 문장 결합
    chosen_idx = [0]
    if n > 1 and len(sents[0]) < 65:
        chosen_idx.append(1)
    others = sorted(
        [i for i in range(n) if i not in chosen_idx],
        key=lambda i: (scores[i] + (0.25 if i < 4 else 0.0)),
        reverse=True,
    )
    for i in others:
        if len(chosen_idx) >= top_n:
            break
        chosen_idx.append(i)
    chosen_idx.sort()
    return [sents[i] for i in chosen_idx]


def _classify_topic(sentence: str) -> str:
    sl = (sentence or "").lower()
    best_cat = "📰 주요 내용·동향"
    best_hits = 0
    for cat, kws in _TOPIC_RULES:
        hits = float(sum(1 for kw in kws if kw.lower() in sl))
        if cat.startswith("📉") and ("수출" in sl or "무역" in sl):
            hits += 1.5
        if cat.startswith("💸") and ("세금" in sl or "세수" in sl):
            hits += 2.0
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def _check_ollama_status(timeout: float = 1.0) -> dict:
    try:
        u = urllib.parse.urlunsplit(("http", "127.0.0.1:11434", "/api/tags", "", ""))
        req = urllib.request.Request(u, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read(200_000).decode("utf-8", errors="ignore"))
        models = [str(m.get("name") or "") for m in (data.get("models") or []) if m.get("name")]
        return {"running": True, "models": models}
    except Exception:
        return {"running": False, "models": []}


def _call_ollama_summary(prompt_text: str, model_name: str) -> tuple[bool, str, str]:
    st_ol = _check_ollama_status(timeout=1.2)
    if not st_ol["running"]:
        return False, "", "Ollama 미실행"
    models = st_ol["models"]
    use_model = model_name if (model_name and (not models or model_name in models)) else (models[0] if models else model_name or "gemma3:4b")
    payload = json.dumps({
        "model": use_model,
        "prompt": prompt_text,
        "stream": False,
        "options": {"temperature": 0.3, "num_predict": 700},
    }, ensure_ascii=False).encode("utf-8")
    u = urllib.parse.urlunsplit(("http", "127.0.0.1:11434", "/api/generate", "", ""))
    req = urllib.request.Request(u, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read(1_000_000).decode("utf-8", errors="ignore"))
        ans = str(data.get("response") or "").strip()
        if ans:
            return True, ans, f"로컬 Ollama ({use_model} · 0원)"
        return False, "", "Ollama 빈 응답"
    except Exception as e:
        return False, "", f"Ollama 오류: {type(e).__name__}"


def _call_gemini_summary(prompt_text: str, api_key: str, model_name: str, *, approved: bool = False) -> tuple[bool, str, str]:
    if approved is not True:
        return False, "", "Gemini 호출 잠금"
    key = (api_key or "").strip()
    if not key:
        return False, "", "Gemini API 키 없음"
    model = (model_name or "gemini-3.5-flash-lite").strip()
    if not re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,70}", model):
        return False, "", "Gemini 모델명 오류"
    url = urllib.parse.urlunsplit((
        "https",
        "generativelanguage.googleapis.com",
        f"/v1beta/models/{urllib.parse.quote(model)}:generateContent",
        "",
        "",
    ))
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 900},
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(req, timeout=18) as resp:
            data = json.loads(resp.read(1_000_000).decode("utf-8", errors="ignore"))
        cands = data.get("candidates") or []
        parts = (((cands[0].get("content") or {}).get("parts")) or []) if cands else []
        ans = "\n".join(str(x.get("text") or "") for x in parts if x.get("text")).strip()
        if ans:
            return True, ans, f"Gemini API ({model})"
        return False, "", "Gemini 빈 응답"
    except Exception as e:
        return False, "", f"Gemini 오류: {type(e).__name__}"


def _build_ai_prompt(filled_slots: list[tuple[str, dict]], user_question: str = "") -> str:
    blocks = []
    for k, s in filled_slots:
        tit = s.get("title") or f"문서 {k}"
        url = s.get("url") or ""
        src_name = s.get("source") or "웹"
        dt_str = s.get("fetched_at") or "최신"
        txt = (s.get("text") or "")[:3200]
        blocks.append(f"[{k}] ({src_name} | {dt_str}) 제목: {tit}\n출처: {url}\n본문:\n{txt}")
    joined = "\n\n---\n\n".join(blocks)
    q_line = f"사용자 입력(단어/질문): {user_question}\n" if user_question else ""
    return (
        "너는 뉴 쿠글(New KOOGLE)의 대화형 설명 주체다. 아래에 제공된 가장 관련 있고 최신인 자료들만 근거로, "
        "링크 목록을 나열하지 말고 사용자에게 직접 말하듯 자연스럽게 설명·요약·정리해 주어라. 없는 내용은 지어내지 마라.\n"
        f"{q_line}"
        "다음 구조로 알기 쉽게 답변하라:\n"
        "1) 핵심 설명 및 요약 (무엇/누구인지, 핵심 배경과 인과관계를 3~4문장으로 설명)\n"
        "2) 분야별·쟁점별 주요 내용 정리 (수출·산업 / 세수·국민 세금 부담 / 물가·환율 / 정치·외교·정책 등 근거가 있는 항목)\n"
        "3) 참조한 최상위 최신 출처(매체·날짜 표기, 문서에 직접 없는 세부 내용은 '문서에 직접 언급 없음'으로 구분)\n\n"
        f"{joined}"
    )


def _enrich_rows_for_qa(rows: list[dict], max_docs: int = 3) -> list[tuple[str, dict]]:
    """검색 결과 상위 웹 문서의 본문을 병렬로 빠르게 수집해 분석용 문서 리스트로 변환."""
    web_rows = [r for r in (rows or []) if str(r.get("url") or "").startswith(("http://", "https://"))]
    # Google 뉴스 리디렉션 URL 외에 실제 본문 수집이 가능한 언론사·웹 기사가 상위에 있으면 우선 혼합해 분석 품질 향상
    direct_rows = [r for r in web_rows if "news.google.com" not in str(r.get("url") or "").lower()]
    gnews_rows = [r for r in web_rows if "news.google.com" in str(r.get("url") or "").lower()]
    candidates = (direct_rows[:max_docs] + gnews_rows)[:max_docs]
    if not candidates:
        return []

    def _fetch_one(idx: int, row: dict):
        u = str(row.get("url") or "").strip()
        tit = str(row.get("title") or u).strip()
        snip = str(row.get("snippet") or "").strip()
        if _is_js_noise(snip) or snip in ("Google뉴스 검색 결과", "웹 검색 결과입니다. [🌐 본문 수집]으로 로컬 색인할 수 있습니다."):
            snip = ""
        txt = f"{tit}. {snip}".strip(". ") if snip else tit
        if "news.google.com" not in u.lower():
            if len(txt) < 400:
                with core.make_sqlite_conn(DB_PATH) as conn:
                    db_r = conn.execute("SELECT body FROM docs WHERE url=?", (u,)).fetchone()
                    if db_r and db_r["body"] and not _is_js_noise(db_r["body"]):
                        txt = db_r["body"][:20000]
            if len(txt) < 400:
                try:
                    pre = _safe_browsing_precheck(u)
                    if pre.get("ok"):
                        _, full_body = _fetch_clean_web_text(u, timeout=4)
                        if full_body and not _is_js_noise(full_body) and len(full_body) > len(txt):
                            txt = full_body[:20000]
                except Exception:
                    pass
        if _is_js_noise(txt):
            txt = tit
        return f"최상위{idx+1}", {"title": tit, "url": u, "source": row.get("source") or "웹", "fetched_at": row.get("fetched_at") or "최신", "text": txt}

    from concurrent.futures import ThreadPoolExecutor
    out_docs = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(_fetch_one, i, r) for i, r in enumerate(candidates)]
        for f in futs:
            try:
                out_docs.append(f.result(timeout=5))
            except Exception:
                pass
    return out_docs


def _analyze_docs_hybrid(
    docs: list[tuple[str, dict]],
    user_question: str = "",
    log_to_chat: bool = True,
    gemini_approved: bool = False,
) -> dict:
    if not docs:
        return {"ok": False, "error": "분석할 문서가 없습니다."}
    with LOCK:
        st = _load_state()
        ai_mode = (st.get("ai_mode") or "local_only").lower()
        ol_model = st.get("ollama_model") or "gemma3:4b"
        gm_model = st.get("gemini_model") or "gemini-3.5-flash-lite"
        gm_key = core.vault_decrypt(st.get("gemini_api_key_enc") or "")

    prompt_text = _build_ai_prompt(docs, user_question)
    used_engine = "로컬 질문·인과 분석 (0원)"
    ai_answer = ""

    if ai_mode in ("auto", "ollama"):
        ok_ol, ans_ol, eng_ol = _call_ollama_summary(prompt_text, ol_model)
        if ok_ol:
            ai_answer = ans_ol
            used_engine = eng_ol

    if not ai_answer and ai_mode == "gemini" and gemini_approved is True and gm_key:
        ok_gm, ans_gm, eng_gm = _call_gemini_summary(prompt_text, gm_key, gm_model, approved=True)
        if ok_gm:
            ai_answer = ans_gm
            used_engine = eng_gm

    if not ai_answer:
        q_kw_str, _ = _extract_search_keywords(user_question)
        q_terms = _tokenize_list(q_kw_str or user_question)
        all_toks: list[str] = []
        per_doc_toks: dict[str, set[str]] = {}
        topic_buckets: dict[str, list[str]] = {}
        core_sents: list[str] = []
        full_corpus_lower = ""

        for k, s in docs:
            txt = s.get("text") or ""
            tit = s.get("title") or ""
            full_corpus_lower += " " + tit.lower() + " " + txt.lower()
            toks = _tokenize_list(tit + " " + txt)
            lead_toks = _tokenize_list(" ".join(_split_sentences(txt)[:2]))
            all_toks.extend(toks)
            all_toks.extend(lead_toks)
            per_doc_toks[k] = set(toks)
            picked = _pick_question_sentences(txt, q_terms, top_n=3 if len(docs) >= 2 else 5)
            for sent in picked:
                core_sents.append(f"[{k}: {tit[:20]}] {sent}")
                cat = _classify_topic(sent)
                topic_buckets.setdefault(cat, []).append(f"[{k}] {sent}")

        top_kw = _ranked_terms(all_toks, set(all_toks), limit=10)
        common_kw: list[str] = []
        if len(docs) >= 2:
            common_set = set.intersection(*(per_doc_toks[k] for k, _ in docs))
            common_kw = _ranked_terms(all_toks, common_set, limit=8)

        q_disp = user_question.strip() or (docs[0][1].get("title") or "선택 문서")
        lines = [
            f"💬 뉴 쿠글 설명 · 요약 정리 — 「{q_disp}」",
            f"• 기준: 가장 관련도 높은 최신 자료 {len(docs)}건 ({used_engine})",
            f"• 핵심 키워드: {', '.join(top_kw[:8]) if top_kw else '-'}",
            "",
            "1️⃣ 핵심 설명 및 요약",
        ]
        if core_sents:
            for cs in core_sents[:5]:
                lines.append(f"  • {cs}")
        else:
            lines.append("  • 본문 문장이 짧아 요약할 내용이 부족합니다. [🌐 본문 수집] 후 다시 확인해 주세요.")

        lines.append("")
        lines.append("2️⃣ 분야별 · 쟁점별 정리")
        if topic_buckets:
            for cat, items in topic_buckets.items():
                lines.append(f"  ▸ {cat}")
                for it in items[:2]:
                    lines.append(f"    - {it}")
        else:
            lines.append("  • 분류 가능한 세부 문장이 부족합니다.")

        lines.append("")
        lines.append("3️⃣ 종합 정리 및 참조한 최상위 최신 출처")
        if len(docs) >= 2 and common_kw:
            lines.append(f"  • 여러 최신 자료는 '{', '.join(common_kw[:5])}' 등을 공통 축으로 다루고 있으며, 전반적으로 '{', '.join(top_kw[:5])}' 흐름으로 요약됩니다.")
        elif top_kw:
            lines.append(f"  • 최상위 최신 자료를 종합하면 '{', '.join(top_kw[:5])}' 내용을 중심으로 핵심 배경과 동향을 파악할 수 있습니다.")
        for k, s in docs:
            src_lbl = s.get("source") or "웹"
            dt_lbl = s.get("fetched_at") or "최신"
            lines.append(f"  - [{k} · {src_lbl} | {dt_lbl}] {(s.get('title') or '')[:46]}")

        missing_q = [t for t in q_terms if len(t) >= 2 and t not in full_corpus_lower]
        if missing_q:
            lines.append(
                f"  • ℹ️ 참고: 현재 최상위 문서 본문에서는 '{', '.join(missing_q[:4])}'에 대한 직접 언급이 확인되지 않았습니다."
            )
        ai_answer = "\n".join(lines)
    else:
        ai_answer = f"🧠 AI 심층 분석 · 설명 ({used_engine})\n\n" + ai_answer

    if log_to_chat:
        u_msg = user_question.strip() if user_question.strip() else f"📝 종합 요약·설명 요청 ({', '.join(k for k, _ in docs)})"
        with LOCK:
            st_c = _load_state()
            hist = list(st_c.get("chat_history") or [])
            hist = (hist + [
                {"role": "user", "text": u_msg},
                {"role": "bot", "text": ai_answer},
            ])[-30:]
            st_c["chat_history"] = hist
            _save_state(st_c)

    return {"ok": True, "engine": used_engine, "reply": ai_answer, "slots_count": len(docs)}


def summarize_slots_hybrid(user_question: str = "", log_to_chat: bool = True, gemini_approved: bool = False) -> dict:
    with LOCK:
        st = _load_state()
        slots = st.get("slots", {})
        last_results = list(st.get("last_results") or [])
        last_query = str(st.get("last_query") or "").strip()

    q_eff = (user_question or "").strip() or last_query
    filled = [
        (f"슬롯 {k}", slots[k])
        for k in ("A", "B", "C", "D", "E")
        if (slots.get(k, {}).get("text") or "").strip() or (slots.get(k, {}).get("title") or "").strip()
    ]
    if not filled:
        if not last_results:
            return {"ok": False, "error": "슬롯이나 검색 결과가 없습니다. 먼저 검색을 실행해 주세요."}
        filled = _enrich_rows_for_qa(last_results, max_docs=3)
        if not filled:
            return {"ok": False, "error": "분석할 웹 문서를 가져오지 못했습니다. 검색 결과에서 체크박스(☑)로 문서를 담아 주세요."}
    return _analyze_docs_hybrid(filled, user_question=q_eff, log_to_chat=log_to_chat, gemini_approved=gemini_approved)


def evaluate_slot_logic(slot_a: str, op: str, slot_b: str, log_to_chat: bool = False) -> dict:
    with LOCK:
        st = _load_state()
        sa = st["slots"].get(slot_a, {})
        sb = st["slots"].get(slot_b, {})
    txt_a, txt_b = sa.get("text", "") or "", sb.get("text", "") or ""
    la, lb = _tokenize_list(txt_a), _tokenize_list(txt_b)
    wa, wb = set(la), set(lb)
    op = (op or "AND").upper()
    if op == "AND":
        res = wa & wb
        desc = "두 문서에 공통으로 나타나는 핵심 주제와 교집합 개념을 중심으로 분석했습니다."
    elif op == "OR":
        res = wa | wb
        desc = "두 문서의 전체 내용을 하나로 통합해 핵심 흐름과 공통·개별 논점을 정리했습니다."
    elif op == "NOT":
        res = wa - wb
        desc = f"슬롯 {slot_a} 문서에는 강조되지만 슬롯 {slot_b} 문서에는 없는 고유 관점을 추출했습니다."
    elif op in ("EOR", "XOR"):
        res = wa ^ wb
        desc = "양쪽 문서 중 어느 한쪽에만 등장하는 차별화·대조 포인트를 추출했습니다."
    elif op == "EAND":
        res = (wa & wb) if (wa and wb) else set()
        desc = "두 슬롯이 모두 채워진 상태에서의 엄격 공통 핵심어를 추출했습니다."
    elif op == "NAND":
        res = (wa | wb) - (wa & wb)
        desc = "공통 배경을 제외하고 각 문서가 따로 다루는 주변·고유 요소를 정리했습니다."
    elif op == "NOR":
        res = set() if (wa or wb) else set()
        desc = "두 슬롯의 공백 여부를 점검하는 부정 논리합 결과입니다."
    else:
        return {"ok": False, "error": f"지원하지 않는 연산자: {op}"}

    union_n = len(wa | wb) or 1
    common_set = wa & wb
    only_a_set = wa - wb
    only_b_set = wb - wa
    jacc = round((len(common_set) / union_n) * 100.0, 1)

    top_terms = _ranked_terms(la + lb, res, limit=30)
    common_top = _ranked_terms(la + lb, common_set, limit=8)
    only_a_top = _ranked_terms(la, only_a_set, limit=6)
    only_b_top = _ranked_terms(lb, only_b_set, limit=6)

    ta = sa.get("title") or f"슬롯 {slot_a}"
    tb = sb.get("title") or f"슬롯 {slot_b}"

    if jacc >= 35.0:
        rel_msg = "매우 밀접함 (동일·유사 주제를 직접 공유)"
    elif jacc >= 15.0:
        rel_msg = "연관성 보통 (핵심 배경·키워드를 일부 공유)"
    elif common_set:
        rel_msg = "부분 연관 (일부 접점 외 각기 다른 시각·주제)"
    else:
        rel_msg = "독립적 (직접 겹치는 핵심어가 거의 없음)"

    # 핵심 문장 발췌 (공통 맥락 + 각 슬롯 요약)
    focus_common = common_top or top_terms
    sent_a_common = _pick_key_sentences(txt_a, focus_common, max_sent=2)
    sent_b_common = _pick_key_sentences(txt_b, focus_common, max_sent=2)
    sent_a_uniq = _pick_key_sentences(txt_a, only_a_top or la[:10], max_sent=1)
    sent_b_uniq = _pick_key_sentences(txt_b, only_b_top or lb[:10], max_sent=1)

    lines = [
        f"📊 [{ta}] vs [{tb}] · 자연어 논리 분석 ({op})",
        f"• 연관도: 자카드 유사도 {jacc}% — {rel_msg}",
        f"• 분석 방향: {desc}",
        "",
        "1️⃣ 공통점 및 핵심 요약",
    ]
    if common_top:
        lines.append(f"  - 공통 핵심어({len(common_set)}개): {', '.join(common_top)}")
    else:
        lines.append("  - 공통 핵심어: 뚜렷하게 겹치는 핵심 키워드가 없습니다.")
    if sent_a_common:
        lines.append(f"  - [슬롯 {slot_a}] 핵심 문맥: \"{' / '.join(sent_a_common)}\"")
    if sent_b_common:
        lines.append(f"  - [슬롯 {slot_b}] 핵심 문맥: \"{' / '.join(sent_b_common)}\"")

    lines.append("")
    lines.append("2️⃣ 차이점 및 문서별 고유 포인트")
    if only_a_top or sent_a_uniq:
        lines.append(f"  - [슬롯 {slot_a} 고유] {', '.join(only_a_top) if only_a_top else '(해당 없음)'}")
        if sent_a_uniq and sent_a_uniq != sent_a_common:
            lines.append(f"    ↳ \"{sent_a_uniq[0]}\"")
    if only_b_top or sent_b_uniq:
        lines.append(f"  - [슬롯 {slot_b} 고유] {', '.join(only_b_top) if only_b_top else '(해당 없음)'}")
        if sent_b_uniq and sent_b_uniq != sent_b_common:
            lines.append(f"    ↳ \"{sent_b_uniq[0]}\"")

    lines.append("")
    lines.append("3️⃣ 종합 정리 설명")
    if not txt_a.strip() or not txt_b.strip():
        lines.append("  - 한쪽 슬롯이 비어 있어 비교 분석이 제한적입니다. 문서 2개를 모두 담아 실행해 주세요.")
    elif op in ("AND", "EAND"):
        if common_top:
            lines.append(
                f"  - 두 문서는 '{', '.join(common_top[:4])}' 등을 공통 축으로 연결되며(유사도 {jacc}%), "
                f"슬롯 {slot_a}는 '{', '.join(only_a_top[:3]) or '전반적 맥락'}', "
                f"슬롯 {slot_b}는 '{', '.join(only_b_top[:3]) or '세부 관점'}'에 무게를 두고 있습니다."
            )
        else:
            lines.append(f"  - 두 문서는 서로 다른 영역({', '.join(only_a_top[:3])} vs {', '.join(only_b_top[:3])})을 다루고 있어 교집합이 적습니다.")
    elif op == "OR":
        lines.append(
            f"  - 두 문서를 통합하면 '{', '.join((common_top + top_terms)[:5])}' 주제를 아우르는 총 {len(res)}개 핵심 개념으로 정리됩니다."
        )
    elif op == "NOT":
        lines.append(
            f"  - 슬롯 {slot_b}와 겹치는 배경을 빼고 나면, 슬롯 {slot_a}만의 핵심 논점은 '{', '.join(only_a_top[:5]) or '특이사항 없음'}'({len(res)}개)입니다."
        )
    else:
        lines.append(
            f"  - 연산({op}) 결과 총 {len(res)}개 어휘가 도출되었으며, 주요 차별 키워드는 '{', '.join(top_terms[:5]) or '없음'}'입니다."
        )

    detail = "\n".join(lines)
    summary = f"슬롯 {slot_a}({len(wa)}어휘) {op} 슬롯 {slot_b}({len(wb)}어휘) → 결과 {len(res)}어휘 (유사도 {jacc}%)"
    if log_to_chat:
        with LOCK:
            st_c = _load_state()
            hist = list(st_c.get("chat_history") or [])
            hist = (hist + [
                {"role": "user", "text": f"🧮 자연어 논리 분석: 슬롯 {slot_a} {op} 슬롯 {slot_b}"},
                {"role": "bot", "text": detail},
            ])[-30:]
            st_c["chat_history"] = hist
            _save_state(st_c)
    return {
        "ok": True,
        "op": op,
        "slot_a": slot_a,
        "slot_b": slot_b,
        "title_a": ta,
        "title_b": tb,
        "count_a": len(wa),
        "count_b": len(wb),
        "count": len(res),
        "jaccard": jacc,
        "terms": top_terms,
        "summary": summary,
        "detail": detail,
    }


def _analyze_filled_slots_nl(query_text: str) -> str:
    with LOCK:
        st = _load_state()
        slots = st.get("slots", {})
    filled = [k for k in ("A", "B", "C", "D", "E") if (slots.get(k, {}).get("text") or "").strip() or (slots.get(k, {}).get("title") or "").strip()]
    if not filled:
        return "아직 슬롯에 담긴 문서가 없습니다. 먼저 검색 결과에서 체크박스(☑)로 문서 1~2개를 담아 주세요."
    if len(filled) == 1:
        k = filled[0]
        s = slots[k]
        txt = s.get("text", "")
        toks = _tokenize_list(txt)
        top_k = _ranked_terms(toks, set(toks), limit=8)
        sents = _pick_key_sentences(txt, top_k, max_sent=3)
        return (
            f"📝 [슬롯 {k}: {s.get('title') or '문서'}] 단독 요약 정리\n"
            f"• 분량: {len(txt)}자 ({len(set(toks))}개 핵심 어휘)\n"
            f"• 주요 키워드: {', '.join(top_k) if top_k else '-'}\n"
            + ("• 핵심 문장 요약:\n  - " + "\n  - ".join(sents) if sents else "• 본문 요약할 문장이 충분하지 않습니다. [🌐 본문 수집] 후 다시 담아 보세요.")
        )
    ql = (query_text or "").lower()
    if any(w in ql for w in ("차이", "다른", "비교 제외", "not")):
        op = "NOT"
    elif any(w in ql for w in ("전체", "통합", "모두", "합치", "or")):
        op = "OR"
    else:
        op = "AND"
    r = evaluate_slot_logic(filled[0], op, filled[1], log_to_chat=False)
    extra = ""
    if len(filled) > 2:
        others = ", ".join(f"슬롯 {x}({slots[x].get('title', '')[:18]})" for x in filled[2:])
        extra = f"\n\n📌 참고: 추가로 {others} 도 채워져 있습니다. (예: '논리 {filled[0]} AND {filled[2]}')"
    return r["detail"] + extra


def save_to_slot(slot_id: str, title: str, url: str, text: str, force: bool = False) -> dict:
    req_sid = (slot_id or "AUTO").strip().upper()
    if req_sid not in ("AUTO", "A", "B", "C", "D", "E"):
        return {"ok": False, "error": "슬롯은 AUTO 또는 A~E만 가능합니다."}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    txt = (text or "").strip()
    if url and len(txt) < 350 and not url.startswith(("slot://", "history://")):
        db_hit = ""
        with core.make_sqlite_conn(DB_PATH) as conn:
            row = conn.execute("SELECT body FROM docs WHERE url=?", (url,)).fetchone()
            if row and row["body"]:
                db_hit = row["body"][:20000]
        if db_hit:
            txt = db_hit
        else:
            # 자연어 분석 품질을 위해 공개 웹 본문을 빠르게 1회 보강 수집(실패 시 요약문 유지)
            try:
                pre = _safe_browsing_precheck(url)
                if pre.get("ok"):
                    _, full_body = _fetch_clean_web_text(url, timeout=5)
                    if len(full_body) > len(txt):
                        txt = full_body[:20000]
            except Exception:
                pass
    with LOCK:
        st = _load_state()
        slots = st["slots"]
        if req_sid == "AUTO":
            sid = ""
            for k in ("A", "B", "C", "D", "E"):
                cur = slots.get(k) or {}
                if not (cur.get("text") or "").strip() and not (cur.get("title") or "").strip():
                    sid = k
                    break
            if not sid:
                return {"ok": False, "error": "슬롯 A~E가 모두 고정되어 있습니다. [✕ 비우기] 후 담아 주세요."}
        else:
            sid = req_sid
            cur = slots.get(sid) or {}
            if not force and ((cur.get("text") or "").strip() or (cur.get("title") or "").strip()):
                return {
                    "ok": False,
                    "need_confirm": True,
                    "slot": sid,
                    "existing_title": cur.get("title") or f"슬롯 {sid}",
                    "error": f"슬롯 {sid}는 [{cur.get('title') or '기존 자료'}]로 고정되어 있습니다. 덮어쓰시겠습니까?",
                }
        slots[sid] = {"title": (title or f"슬롯 {sid}")[:160], "url": url or "", "text": txt[:25000], "updated_at": now}
        _save_state(st)
    return {"ok": True, "slot": sid, "chars": len(txt), "message": f"슬롯 {sid}에 [{title[:30]}] 고정 완료 ({len(txt)}자)"}


def clear_slot(slot_id: str) -> dict:
    sid = (slot_id or "A").upper()
    if sid not in ("A", "B", "C", "D", "E"):
        return {"ok": False, "error": "슬롯은 A~E만 가능합니다."}
    with LOCK:
        st = _load_state()
        st["slots"][sid] = {"title": "", "url": "", "text": "", "updated_at": ""}
        _save_state(st)
    return {"ok": True, "message": f"슬롯 {sid} 비우기 완료"}


def refresh_watch_links() -> dict:
    with LOCK:
        st = _load_state()
        links = list(st.get("watch_links") or [])
    ok_cnt, chg_cnt = 0, 0
    details = []
    for lk in links:
        r = fetch_and_index_url(lk["url"])
        if r.get("ok"):
            ok_cnt += 1
            if r.get("changed"):
                chg_cnt += 1
        details.append({"url": lk["url"], "ok": r.get("ok", False), "changed": r.get("changed", False)})
    pol = core.record_update_event(M1_VERSION, f"감시 웹 링크 {ok_cnt}/{len(links)}건 갱신 (변경 {chg_cnt}건)", [x["url"] for x in links])
    return {"ok": True, "checked": len(links), "success": ok_cnt, "changed": chg_cnt, "policy": pol, "details": details}


def check_url_with_m5(url: str) -> dict:
    """로컬 Safe Browsing 사전검사(해시 프리픽스 포함) + 모듈 5(:8895) 연계 확인."""
    pre = _safe_browsing_precheck(url)
    return {
        "ok": True,
        "url": url,
        "prefix": pre.get("prefix", ""),
        "level": pre.get("level", "안전") if pre.get("ok") else "차단",
        "warnings": pre.get("warnings") or ([pre.get("reason")] if not pre.get("ok") else []),
        "m5_port": core.PORTS["m5"],
    }


def _answer_search_query(q: str) -> str:
    r = search_unified(q)
    if not r.get("ok"):
        return r.get("error", "검색 실패")
    rows = r.get("rows", [])
    if r.get("scope") == "logic_search":
        lines = "\n".join(f"• [{x['source']}] {x['title']} — {x['url']}" for x in rows[:12])
        related = r.get("related_rows", [])
        extra = ""
        if related:
            extra = "\n\n관련 자료(부분 일치 · 정확 일치 아님)\n" + "\n".join(
                f"• [{', '.join(x['matched_terms'])}] {x['title']} — {x['url']}" for x in related[:12])
        return f"🔍 논리검색 결과 {len(rows)}건\n" + (lines or "조건에 맞는 결과 없음") + extra + "\n" + r.get("engine_note", "")
    if rows:
        docs = _enrich_rows_for_qa(rows, max_docs=3)
        if docs:
            ans = _analyze_docs_hybrid(docs, user_question=q, log_to_chat=False)
            return ans["reply"] if ans.get("ok") else ans.get("error", "")
        return f"🔍 「{q}」 최상위 검색 결과 ({len(rows)}건):\n" + "\n".join(f"• [{x['source']}] {x['title']}" for x in rows[:5])
    return f"🔍 「{q}」에 대한 최신 관련 자료를 찾지 못했습니다. 검색어를 조금 바꾸거나 공개 웹 URL을 직접 수집해 주세요."


def run_nl(cmd: str) -> dict:
    raw = (cmd or "").strip()
    if not raw:
        return {"ok": False, "error": "명령을 입력하세요."}
    with LOCK:
        st = _load_state()
        st["chat_history"] = (st.get("chat_history") or [])[-30:] + [{"role": "user", "text": raw}]
        _save_state(st)
    if raw.startswith("수집 "):
        r = collect_public_web_input(raw[3:].strip())
        if r.get("ok"):
            rep = r.get("message") or f"✅ 수집·색인 완료: {r.get('title')} ({r.get('chars')}자)"
        else:
            rep = r.get("error", "실패")
    elif raw.startswith("논리 "):
        expr = raw[3:].strip()
        m = re.fullmatch(r"([A-E])\s+(AND|OR|NOT|EOR|XOR|EAND|NAND|NOR)\s+([A-E])", expr, re.I)
        if m:
            result = evaluate_slot_logic(m.group(1).upper(), m.group(2).upper(), m.group(3).upper())
            rep = result.get("detail") or result.get("error", "연산 실패")
        else:
            try:
                tree = parse_logic_query(expr, required=True)
                if all(re.fullmatch(r"[A-Za-z]", t) for t in _logic_terms(tree)):
                    rep = evaluate_multi_slot_logic(tree)
                else:
                    rep = _answer_search_query(expr)
            except ValueError as exc:
                rep = str(exc)
    elif raw.startswith("검색 ") or (not raw.startswith("@") and _LOGIC_OPS.search(raw)):
        rep = _answer_search_query(raw[3:].strip() if raw.startswith("검색 ") else raw)
    elif "슬롯" in raw and ("현황" in raw or "상태" in raw):
        with LOCK:
            sl = _load_state()["slots"]
        lines = [f"- 슬롯 {k}: {sl[k]['title'] or '비어 있음'} ({len(sl[k]['text'])}자)" for k in ("A", "B", "C", "D", "E")]
        rep = "📦 현재 5슬롯 현황:\n" + "\n".join(lines)
    elif any(kw in raw for kw in ("요약", "정리", "해설", "설명")) and len(raw) <= 20:
        rs = summarize_slots_hybrid(raw, log_to_chat=False)
        rep = rs["reply"] if rs.get("ok") else rs.get("error", "분석 실패")
    elif any(kw in raw for kw in ("공통점", "차이점", "비교")) and len(raw) <= 20:
        rep = _analyze_filled_slots_nl(raw)
    elif "갱신" in raw or "업데이트" in raw:
        r = refresh_watch_links()
        rep = f"🔄 감시 웹 문서 {r['success']}/{r['checked']}건 점검 완료 (변경 {r['changed']}건)"
    elif "사용법" in raw or "도움" in raw:
        rep = "사용 가능 명령: '트럼프 관세가 한국에 미치는 파급력은?'(질문 자동 검색·분석), '공통점 분석', '요약 정리', '논리 A AND B', '논리 (A 또는 B) 그리고 C 제외 D', '검색 중동 그리고 유가 제외 선물', '@슬롯 키워드'"
    else:
        rep = _answer_search_query(raw)
    with LOCK:
        st = _load_state()
        st["chat_history"] = (st.get("chat_history") or [])[-30:] + [{"role": "bot", "text": rep}]
        _save_state(st)
    return {"ok": True, "reply": rep}


HTML_M1 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 1 통합 포털</title>
<style>{core.COMMON_CSS}
.tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}}
.tab{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px}}
.tab.active{{background:#2563eb;color:#fff;border-color:#3b82f6;font-weight:700}}
.slot-card{{background:#0a1326;border:1px solid var(--line);border-radius:8px;padding:8px;margin-bottom:6px}}
.chip{{display:inline-block;background:#162442;border:1px solid #2b447a;border-radius:999px;padding:2px 8px;margin:2px;font-size:11.5px}}
.res-item{{padding:8px;border:1px solid var(--line);border-radius:8px;margin-bottom:8px;background:#0a1326}}
.res-url{{display:block;font-size:11.5px;color:#60a5fa;text-decoration:none;word-break:break-all;margin:3px 0 4px 0}}
.res-url:hover{{text-decoration:underline;color:#93c5fd}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🔍 뉴 쿠글 · 모듈 1 통합 포털 (v{M1_VERSION})</strong>
<span id="pol-badge" class="badge">주간/월간 점검: -</span>
<span id="browser-badge" class="badge" title="현재 접속한 웹 브라우저와 기기 내 자동 번역 지원 여부를 표시합니다.">🌐 브라우저 확인 중...</span></div>
<div class="row"><button type="button" onclick="openAiModal()" title="0원 로컬 TextRank · PC 내장 Ollama · 선택형 Gemini API 요약 엔진 설정">🧠 요약 엔진</button>
<button type="button" onclick="openTranslateGuide()" title="현재 브라우저에 맞는 한국어 번역 방법과 조언을 봅니다.">🌐 번역 안내</button>
<button type="button" onclick="refreshWatch()" title="등록된 감시 웹 링크를 일괄 수집·색인합니다.">🔄 감시 링크 일괄 갱신</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false" title="F1 도우미">📘 도우미</button>
<label class="badge" title="풍선도움말 켜기/끄기"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>

<div class="panel">
<div class="row" style="margin-bottom:8px">
<input id="q-inp" list="omnibox-suggest" type="text" style="flex:1" placeholder="검색어 · 중동 그리고 유가 제외 선물 · @슬롯" onkeydown="if(event.key==='Enter')doSearch()" title="논리검색 최대 4개: 그리고(AND), 또는(OR), 제외(NOT), 괄호. 예: (중동 또는 유럽) 그리고 유가 제외 선물. 기존 @슬롯/@히스토리/@감시 지원">
<datalist id="omnibox-suggest"><option value="@슬롯 "><option value="@히스토리 "><option value="@감시 "></datalist>
<button type="button" class="primary" onclick="doSearch()">🔍 쿠글 결과 보기</button>
<select id="default-site-select" onchange="onSiteChange()" title="기본 외부 검색 사이트 선택 (변경 시 쿠글 결과창에 바로 반영)"><option value="google">구글 (Google/통합)</option><option value="yahoo">야후 (Yahoo 크롤링)</option><option value="edge">엣지 (Bing 크롤링)</option></select>
<button type="button" onclick="openExternalSite()" title="새 창으로 나가지 않고 선택한 사이트 결과를 크롤링해 쿠글 검색창에 바로 뿌립니다.">🌐 선택 사이트 검색</button>
</div>
<div class="row">
<input id="u-inp" type="text" style="flex:1" placeholder="수집할 공개 웹 URL (https://...) 또는 한글 키워드 직접 입력 (예: 이재명, 트럼프 관세)" onkeydown="if(event.key==='Enter')doFetch()" title="한글 도메인·경로 URL은 물론, 한글 검색어를 입력해도 관련 공개 웹 문서를 다이렉트로 찾아 자동 수집·색인합니다.">
<button type="button" class="green" onclick="doFetch()">🌐 웹 문서 수집·색인</button>
<label class="badge" title="검색 시 최상위 최신 결과를 바탕으로 대화창에 설명·요약·정리를 자동 작성합니다."><input id="auto-explain-cb" type="checkbox" checked> 검색 시 대화창 자동 설명</label>
<div class="row" style="font-size:11.5px"><button type="button" style="padding:2px 7px;font-size:11px" onclick="quickScope('@슬롯 ')">@슬롯</button><button type="button" style="padding:2px 7px;font-size:11px" onclick="quickScope('@히스토리 ')">@히스토리</button><button type="button" style="padding:2px 7px;font-size:11px" onclick="quickScope('@감시 ')">@감시</button><span id="recent-box" class="row" style="font-size:11.5px"></span></div>
</div>
</div>

<div class="grid-2">
<div>
<div class="panel">
<div class="row" style="justify-content:space-between"><strong>📄 통합 결과 창</strong><span id="res-meta" class="badge">대기 중</span></div>
<div class="tabs">
<button type="button" id="tab-btn-1" class="tab" onclick="swResTab(1)">🌐 기본 사이트 검색</button>
<button type="button" id="tab-btn-2" class="tab active" onclick="swResTab(2)">📋 검색 결과 (12건 · P1~)</button>
</div>
<div id="res-tab-1" hidden>
<div class="row" style="margin-bottom:8px">
<input id="cse-url" type="text" style="flex:1" placeholder="선택: 사용자 지정 검색 엔진 URL">
<button type="button" onclick="saveSiteCfg()">기본 사이트 저장</button>
</div>
<div class="row">
<button type="button" class="primary" onclick="openExternalSite()">🌐 선택한 기본 사이트 결과 쿠글에 뿌리기</button>
<button type="button" class="green" onclick="doSearch()">🔍 쿠글 통합검색(탭 2) 실행</button>
</div>
<div class="badge" style="margin-top:8px;display:block">크로니엄 Omnibox 팁: 검색창에 <b>@슬롯 키워드</b>, <b>@히스토리 키워드</b>, <b>@감시 키워드</b>를 입력해 범위를 즉시 좁힐 수 있습니다.</div>
</div>
<div id="res-tab-2">
<div class="row" style="margin-bottom:8px;justify-content:space-between">
<div class="row"><span id="auto-slot-badge" class="badge" title="체크박스(☑) 또는 [📥 슬롯 담기]를 누르면 비어 있는 슬롯(A→B→C→D→E)에 자동으로 순서대로 고정됩니다.">📥 자동 슬롯: A 대기</span>
<button type="button" id="btn-tr-all" style="padding:4px 9px;font-size:12px" onclick="translateAllVisible()" title="외부 서버 전송 없이 브라우저 내장 기기 번역으로 현재 페이지 외국어 결과를 한글로 변환합니다.">🇰🇷 현재 목록 한글 번역</button>
<button type="button" style="padding:4px 9px;font-size:12px" onclick="quickLogicAB()" title="슬롯 A와 B에 담긴 문서를 바로 논리연산합니다.">🧮 A·B 논리연산</button>
<button type="button" class="primary" style="padding:4px 9px;font-size:12px" onclick="runHybridSummary()" title="슬롯에 담긴 문서들을 바탕으로 핵심 배경·분야별 내용·공통점·종합 설명을 대화창에 정리합니다.">📝 종합 요약·설명</button></div>
<div id="pager" class="row"></div>
</div>
<div id="res-box" style="max-height:380px;overflow:auto"></div>
</div>
</div>

<div class="panel"><strong>🧮 5슬롯(A~E) 관리 & 자연어 논리연산</strong>
<div id="slots-box" style="margin:8px 0"></div>
<div class="row" style="margin:8px 0">
<select id="sa"><option>A</option><option>B</option><option>C</option><option>D</option><option>E</option></select>
<select id="sop"><option>AND</option><option>OR</option><option>NOT</option><option>EOR</option><option>EAND</option><option>NAND</option><option>NOR</option></select>
<select id="sb"><option>B</option><option>A</option><option>C</option><option>D</option><option>E</option></select>
<button type="button" class="primary" onclick="doLogic()">연산 실행</button>
<button type="button" class="green" onclick="runHybridSummary()">📝 종합 요약·설명</button>
<button type="button" onclick="openLogicModal()">🪟 상세 결과 창</button>
</div>
<div id="logic-out" class="badge" style="display:block;white-space:pre-wrap;line-height:1.5">연산 대기 중</div>
<div id="logic-chips" style="margin-top:6px"></div>
</div>
</div>

<div>
<div class="panel">
<div class="row" style="justify-content:space-between"><strong>💬 대화형 자연어 실행 창</strong>
<div class="row"><button type="button" onclick="openChatModal()">🪟 큰 창으로 보기</button><button type="button" onclick="clearChat()">비우기</button></div></div>
<div id="chat-feed" class="chat-feed" style="height:360px;margin:8px 0"></div>
<div class="row"><input id="nl-inp" type="text" style="flex:1" placeholder="질문 입력 시 자동 검색·분석! 예: 트럼프 관세가 한국에 미치는 파급력은?, 요약 정리" onkeydown="if(event.key==='Enter')sendNl()">
<button type="button" class="primary" onclick="sendNl()">실행</button></div>
</div>
<div class="panel"><strong>🔗 감시 웹 링크 (주간/월간 자동 점검)</strong>
<div id="watch-box" style="margin-top:8px;max-height:170px;overflow:auto;font-size:12.5px"></div></div>
</div>
</div></div>

<div id="logic-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🧮 5슬롯 논리연산 상세 해설</strong><button type="button" onclick="document.getElementById('logic-modal').hidden=true">닫기</button></div>
<pre id="logic-modal-body" style="white-space:pre-wrap;font-family:inherit;line-height:1.55;margin:0"></pre>
<div id="logic-modal-chips" style="margin-top:10px"></div>
</div></div>

<div id="chat-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win" style="width:min(820px,95vw)">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>💬 대화형 자연어 실행 창 (큰 창)</strong><button type="button" onclick="document.getElementById('chat-modal').hidden=true">닫기</button></div>
<div id="chat-feed-big" class="chat-feed" style="height:60vh"></div>
</div></div>

<div id="tr-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🌐 브라우저 감지 및 한국어 번역 조언</strong><button type="button" onclick="document.getElementById('tr-modal').hidden=true">닫기</button></div>
<div id="tr-guide-body" style="line-height:1.65;font-size:13px"></div>
</div></div>


<div id="ai-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🧠 모듈 1 요약·설명 엔진 설정</strong><button type="button" onclick="document.getElementById('ai-modal').hidden=true">닫기</button></div>
<div class="slot-card" style="font-size:12.5px;line-height:1.55">
  <div><b>현재 로컬 AI(Ollama) 상태:</b> <span id="ai-ol-status">확인 중...</span></div>
  <div style="margin-top:4px"><b>저장된 Gemini 키:</b> <span id="ai-gm-status">-</span></div>
</div>
<div style="margin-top:10px;font-size:12.5px">
  <label style="display:block;margin-bottom:6px"><b>동작 방식 선택</b>
    <select id="ai-mode-sel" style="width:100%;margin-top:4px">
      <option value="auto">자동 (로컬 Ollama → 0원 로컬 TextRank)</option>
      <option value="local_only">0원 로컬 요약만 사용 (TextRank + 분야별 정리 · 외부 전송 0)</option>
      <option value="ollama">내 PC 무료 로컬 AI (Ollama) 우선 사용</option>
      <option value="gemini">선택형 Gemini API (수동 요약마다 전송·과금 승인 필요)</option>
    </select>
  </label>
  <label style="display:block;margin-bottom:6px"><b>Ollama 모델명 (선택)</b>
    <input id="ai-ol-model" type="text" style="width:100%;margin-top:4px" placeholder="예: gemma3:4b, qwen2.5:7b, llama3.2">
  </label>
  <label style="display:block;margin-bottom:6px"><b>Gemini 모델명 (선택 · 가장 저렴한 경량 모델 권장)</b>
    <input id="ai-gm-model" type="text" style="width:100%;margin-top:4px" placeholder="예: gemini-3.5-flash-lite">
  </label>
  <label style="display:block;margin-bottom:8px"><b>Gemini API 키 (선택 · 미입력 시 0원 로컬 요약으로 동작)</b>
    <input id="ai-gm-key" type="password" style="width:100%;margin-top:4px" placeholder="새로 입력할 때만 적으세요 (ENC1 암호화 저장)">
  </label>
</div>
<div class="row" style="justify-content:flex-end;gap:8px;margin-top:8px">
  <button type="button" onclick="clearGeminiKey()">저장된 키 삭제</button>
  <button type="button" class="primary" onclick="saveAiCfg()">설정 저장</button>
</div>
</div></div>

<script>{core.COMMON_TIP_AND_HELP_JS}
let STATE={{slots:{{}},last_results:[],last_related_results:[],recent_queries:[],watch_links:[],chat_history:[]}};
let CUR_PAGE=1;
const PAGE_SIZE=12;
let LAST_LOGIC=null;
let SEARCH_SEQ=0;
let LAST_ENGINE_NOTE='';

function swResTab(n){{
  document.getElementById('res-tab-1').hidden=(n!==1);
  document.getElementById('res-tab-2').hidden=(n!==2);
  document.getElementById('tab-btn-1').classList.toggle('active',n===1);
  document.getElementById('tab-btn-2').classList.toggle('active',n===2);
}}

async function load(){{
  const d=await apiJson('/api/m1/state');
  STATE=d;
  LAST_ENGINE_NOTE=d.last_engine_note||'';
  document.getElementById('pol-badge').textContent=`주간 D-${{d.policy.weekly_remaining_days}} · 월간 D-${{d.policy.monthly_remaining_days}}`;
  document.getElementById('default-site-select').value=d.default_site||'google';
  document.getElementById('cse-url').value=d.cse_url||'';
  document.getElementById('recent-box').innerHTML=(d.recent_queries||[]).slice(0,5).map(q=>`<button type="button" style="padding:2px 7px;font-size:11px" onclick="quickSearch('${{esc(q)}}')">${{esc(q)}}</button>`).join('');
  const dl=document.getElementById('omnibox-suggest');if(dl){{const base=['@슬롯 ','@히스토리 ','@감시 '];const rec=(d.recent_queries||[]).slice(0,8);dl.innerHTML=[...base,...rec].map(x=>`<option value="${{esc(x)}}">`).join('');}}
  renderSlots();
  renderResults();
  renderWatch();
  const chatHtml=(d.chat_history||[]).map(m=>`<div class="msg ${{m.role==='user'?'user':'bot'}}">${{esc(m.text)}}</div>`).join('');
  const cf=document.getElementById('chat-feed');
  const cfb=document.getElementById('chat-feed-big');
  if(cf){{cf.innerHTML=chatHtml;cf.scrollTop=cf.scrollHeight;}}
  if(cfb){{cfb.innerHTML=chatHtml;cfb.scrollTop=cfb.scrollHeight;}}
}}

function nextEmptySlot(){{
  const sl=STATE.slots||{{}};
  for(const k of ['A','B','C','D','E']){{
    const s=sl[k]||{{}};
    if(!(s.text||'').trim()&&!(s.title||'').trim())return k;
  }}
  return '';
}}
function renderSlots(){{
  const sl=STATE.slots||{{}};
  const nxt=nextEmptySlot();
  const ab=document.getElementById('auto-slot-badge');
  if(ab){{
    ab.textContent=nxt?`📥 자동 슬롯: 다음 ${{nxt}}`:'📥 자동 슬롯: 모두 고정됨';
    ab.style.color=nxt?'#60a5fa':'#fbbf24';
  }}
  document.getElementById('slots-box').innerHTML=['A','B','C','D','E'].map(k=>{{
    const s=sl[k]||{{}};
    const has=Boolean((s.text||'').trim()||(s.title||'').trim());
    const lockBadge=has?'<span class="badge" style="color:#4ade80">🔒 고정</span>':'<span class="badge">대기</span>';
    return `<div class="slot-card"><div class="row" style="justify-content:space-between"><span><b>슬롯 ${{k}}</b> ${{lockBadge}} · ${{esc(s.title||'비어 있음')}} <span class="badge">${{(s.text||'').length}}자</span></span>${{has?`<button type="button" style="padding:2px 8px;font-size:11.5px" onclick="clrSlot('${{k}}')">✕ 비우기</button>`:''}}</div></div>`;
  }}).join('');
}}

function fmtUrl(u){{
  try{{return decodeURIComponent(String(u||''));}}catch(e){{return String(u||'');}}
}}
function findSlotForResult(r){{
  if(!r)return '';
  const sl=STATE.slots||{{}};
  const ru=String(r.url||'').trim();
  const rt=String(r.title||'').trim();
  for(const k of ['A','B','C','D','E']){{
    const s=sl[k]||{{}};
    const su=String(s.url||'').trim();
    const st=String(s.title||'').trim();
    if(!st&&!(s.text||'').trim())continue;
    if(ru&&su&&ru===su)return k;
    if(!ru&&rt&&st&&rt===st)return k;
  }}
  return '';
}}
function renderResults(){{
  const rows=STATE.last_results||[];
  const totalPages=Math.max(1,Math.ceil(rows.length/PAGE_SIZE));
  if(CUR_PAGE>totalPages)CUR_PAGE=totalPages;
  const start=(CUR_PAGE-1)*PAGE_SIZE;
  const slice=rows.slice(start,start+PAGE_SIZE);
  document.getElementById('res-meta').textContent=`${{rows.length}}건 (P${{CUR_PAGE}}/${{totalPages}})`+(LAST_ENGINE_NOTE?` · ${{LAST_ENGINE_NOTE}}`:'');
  const related=STATE.last_related_results||[];
  const strict=STATE.last_search_scope==='logic_search';
  const meta=document.getElementById('res-meta');
  if(strict){{
    meta.textContent='정확 일치 '+rows.length+'건 (P'+CUR_PAGE+'/'+totalPages+')';
    meta.title=LAST_ENGINE_NOTE||'';
  }}else{{meta.title='';}}
  if(related.length)meta.textContent+=' · 관련 자료 '+related.length+'건 (별도)';
  let pg='';
  if(rows.length>0){{
    for(let i=1;i<=totalPages;i++){{
      pg+=`<button type="button" class="${{i===CUR_PAGE?'primary':''}}" style="padding:3px 8px;font-size:11.5px" onclick="CUR_PAGE=${{i}};renderResults()">P${{i}}</button>`;
    }}
  }}
  document.getElementById('pager').innerHTML=pg;
  document.getElementById('res-box').innerHTML=slice.map((r,idx)=>{{
    const gi=start+idx;
    const rawUrl=String(r.url||'').trim();
    const isWeb=rawUrl.startsWith('http://')||rawUrl.startsWith('https://');
    const prettyUrl=fmtUrl(rawUrl);
    const shortUrl=prettyUrl.length>88?(prettyUrl.slice(0,62)+'...'+prettyUrl.slice(-20)):prettyUrl;
    const urlHtml=isWeb
      ? `<a class="res-url" href="${{esc(rawUrl)}}" target="_blank" rel="noopener noreferrer" title="${{esc(prettyUrl)}}">🔗 ${{esc(shortUrl)}}</a>`
      : (rawUrl?`<div style="font-size:11.5px;color:var(--muted);margin:3px 0">${{esc(rawUrl)}}</div>`:'');
    const openBtn=isWeb?`<button type="button" style="padding:4px 8px;font-size:12px" onclick="openResUrl(${{gi}})">🔗 링크 열기</button>`:'';
    const showTit=r._tr_on&&r._tr_title?r._tr_title:r.title;
    const showSnip=r._tr_on&&r._tr_snippet?r._tr_snippet:r.snippet;
    const assignedSlot=findSlotForResult(r);
    const slotTag=assignedSlot?`<span class="badge" style="color:#4ade80;border-color:#22c55e;margin-right:4px">슬롯 ${{assignedSlot}}</span>`:'';
    const trBadge=r._tr_on?'<span class="badge" style="color:#4ade80;margin-left:4px">🇰🇷 번역됨</span>':'';
    const trBtnLabel=r._tr_on?'🌐 원문 보기':'🇰🇷 한글 번역';
    return `<div class="res-item">
      <div class="row" style="justify-content:space-between"><label class="row" style="cursor:pointer;gap:6px;flex:1;min-width:0"><input type="checkbox" style="width:16px;height:16px;cursor:pointer;accent-color:#3b82f6;flex-shrink:0" ${{assignedSlot?'checked':''}} onchange="toggleResultSlot(${{gi}},this)" title="체크하면 빈 슬롯(A→B→C→D→E)에 순서대로 고정되고, 해제하면 비워집니다.">${{slotTag}}<b>${{gi+1}}. [${{esc(r.source||'FTS5')}}] ${{esc(showTit)}}${{trBadge}}</b></label><span class="badge">${{esc(r.fetched_at||'-')}}</span></div>
      ${{urlHtml}}
      <div style="font-size:12px;color:var(--muted);margin:4px 0">${{esc(showSnip)}}</div>
      <div class="row" style="margin-top:6px">
        ${{openBtn}}
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="translateResult(${{gi}})">${{trBtnLabel}}</button>
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="putSlot(${{gi}})">📥 슬롯 담기</button>
        <select style="padding:3px 5px;font-size:11.5px" title="원하는 슬롯(A~E)에 바로 고정" onchange="if(this.value){{putSlot(${{gi}},this.value);this.value='';}}"><option value="">지정▾</option><option value="A">A</option><option value="B">B</option><option value="C">C</option><option value="D">D</option><option value="E">E</option></select>
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="fetchFromRes(${{gi}})">🌐 본문 수집</button>
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="checkM5(${{gi}})">🛡️ 모듈 5 검사</button>
      </div>
    </div>`;
  }}).join('')||(strict?'<div class="badge">정확 일치 0건. 관련 자료는 전체 논리조건을 만족한 결과가 아닙니다.</div>':'<div class="badge">검색 결과가 없습니다. 검색어를 입력하거나 웹 문서를 수집해 주세요.</div>');
  if(!rows.length&&related.length){{
    const box=document.getElementById('res-box');
    const heading=document.createElement('div');
    heading.style.cssText='margin:10px 0 6px;color:#fbbf24;font-weight:bold';
    heading.textContent='관련 자료 · 부분 일치 (정확 일치와 별도)';
    box.appendChild(heading);
    for(const r of related){{
      const panel=document.createElement('div');
      panel.className='res-item';
      const title=document.createElement('b');
      title.textContent='['+(r.source||'관련')+'] '+(r.title||'');
      panel.appendChild(title);
      const hits=r.matched_terms||[];
      const evidence=document.createElement('div');
      evidence.className='badge';
      evidence.style.cssText='display:block;margin:4px 0;color:#fbbf24';
      evidence.textContent='확인된 포함어 '+hits.length+'/'+(Number(r.match_total)||0)+': '+hits.join(', ');
      panel.appendChild(evidence);
      const u=String(r.url||'');
      if(u.startsWith('https://')||u.startsWith('http://')){{
        const a=document.createElement('a');
        a.className='res-url';a.href=u;a.target='_blank';a.rel='noopener noreferrer';a.textContent=u;
        panel.appendChild(a);
      }}
      const snippet=document.createElement('div');
      snippet.style.cssText='font-size:12px;color:var(--muted)';
      snippet.textContent=r.snippet||'';
      panel.appendChild(snippet);
      if(u.startsWith('https://')||u.startsWith('http://')){{
        const btn=document.createElement('button');
        btn.type='button';btn.textContent='🌐 본문 수집';
        btn.style.marginTop='5px';btn.addEventListener('click',()=>fetchDirect(u));
        panel.appendChild(btn);
      }}
      box.appendChild(panel);
    }}
  }}
  if(strict&&LAST_ENGINE_NOTE){{
    const detail=document.createElement('details');
    detail.style.cssText='margin:8px 0;font-size:12px;color:var(--muted)';
    const label=document.createElement('summary');
    label.textContent='검색원 상세 및 논리식';
    const body=document.createElement('div');
    body.textContent=LAST_ENGINE_NOTE;
    detail.appendChild(label);detail.appendChild(body);
    document.getElementById('res-box').appendChild(detail);
  }}
}}

function renderWatch(){{
  document.getElementById('watch-box').innerHTML=(STATE.watch_links||[]).map(w=>`<div style="padding:5px 0;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:8px;align-items:center"><div><div><b>[${{esc(w.category||'일반')}}]</b> ${{esc(w.title)}}</div><a class="res-url" style="margin:2px 0 0 0" href="${{esc(w.url)}}" target="_blank" rel="noopener noreferrer">${{esc(w.url)}}</a></div><button type="button" style="padding:2px 8px;font-size:11.5px;flex-shrink:0" onclick="fetchDirect('${{esc(w.url)}}')">수집</button></div>`).join('');
}}
function openResUrl(gi){{
  const r=(STATE.last_results||[])[gi];
  const u=String((r&&r.url)||'').trim();
  if(!u||!(u.startsWith('http://')||u.startsWith('https://'))){{toast('열 수 있는 웹 링크가 없습니다.');return;}}
  window.open(u,'_blank','noopener,noreferrer');
}}

function quickSearch(q){{document.getElementById('q-inp').value=q;doSearch();}}
function quickScope(prefix){{const el=document.getElementById('q-inp');el.value=prefix;el.focus();doSearch();}}
async function saveSiteCfg(){{await apiJson('/api/m1/default_site',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{default_site:document.getElementById('default-site-select').value,cse_url:document.getElementById('cse-url').value}})}});toast('기본 검색 사이트 저장됨');}}
async function onSiteChange(){{
  await saveSiteCfg();
  if(document.getElementById('q-inp').value.trim()){{
    openExternalSite();
  }}
}}
async function _runSearchReq(q, site, siteOnly){{
  const seq=++SEARCH_SEQ;
  CUR_PAGE=1;
  swResTab(2);
  LAST_ENGINE_NOTE='';
  STATE.last_results=[];
  STATE.last_related_results=[];
  STATE.last_search_scope='';
  document.getElementById('pager').innerHTML='';
  const qLabel=String(q||'').trim();
  document.getElementById('res-meta').textContent=qLabel?`🔍 "${{qLabel}}" 검색 중...`:'목록 불러오는 중...';
  document.getElementById('res-box').innerHTML=qLabel
    ? `<div class="badge" style="padding:10px">🔍 <b>${{esc(qLabel)}}</b> 최신 결과를 가져오는 중입니다...</div>`
    : '<div class="badge" style="padding:10px">로컬 색인 문서를 불러오는 중...</div>';
  try{{
    const d=await apiJson('/api/m1/search',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{query:q,site,site_only:siteOnly}})}});
    if(seq!==SEARCH_SEQ)return;
    STATE.last_results=d.rows||[];
    STATE.last_related_results=d.related_rows||[];
    STATE.last_search_scope=d.scope||'';
    LAST_ENGINE_NOTE=d.engine_note||'';
    renderResults();
    if(STATE.last_results.length===0&&d.scope!=='logic_search'){{
      document.getElementById('res-box').innerHTML=`<div class="badge" style="padding:10px">🔍 <b>${{esc(qLabel||'검색어')}}</b>에 대한 결과가 없습니다.${{LAST_ENGINE_NOTE?` (${{esc(LAST_ENGINE_NOTE)}})`:''}}</div>`;
    }}
    await load();
    if(d.engine_note&&(siteOnly||STATE.last_results.length===0))toast(d.engine_note);
    const autoEx=document.getElementById('auto-explain-cb');
    if(autoEx&&autoEx.checked&&qLabel&&!qLabel.startsWith('@')&&d.scope!=='logic_search'&&STATE.last_results.length>0){{
      _autoExplainTop(qLabel, seq);
    }}
  }}catch(e){{
    if(seq!==SEARCH_SEQ)return;
    document.getElementById('res-meta').textContent='검색 오류';
    document.getElementById('res-box').innerHTML=`<div class="badge" style="padding:10px;color:#fca5a5">검색 오류: ${{esc(e.message)}}</div>`;
    toast('검색 오류: '+e.message);
  }}
}}

async function _autoExplainTop(qLabel, seq){{
  try{{
    const feed=document.getElementById('chat-feed');
    if(feed){{
      const tmp=document.createElement('div');
      tmp.className='msg bot';
      tmp.textContent=`✍️ "${{qLabel}}" 최상위 최신 자료를 분석해 설명·요약 정리 중입니다...`;
      feed.appendChild(tmp);
      feed.scrollTop=feed.scrollHeight;
    }}
    await apiJson('/api/m1/explain_top',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{query:qLabel}})}});
    if(seq===SEARCH_SEQ)await load();
  }}catch(e){{}}
}}

async function openExternalSite(){{
  const q=document.getElementById('q-inp').value.trim();
  if(!q){{toast('먼저 위 검색창에 검색어를 입력해 주세요.');document.getElementById('q-inp').focus();return;}}
  const site=document.getElementById('default-site-select').value;
  toast(`[${{site.toUpperCase()}}] 웹 검색 결과를 새로 가져오는 중...`);
  return _runSearchReq(q, site, true);
}}

async function doSearch(){{
  const q=document.getElementById('q-inp').value;
  const site=document.getElementById('default-site-select').value;
  return _runSearchReq(q, site, false);
}}

async function doFetch(){{return fetchDirect(document.getElementById('u-inp').value);}}
async function fetchFromRes(gi){{const r=(STATE.last_results||[])[gi];if(!r||!r.url||r.url.startsWith('slot://')||r.url.startsWith('history://'))return toast('수집 가능한 웹 URL이 아닙니다.');return fetchDirect(r.url);}}
async function fetchDirect(url){{
  const target=String(url||'').trim();
  if(!target){{toast('수집할 공개 웹 URL 또는 한글 검색어를 입력해 주세요.');document.getElementById('u-inp').focus();return;}}
  toast('한글/URL 검사 및 공개 웹 문서 수집 중...');
  try{{
    const d=await apiJson('/api/m1/fetch',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{url:target}})}});
    if(d.mode==='keyword_direct'){{
      toast(d.message||'다이렉트 수집 완료');
      if(d.rows){{
        STATE.last_results=d.rows;
        STATE.last_related_results=[];
        STATE.last_search_scope='keyword_direct';
        LAST_ENGINE_NOTE=d.engine_note||'';
        CUR_PAGE=1;
        swResTab(2);
        renderResults();
      }}
      await load();
    }}else{{
      toast('수집 완료: '+d.title+' ('+d.chars+'자)');
      doSearch();
    }}
  }}catch(e){{toast(e.message);}}
}}

async function toggleResultSlot(gi, cb){{
  const r=(STATE.last_results||[])[gi];if(!r)return;
  if(cb&&cb.checked){{
    const ok=await putSlot(gi, 'AUTO', false);
    if(!ok)cb.checked=false;
  }}else{{
    const sid=findSlotForResult(r);
    if(sid)await clrSlot(sid);
    else renderResults();
  }}
}}
async function quickLogicAB(){{
  const sl=STATE.slots||{{}};
  if(!((sl.A&&(sl.A.text||sl.A.title))&&(sl.B&&(sl.B.text||sl.B.title)))){{
    toast('먼저 문서 2개를 체크하거나 슬롯 A·B에 담아 주세요.');return;
  }}
  document.getElementById('sa').value='A';
  document.getElementById('sb').value='B';
  await doLogic();
  const el=document.getElementById('logic-out');
  if(el)el.scrollIntoView({{behavior:'smooth',block:'center'}});
}}
async function putSlot(gi, explicitSid, forceOverwrite){{
  const r=(STATE.last_results||[])[gi];if(!r)return false;
  const sid=explicitSid||'AUTO';
  try{{
    const d=await apiJson('/api/m1/slot',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{slot:sid,title:r.title,url:r.url,text:r.snippet,force:Boolean(forceOverwrite)}})}});
    toast(d.message);
    await load();
    const sl=STATE.slots||{{}};
    if((sl.A&&(sl.A.text||sl.A.title))&&(sl.B&&(sl.B.text||sl.B.title))&&d.slot==='B'){{
      toast('슬롯 A·B 고정 완료! 아래 5슬롯 논리연산 또는 [🧮 A·B 논리연산]으로 바로 실행하세요.');
    }}
    return true;
  }}catch(e){{
    if(sid!=='AUTO'&&e.message&&e.message.includes('덮어쓰시겠습니까')){{
      if(confirm(e.message)){{return await putSlot(gi, sid, true);}}
      return false;
    }}
    toast(e.message);
    return false;
  }}
}}
async function clrSlot(sid){{const d=await apiJson('/api/m1/slot_clear',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{slot:sid}})}});toast(d.message);load();}}

async function checkM5(gi){{
  const r=(STATE.last_results||[])[gi];if(!r)return;
  const d=await apiJson('/api/m1/check_m5',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{url:r.url||''}})}});
  toast(`사전검사 [${{d.level}}]`+(d.warnings&&d.warnings.length?': '+d.warnings.join(', '):' · 안전'));
}}


async function runHybridSummary(){{
  toast('슬롯 문서 요약·설명 보고서를 생성하는 중...');
  try{{
    const cfg=await apiJson('/api/m1/ai_status');
    const approved=cfg.ai_mode==='gemini' && cfg.has_gemini_key && confirm('선택 문서와 질문을 Google Gemini에 전송합니다. 과금 가능성이 있습니다. 이번 1회 호출을 승인하시겠습니까?');
    const d=await apiJson('/api/m1/summarize',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{gemini_approved:approved,question:(document.getElementById('q-inp')?document.getElementById('q-inp').value.trim():'')}})}});
    document.getElementById('logic-out').textContent=d.reply||'';
    await load();
    toast(`요약 완료 (${{d.engine||'로컬'}}) · 오른쪽 대화창에 기록됨`);
  }}catch(e){{toast(e.message);}}
}}
async function openAiModal(){{
  try{{
    const d=await apiJson('/api/m1/ai_status');
    document.getElementById('ai-mode-sel').value=d.ai_mode||'local_only';
    document.getElementById('ai-ol-model').value=d.ollama_model||'gemma3:4b';
    document.getElementById('ai-gm-model').value=d.gemini_model||'gemini-3.5-flash-lite';
    document.getElementById('ai-gm-key').value='';
    document.getElementById('ai-ol-status').innerHTML=d.ollama_running
      ? `<span style="color:#4ade80">🟢 실행 중</span> (${{(d.ollama_models||[]).slice(0,4).join(', ')||'모델 확인됨'}})`
      : '<span style="color:#fbbf24">⚪ 미실행</span> (미설치 시 자동으로 0원 로컬 TextRank 요약 사용)';
    document.getElementById('ai-gm-status').innerHTML=d.has_gemini_key
      ? '<span style="color:#4ade80">🔒 암호화 금고에 저장됨</span>'
      : '<span style="color:var(--muted)">미등록 (0원 모드)</span>';
    document.getElementById('ai-modal').hidden=false;
  }}catch(e){{toast(e.message);}}
}}
async function saveAiCfg(){{
  try{{
    const payload={{
      ai_mode:document.getElementById('ai-mode-sel').value,
      ollama_model:document.getElementById('ai-ol-model').value.trim(),
      gemini_model:document.getElementById('ai-gm-model').value.trim(),
      gemini_api_key:document.getElementById('ai-gm-key').value.trim(),
    }};
    const d=await apiJson('/api/m1/ai_config',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(payload)}});
    toast(d.message||'요약 엔진 설정 저장됨');
    document.getElementById('ai-modal').hidden=true;
  }}catch(e){{toast(e.message);}}
}}
async function clearGeminiKey(){{
  try{{
    const d=await apiJson('/api/m1/ai_config',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{clear_key:true}})}});
    toast(d.message||'저장된 API 키 삭제됨');
    openAiModal();
  }}catch(e){{toast(e.message);}}
}}

async function doLogic(){{
  try{{
    const d=await apiJson('/api/m1/logic',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{a:document.getElementById('sa').value,op:document.getElementById('sop').value,b:document.getElementById('sb').value}})}});
    LAST_LOGIC=d;
    document.getElementById('logic-out').textContent=d.detail;
    document.getElementById('logic-chips').innerHTML=(d.terms||[]).map(t=>`<span class="chip">${{esc(t)}}</span>`).join('');
    await load();
    toast('연산 결과가 왼쪽 결과창과 오른쪽 자연어 대화창에 모두 표시되었습니다.');
  }}catch(e){{toast(e.message);}}
}}
function openLogicModal(){{
  if(!LAST_LOGIC)return toast('먼저 논리연산을 실행하세요.');
  document.getElementById('logic-modal-body').textContent=LAST_LOGIC.detail;
  document.getElementById('logic-modal-chips').innerHTML=(LAST_LOGIC.terms||[]).map(t=>`<span class="chip">${{esc(t)}}</span>`).join('');
  document.getElementById('logic-modal').hidden=false;
}}

async function refreshWatch(){{toast('감시 웹 링크 일괄 갱신 중...');try{{const d=await apiJson('/api/m1/refresh_watch',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(`갱신 ${{d.success}}/${{d.checked}}건 (변경 ${{d.changed}}건)`);load();}}catch(e){{toast(e.message);}}}}
async function sendNl(){{const v=document.getElementById('nl-inp').value.trim();if(!v)return;document.getElementById('nl-inp').value='';await apiJson('/api/m1/nl',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{cmd:v}})}});load();}}
async function clearChat(){{await apiJson('/api/m1/chat_clear',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});load();}}
function openChatModal(){{document.getElementById('chat-modal').hidden=false;}}
let BROWSER_INFO={{name:'알 수 없음',version:'',hasOnDevice:false,advice:''}};
async function detectBrowserInfo(){{
  const ua=navigator.userAgent||'';
  let name='일반 웹 브라우저', ver='', advice='';
  let isBrave=false;
  try{{if(navigator.brave&&typeof navigator.brave.isBrave==='function')isBrave=await navigator.brave.isBrave();}}catch(e){{}}
  if(/Whale\\/([\\d.]+)/i.test(ua)){{
    name='네이버 웨일 (Naver Whale)'; ver=RegExp.$1;
    advice='화면 빈 곳을 마우스 오른쪽 클릭 후 <b>[번역하기]</b>를 누르거나, 주소창 오른쪽의 <b>파파고 번역 아이콘</b>을 클릭하면 페이지 전체가 한글로 번역됩니다.';
  }}else if(/Edg\\/([\\d.]+)/i.test(ua)){{
    name='Microsoft Edge'; ver=RegExp.$1;
    advice='주소창 오른쪽의 <b>번역 아이콘</b>을 클릭하거나, 화면 빈 곳을 우클릭해 <b>[한국어로 번역]</b>을 선택하면 외부 유료 키 없이 바로 한글로 번역됩니다.';
  }}else if(/OPR\\/([\\d.]+)/i.test(ua)){{
    name='Opera'; ver=RegExp.$1;
    advice='현재 Opera는 내장 번역이 제한적일 수 있습니다. <b>Chrome·Edge·Firefox</b>로 접속하시거나 Opera 번역 확장 기능을 함께 사용해 주세요.';
  }}else if(isBrave){{
    const m=ua.match(/Chrome\\/([\\d.]+)/i); ver=m?m[1]:'';
    name='Brave';
    advice='주소창 오른쪽의 <b>Brave 번역 아이콘</b>을 누르거나, <b>설정 → 언어 → Brave 번역 사용</b>을 켜면 외국어 검색 결과를 바로 한글로 볼 수 있습니다.';
  }}else if(/Firefox\\/([\\d.]+)/i.test(ua)){{
    name='Mozilla Firefox'; ver=RegExp.$1;
    advice='Firefox(118 이상)는 <b>완전 오프라인 기기 내 로컬 번역</b>을 지원합니다! 주소창 오른쪽의 <b>번역 아이콘</b>을 누르거나, 메뉴(≡) → 설정 → 일반 → 언어에서 한국어 번역을 실행하세요.';
  }}else if(/Chrome\\/([\\d.]+)/i.test(ua)){{
    name='Google Chrome'; ver=RegExp.$1;
    advice='① 화면 빈 곳을 우클릭 → <b>[한국어(으)로 번역]</b> 또는 주소창 오른쪽 <b>번역 아이콘</b>을 누르세요.<br>② 최신 Chrome에서는 <b>기기 내(On-Device) 번역 API</b>를 켜면 <b>[🇰🇷 한글 번역]</b> 버튼으로 개별 카드만 즉시 번역할 수도 있습니다.';
  }}else if(/Safari\\/([\\d.]+)/i.test(ua)){{
    name='Apple Safari'; ver=RegExp.$1;
    advice='Safari 주소창 옆의 <b>번역 아이콘(가/文)</b>을 눌러 <b>[한국어로 번역]</b>을 선택해 주세요.';
  }}else{{
    advice='현재 브라우저에서는 내장 기기 번역 API가 확인되지 않았습니다. 브라우저 우클릭 메뉴의 페이지 번역 기능이나 Chrome·Edge·Firefox를 이용해 주세요.';
  }}
  const hasOnDevice=Boolean(('Translator' in self)||(self.ai&&self.ai.translator));
  BROWSER_INFO={{name,version:ver,hasOnDevice,advice}};
  const badge=document.getElementById('browser-badge');
  if(badge){{
    badge.innerHTML=hasOnDevice
      ? `🌐 ${{esc(name)}} · <span style="color:#4ade80">기기내 번역 지원</span>`
      : `🌐 ${{esc(name)}} · <span style="color:#fbbf24">브라우저 메뉴 번역 권장</span>`;
  }}
}}

function openTranslateGuide(){{
  const b=BROWSER_INFO;
  const stLine=b.hasOnDevice
    ? '<span style="color:#4ade80;font-weight:700">✅ 브라우저 내장 기기(On-Device) 번역 API가 활성화되어 있습니다.</span> (외부 서버 전송 없이 0원으로 번역 가능)'
    : '<span style="color:#fbbf24;font-weight:700">ℹ️ 현재 브라우저에서는 웹페이지 JS 기기 번역 API가 비활성화 상태입니다.</span><br>대신 사용 중인 브라우저 자체의 내장 번역 기능을 바로 쓰실 수 있습니다.';
  document.getElementById('tr-guide-body').innerHTML=`
    <div class="slot-card">
      <div><b>감지된 브라우저:</b> ${{esc(b.name)}} ${{b.version?'v'+esc(b.version):''}}</div>
      <div style="margin-top:6px">${{stLine}}</div>
    </div>
    <div class="slot-card" style="margin-top:8px">
      <div><b>💡 ${{esc(b.name)}} 맞춤형 한글 번역 조언</b></div>
      <div style="margin-top:6px">${{b.advice}}</div>
    </div>
    <div class="badge" style="margin-top:8px;display:block">보안 원칙: 뉴 쿠글은 유료 외부 번역 API나 개인정보 전송 없이 브라우저 자체 번역만 활용합니다.</div>
  `;
  document.getElementById('tr-modal').hidden=false;
}}

async function _runOnDeviceTranslate(text){{
  const s=String(text||'').trim();
  if(!s)return s;
  if(typeof Translator!=='undefined'&&typeof Translator.create==='function'){{
    let src='en';
    try{{
      if(typeof LanguageDetector!=='undefined'&&typeof LanguageDetector.create==='function'){{
        const det=await LanguageDetector.create();
        const r=await det.detect(s);
        if(r&&r[0]&&r[0].detectedLanguage&&r[0].detectedLanguage!=='ko')src=r[0].detectedLanguage;
      }}
    }}catch(e){{}}
    const tr=await Translator.create({{sourceLanguage:src,targetLanguage:'ko'}});
    return await tr.translate(s);
  }}
  if(self.ai&&self.ai.translator&&typeof self.ai.translator.create==='function'){{
    const tr=await self.ai.translator.create({{sourceLanguage:'en',targetLanguage:'ko'}});
    return await tr.translate(s);
  }}
  throw new Error('NO_ON_DEVICE_API');
}}

function _isMostlyKorean(t){{
  const s=String(t||'');
  const ko=(s.match(/[가-힣]/g)||[]).length;
  const en=(s.match(/[A-Za-z]/g)||[]).length;
  return ko>en&&ko>=3;
}}

async function translateResult(gi){{
  const r=(STATE.last_results||[])[gi];
  if(!r)return;
  if(r._tr_on){{r._tr_on=false;renderResults();return;}}
  if(r._tr_title||r._tr_snippet){{r._tr_on=true;renderResults();return;}}
  if(_isMostlyKorean((r.title||'')+' '+(r.snippet||''))){{
    toast('이미 한국어 문서입니다.');return;
  }}
  if(!BROWSER_INFO.hasOnDevice){{
    toast(`${{BROWSER_INFO.name}} 번역 안내를 확인해 주세요.`);
    openTranslateGuide();
    return;
  }}
  toast('브라우저 기기 내 번역 중...');
  try{{
    r._tr_title=await _runOnDeviceTranslate(r.title||'');
    r._tr_snippet=await _runOnDeviceTranslate(r.snippet||'');
    r._tr_on=true;
    renderResults();
    toast('한글 번역 완료 (기기 내 처리)');
  }}catch(e){{
    openTranslateGuide();
  }}
}}

async function translateAllVisible(){{
  const rows=STATE.last_results||[];
  if(!rows.length){{toast('먼저 검색을 실행해 주세요.');return;}}
  if(!BROWSER_INFO.hasOnDevice){{
    toast(`${{BROWSER_INFO.name}}에서는 브라우저 자체 번역 메뉴를 이용해 주세요.`);
    openTranslateGuide();
    return;
  }}
  const start=(CUR_PAGE-1)*PAGE_SIZE;
  const end=Math.min(rows.length,start+PAGE_SIZE);
  let cnt=0;
  toast('현재 페이지 외국어 결과를 기기 내에서 번역 중...');
  for(let i=start;i<end;i++){{
    const r=rows[i];
    if(!r||_isMostlyKorean((r.title||'')+' '+(r.snippet||'')))continue;
    try{{
      if(!r._tr_title)r._tr_title=await _runOnDeviceTranslate(r.title||'');
      if(!r._tr_snippet)r._tr_snippet=await _runOnDeviceTranslate(r.snippet||'');
      r._tr_on=true; cnt++;
    }}catch(e){{break;}}
  }}
  renderResults();
  toast(cnt>0?`${{cnt}}건 한글 번역 완료`:'번역할 외국어 결과가 없습니다.');
}}

detectBrowserInfo();
load();
</script></body></html>"""


class M1Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        if p == "/":
            page = core.inject_help_and_tip(HTML_M1, "모듈 1 · 통합 포털", [
                "5개 검색원 병렬 검색 + 관련도·최신성 정렬과 @슬롯/@히스토리/@감시 스코프 검색을 지원합니다.",
                "공개 웹 수집 칸에 URL(한글 도메인·경로 포함)뿐 아니라 한글 키워드를 바로 입력해도 최신 문서를 다이렉트로 수집·색인합니다.",
                "대화창에 단어 하나 또는 긴 질문을 입력하면 최상위 최신 자료를 읽어 핵심 설명·분야별 정리·출처를 답변합니다.",
                "논리검색 예: (중동 또는 유럽) 그리고 유가 제외 선물. 최대 4개 검색어, AND/OR/NOT 및 괄호 지원. 웹은 제목·요약문 기준으로만 검사합니다.",
                "정확 일치 0건이면 포함어가 일부 확인된 관련 자료를 별도 표시합니다. 관련 자료는 정확 일치 건수·자동 분석에 포함하지 않습니다.",
                "대화창에서 논리 (A 또는 B) 그리고 C 제외 D로 슬롯 핵심어를 연산할 수 있습니다. 기존 A~E 저장 및 2슬롯 연산은 유지합니다.",
                "5슬롯(A~E) 불리언 논리연산과 0원 로컬 TextRank · PC 무료 Ollama · 선택형 Gemini(3.5-flash-lite) 요약 엔진, 기기 내 번역 안내를 지원합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/m1/ai_status":
            with LOCK:
                st = _load_state()
            ol = _check_ollama_status(timeout=0.8)
            return self._json(200, {
                "ok": True,
                "ai_mode": st.get("ai_mode", "local_only"),
                "ollama_model": st.get("ollama_model", "gemma3:4b"),
                "gemini_model": st.get("gemini_model", "gemini-3.5-flash-lite"),
                "has_gemini_key": bool(core.vault_decrypt(st.get("gemini_api_key_enc") or "")),
                "ollama_running": ol["running"],
                "ollama_models": ol["models"],
            })
        if p == "/api/m1/state":
            with LOCK:
                st = _load_state()
            return self._json(200, {
                "ok": True,
                "version": M1_VERSION,
                "default_site": st.get("default_site", "google"),
                "cse_url": st.get("cse_url", ""),
                "recent_queries": st.get("recent_queries", []),
                "slots": st.get("slots", {}),
                "last_results": st.get("last_results", []),
                "last_related_results": st.get("last_related_results", []),
                "last_engine_note": st.get("last_engine_note", ""),
                "last_search_scope": st.get("last_search_scope", ""),
                "watch_links": st.get("watch_links", []),
                "chat_history": st.get("chat_history", []),
                "policy": core.get_update_policy_status(),
            })
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m1/default_site":
                with LOCK:
                    st = _load_state()
                    ds = str(body.get("default_site") or "google").lower()
                    st["default_site"] = ds if ds in ("google", "yahoo", "edge") else "google"
                    st["cse_url"] = str(body.get("cse_url") or "").strip()[:300]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m1/search":
                r = search_unified(str(body.get("query") or ""), str(body.get("site") or ""), bool(body.get("site_only")))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/fetch":
                r = collect_public_web_input(body.get("url", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/slot":
                r = save_to_slot(body.get("slot", "AUTO"), body.get("title", ""), body.get("url", ""), body.get("text", ""), bool(body.get("force", False)))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/slot_clear":
                r = clear_slot(body.get("slot", "A"))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/check_m5":
                return self._json(200, check_url_with_m5(body.get("url", "")))
            if p == "/api/m1/summarize":
                r = summarize_slots_hybrid(str(body.get("question") or ""), log_to_chat=True, gemini_approved=body.get("gemini_approved") is True)
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/explain_top":
                q_ex = str(body.get("query") or "").strip()
                with LOCK:
                    rows_ex = list(_load_state().get("last_results") or [])
                if not rows_ex:
                    return self._json(400, {"ok": False, "error": "설명할 검색 결과가 없습니다."})
                docs_ex = _enrich_rows_for_qa(rows_ex, max_docs=3)
                r = _analyze_docs_hybrid(docs_ex, user_question=q_ex, log_to_chat=True)
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/ai_config":
                with LOCK:
                    st = _load_state()
                    if body.get("clear_key"):
                        st["gemini_api_key_enc"] = ""
                        _save_state(st)
                        return self._json(200, {"ok": True, "message": "저장된 Gemini API 키를 삭제했습니다."})
                    am = str(body.get("ai_mode") or "local_only").lower()
                    st["ai_mode"] = am if am in ("auto", "local_only", "ollama", "gemini") else "local_only"
                    if body.get("ollama_model"):
                        st["ollama_model"] = str(body.get("ollama_model")).strip()[:80]
                    if body.get("gemini_model"):
                        st["gemini_model"] = str(body.get("gemini_model")).strip()[:80]
                    gk = str(body.get("gemini_api_key") or "").strip()
                    if gk:
                        st["gemini_api_key_enc"] = core.vault_encrypt(gk)
                    _save_state(st)
                return self._json(200, {"ok": True, "message": "요약·설명 엔진 설정이 저장되었습니다."})
            if p == "/api/m1/logic":
                r = evaluate_slot_logic(body.get("a", "A"), body.get("op", "AND"), body.get("b", "B"), log_to_chat=True)
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/refresh_watch":
                return self._json(200, refresh_watch_links())
            if p == "/api/m1/nl":
                return self._json(200, run_nl(body.get("cmd", "")))
            if p == "/api/m1/chat_clear":
                with LOCK:
                    st = _load_state()
                    st["chat_history"] = []
                    _save_state(st)
                return self._json(200, {"ok": True})
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 1")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    ap.add_argument("--open-browser", action="store_true")
    ap.add_argument("--reset-workspace", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    _init_db()
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M1Handler)
    if args.reset_workspace:
        try:
            reset_startup_workspace()
        except Exception:
            srv.server_close()
            raise
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M1 v{M1_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    if args.open_browser:
        import threading
        import webbrowser
        import urllib.request
        def open_window():
            import time
            url = f"http://127.0.0.1:{args.port}/"
            for _ in range(40):
                try:
                    with urllib.request.urlopen(url, timeout=1):
                        pass
                    break
                except Exception:
                    time.sleep(0.25)
            else:
                print("Browser readiness check failed:", url)
                return
            try:
                if not webbrowser.open(url, new=2):
                    print("Open manually:", url)
            except Exception:
                print("Open manually:", url)
        threading.Thread(target=open_window, daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== new_koogle_m2_tv.py =====
FILES['new_koogle_m2_tv.py'] = r'''
# -*- coding: utf-8 -*-
"""뉴 쿠글 (New KOOGLE) · 모듈 2 · 스마트 TV (new_koogle_m2_tv.py, 포트 8892)"""

import argparse
import sys

import new_koogle_core as core

M2_VERSION = "6.13.1-m2-final"
DEFAULT_PORT = core.PORTS["m2"]
TV_DIR = core.BASE_DIR / "tv_m2"


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 2 · 스마트 TV")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()

    if not TV_DIR.is_dir():
        raise SystemExit(f"tv_m2 directory not found: {TV_DIR}")

    tv_str = str(TV_DIR)
    if tv_str not in sys.path:
        sys.path.insert(0, tv_str)

    import server as tv_server

    srv, ctx = tv_server.create_server(tv_str, port=args.port)
    print(f"New KOOGLE M2 Smart TV v{M2_VERSION} listening on 127.0.0.1:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            ctx.transcoder.stop_all()
        except Exception:
            pass
        try:
            srv.server_close()
        except Exception:
            pass


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== new_koogle_m3_care.py =====
FILES['new_koogle_m3_care.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 3 · 재가요양센터 제공일별 통합 관리 (new_koogle_m3_care.py, 포트 8893)
================================================================================
- 개인 전용 로컬 호스트(127.0.0.1:8893) 단독 실행 · 수급자/직원 데이터 외부 전송 금지
- 2026년 고시 기준 등급별 월 한도액 · 방문요양(30~240분)/방문목욕 수가 · 본인부담(15%/9%/6%/0%)
  * 중증(1·2등급) 가산(방문요양 시간당 2,000원·일 최대 6,000원 / 방문목욕 1인 3,000원·2인 6,000원)
  * 시행일과 서명을 확인한 수가표만 사용
- 고시 제2025-209호 2026년 개편 평가지표 4개 영역 26개 지표 · 부분점수 폐지(0점위험 필터) · 면담 표본 인원 계산
- 2026 반기(5종)·분기(2종)·연간/격년 의무일정 알림 & 완료체크 · 5단계 법정서식 날짜 & 0점 연동 사슬 검사
- 로컬 수급자/직원 관리 · 요양보호사 처우개선(선임수당·장기근속장려금·취약지역) & 보수교육 격년제 · 5년 보존 · 종결 1년 폐기 · 10년 감사 이력 · 긴급 대직 매칭 · 자연어 창
================================================================================
"""

import argparse
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import new_koogle_core as core
import new_koogle_rates as rates

M3_VERSION = "39.9-test"
DEFAULT_PORT = core.PORTS["m3"]
DB_PATH = core.BASE_DIR / "new_koogle_m3_care.sqlite3"
LOCK = threading.Lock()
SERVER_REF = {"server": None}

# 2026년 재가급여 월 한도액 (복지용구 연 160만원 별도)
MONTHLY_LIMITS_2026 = {
    "1등급": 2_512_900,
    "2등급": 2_331_200,
    "3등급": 1_528_200,
    "4등급": 1_409_700,
    "5등급": 1_208_900,
    "인지지원등급": 676_320,
}

# 2026년 방문요양 수가 (2026.01.01.~)
VISIT_CARE_FEE_2026 = {
    30: 17_450,
    60: 25_320,
    90: 34_120,
    120: 43_430,
    150: 50_640,
    180: 57_020,
    210: 63_530,
    240: 70_080,
}

VISIT_BATH_FEE_2026 = {
    "방문목욕(차량내)": 86_480,
    "방문목욕(가정내)": 77_940,
    "방문목욕(차량미이용)": 48_690,
}

COPAY_RATES = {
    "일반(15%)": 0.15,
    "감경40%(9%)": 0.09,
    "감경60%(6%)": 0.06,
    "기초수급(0%)": 0.0,
}

RETENTION_5_FORMS = [
    "장기요양급여제공계획서",
    "욕구사정기록지",
    "표준장기요양이용계획서(계약서)",
    "장기요양급여제공기록지",
    "본인부담금수납대장",
]

# 고시 제2025-209호 · 2026 방문요양 4개 영역 26개 평가지표 (총 100점)
EVAL_INDICATORS_26 = [
    {"no": 1, "area": "기관운영", "title": "운영규정 및 윤리경영", "pts": 4, "zero_risk": False},
    {"no": 2, "area": "기관운영", "title": "인력배치 및 자격기준 준수", "pts": 5, "zero_risk": True},
    {"no": 3, "area": "기관운영", "title": "직원 교육(노인인권·감염·응급)", "pts": 4, "zero_risk": True},
    {"no": 4, "area": "기관운영", "title": "직원 복지·포상 제공(분기 1회)", "pts": 3, "zero_risk": False},
    {"no": 5, "area": "기관운영", "title": "고충처리 및 고충상담 관리", "pts": 3, "zero_risk": False},
    {"no": 6, "area": "기관운영", "title": "개인정보 보호 및 5년 서류 보존", "pts": 4, "zero_risk": True},
    {"no": 7, "area": "기관운영", "title": "감염병 예방 및 위생·안전관리", "pts": 4, "zero_risk": False},
    {"no": 8, "area": "기관운영", "title": "요양보호사 정기 상담(분기 1회)", "pts": 4, "zero_risk": True},
    {"no": 9, "area": "수급자 존중", "title": "수급자 알권리·계약 및 설명의무", "pts": 4, "zero_risk": True},
    {"no": 10, "area": "수급자 존중", "title": "노인학대 예방 및 인권보장(반기 1회)", "pts": 4, "zero_risk": True},
    {"no": 11, "area": "수급자 존중", "title": "수급자 사생활 및 비밀보장", "pts": 3, "zero_risk": False},
    {"no": 12, "area": "수급자 존중", "title": "수급자·보호자 의사존중 및 참여", "pts": 4, "zero_risk": False},
    {"no": 13, "area": "수급자 존중", "title": "본인부담금 수납·영수증 투명관리", "pts": 3, "zero_risk": True},
    {"no": 14, "area": "서비스 제공", "title": "욕구사정(서술형 총평·기피식품)", "pts": 5, "zero_risk": True},
    {"no": 15, "area": "서비스 제공", "title": "위험도평가(낙상·욕창·인지 반기 1회)", "pts": 5, "zero_risk": True},
    {"no": 16, "area": "서비스 제공", "title": "급여제공계획 수립·서명·시작일 통보", "pts": 5, "zero_risk": True},
    {"no": 17, "area": "서비스 제공", "title": "변경 계획 서명·통보 연동 준수", "pts": 4, "zero_risk": True},
    {"no": 18, "area": "서비스 제공", "title": "방문요양 급여제공 및 기록지 작성", "pts": 5, "zero_risk": True},
    {"no": 19, "area": "서비스 제공", "title": "인지활동·기능회복 프로그램(직원교육)", "pts": 4, "zero_risk": False},
    {"no": 20, "area": "서비스 제공", "title": "사례관리 회의(반기 1회·3인 이상)", "pts": 4, "zero_risk": True},
    {"no": 21, "area": "서비스 제공", "title": "응급상황 대응 및 연계 체계", "pts": 3, "zero_risk": False},
    {"no": 22, "area": "서비스 결과", "title": "급여제공 결과평가서(반기 1회)", "pts": 4, "zero_risk": True},
    {"no": 23, "area": "서비스 결과", "title": "수급자 상태변화 모니터링·반영", "pts": 4, "zero_risk": False},
    {"no": 24, "area": "서비스 결과", "title": "현장 시연 및 직원 면담 평가", "pts": 4, "zero_risk": True},
    {"no": 25, "area": "서비스 결과", "title": "수급자·보호자 만족도 조사", "pts": 3, "zero_risk": False},
    {"no": 26, "area": "서비스 결과", "title": "청구 적정성 및 가산·감산 준수", "pts": 2, "zero_risk": True},
]

OBLIGATION_SCHEDULES = [
    {"code": "H1", "cycle": "반기", "title": "노인인권·학대예방 교육 (교육일시 기재)"},
    {"code": "H2", "cycle": "반기", "title": "낙상·욕창·인지 위험도평가 (대면·인지검사 원본)"},
    {"code": "H3", "cycle": "반기", "title": "급여제공 결과평가서 작성 (평가일자·총평·작성자)"},
    {"code": "H4", "cycle": "반기", "title": "사례관리 회의 개최 (3인 이상·직원별 의견)"},
    {"code": "H5", "cycle": "반기", "title": "인지프로그램 관련 직원 교육 실시"},
    {"code": "Q1", "cycle": "분기", "title": "요양보호사 정기 상담 기록"},
    {"code": "Q2", "cycle": "분기", "title": "직원 복지·포상 제공 대장 (2026.01~ 확인)"},
    {"code": "Y1", "cycle": "연간", "title": "인권교육 이수 (센터장 포함 전 직원 매년 4시간 이상)"},
    {"code": "Y2", "cycle": "격년", "title": "요양보호사 보수교육 8시간 (2026년 짝수 출생연도 대상)"},
]


def _ensure_column(conn, table: str, col: str, col_def: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if col not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def _init_db() -> None:
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS beneficiaries(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                grade TEXT NOT NULL,
                start_date TEXT NOT NULL,
                status TEXT DEFAULT '이용중',
                end_date TEXT DEFAULT '',
                dispose_due_date TEXT DEFAULT '',
                forms_json TEXT DEFAULT '{}',
                created_at TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS staff(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT DEFAULT '요양보호사',
                status TEXT DEFAULT '대직가능',
                assigned_count INTEGER DEFAULT 0,
                years_service REAL DEFAULT 0.0,
                birth_year INTEGER DEFAULT 1970,
                senior_edu INTEGER DEFAULT 0,
                rural_area INTEGER DEFAULT 0,
                monthly_hours INTEGER DEFAULT 60,
                created_at TEXT
            )"""
        )
        _ensure_column(conn, "staff", "years_service", "REAL DEFAULT 0.0")
        _ensure_column(conn, "staff", "birth_year", "INTEGER DEFAULT 1970")
        _ensure_column(conn, "staff", "senior_edu", "INTEGER DEFAULT 0")
        _ensure_column(conn, "staff", "rural_area", "INTEGER DEFAULT 0")
        _ensure_column(conn, "staff", "monthly_hours", "INTEGER DEFAULT 60")

        conn.execute(
            """CREATE TABLE IF NOT EXISTS eval_status(
                no INTEGER PRIMARY KEY,
                status TEXT DEFAULT '미점검',
                updated_at TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS schedule_checks(
                code TEXT PRIMARY KEY,
                done INTEGER DEFAULT 0,
                done_date TEXT DEFAULT ''
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS audit_logs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT,
                detail TEXT,
                created_at TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS care_settings(
                k TEXT PRIMARY KEY,
                v TEXT
            )"""
        )
        for ind in EVAL_INDICATORS_26:
            conn.execute(
                "INSERT OR IGNORE INTO eval_status(no, status, updated_at) VALUES (?, '미점검', ?)",
                (ind["no"], now),
            )
        for sch in OBLIGATION_SCHEDULES:
            conn.execute(
                "INSERT OR IGNORE INTO schedule_checks(code, done, done_date) VALUES (?, 0, '')",
                (sch["code"],),
            )
        if conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0] == 0:
            for nm, st, cnt, yrs, by, sedu in [
                ("김영희 선생", "대직가능", 1, 5.5, 1968, 1),
                ("박정숙 선생", "근무가능", 2, 2.0, 1971, 0),
                ("이순자 선생", "대직가능", 0, 7.2, 1966, 1),
            ]:
                conn.execute(
                    "INSERT INTO staff(name, role, status, assigned_count, years_service, birth_year, senior_edu, rural_area, monthly_hours, created_at) VALUES (?, '요양보호사', ?, ?, ?, ?, ?, 0, 80, ?)",
                    (nm, st, cnt, yrs, by, sedu, now),
                )
        conn.execute("INSERT OR IGNORE INTO care_settings(k, v) VALUES ('staff_count', '12')")
        conn.execute("INSERT OR IGNORE INTO care_settings(k, v) VALUES ('prev_eval_pass', '0')")
        conn.commit()


def _log_audit(action: str, detail: str) -> None:
    """개인정보를 제외한 비식별 감사 이력(10년 보관 기준) 기록."""
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute("INSERT INTO audit_logs(action, detail, created_at) VALUES (?, ?, ?)", (action, detail, now))
        conn.commit()


def calc_staff_allowances(years_service: float, birth_year: int, senior_edu: bool, rural_area: bool, monthly_hours: int, check_year=None) -> dict:
    """2026년 7월 시행 요양보호사 처우개선 수당(방문형 기준) 및 격년제 보수교육 대상 판별."""
    yrs = max(0.0, float(years_service or 0.0))
    check_year=check_year or rates.today().year
    try:
        day,row=rates.select()
        pay=(row or {}).get("staff_pay")
        if not row and day.year==2026 and day.month>=7:
            pay={"1":50000,"3":110000,"5":130000,"7":150000,"senior":150000,"rural":50000}
    except Exception:
        pay=None
    band=next((n for n in (7,5,3,1) if yrs>=n),0)
    longevity=pay[str(band)] if pay and band else 0
    longevity_band=f"{band}년 이상" if pay else "수당표 미확인"
    senior_pay=pay["senior"] if pay and yrs>=5 and senior_edu else 0
    rural_pay=pay["rural"] if pay and rural_area and int(monthly_hours or 0)>=60 else 0
    total_allowance = longevity + senior_pay + rural_pay
    by = int(birth_year or 1970)
    edu_due = (by % 2) == (check_year % 2)
    return {
        "longevity_pay": longevity,
        "longevity_band": longevity_band,
        "senior_pay": senior_pay,
        "rural_pay": rural_pay,
        "total_allowance": total_allowance if pay else None,
        "edu_due": edu_due,
        "edu_note": f"{check_year}년 보수교육 대상({'짝수' if check_year % 2 == 0 else '홀수'} 출생연도 8시간)" if edu_due else f"{check_year}년 보수교육 비대상(차기 연도)",
    }


def calculate_care_fee(
    grade: str,
    service_type: str,
    minutes: int,
    sessions_per_month: int,
    copay_type: str,
    extra_rate_pct: float = 0.0,
    severe_add: bool = False,
    bath_workers: int = 2,
    year=None, service_date=None,
) -> dict:
    try:
        day, row = rates.select(year, service_date)
    except ValueError as e:
        return {"ok":False, "error":str(e)}
    except Exception:
        return {"ok":False, "error":"수가표 검증 실패 · 모듈 6을 확인하세요."}
    yr = str(day.year)
    limits_map = row["limits"] if row else MONTHLY_LIMITS_2026
    bath = row["bath"] if row else VISIT_BATH_FEE_2026
    care = {int(k):v for k,v in row["care"].items()} if row else VISIT_CARE_FEE_2026
    adds = row["extra"] if row else {"60":2000,"120":4000,"180":6000,"bath_worker":3000}
    if grade not in limits_map or copay_type not in COPAY_RATES:
        return {"ok":False,"error":"등급 또는 부담 유형을 확인하세요."}
    if service_type not in bath and (service_type!="방문요양" or minutes not in care):
        return {"ok":False,"error":"지원되지 않는 서비스 또는 시간입니다."}
    limit = limits_map[grade]
    cnt = max(1, min(31, int(sessions_per_month or 20)))

    is_bath = service_type in bath
    if is_bath:
        base_unit = bath[service_type]
        unit_desc = service_type
        used_mins = 60
    else:
        used_mins = min(care.keys(), key=lambda m: abs(m - int(minutes or 180)))
        base_unit = care[used_mins]
        unit_desc = f"방문요양 {used_mins}분"

    extra = max(0.0, min(60.0, float(extra_rate_pct or 0.0)))
    unit_fee = int(round(base_unit * (1.0 + extra / 100.0)))

    # 고시 기준 중증(1·2등급) 가산: 월 한도액 제외 & 수급자 본인부담 0원(전액 공단 부담)
    # - 방문요양: 60분~120분 미만 2,000원 / 120분~180분 미만 4,000원 / 180분 이상 6,000원 (60분 미만 0원)
    # - 방문목욕(60분 이상): 요양보호사 1인 3,000원 / 2인 6,000원
    severe_unit_add = 0
    if severe_add and grade in ("1등급", "2등급"):
        if is_bath:
            w = 2 if int(bath_workers or 2) >= 2 else 1
            severe_unit_add = adds["bath_worker"] * w
        else:
            if used_mins >= 180:
                severe_unit_add = adds["180"]
            elif used_mins >= 120:
                severe_unit_add = adds["120"]
            elif used_mins >= 60:
                severe_unit_add = adds["60"]
            else:
                severe_unit_add = 0

    base_total = unit_fee * cnt
    severe_total = severe_unit_add * cnt
    total = base_total + severe_total
    rate = row["copay_bp"][copay_type.split("(")[0]]/10000 if row else COPAY_RATES[copay_type]
    covered = min(base_total, limit)
    excess = max(0, base_total - limit)
    copay_covered = int(round(covered * rate))
    copay = copay_covered + excess
    nhis_pay = (covered - copay_covered) + severe_total

    note = (f'{row["notice"]} · 시행 {row["start"]} · 보험료율 {row["insurance_bp100"]/10000:g}% · {row["source"]}'
            if row else "2026년 내장 예시 · 실제 청구 전 공식 기준 확인 필요")
    state = core.read_json_safe(rates.ROOT/"status.json",{})
    if state.get("success")!=rates.today().isoformat() or "실패" in state.get("message",""):
        note += " · 최신 자료 확인 안 됨"
    return {
        "service_date":day.isoformat(), "copay_percent": round(rate*100, 4),
        "ok": True,
        "year": yr,
        "grade": grade,
        "service": unit_desc,
        "monthly_limit": limit,
        "unit_fee": unit_fee,
        "severe_unit_add": severe_unit_add,
        "severe_total": severe_total,
        "sessions": cnt,
        "extra_rate_pct": extra,
        "total_fee": total,
        "excess": excess,
        "copay": copay,
        "nhis_pay": nhis_pay,
        "limit_over": excess > 0,
        "note": note,
    }


def validate_legal_dates(
    assess_date: str,
    plan_date: str,
    confirm_date: str,
    notify_date: str,
    start_date: str,
    has_narrative_and_food: bool = True,
    has_cist_original: bool = True,
    has_change_sign_notify: bool = True,
) -> dict:
    labels = [
        ("욕구사정일", assess_date),
        ("계획서 작성일", plan_date),
        ("수급자 확인일", confirm_date),
        ("공단 통보일", notify_date),
        ("급여 시작일", start_date),
    ]
    parsed = []
    for lb, val in labels:
        try:
            parsed.append((lb, datetime.strptime((val or "").strip(), "%Y-%m-%d")))
        except Exception:
            return {"ok": False, "error": f"{lb} 날짜는 YYYY-MM-DD 형식이어야 합니다."}

    issues = []
    for i in range(len(parsed) - 1):
        lb1, d1 = parsed[i]
        lb2, d2 = parsed[i + 1]
        if d2 < d1:
            issues.append(f"{lb2}({d2.strftime('%Y-%m-%d')})이 {lb1}({d1.strftime('%Y-%m-%d')})보다 빠릅니다.")
    if not has_narrative_and_food:
        issues.append("[0점위험] 욕구사정 서술형 총평 및 기피식품 기재 누락")
    if not has_cist_original:
        issues.append("[0점위험] 위험도평가 인지검사(CIST/K-MMSE) 원본 보관 누락")
    if not has_change_sign_notify:
        issues.append("[0점위험] 변경 계획 서명 및 급여 시작일까지 통보 미완료")

    ok = len(issues) == 0
    _log_audit("LEGAL_DATE_CHECK", f"result={'PASS' if ok else 'FAIL'} issues={len(issues)}")
    return {
        "ok": ok,
        "issues": issues,
        "message": "✅ 5단계 법정서식 날짜 및 2026 연동 사슬 검증 통과" if ok else "⚠️ " + " / ".join(issues),
    }


def _interview_sample_count(staff_count: int) -> int:
    if staff_count >= 30:
        return 4
    if staff_count >= 10:
        return 3
    return 2


def get_care_state() -> dict:
    with core.make_sqlite_conn(DB_PATH) as conn:
        bens = [dict(r) for r in conn.execute("SELECT * FROM beneficiaries ORDER BY id DESC").fetchall()]
        for b in bens:
            try:
                b["forms"] = json.loads(b.get("forms_json") or "{}")
            except Exception:
                b["forms"] = {}
        staff_raw = [dict(r) for r in conn.execute("SELECT * FROM staff ORDER BY assigned_count ASC, id ASC").fetchall()]
        staff = []
        for s in staff_raw:
            al = calc_staff_allowances(
                s.get("years_service") or 0.0,
                s.get("birth_year") or 1970,
                bool(s.get("senior_edu")),
                bool(s.get("rural_area")),
                s.get("monthly_hours",60),
            )
            staff.append({**s, **al})
        ev_map = {r["no"]: r["status"] for r in conn.execute("SELECT no, status FROM eval_status").fetchall()}
        sch_map = {r["code"]: dict(r) for r in conn.execute("SELECT code, done, done_date FROM schedule_checks").fetchall()}
        audits = [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 20").fetchall()]
        cfg_rows = {r["k"]: r["v"] for r in conn.execute("SELECT k, v FROM care_settings").fetchall()}

    staff_cnt = int(cfg_rows.get("staff_count") or 12)
    prev_pass = cfg_rows.get("prev_eval_pass") == "1"
    eval_list = []
    score = 0
    zero_risk_pending = 0
    for ind in EVAL_INDICATORS_26:
        st = ev_map.get(ind["no"], "미점검")
        if st == "충족":
            score += ind["pts"]
        elif ind["zero_risk"]:
            zero_risk_pending += 1
        eval_list.append({**ind, "status": st})

    sched_list = []
    undone_sched = 0
    for s in OBLIGATION_SCHEDULES:
        row = sch_map.get(s["code"], {"done": 0, "done_date": ""})
        done = bool(row.get("done"))
        if not done:
            undone_sched += 1
        sched_list.append({**s, "done": done, "done_date": row.get("done_date") or ""})

    return {
        "ok": True,
        "version": M3_VERSION,
        "beneficiaries": bens,
        "staff": staff,
        "eval_indicators": eval_list,
        "eval_score": score,
        "zero_risk_pending": zero_risk_pending,
        "staff_count": staff_cnt,
        "interview_sample": _interview_sample_count(staff_cnt),
        "prev_eval_pass": prev_pass,
        "schedules": sched_list,
        "undone_schedules": undone_sched,
        "audit_logs": audits,
        "retention_5_forms": RETENTION_5_FORMS,
    }


def add_beneficiary(name: str, grade: str, start_date: str, forms: dict | None = None) -> dict:
    nm = (name or "").strip()
    if not nm:
        return {"ok": False, "error": "수급자 성명을 입력하세요."}
    sd = (start_date or "").strip() or time.strftime("%Y-%m-%d")
    f_obj = forms or {k: False for k in RETENTION_5_FORMS}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO beneficiaries(name, grade, start_date, status, forms_json, created_at) VALUES (?, ?, ?, '이용중', ?, ?)",
            (nm, grade or "4등급", sd, json.dumps(f_obj, ensure_ascii=False), now),
        )
        conn.commit()
    _log_audit("BEN_ADD", f"grade={grade or '4등급'} start={sd}")
    return {"ok": True, "message": f"수급자 등록 완료 (로컬 DB 전용 저장 · {grade or '4등급'})"}


def end_beneficiary(ben_id: int, end_date: str = "") -> dict:
    ed = (end_date or "").strip() or time.strftime("%Y-%m-%d")
    try:
        dt = datetime.strptime(ed, "%Y-%m-%d")
    except Exception:
        return {"ok": False, "error": "종결일은 YYYY-MM-DD 형식이어야 합니다."}
    dispose_due = (dt + timedelta(days=365)).strftime("%Y-%m-%d")
    with core.make_sqlite_conn(DB_PATH) as conn:
        cur = conn.execute("SELECT id FROM beneficiaries WHERE id=?", (int(ben_id),)).fetchone()
        if not cur:
            return {"ok": False, "error": "해당 수급자를 찾을 수 없습니다."}
        conn.execute(
            "UPDATE beneficiaries SET status='종결', end_date=?, dispose_due_date=? WHERE id=?",
            (ed, dispose_due, int(ben_id)),
        )
        conn.commit()
    _log_audit("BEN_END", f"id={ben_id} end={ed} dispose_due={dispose_due}")
    return {"ok": True, "dispose_due_date": dispose_due, "message": f"종결 처리 완료 (1년 후 폐기예정일: {dispose_due})"}


def toggle_ben_form(ben_id: int, form_name: str) -> dict:
    with core.make_sqlite_conn(DB_PATH) as conn:
        row = conn.execute("SELECT forms_json FROM beneficiaries WHERE id=?", (int(ben_id),)).fetchone()
        if not row:
            return {"ok": False, "error": "수급자를 찾을 수 없습니다."}
        try:
            f = json.loads(row["forms_json"] or "{}")
        except Exception:
            f = {}
        f[form_name] = not bool(f.get(form_name))
        conn.execute("UPDATE beneficiaries SET forms_json=? WHERE id=?", (json.dumps(f, ensure_ascii=False), int(ben_id)))
        conn.commit()
    return {"ok": True, "forms": f}


def add_staff(
    name: str,
    status: str = "대직가능",
    years_service: float = 0.0,
    birth_year: int = 1970,
    senior_edu: bool = False,
    rural_area: bool = False,
    monthly_hours: int = 60,
) -> dict:
    nm = (name or "").strip()
    if not nm:
        return {"ok": False, "error": "직원 이름을 입력하세요."}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    yrs = max(0.0, min(50.0, float(years_service or 0.0)))
    by = max(1940, min(2010, int(birth_year or 1970)))
    mh = max(0, min(300, int(monthly_hours or 0)))
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO staff(name, role, status, assigned_count, years_service, birth_year, senior_edu, rural_area, monthly_hours, created_at) VALUES (?, '요양보호사', ?, 0, ?, ?, ?, ?, ?, ?)",
            (nm, status if status in ("대직가능", "근무가능", "휴무") else "대직가능", yrs, by, 1 if senior_edu else 0, 1 if rural_area else 0, mh, now),
        )
        conn.commit()
    al = calc_staff_allowances(yrs, by, senior_edu, rural_area, mh)
    _log_audit("STAFF_ADD", f"status={status} yrs={yrs}")
    if al["total_allowance"] is None:
        return {"ok": True, "message":"직원 등록 완료 · 수당표 미확인"}
    return {"ok": True, "message": f"직원 [{nm}] 등록 완료 (예상 처우수당 월 {al['total_allowance']:,}원)"}


def assign_emergency_sub(reason: str = "결원 긴급 대직") -> dict:
    with core.make_sqlite_conn(DB_PATH) as conn:
        cand = conn.execute(
            "SELECT * FROM staff WHERE status IN ('대직가능', '근무가능') ORDER BY (CASE WHEN status='대직가능' THEN 0 ELSE 1 END), assigned_count ASC, id ASC LIMIT 1"
        ).fetchone()
        if not cand:
            return {"ok": False, "error": "현재 대직 또는 근무 가능한 직원이 없습니다."}
        conn.execute("UPDATE staff SET assigned_count = assigned_count + 1 WHERE id=?", (cand["id"],))
        conn.commit()
    _log_audit("SUB_ASSIGN", f"staff_id={cand['id']} reason={reason}")
    return {
        "ok": True,
        "staff_name": cand["name"],
        "message": f"🚨 긴급 대직 자동 배정 완료: [{cand['name']}] (사유: {reason})",
    }


def update_eval_item(no: int, status: str) -> dict:
    if status not in ("미점검", "충족", "누락(0점위험)"):
        return {"ok": False, "error": "유효하지 않은 점검 상태입니다."}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute("UPDATE eval_status SET status=?, updated_at=? WHERE no=?", (status, now, int(no)))
        conn.commit()
    _log_audit("EVAL_UPDATE", f"no={no} status={status}")
    return {"ok": True, "message": f"지표 {no}번 → [{status}] 반영"}


def toggle_schedule(code: str) -> dict:
    today = time.strftime("%Y-%m-%d")
    with core.make_sqlite_conn(DB_PATH) as conn:
        row = conn.execute("SELECT done FROM schedule_checks WHERE code=?", (code,)).fetchone()
        if not row:
            return {"ok": False, "error": "일정 코드를 찾을 수 없습니다."}
        new_done = 0 if row["done"] else 1
        conn.execute("UPDATE schedule_checks SET done=?, done_date=? WHERE code=?", (new_done, today if new_done else "", code))
        conn.commit()
    _log_audit("SCHED_TOGGLE", f"code={code} done={new_done}")
    return {"ok": True, "message": f"의무일정 [{code}] {'완료 기록(' + today + ')' if new_done else '미완료 복원'}"}


def save_eval_meta(staff_count: int, prev_eval_pass: bool) -> dict:
    sc = max(1, min(500, int(staff_count or 12)))
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute("INSERT OR REPLACE INTO care_settings(k, v) VALUES ('staff_count', ?)", (str(sc),))
        conn.execute("INSERT OR REPLACE INTO care_settings(k, v) VALUES ('prev_eval_pass', ?)", ("1" if prev_eval_pass else "0",))
        conn.commit()
    return {"ok": True, "interview_sample": _interview_sample_count(sc), "message": f"기관 종사자 {sc}명 기준 면담 표본 {_interview_sample_count(sc)}명 반영"}


def run_nl_care(cmd: str) -> dict:
    q = (cmd or "").strip()
    if not q:
        return {"ok": False, "reply": "명령을 입력하세요."}
    st = get_care_state()
    if "계산" in q or "수가" in q:
        g = "3등급" if "3등급" in q else ("1등급" if "1등급" in q else ("2등급" if "2등급" in q else ("5등급" if "5등급" in q else ("인지" if "인지" in q else "4등급"))))
        m_min = re.search(r"(\d+)\s*분", q)
        m_cnt = re.search(r"(\d+)\s*회", q)
        mins = int(m_min.group(1)) if m_min else 180
        cnt = int(m_cnt.group(1)) if m_cnt else 20
        svc = "방문목욕(차량내)" if "목욕" in q else "방문요양"
        years = re.findall(r"(?<!\d)(\d{4})(?!\d)", q)
        if len(years)>1:
            return {"ok":True,"reply":"한 번에 한 제공일을 입력하세요."}
        yr = years[0] if years else None
        date_match = re.search(r"(\d{4})[-./년]\s*(\d{1,2})[-./월]\s*(\d{1,2})",q)
        provided = "-".join(x.zfill(2) for x in date_match.groups()) if date_match else None
        if g=="인지": g="인지지원등급"
        sev = ("중증" in q) or (g in ("1등급", "2등급") and "가산" in q)
        bw = 1 if ("1인" in q and "목욕" in q) else 2
        r = calculate_care_fee(g, svc, mins, cnt, "일반(15%)", 0.0, severe_add=sev, bath_workers=bw, year=yr, service_date=provided)
        if not r["ok"]:
            return {"ok":True,"reply":r["error"]}
        return {
            "ok": True,
            "reply": f"[{r['year']}년 · {r['grade']} · {r['service']} {r['sessions']}회] 월한도 {r['monthly_limit']:,}원 | 총수가 {r['total_fee']:,}원(중증가산 회당 {r['severe_unit_add']:,}원) | 본인부담 {r['copay']:,}원 (초과 {r['excess']:,}원) · {r['note']}",
        }
    if "처우" in q or "수당" in q or "보수교육" in q:
        due_names = [s["name"] for s in st["staff"] if s.get("edu_due")]
        return {
            "ok": True,
            "reply": f"현재 수당 기준은 직원 목록에서 확인하세요. 보수교육 대상: {due_names}",
        }
    if "날짜" in q or "서식" in q:
        return {
            "ok": True,
            "reply": "5단계 순서: 욕구사정일 ≤ 계획서 작성일 ≤ 확인일 ≤ 통보일 ≤ 급여 시작일. (2026 연동 사슬: 서술형 총평·기피식품, 인지검사 원본 보관, 변경 계획 서명·시작일까지 통보 필수)",
        }
    if "평가지표" in q or "점수" in q:
        return {
            "ok": True,
            "reply": f"2026 방문요양 26개 지표 예상 점수: {st['eval_score']}/100점 | 0점위험 미점검·누락 {st['zero_risk_pending']}건 | 면담 표본 {st['interview_sample']}명 (종사자 {st['staff_count']}명 기준)",
        }
    if "반기" in q or "분기" in q or "일정" in q:
        undone = [f"{s['code']}({s['cycle']}): {s['title']}" for s in st["schedules"] if not s["done"]]
        return {
            "ok": True,
            "reply": f"미완료 의무일정 {len(undone)}건: " + (" / ".join(undone[:4]) if undone else "전체 완료!"),
        }
    if "폐기" in q or "종결" in q:
        ended = [f"{b['name']}(종결 {b['end_date']} → 폐기 {b['dispose_due_date']})" for b in st["beneficiaries"] if b["status"] == "종결"]
        return {
            "ok": True,
            "reply": f"종결 수급자 1년 후 폐기 예정 {len(ended)}건: " + (", ".join(ended[:4]) if ended else "없음"),
        }
    if "대직" in q:
        r = assign_emergency_sub("자연어 긴급 대직")
        return {"ok": r.get("ok", False), "reply": r.get("message") or r.get("error")}
    return {
        "ok": True,
        "reply": "지원 명령 예: '3등급 방문요양 180분 20회 계산', '2027년 1등급 계산', '요양보호사 수당 보수교육', '법정서식 날짜 규칙', '2026 평가지표 점수', '반기 의무 일정', '종결 수급자 폐기 현황', '긴급 대직 추천'",
    }


HTML_M3 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 3 재가요양센터 통합관리</title>
<style>{core.COMMON_CSS}
.tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}}
.tab{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px}}
.tab.active{{background:#2563eb;color:#fff;border-color:#3b82f6;font-weight:700}}
.pill-ok{{color:#4ade80;font-weight:700}} .pill-warn{{color:#f87171;font-weight:700}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🏥 뉴 쿠글 · 모듈 3 재가요양센터 제공일별 통합관리 (v{M3_VERSION})</strong>
<span class="badge" style="color:#4ade80">로컬 SQLite 전용 · 개인정보 외부전송 차단</span>
<span id="top-score" class="badge">예상점수: -</span>
<span id="top-sched" class="badge">미완료 일정: -</span></div>
<div class="row"><button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>

<div class="tabs">
<button type="button" class="tab active" onclick="swTab('t-calc',this)">🧮 수가·중증가산·날짜</button>
<button type="button" class="tab" onclick="swTab('t-eval',this)">🏅 2026 평가지표 26종</button>
<button type="button" class="tab" onclick="swTab('t-sched',this)">📅 반기·분기·교육 일정</button>
<button type="button" class="tab" onclick="swTab('t-ben',this)">👥 수급자·직원처우·대직</button>
</div>

<div id="t-calc" class="tab-pane">
<div class="grid-2">
<div class="panel"><strong>🧮 제공일별 장기요양 수가 · 월 한도액 · 중증가산 계산기</strong>
<div class="row" style="margin:8px 0">
<label>제공일 <input type="date" id="c-date" required></label>
<select id="c-grade"><option>1등급</option><option>2등급</option><option>3등급</option><option selected>4등급</option><option>5등급</option><option>인지지원등급</option></select>
<select id="c-svc" onchange="document.getElementById('c-min').disabled=this.value!=='방문요양';document.getElementById('c-bw').disabled=this.value==='방문요양'">
<option value="방문요양">방문요양</option><option>방문목욕(차량내)</option><option>방문목욕(가정내)</option><option>방문목욕(차량미이용)</option></select>
<select id="c-min"><option value="30">30분</option><option value="60">60분</option><option value="90">90분</option><option value="120">120분</option><option value="150">150분</option><option value="180" selected>180분</option><option value="210">210분</option><option value="240">240분</option></select>
<select id="c-bw" disabled title="목욕 인원"><option value="2" selected>목욕 2인</option><option value="1">목욕 1인</option></select></div>
<div class="row" style="margin-bottom:8px">
<input id="c-cnt" type="number" value="20" min="1" max="31" style="width:68px" title="월 이용 횟수">
<select id="c-rate"><option value="일반(15%)">일반</option><option value="감경40%(9%)">감경40%</option><option value="감경60%(6%)">감경60%</option><option value="기초수급(0%)">기초수급</option></select>
<label class="badge">가산(%) <input id="c-ext" type="number" value="0" min="0" max="60" style="width:56px"></label>
<label class="badge" title="제공일 기준 가산"><input id="c-sev" type="checkbox"> 중증(1·2등급) 가산</label>
<button type="button" class="primary" onclick="calcFee()">계산</button></div>
<div id="fee-out" class="badge" style="display:block;line-height:1.6">계산 대기 중</div>
<div style="font-size:11.5px;color:var(--muted);margin-top:6px">※ 실전 청구 및 RFID 태그 전송은 공단 스마트장기요양 전산과 병행하세요.</div></div>

<div class="panel"><strong>📋 5단계 법정서식 날짜 & 2026년 0점 연동 사슬 검사</strong>
<div class="row" style="margin:8px 0">
<label class="badge">욕구사정 <input id="d-1" type="date" value="2026-12-01"></label>
<label class="badge">계획작성 <input id="d-2" type="date" value="2026-12-02"></label>
<label class="badge">확인 <input id="d-3" type="date" value="2026-12-03"></label>
<label class="badge">통보 <input id="d-4" type="date" value="2026-12-04"></label>
<label class="badge">급여시작 <input id="d-5" type="date" value="2026-12-05"></label></div>
<div class="row" style="margin-bottom:8px">
<label class="badge"><input id="chk-nar" type="checkbox" checked> 서술형 총평·기피식품</label>
<label class="badge"><input id="chk-cist" type="checkbox" checked> 인지검사(CIST/MMSE) 원본</label>
<label class="badge"><input id="chk-chg" type="checkbox" checked> 변경계획 서명·통보</label>
<button type="button" class="green" onclick="chkDate()">연동 사슬 검증</button></div>
<div id="date-out" class="badge" style="display:block">검증 대기 중</div></div>
</div></div>

<div id="t-eval" class="tab-pane" hidden>
<div class="panel">
<div class="row" style="justify-content:space-between;margin-bottom:8px">
<div class="row"><strong>🏅 고시 제2025-209호 · 2026 방문요양 4개 영역 26개 평가지표 (부분점수 폐지)</strong>
<label class="badge"><input id="flt-zero" type="checkbox" onchange="renderEval()"> ⚠️ 0점위험만 보기</label></div>
<div class="row">
<label class="badge">종사자 수 <input id="meta-staff" type="number" value="12" min="1" style="width:60px"></label>
<label class="badge"><input id="meta-prev" type="checkbox"> 직전평가 충족(전산연계 경감)</label>
<button type="button" onclick="saveMeta()">표본 계산</button>
<span id="meta-out" class="badge">면담 표본: -</span></div></div>
<div style="max-height:380px;overflow:auto"><table><tr><th>번호</th><th>영역</th><th>지표명</th><th>배점</th><th>0점위험</th><th>상태 변경</th></tr><tbody id="eval-rows"></tbody></table></div>
</div></div>

<div id="t-sched" class="tab-pane" hidden>
<div class="panel"><strong>📅 2026 반기(5종) · 분기(2종) · 연간/격년(2종) 의무 일정 알림 및 완료 체크</strong>
<table style="margin-top:8px"><tr><th>코드</th><th>주기</th><th>의무 항목</th><th>상태</th><th>완료일</th><th>처리</th></tr><tbody id="sched-rows"></tbody></table>
</div></div>

<div id="t-ben" class="tab-pane" hidden>
<div class="grid-2">
<div class="panel"><strong>👵 수급자 등록 · 5년 의무보존 5종 · 종결 1년 폐기</strong>
<div class="row" style="margin:8px 0">
<input id="b-name" placeholder="수급자 성명" style="width:120px">
<select id="b-grade"><option>1등급</option><option>2등급</option><option>3등급</option><option selected>4등급</option><option>5등급</option><option>인지지원등급</option></select>
<input id="b-date" type="date" value="2026-12-23">
<button type="button" class="primary" onclick="addBen()">등록</button></div>
<div id="ben-box" style="max-height:260px;overflow:auto"></div></div>

<div class="panel"><strong>🧑‍⚕️ 요양보호사 처우개선(현재 기준) · 보수교육 · 긴급 대직</strong>
<div class="row" style="margin:8px 0">
<input id="s-name" placeholder="성명" style="width:88px">
<select id="s-st"><option>대직가능</option><option>근무가능</option><option>휴무</option></select>
<label class="badge">근속(년) <input id="s-yrs" type="number" value="3" step="0.5" min="0" style="width:48px"></label>
<label class="badge">출생연도 <input id="s-by" type="number" value="1970" min="1940" max="2010" style="width:58px"></label></div>
<div class="row" style="margin-bottom:8px">
<label class="badge"><input id="s-sedu" type="checkbox"> 선임승급교육</label>
<label class="badge"><input id="s-rur" type="checkbox"> 취약지역(월60h+)</label>
<button type="button" onclick="addStaff()">직원 등록</button>
<button type="button" class="danger" onclick="assignSub()">🚨 긴급 대직 매칭</button></div>
<div id="staff-box" style="max-height:130px;overflow:auto;margin-bottom:8px"></div>
<strong>📜 10년 비식별 감사 이력 (최근 20건)</strong>
<div id="audit-box" style="max-height:95px;overflow:auto;margin-top:4px"></div></div>
</div></div>

<div class="panel" style="margin-top:12px"><strong>💬 대화형 자연어 실행 창</strong>
<div class="row" style="margin-top:8px">
<input id="nl-q" style="flex:1" placeholder="예: 3등급 방문요양 180분 20회 계산, 2027년 1등급 계산, 요양보호사 수당 보수교육, 법정서식 날짜 규칙" onkeydown="if(event.key==='Enter')askNl()">
<button type="button" class="primary" onclick="askNl()">실행</button></div>
<div id="nl-out" class="badge" style="display:block;margin-top:8px">자연어 질의를 입력해 주세요.</div></div>
</div>

<script>{core.COMMON_TIP_AND_HELP_JS}
let STATE={{eval_indicators:[],schedules:[],beneficiaries:[],staff:[],audit_logs:[],retention_5_forms:[]}};
function hdr(){{return {{'Content-Type':'application/json'}};}}
function swTab(id,btn){{document.querySelectorAll('.tab-pane').forEach(p=>p.hidden=true);document.querySelectorAll('.tab').forEach(b=>b.classList.remove('active'));document.getElementById(id).hidden=false;btn.classList.add('active');}}
async function loadState(){{
  const d=await apiJson('/api/m3/state',{{headers:hdr()}});
  STATE=d;
  document.getElementById('top-score').textContent=`예상점수: ${{d.eval_score}}/100 (0점위험 ${{d.zero_risk_pending}}건)`;
  document.getElementById('top-sched').textContent=`미완료 일정: ${{d.undone_schedules}}건`;
  document.getElementById('meta-staff').value=d.staff_count;
  document.getElementById('meta-prev').checked=Boolean(d.prev_eval_pass);
  document.getElementById('meta-out').textContent=`면담 표본: ${{d.interview_sample}}명`+(d.prev_eval_pass?' (전산연계 경감 적용)':'');
  renderEval(); renderSched(); renderBen(); renderStaff();
}}
function renderEval(){{
  const onlyZero=document.getElementById('flt-zero').checked;
  const rows=(STATE.eval_indicators||[]).filter(x=>!onlyZero||x.zero_risk);
  document.getElementById('eval-rows').innerHTML=rows.map(x=>`<tr><td>${{x.no}}</td><td>${{esc(x.area)}}</td><td>${{esc(x.title)}}</td><td>${{x.pts}}</td><td>${{x.zero_risk?'<span class="pill-warn">⚠️ 위험</span>':'-'}}</td><td><select onchange="updEval(${{x.no}},this.value)"><option ${{x.status==='미점검'?'selected':''}}>미점검</option><option ${{x.status==='충족'?'selected':''}}>충족</option><option ${{x.status==='누락(0점위험)'?'selected':''}}>누락(0점위험)</option></select></td></tr>`).join('');
}}
function renderSched(){{
  document.getElementById('sched-rows').innerHTML=(STATE.schedules||[]).map(s=>`<tr><td>${{esc(s.code)}}</td><td>${{esc(s.cycle)}}</td><td>${{esc(s.title)}}</td><td class="${{s.done?'pill-ok':'pill-warn'}}">${{s.done?'✅ 완료':'⏳ 미완료'}}</td><td>${{esc(s.done_date||'-')}}</td><td><button type="button" onclick="togSched('${{esc(s.code)}}')">완료체크</button></td></tr>`).join('');
}}
function renderBen(){{
  const fList=STATE.retention_5_forms||[];
  document.getElementById('ben-box').innerHTML='<table><tr><th>성명</th><th>등급</th><th>상태/폐기예정</th><th>5년보존 5종</th><th>관리</th></tr>'+(STATE.beneficiaries||[]).map(b=>{{
    const chk=fList.map(fn=>`<label style="margin-right:6px;font-size:11px"><input type="checkbox" ${{b.forms&&b.forms[fn]?'checked':''}} onchange="togForm(${{b.id}},'${{esc(fn)}}')">${{esc(fn.slice(0,4))}}</label>`).join('');
    const stTxt=b.status==='종결'?`종결(폐기:${{esc(b.dispose_due_date)}})`:`이용중(${{esc(b.start_date)}})`;
    return `<tr><td><b>${{esc(b.name)}}</b></td><td>${{esc(b.grade)}}</td><td>${{stTxt}}</td><td>${{chk}}</td><td>${{b.status==='이용중'?`<button type="button" class="danger" onclick="endBen(${{b.id}})">종결</button>`:'-'}}</td></tr>`;
  }}).join('')+'</table>';
}}
function renderStaff(){{
  document.getElementById('staff-box').innerHTML='<table><tr><th>성명</th><th>상태/배정</th><th>근속/처우수당</th><th>보수교육</th></tr>'+(STATE.staff||[]).map(s=>`<tr><td>${{esc(s.name)}}</td><td>${{esc(s.status)}}(${{s.assigned_count}})</td><td>${{s.years_service||0}}년 / ${{s.total_allowance==null?'수당표 미확인':Number(s.total_allowance).toLocaleString()+'원'}}</td><td class="${{s.edu_due?'pill-warn':''}}">${{s.edu_due?'대상':'비대상'}}</td></tr>`).join('')+'</table>';
  document.getElementById('audit-box').innerHTML='<table><tr><th>시각</th><th>행동</th><th>상세(비식별)</th></tr>'+(STATE.audit_logs||[]).map(a=>`<tr><td>${{esc(a.created_at)}}</td><td>${{esc(a.action)}}</td><td>${{esc(a.detail)}}</td></tr>`).join('')+'</table>';
}}
document.getElementById('c-date').value=new Date(Date.now()+32400000).toISOString().slice(0,10);
async function calcFee(){{try{{if(!document.getElementById('c-date').value)throw Error('제공일을 입력하세요.');const d=await apiJson('/api/m3/calc',{{method:'POST',headers:hdr(),body:JSON.stringify({{service_date:document.getElementById('c-date').value,grade:document.getElementById('c-grade').value,service_type:document.getElementById('c-svc').value,minutes:Number(document.getElementById('c-min').value),sessions:Number(document.getElementById('c-cnt').value),copay_type:document.getElementById('c-rate').value,extra_rate_pct:Number(document.getElementById('c-ext').value||0),severe_add:document.getElementById('c-sev').checked,bath_workers:Number(document.getElementById('c-bw').value||2)}})}});const sevTxt=d.severe_unit_add>0?`중증가산 회당 ${{Number(d.severe_unit_add).toLocaleString()}}원(총 ${{Number(d.severe_total||0).toLocaleString()}}원·한도제외·본인부담 0원)`:'중증가산 0원';document.getElementById('fee-out').textContent=`[${{d.year}}년 · ${{d.grade}} · ${{d.service}} ${{d.sessions}}회] 월한도 ${{d.monthly_limit.toLocaleString()}}원 | 총수가 ${{d.total_fee.toLocaleString()}}원(${{sevTxt}}) | 공단 ${{d.nhis_pay.toLocaleString()}}원 | 본인부담 ${{d.copay.toLocaleString()}}원 (초과 ${{d.excess.toLocaleString()}}원)`+' · 적용 부담률 '+d.copay_percent+'%'+(d.note?' | '+d.note:'');}}catch(e){{document.getElementById('fee-out').textContent=e.message;}}}}
async function chkDate(){{const d=await apiJson('/api/m3/check_dates',{{method:'POST',headers:hdr(),body:JSON.stringify({{assess:document.getElementById('d-1').value,plan:document.getElementById('d-2').value,confirm:document.getElementById('d-3').value,notify:document.getElementById('d-4').value,start:document.getElementById('d-5').value,nar:document.getElementById('chk-nar').checked,cist:document.getElementById('chk-cist').checked,chg:document.getElementById('chk-chg').checked}})}});document.getElementById('date-out').textContent=d.message;toast(d.message);loadState();}}
async function updEval(no,st){{const d=await apiJson('/api/m3/eval_update',{{method:'POST',headers:hdr(),body:JSON.stringify({{no,status:st}})}});toast(d.message);loadState();}}
async function togSched(code){{const d=await apiJson('/api/m3/sched_toggle',{{method:'POST',headers:hdr(),body:JSON.stringify({{code}})}});toast(d.message);loadState();}}
async function saveMeta(){{const d=await apiJson('/api/m3/eval_meta',{{method:'POST',headers:hdr(),body:JSON.stringify({{staff_count:Number(document.getElementById('meta-staff').value||12),prev_eval_pass:document.getElementById('meta-prev').checked}})}});toast(d.message);loadState();}}
async function addBen(){{const d=await apiJson('/api/m3/ben_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{name:document.getElementById('b-name').value,grade:document.getElementById('b-grade').value,start_date:document.getElementById('b-date').value}})}});toast(d.message);document.getElementById('b-name').value='';loadState();}}
async function endBen(id){{const d=await apiJson('/api/m3/ben_end',{{method:'POST',headers:hdr(),body:JSON.stringify({{id}})}});toast(d.message);loadState();}}
async function togForm(id,form_name){{await apiJson('/api/m3/ben_form',{{method:'POST',headers:hdr(),body:JSON.stringify({{id,form_name}})}});loadState();}}
async function addStaff(){{const d=await apiJson('/api/m3/staff_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{name:document.getElementById('s-name').value,status:document.getElementById('s-st').value,years_service:Number(document.getElementById('s-yrs').value||0),birth_year:Number(document.getElementById('s-by').value||1970),senior_edu:document.getElementById('s-sedu').checked,rural_area:document.getElementById('s-rur').checked}})}});toast(d.message);document.getElementById('s-name').value='';loadState();}}
async function assignSub(){{try{{const d=await apiJson('/api/m3/sub_assign',{{method:'POST',headers:hdr(),body:JSON.stringify({{reason:'긴급 결원 대직'}})}});toast(d.message);loadState();}}catch(e){{toast(e.message);}}}}
async function askNl(){{const q=document.getElementById('nl-q').value.trim();if(!q)return;const d=await apiJson('/api/m3/nl',{{method:'POST',headers:hdr(),body:JSON.stringify({{cmd:q}})}});document.getElementById('nl-out').textContent=d.reply;}}
loadState();
</script></body></html>"""


class M3Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        if p == "/":
            page = core.inject_help_and_tip(HTML_M3, "모듈 3 · 재가요양센터 제공일별 통합관리", [
                "제공일을 선택하세요. 미확정 연도 계산은 차단됩니다.",
                "고시 제2025-209호 26개 평가지표(0점위험 필터), 반기·분기·연간/격년 의무일정, 5단계 법정서식 날짜 검증을 지원합니다.",
                "요양보호사 처우개선(선임수당·장기근속장려금·취약지역)과 격년제 보수교육 대상 판별을 함께 제공합니다.",
                "수급자 종결 1년 후 폐기예정일 자동 산출, 10년 감사 이력 보관, 긴급 대직 매칭 및 자연어 명령창을 지원합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/m3/state":
            return self._json(200, get_care_state())
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m3/calc":
                return self._json(200, calculate_care_fee(
                    body.get("grade", "4등급"),
                    body.get("service_type", "방문요양"),
                    int(body.get("minutes") or 180),
                    int(body.get("sessions") or 20),
                    body.get("copay_type", "일반(15%)"),
                    float(body.get("extra_rate_pct") or 0.0),
                    bool(body.get("severe_add", False)),
                    int(body.get("bath_workers") or 2),
                    body.get("year"), body.get("service_date"),
                ))
            if p == "/api/m3/check_dates":
                return self._json(200, validate_legal_dates(
                    body.get("assess", ""),
                    body.get("plan", ""),
                    body.get("confirm", ""),
                    body.get("notify", ""),
                    body.get("start", ""),
                    bool(body.get("nar", True)),
                    bool(body.get("cist", True)),
                    bool(body.get("chg", True)),
                ))
            if p == "/api/m3/eval_update":
                return self._json(200, update_eval_item(int(body.get("no") or 1), body.get("status", "미점검")))
            if p == "/api/m3/sched_toggle":
                return self._json(200, toggle_schedule(body.get("code", "")))
            if p == "/api/m3/eval_meta":
                return self._json(200, save_eval_meta(int(body.get("staff_count") or 12), bool(body.get("prev_eval_pass"))))
            if p == "/api/m3/ben_add":
                r = add_beneficiary(body.get("name", ""), body.get("grade", "4등급"), body.get("start_date", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/ben_end":
                r = end_beneficiary(int(body.get("id") or 0), body.get("end_date", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/ben_form":
                return self._json(200, toggle_ben_form(int(body.get("id") or 0), body.get("form_name", "")))
            if p == "/api/m3/staff_add":
                r = add_staff(
                    body.get("name", ""),
                    body.get("status", "대직가능"),
                    float(body.get("years_service") or 0.0),
                    int(body.get("birth_year") or 1970),
                    bool(body.get("senior_edu", False)),
                    bool(body.get("rural_area", False)),
                    int(body.get("monthly_hours") or 60),
                )
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/sub_assign":
                r = assign_emergency_sub(body.get("reason", "결원 긴급 대직"))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m3/nl":
                return self._json(200, run_nl_care(body.get("cmd", "")))
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 3")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    _init_db()
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M3Handler)
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M3 v{M3_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== new_koogle_m4_music.py =====
FILES['new_koogle_m4_music.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 4 · AI 음악 & 차와 음악 스튜디오 (new_koogle_m4_music.py, 포트 8894)
================================================================================
- 12종 한국 가요 장르 프로필(발라드·K-Pop·트로트·세미트로트·한국록·K-힙합·K-R&B·인디포크·시티팝·7080·국악크로스오버·로파이카페)
- 장르별 자동 작사 + 음계/코드진행/리듬/포먼트 보컬이 실제 반영되는 0원 무료 로컬 WAV/MIDI 작곡
- 유튜브(임베드+장르별 추천 검색) & 인터넷 라디오(실시간 스트리밍+국내 방송 바로가기+티타임 타이머) 연동 '차와 음악' 감상실
- 선택형 구글 Lyria 최적화 엔진: Keep-Alive 커넥션, SHA-256 프롬프트 캐시, 일일 예산 가드
================================================================================
"""

import argparse
import array
import base64
import hashlib
import http.client
import json
import math
import os
import random
import re
import threading
import time
import urllib.parse
import uuid
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import new_koogle_core as core
import new_koogle_updates as updates

M4_VERSION = "2.4.1-player"
DEFAULT_PORT = core.PORTS["m4"]
STATE_PATH = core.BASE_DIR / "new_koogle_m4_state.json"
CACHE_PATH = core.BASE_DIR / "new_koogle_m4_lyria_cache.json"
OUT_MUSIC_DIR = core.BASE_DIR / "new_koogle_music_out"
LOCK = threading.Lock()
LYRIA_LOCK = threading.Lock()
IN_FLIGHT: dict[str, dict] = {}
SERVER_REF = {"server": None}

LYRIA_MODELS = {
    "lyria-4": {"label": "Lyria 4 (48kHz·최대 5분·곡당 $0.10)", "usd": 0.10},
    "lyria-3.5": {"label": "Lyria 3.5 (곡당 $0.08)", "usd": 0.08},
    "lyria-3-pro-preview": {"label": "Lyria 3 Pro Preview (곡당 $0.08)", "usd": 0.08},
    "lyria-3-clip-preview": {"label": "Lyria 3 Clip Preview (클립당 $0.04)", "usd": 0.04},
}

K_GENRES = {
    "한국 발라드 (감성 K-발라드)": {
        "mood": "서정적·애틋한 감성", "bpm": 74, "key": "C Major", "root_midi": 60,
        "scale": [0, 2, 4, 5, 7, 9, 11, 12], "chords": [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]],
        "rhythm": "ballad", "timbre": "piano_pad", "vibrato": 0.008, "yt_query": "한국 감성 발라드 명곡 모음", "lyric_style": "ballad",
    },
    "K-Pop 댄스 / 일렉트로팝": {
        "mood": "경쾌하고 세련된 에너지", "bpm": 122, "key": "A Minor", "root_midi": 57,
        "scale": [0, 2, 3, 5, 7, 8, 10, 12], "chords": [[0, 3, 7], [-4, 0, 3], [-2, 2, 5], [-5, -2, 2]],
        "rhythm": "dance", "timbre": "synth_pop", "vibrato": 0.004, "yt_query": "최신 K-POP 댄스 히트곡 플레이리스트", "lyric_style": "kpop",
    },
    "트로트 (전통 트로트 가요)": {
        "mood": "구성지고 흥겨운 정서", "bpm": 112, "key": "F Major (5음계)", "root_midi": 65,
        "scale": [0, 2, 4, 7, 9, 12], "chords": [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]],
        "rhythm": "trot", "timbre": "brass_trot", "vibrato": 0.014, "yt_query": "신나는 한국 트로트 명곡 메들리", "lyric_style": "trot",
    },
    "세미트로트 / 뉴트로": {
        "mood": "경쾌하고 발랄한 흥", "bpm": 118, "key": "G Major", "root_midi": 67,
        "scale": [0, 2, 4, 7, 9, 11, 12], "chords": [[0, 4, 7], [7, 11, 14], [-3, 0, 4], [5, 9, 12]],
        "rhythm": "trot", "timbre": "synth_pop", "vibrato": 0.011, "yt_query": "신나는 세미트로트 뉴트로 노래 모음", "lyric_style": "trot",
    },
    "한국 록 / 모던 록": {
        "mood": "강렬하고 시원한 밴드 사운드", "bpm": 132, "key": "E Minor", "root_midi": 64,
        "scale": [0, 2, 3, 5, 7, 10, 12], "chords": [[0, 7, 12], [-4, 3, 8], [-2, 5, 10], [-5, 2, 7]],
        "rhythm": "rock", "timbre": "rock_drive", "vibrato": 0.005, "yt_query": "한국 록 모던록 밴드 명곡 모음", "lyric_style": "rock",
    },
    "K-힙합 / 랩 (트랩·붐뱁)": {
        "mood": "리드미컬하고 직설적인 그루브", "bpm": 92, "key": "D Minor", "root_midi": 62,
        "scale": [0, 2, 3, 5, 7, 8, 10, 12], "chords": [[0, 3, 7], [0, 3, 7], [-2, 2, 5], [-4, 0, 3]],
        "rhythm": "hiphop", "timbre": "sub_808", "vibrato": 0.002, "yt_query": "감성 한국 힙합 붐뱁 플레이리스트", "lyric_style": "hiphop",
    },
    "K-R&B / 소울": {
        "mood": "부드럽고 세련된 야간 그루브", "bpm": 84, "key": "Eb Major", "root_midi": 63,
        "scale": [0, 2, 4, 7, 9, 11, 12], "chords": [[2, 5, 9, 12], [7, 11, 14, 17], [0, 4, 7, 11], [-3, 0, 4, 7]],
        "rhythm": "rnb", "timbre": "ep_warm", "vibrato": 0.009, "yt_query": "새벽 감성 한국 R&B 소울 플레이리스트", "lyric_style": "rnb",
    },
    "어쿠스틱 인디 / 포크": {
        "mood": "따뜻하고 담백한 일상 감성", "bpm": 96, "key": "G Major", "root_midi": 67,
        "scale": [0, 2, 4, 5, 7, 9, 11, 12], "chords": [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [5, 9, 12]],
        "rhythm": "folk", "timbre": "acoustic", "vibrato": 0.005, "yt_query": "따뜻한 한국 어쿠스틱 인디 음악 모음", "lyric_style": "folk",
    },
    "시티팝 (한국형 레트로 드라이브)": {
        "mood": "네온 야경과 낭만적인 드라이브", "bpm": 108, "key": "F Major", "root_midi": 65,
        "scale": [0, 2, 4, 5, 7, 9, 11, 12], "chords": [[5, 9, 12, 16], [7, 11, 14, 17], [4, 7, 11, 14], [9, 12, 16, 19]],
        "rhythm": "dance", "timbre": "ep_warm", "vibrato": 0.006, "yt_query": "한국 시티팝 야경 드라이브 플레이리스트", "lyric_style": "citypop",
    },
    "7080 포크·통기타 가요": {
        "mood": "아련한 추억과 낭만", "bpm": 88, "key": "C Major", "root_midi": 60,
        "scale": [0, 2, 4, 5, 7, 9, 12], "chords": [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]],
        "rhythm": "folk", "timbre": "acoustic", "vibrato": 0.007, "yt_query": "7080 통기타 포크 명곡 모음", "lyric_style": "7080",
    },
    "국악 크로스오버 (퓨전 민요·판소리)": {
        "mood": "한국적 한과 신명이 어우러진 울림", "bpm": 98, "key": "D 평조(5음계)", "root_midi": 62,
        "scale": [0, 2, 5, 7, 9, 12], "chords": [[0, 5, 7], [2, 7, 9], [-3, 2, 5], [0, 5, 7]],
        "rhythm": "gugak", "timbre": "gugak_fusion", "vibrato": 0.016, "yt_query": "퓨전 국악 크로스오버 힐링 연주", "lyric_style": "gugak",
    },
    "차와 음악 · 로파이 카페 BGM": {
        "mood": "차 한 잔과 함께하는 평온한 휴식", "bpm": 80, "key": "F Major", "root_midi": 65,
        "scale": [0, 2, 4, 7, 9, 11, 12], "chords": [[0, 4, 7, 11], [-3, 0, 4, 7], [2, 5, 9, 12], [-5, -1, 2, 5]],
        "rhythm": "rnb", "timbre": "ep_warm", "vibrato": 0.004, "yt_query": "비 오는 날 차 마시며 듣는 한국 로파이 재즈 피아노", "lyric_style": "tea",
    },
}
DEFAULT_RADIOS = [
    {"name": "🍵 SomaFM Groove Salad (라운지·카페 칠)", "url": "https://ice1.somafm.com/groovesalad-128-mp3", "category": "차와 음악"},
    {"name": "🌿 SomaFM Lush (따뜻한 보컬·감성)", "url": "https://ice1.somafm.com/lush-128-mp3", "category": "감성"},
    {"name": "🎷 SomaFM Illinois Street Lounge (재즈 라운지)", "url": "https://ice1.somafm.com/illstreet-128-mp3", "category": "재즈"},
    {"name": "🌙 SomaFM Drone Zone (명상·다도 앰비언트)", "url": "https://ice1.somafm.com/dronezone-128-mp3", "category": "명상"},
    {"name": "🎹 Radio Paradise Mellow Mix (어쿠스틱·소프트)", "url": "https://stream.radioparadise.com/mellow-128", "category": "어쿠스틱"},
]

KR_RADIO_PORTALS = [
    {"name": "KBS 라디오 (콩)", "url": "https://radio.kbs.co.kr/"},
    {"name": "MBC 라디오 (미니)", "url": "https://mini.imbc.com/"},
    {"name": "SBS 라디오", "url": "https://www.sbs.co.kr/radio"},
    {"name": "EBS 라디오 (반디)", "url": "https://www.ebs.co.kr/radio"},
]

DEFAULT_YT_PRESETS = [
    {"label": "🍵 차와 음악 · 감성 피아노/발라드", "query": "차 한잔과 함께 듣는 한국 감성 발라드 피아노"},
    {"label": "🎶 최신 K-Pop · 드라이브 명곡", "query": "한국 가요 드라이브 히트곡 플레이리스트"},
    {"label": "🎤 트로트 · 세미트로트 흥겨운 모음", "query": "신나는 한국 트로트 명곡 연속듣기"},
    {"label": "🎸 7080 통기타 · 어쿠스틱 포크", "query": "7080 통기타 포크 명곡 연속듣기"},
    {"label": "🌃 한국 시티팝 · R&B 야경", "query": "한국 시티팝 R&B 밤 드라이브 모음"},
    {"label": "🍃 퓨전 국악 · 다도 명상", "query": "차 마실 때 듣는 퓨전 국악 힐링 음악"},
]

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus", ".webm"}

DEFAULT_ONLINE_TRACKS = [
    {"id": "onl-1", "title": "🎹 클래식 피아노 · 비발디/쇼팽 스트림 (Classical)", "url": "https://stream.radioparadise.com/mellow-128", "kind": "audio", "tag": "클래식·피아노"},
    {"id": "onl-2", "title": "🍵 로파이 · 카페 칠아웃 스트림 (Groove Salad)", "url": "https://ice1.somafm.com/groovesalad-128-mp3", "kind": "audio", "tag": "로파이·카페"},
    {"id": "onl-3", "title": "🎷 재즈 · 라운지 스트림 (Illinois Street)", "url": "https://ice1.somafm.com/illstreet-128-mp3", "kind": "audio", "tag": "재즈·라운지"},
    {"id": "onl-4", "title": "🌿 감성 보컬 · 드림팝 스트림 (Lush)", "url": "https://ice1.somafm.com/lush-128-mp3", "kind": "audio", "tag": "보컬·감성"},
    {"id": "onl-5", "title": "▶️ 유튜브 · 한국 감성 발라드 명곡 모음", "url": "https://www.youtube.com/results?search_query=%ED%95%9C%EA%B5%AD+%EA%B0%90%EC%84%B1+%EB%B0%9C%EB%9D%BC%EB%93%9C+%EB%AA%85%EA%B3%A1+%EB%AA%A8%EC%9D%8C", "kind": "youtube", "tag": "유튜브"},
]


class _KeepAliveClient:
    def __init__(self, host: str = "generativelanguage.googleapis.com"):
        self.host = host
        self._conn = None
        self._lock = threading.Lock()

    def post_json(self, path: str, headers: dict, payload: dict, timeout: int = 90) -> tuple[int, dict, str]:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        with self._lock:
            for attempt in range(2):
                try:
                    if self._conn is None:
                        self._conn = http.client.HTTPSConnection(self.host, timeout=timeout)
                    self._conn.request("POST", path, body=body, headers=headers)
                    resp = self._conn.getresponse()
                    raw = resp.read().decode("utf-8", errors="ignore")
                    return resp.status, {k.lower(): v for k, v in resp.getheaders()}, raw
                except Exception:
                    try:
                        if self._conn:
                            self._conn.close()
                    except Exception:
                        pass
                    self._conn = None
                    if attempt == 1:
                        raise
        return 500, {}, ""


GOOGLE_CLIENT = _KeepAliveClient()


def _default_state() -> dict:
    return {
        "genre": "한국 발라드 (감성 K-발라드)",
        "mood": "서정적·애틋한 감성",
        "topic": "비 오는 날 따뜻한 차 한 잔과 추억",
        "bpm": 74,
        "key": "C Major",
        "bars": 16,
        "lyrics": "[1절]\n창밖엔 조용히 밤비가 내리고\n따뜻한 찻잔에 온기가 번지네\n[후렴]\n그리운 이름 불러보는 이 밤에\n우리의 노래가 바람에 실려가네",
        "lyria_api_key_enc": "",
        "lyria_model": "lyria-3.5",
        "lyria_daily_budget_usd": 1.0,
        "lyria_spent_date": time.strftime("%Y-%m-%d"),
        "lyria_spent_usd": 0.0,
        "lyria_saved_usd": 0.0,
        "last_wav": "",
        "last_mid": "",
        "songs_history": [],
        "custom_radios": [],
        "local_music_dir": "",
        "local_tracks": [],
        "online_tracks": list(DEFAULT_ONLINE_TRACKS),
    }


def _load_state() -> dict:
    st = _default_state()
    saved = core.read_json_safe(STATE_PATH, {})
    for k, v in saved.items():
        st[k] = v
    today = time.strftime("%Y-%m-%d")
    if st.get("lyria_spent_date") != today:
        st["lyria_spent_date"] = today
        st["lyria_spent_usd"] = 0.0
    return st


def _save_state(st: dict) -> None:
    core.atomic_write_json(STATE_PATH, st)


def _get_genre_profile(genre_name: str) -> dict:
    if genre_name in K_GENRES:
        return K_GENRES[genre_name]
    g_l = (genre_name or "").lower()
    for k, v in K_GENRES.items():
        if k.lower() in g_l or any(tok in g_l for tok in k.lower().replace("(", " ").replace(")", " ").split() if len(tok) >= 2):
            return v
    return K_GENRES["한국 발라드 (감성 K-발라드)"]


def generate_genre_lyrics(genre: str = "", topic: str = "") -> dict:
    """선택한 한국 가요 장르의 운율·정서·섹션 구조에 맞춘 0원 한국어 자동 작사."""
    with LOCK:
        st = _load_state()
        g = (genre or st.get("genre") or "한국 발라드 (감성 K-발라드)").strip()
        tp = (topic or st.get("topic") or "오늘의 마음과 풍경").strip()
    prof = _get_genre_profile(g)
    style = prof["lyric_style"]

    templates = {
        "ballad": (
            f"[Intro - 잔잔한 피아노]\n{tp} 앞에 서서 조용히 숨을 고르네\n\n"
            f"[1절]\n말없이 지나간 계절의 끝자락에서\n{tp} 떠올리면 가슴이 먹먹해져 와\n"
            f"희미한 불빛 아래 남겨진 발자국마다\n아직도 네 온기가 그대로 남아 있어\n\n"
            f"[후렴]\n사랑했기에 더 아팠던 시간들\n{tp} 노래로 불러 보내는 이 밤\n"
            f"언젠가 다시 마주할 그날까지\n내 마음 한켠에 너를 간직할게"
        ),
        "kpop": (
            f"[Intro - 신스 비트]\nYeah, 느껴봐 지금 이 리듬 ({tp})\n\n"
            f"[1절]\n멈추지 마 시선을 돌려봐 눈앞이 빛나\n{tp} 향해 달려가는 순간 심장이 뛰잖아\n"
            f"어제보다 더 선명해진 우리의 스포트라이트\n\n"
            f"[후렴]\nTurn it up! 오늘 밤 주인공은 우리야\n{tp} 위로 날아올라 자유롭게 춤춰\n"
            f"One, two, three 다 같이 손을 들어 올려\n빛나는 이 밤을 끝없이 노래해"
        ),
        "trot": (
            f"[전주 - 신명나는 브라스]\n얼씨구 좋다! {tp} 한 번 불러보자~\n\n"
            f"[1절]\n세월아 가지 마라 청춘이 흘러가네\n{tp} 붙잡고서 찻잔 앞에 웃어보네\n"
            f"굽이굽이 돌아온 내 인생길 구비마다\n정 하나 믿고서 여기까지 왔건만\n\n"
            f"[후렴]\n아~ 아~ 님아 내 사랑아 {tp} 둥실 떴네\n좋다 좋아 인생 뭐 있나 오늘이 최고로세\n"
            f"쿵짝 쿵짝 박자 맞춰서 한판 신나게 놀아보세"
        ),
        "rock": (
            f"[Intro - 일렉 기타 리프]\n(카운트! 하나 둘 셋 넷!)\n\n"
            f"[1절]\n답답한 벽을 부수고 거친 바람을 맞아\n{tp} 향한 외침이 하늘 끝까지 울려 퍼져\n"
            f"넘어져도 다시 일어나 땀방울을 닦아내\n\n"
            f"[후렴]\n소리쳐 봐! 세상이 다 들리도록\n{tp} 밝혀줄 뜨거운 우리의 심장\n"
            f"후회 없이 달려간다 저 태양을 향해서"
        ),
        "hiphop": (
            f"[Intro - 808 베이스]\nCheck, 1-2, 이건 내 이야기 ({tp})\n\n"
            f"[Verse 1]\n새벽 공기를 가르며 적어 내려간 라임\n{tp} 위에서 증명해 냈지 나의 프라임 타임\n"
            f"남들 시선 따윈 접어두고 직진하는 페이스\n거친 비트 위에 새겨 놓는 나만의 트랙\n\n"
            f"[Hook]\nHands up, 흔들리지 않아 내 중심은 단단해\n{tp} 끝에서 웃는 건 결국 나일 테니까"
        ),
        "rnb": (
            f"[Intro - 일렉트릭 피아노]\nMmm, 늦은 밤 너와 나의 시간\n\n"
            f"[1절]\n은은한 조명 아래 흐르는 멜로디처럼\n{tp} 감싸 안은 공기마저 달콤하게 번져\n"
            f"서두르지 않아도 돼 우리 밤은 아직 기니까\n\n"
            f"[후렴]\nBaby, {tp} 속에 녹아드는 이 순간\n너의 숨결에 맞춰 천천히 스며들어\n말보다 깊은 눈빛으로 우릴 채워가"
        ),
        "folk": (
            f"[Intro - 통기타 아르페지오]\n살랑이는 바람결에 콧노래가 나오네\n\n"
            f"[1절]\n골목길 모퉁이 작은 찻집 창가에 앉아\n{tp} 바라보며 오늘 하루를 쉬어 가네\n"
            f"크지 않아도 괜찮아 소박한 웃음 하나면\n\n"
            f"[후렴]\n라랄라 가벼운 발걸음으로 걸어가자\n{tp} 함께라면 어디든 포근한 길이 될 테니"
        ),
        "citypop": (
            f"[Intro - 레트로 EP & 베이스]\n네온사인 번진 서울의 밤거리\n\n"
            f"[1절]\n라디오에서 흘러나온 익숙한 80년대 멜로디\n{tp} 스쳐 지나가는 자동차 불빛이 반짝여\n"
            f"창문을 살짝 열면 선선한 밤바람이 불어와\n\n"
            f"[후렴]\nMidnight drive, {tp} 따라 끝없이 달려가\n도시의 불빛 아래 우리만의 낭만을 켜 줘"
        ),
        "7080": (
            f"[Intro - 추억의 통기타]\n그 시절 강변에 노을이 지던 날\n\n"
            f"[1절]\n청바지에 통기타 메고 모였던 벤치 위\n{tp} 이야기하며 밤새워 부르던 노래들\n"
            f"세월은 흘렀어도 그 노래만은 맑고 푸르네\n\n"
            f"[후렴]\n아름답던 그 시절 {tp} 잊지 못해\n오늘도 나지막이 옛 노래를 흥얼거리네"
        ),
        "gugak": (
            f"[도입 - 대금과 장구]\n어허야 디여라~ {tp}에 바람이 부네\n\n"
            f"[1절]\n청산은 말이 없고 흐르는 물만 정다운데\n{tp} 품에 안고서 한 고비 넘어가누나\n"
            f"깊이 담긴 사연일랑 강물에 띄워 보내고\n\n"
            f"[후렴]\n에헤야 어허야 신명 나게 울려라\n{tp} 따라 춤추는 우리 가락 천지간에 퍼지네"
        ),
        "tea": (
            f"[차와 음악 - 로파이 피아노]\n김이 모락모락 피어오르는 따뜻한 찻잔\n\n"
            f"[1절]\n바쁜 하루를 잠시 내려놓고 숨을 쉬어\n{tp} 곁에 두고 잔잔한 선율에 마음을 기대네\n"
            f"창밖의 풍경도 오늘따라 느리게 흘러가\n\n"
            f"[후렴]\n한 모금의 여유, {tp}과 함께하는 이 평온\n아무 걱정 없이 지금 이 순간을 음미해"
        ),
    }
    lyrics = templates.get(style, templates["ballad"])
    with LOCK:
        st = _load_state()
        st["genre"] = g
        st["topic"] = tp
        st["mood"] = prof["mood"]
        st["bpm"] = prof["bpm"]
        st["key"] = prof["key"]
        st["lyrics"] = lyrics
        _save_state(st)
    return {
        "ok": True,
        "genre": g,
        "bpm": prof["bpm"],
        "key": prof["key"],
        "mood": prof["mood"],
        "lyrics": lyrics,
        "message": f"✍️ [{g}] 스타일 가사 작사 완료!",
    }


def _midi_to_hz(m: int) -> float:
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _korean_syllable_formant(ch: str) -> tuple[float, float]:
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        jung = ((code - 0xAC00) % (21 * 28)) // 28
        if jung in (0, 1, 2, 3):
            return 1.0, 1.35
        if jung in (4, 5, 6, 7):
            return 0.92, 1.22
        if jung in (8, 9, 10, 11):
            return 0.85, 1.08
        if jung in (13, 14, 15, 16):
            return 0.80, 0.98
        return 1.08, 1.48
    return 1.0, 1.25


def _render_free_wav(out_path: Path, genre_name: str, bpm: int, bars: int, lyrics: str = "", include_vocal: bool = True) -> float:
    prof = _get_genre_profile(genre_name)
    sr = 22050
    bpm = max(55, min(170, int(bpm or prof["bpm"])))
    bars = max(4, min(96, int(bars or 16)))
    sec = min(180.0, max(4.0, (bars * 4.0 * 60.0) / bpm))
    n = int(sr * sec)

    root = prof["root_midi"]
    scale = prof["scale"]
    chords = prof["chords"]
    rhythm = prof["rhythm"]
    timbre = prof["timbre"]
    vib_depth = prof["vibrato"]

    syllables = [ch for ch in re.sub(r"\[[^\]]*\]", "", lyrics or "") if ch.strip() and not ch.isspace()]
    if not syllables:
        syllables = list("아라리요노래해요")

    seed_val = int(hashlib.md5(f"{genre_name}|{lyrics[:40]}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_val)
    melody_notes = []
    for step in range(bars * 4):
        bar_idx = step // 4
        chord = chords[bar_idx % len(chords)]
        if step % 4 == 0:
            deg = chord[0]
        elif step % 4 == 2:
            deg = chord[min(1, len(chord) - 1)]
        else:
            deg = rng.choice(scale)
        melody_notes.append(_midi_to_hz(root + 12 + deg))

    beat_samples = max(1, int(sr * (60.0 / bpm)))
    samples = array.array("h")
    noise_state = 1234567

    for i in range(n):
        t = i / sr
        beat_idx = i // beat_samples
        bar_idx = beat_idx // 4
        beat_in_bar = beat_idx % 4
        pos_in_beat = (i % beat_samples) / beat_samples

        chord = chords[bar_idx % len(chords)]
        bass_hz = _midi_to_hz(root - 12 + chord[0])
        lead_hz = melody_notes[beat_idx % len(melody_notes)]

        drum = 0.0
        if rhythm in ("dance", "rock"):
            if pos_in_beat < 0.16:
                k_freq = 120.0 * math.exp(-18.0 * pos_in_beat) + 42.0
                drum += 0.30 * math.exp(-12.0 * pos_in_beat) * math.sin(2 * math.pi * k_freq * t)
            if beat_in_bar in (1, 3) and pos_in_beat < 0.14:
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.16 * math.exp(-18.0 * pos_in_beat) * nz
        elif rhythm == "trot":
            if beat_in_bar in (0, 2) and pos_in_beat < 0.18:
                k_freq = 105.0 * math.exp(-15.0 * pos_in_beat) + 46.0
                drum += 0.28 * math.exp(-10.0 * pos_in_beat) * math.sin(2 * math.pi * k_freq * t)
            elif beat_in_bar in (1, 3) and pos_in_beat < 0.12:
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.14 * math.exp(-20.0 * pos_in_beat) * nz
        elif rhythm == "hiphop":
            if beat_in_bar in (0, 2) and pos_in_beat < 0.25:
                k_freq = 95.0 * math.exp(-12.0 * pos_in_beat) + 36.0
                drum += 0.34 * math.exp(-6.0 * pos_in_beat) * math.sin(2 * math.pi * k_freq * t)
            if pos_in_beat < 0.06 or (0.5 <= pos_in_beat < 0.56):
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.07 * nz
        elif rhythm == "gugak":
            if beat_in_bar == 0 and pos_in_beat < 0.22:
                drum += 0.30 * math.exp(-9.0 * pos_in_beat) * math.sin(2 * math.pi * 88.0 * t)
            elif beat_in_bar == 2 and pos_in_beat < 0.12:
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.15 * math.exp(-22.0 * pos_in_beat) * nz
        else:
            if beat_in_bar == 0 and pos_in_beat < 0.18:
                drum += 0.18 * math.exp(-12.0 * pos_in_beat) * math.sin(2 * math.pi * 65.0 * t)

        chord_val = 0.0
        chord_env = math.exp(-1.6 * pos_in_beat) if timbre in ("piano_pad", "acoustic", "ep_warm") else math.exp(-2.8 * pos_in_beat)
        for c_deg in chord[:3]:
            cf = _midi_to_hz(root + c_deg)
            chord_val += math.sin(2 * math.pi * cf * t)
        chord_val /= max(1, len(chord[:3]))

        if timbre == "rock_drive":
            chord_val = math.tanh(chord_val * 2.4) * 0.22 * chord_env
        elif timbre == "brass_trot":
            chord_val = (0.7 * chord_val + 0.3 * math.sin(4 * math.pi * _midi_to_hz(root + chord[0]) * t)) * 0.20 * chord_env
        elif timbre == "gugak_fusion":
            chord_val = (0.8 * chord_val + 0.2 * math.sin(6 * math.pi * _midi_to_hz(root + chord[0]) * t)) * 0.18 * math.exp(-3.5 * pos_in_beat)
        else:
            chord_val = chord_val * 0.18 * chord_env

        bass_val = 0.18 * math.exp(-2.2 * pos_in_beat) * math.sin(2 * math.pi * bass_hz * t)

        vocal_val = 0.0
        if include_vocal:
            syl = syllables[beat_idx % len(syllables)]
            f1_mul, f2_mul = _korean_syllable_formant(syl)
            vib = 1.0 + vib_depth * math.sin(2 * math.pi * 5.4 * t)
            mel_env = math.sin(min(1.0, pos_in_beat * 6.0) * (math.pi / 2.0)) * math.exp(-1.9 * pos_in_beat)
            f0 = lead_hz * vib
            vocal_val = mel_env * (
                0.22 * math.sin(2 * math.pi * f0 * t)
                + 0.09 * math.sin(2 * math.pi * (f0 * f1_mul * 2.0) * t)
                + 0.05 * math.sin(2 * math.pi * (f0 * f2_mul * 3.0) * t)
            )

        val = max(-0.95, min(0.95, drum + chord_val + bass_val + vocal_val))
        samples.append(int(val * 32767))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())
    return round(sec, 1)


def _vlq(v: int) -> bytes:
    buf = [v & 0x7F]
    v >>= 7
    while v:
        buf.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(buf))


def _render_free_midi(out_path: Path, genre_name: str, bpm: int, bars: int, lyrics: str = "") -> None:
    prof = _get_genre_profile(genre_name)
    tpq = 480
    bpm = max(55, min(170, int(bpm or prof["bpm"])))
    bars = max(4, min(96, int(bars or 16)))
    tempo_us = int(60_000_000 / bpm)
    root = prof["root_midi"]
    scale = prof["scale"]
    chords = prof["chords"]
    seed_val = int(hashlib.md5(f"{genre_name}|{lyrics[:40]}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_val)

    t0 = bytearray(b"\x00\xFF\x51\x03" + tempo_us.to_bytes(3, "big"))
    for step in range(bars * 4):
        chord = chords[(step // 4) % len(chords)]
        deg = chord[0] if step % 4 == 0 else (chord[min(1, len(chord) - 1)] if step % 4 == 2 else rng.choice(scale))
        note = max(36, min(96, root + 12 + deg))
        t0.extend(_vlq(0) + bytes([0x90, note, 92]))
        t0.extend(_vlq(tpq) + bytes([0x80, note, 0]))
    t0.extend(b"\x00\xFF\x2F\x00")

    t1 = bytearray()
    for b_idx in range(bars):
        chord = chords[b_idx % len(chords)]
        c_notes = [max(36, min(84, root + d)) for d in chord[:3]]
        for cn in c_notes:
            t1.extend(_vlq(0) + bytes([0x91, cn, 64]))
        for idx, cn in enumerate(c_notes):
            t1.extend(_vlq(tpq * 4 if idx == 0 else 0) + bytes([0x81, cn, 0]))
    t1.extend(b"\x00\xFF\x2F\x00")

    hdr = b"MThd\x00\x00\x00\x06\x00\x01\x00\x02" + tpq.to_bytes(2, "big")
    trk0 = b"MTrk" + len(t0).to_bytes(4, "big") + bytes(t0)
    trk1 = b"MTrk" + len(t1).to_bytes(4, "big") + bytes(t1)
    out_path.write_bytes(hdr + trk0 + trk1)


def generate_free_song(genre: str = "", bpm: int = 0, bars: int = 0, lyrics: str = "", topic: str = "") -> dict:
    with LOCK:
        st = _load_state()
        g = (genre or st.get("genre") or "한국 발라드 (감성 K-발라드)").strip()
        prof = _get_genre_profile(g)
        b = int(bpm or st.get("bpm") or prof["bpm"])
        br = int(bars or st.get("bars") or 16)
        lyr = (lyrics if lyrics is not None and lyrics.strip() else st.get("lyrics") or "").strip()
        tp = (topic if topic is not None and topic.strip() else st.get("topic") or "").strip()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    wav_name = f"new_koogle_free_{stamp}.wav"
    mid_name = f"new_koogle_free_{stamp}.mid"
    dur = _render_free_wav(OUT_MUSIC_DIR / wav_name, g, b, br, lyrics=lyr, include_vocal=True)
    _render_free_midi(OUT_MUSIC_DIR / mid_name, g, b, br, lyrics=lyr)
    title = f"[0원 · {g.split('(')[0].strip()}] {tp[:14] or '작곡'}"
    with LOCK:
        st = _load_state()
        st["genre"], st["bpm"], st["bars"], st["key"], st["mood"] = g, b, br, prof["key"], prof["mood"]
        if lyr:
            st["lyrics"] = lyr
        if tp:
            st["topic"] = tp
        st["last_wav"], st["last_mid"] = wav_name, mid_name
        hist = st.get("songs_history") or []
        hist.insert(0, {"title": title, "wav": wav_name, "mid": mid_name, "dur": f"{dur}초", "genre": g})
        st["songs_history"] = hist[:20]
        _save_state(st)
    return {"ok": True, "title": title, "wav": wav_name, "mid": mid_name, "dur": dur, "message": f"🎵 [{g.split('(')[0].strip()}] 0원 무료 작곡 완료 ({wav_name}, {dur}초)"}


def generate_lyria_optimized(prompt: str = "", model_id: str = "", force_new: bool = False, genre: str = "", lyrics: str = "", approved: bool = False) -> dict:
    if approved is not True:
        return {"ok": False, "error": "유료 API 호출 승인 필요"}
    with LOCK:
        st = _load_state()
        mdl = model_id if model_id in LYRIA_MODELS else st.get("lyria_model", "lyria-3.5")
        blocked=updates.setting("m4")
        if "*" in blocked or mdl in blocked or mdl not in LYRIA_MODELS:
            return {"ok":False,"error":"지원 종료 모델이거나 업데이트 서명이 유효하지 않습니다."}
        api_key = core.vault_decrypt(st.get("lyria_api_key_enc") or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()
        budget = float(st.get("lyria_daily_budget_usd") or 1.0)
        spent = float(st.get("lyria_spent_usd") or 0.0)
        g = genre or st["genre"]
        prof = _get_genre_profile(g)
        lyr = (lyrics or st.get("lyrics") or "")[:300]
        norm_p = re.sub(r"\s+", " ", f"[Korean Music Genre:{g}][Mood:{prof['mood']}][BPM:{st['bpm']}][Key:{prof['key']}] {prompt} | Lyrics:{lyr}".strip())
    if not api_key:
        return {"ok": False, "error": "구글 Lyria API 키가 없습니다. 0원 무료 작곡을 사용하거나 API 키를 먼저 등록하세요."}
    ckey = hashlib.sha256(f"{mdl}|{norm_p}".encode("utf-8")).hexdigest()[:24]
    cache = core.read_json_safe(CACHE_PATH, {})
    if not force_new and ckey in cache and (OUT_MUSIC_DIR / cache[ckey]["file"]).exists():
        saved_usd = LYRIA_MODELS[mdl]["usd"]
        with LOCK:
            st = _load_state()
            st["lyria_saved_usd"] = round(float(st.get("lyria_saved_usd") or 0.0) + saved_usd, 4)
            st["last_wav"] = cache[ckey]["file"]
            _save_state(st)
        return {"ok": True, "cached": True, "file": cache[ckey]["file"], "message": f"⚡ [구글 {mdl} · 캐시 즉시 반환] 0원(${saved_usd:.2f} 절감)"}
    cost = LYRIA_MODELS[mdl]["usd"]
    if spent + cost > budget + 1e-9:
        return {"ok": False, "error": f"일일 예산(${budget:.2f}) 초과 차단 (현재 ${spent:.2f})"}

    with LYRIA_LOCK:
        slot = IN_FLIGHT.get(ckey)
        if slot:
            ev = slot["ev"]
            wait_only = True
        else:
            ev = threading.Event()
            slot = {"ev": ev, "res": None}
            IN_FLIGHT[ckey] = slot
            wait_only = False
    if wait_only:
        ev.wait(timeout=120)
        return slot["res"] or {"ok": False, "error": "동시 요청 대기 시간 초과"}

    try:
        with LOCK:
            st = _load_state()
            budget = float(st.get("lyria_daily_budget_usd", 0))
            spent = float(st.get("lyria_spent_usd", 0))
            if not (0 <= spent <= budget and spent + cost <= budget + 1e-9):
                res = {"ok": False, "error": "예산 초과 차단"}
                return res
            st["lyria_spent_usd"] = round(spent + cost, 4)
            _save_state(st)
        path = f"/v1beta/models/{quote(mdl)}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key, "Connection": "keep-alive"}
        payload = {"contents": [{"role": "user", "parts": [{"text": norm_p}]}]}
        status, _, raw = GOOGLE_CLIENT.post_json(path, headers, payload)
        if status != 200:
            res = {"ok": False, "error": f"구글 Lyria API 오류 (HTTP {status})"}
        else:
            data = json.loads(raw)
            b64 = ""
            for cand in data.get("candidates") or []:
                for part in (cand.get("content") or {}).get("parts") or []:
                    idata = part.get("inlineData") or part.get("inline_data") or {}
                    if idata.get("data"):
                        b64 = idata["data"]
                        break
                if b64:
                    break
            if not b64:
                res = {"ok": False, "error": "응답에 오디오 데이터가 없습니다."}
            else:
                fname = f"new_koogle_lyria_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}.wav"
                OUT_MUSIC_DIR.mkdir(parents=True, exist_ok=True)
                (OUT_MUSIC_DIR / fname).write_bytes(base64.b64decode(b64))
                cache[ckey] = {"file": fname, "model": mdl, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
                core.atomic_write_json(CACHE_PATH, cache)
                with LOCK:
                    st = _load_state()
                    st["last_wav"] = fname
                    _save_state(st)
                res = {"ok": True, "cached": False, "file": fname, "message": f"🎼 [구글 {mdl}] 생성 완료: {fname}"}
    except Exception as e:
        res = {"ok": False, "error": f"호출 실패: {e}"}
    finally:
        with LYRIA_LOCK:
            slot["res"] = res
            ev.set()
            IN_FLIGHT.pop(ckey, None)
    return res

_GENRE_META_JSON = json.dumps(
    {k: {"bpm": v["bpm"], "key": v["key"], "mood": v["mood"], "yt_query": v["yt_query"]} for k, v in K_GENRES.items()},
    ensure_ascii=False,
)
_DEFAULT_RADIOS_JSON = json.dumps(DEFAULT_RADIOS, ensure_ascii=False)
_KR_PORTALS_JSON = json.dumps(KR_RADIO_PORTALS, ensure_ascii=False)

def _audio_mime(ext: str) -> str:
    return {
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".opus": "audio/opus",
        ".webm": "audio/webm",
    }.get(ext.lower(), "application/octet-stream")


def scan_local_music_dir(dir_path: str) -> dict:
    raw_dir = (dir_path or "").strip()
    if not raw_dir:
        return {"ok": False, "error": "로컬 음악 폴더 경로를 입력해 주세요."}
    try:
        target = Path(raw_dir).expanduser().resolve()
    except Exception as e:
        return {"ok": False, "error": f"잘못된 경로입니다: {e}"}
    if not target.exists() or not target.is_dir():
        return {"ok": False, "error": f"존재하지 않는 폴더입니다: {target}"}
    tracks = []
    try:
        for root, _, files in os.walk(target):
            for fn in sorted(files):
                ext = Path(fn).suffix.lower()
                if ext in AUDIO_EXTS:
                    fp = Path(root) / fn
                    try:
                        sz_kb = round(fp.stat().st_size / 1024.0, 1)
                    except Exception:
                        sz_kb = 0.0
                    tracks.append({
                        "name": fp.stem,
                        "filename": fn,
                        "path": str(fp),
                        "ext": ext,
                        "size_kb": sz_kb,
                    })
                    if len(tracks) >= 300:
                        break
            if len(tracks) >= 300:
                break
    except Exception as e:
        return {"ok": False, "error": f"폴더 스캔 오류: {e}"}
    with LOCK:
        st = _load_state()
        st["local_music_dir"] = str(target)
        st["local_tracks"] = tracks
        _save_state(st)
    return {"ok": True, "dir": str(target), "count": len(tracks), "tracks": tracks, "message": f"📂 로컬 음악 {len(tracks)}곡 스캔 완료"}


_DEFAULT_ONLINE_TRACKS_JSON = json.dumps(DEFAULT_ONLINE_TRACKS, ensure_ascii=False)

_YT_PRESETS_JSON = json.dumps(DEFAULT_YT_PRESETS, ensure_ascii=False)
_GENRE_OPTIONS_HTML = "".join(f'<option value="{g}">{g}</option>' for g in K_GENRES.keys())

HTML_M4 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 4 AI 음악 & 차와 음악</title>
<style>{core.COMMON_CSS}
.tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}}
.tab{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:10px;padding:8px 14px;cursor:pointer;font-size:13px;font-weight:600}}
.tab.active{{background:#2563eb;color:#fff;border-color:#60a5fa}}
.player-card{{background:linear-gradient(135deg,#0c1934,#0a1326);border:1px solid #35589c;border-radius:14px;padding:14px 16px;margin-top:8px;box-shadow:0 8px 24px rgba(0,0,0,.35)}}
.player-top{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}}
.track-name{{font-size:14.5px;font-weight:700;color:#ffffff}}
.track-status{{font-size:12px;padding:3px 10px;border-radius:999px;background:#162d59;color:#93c5fd;border:1px solid #3b82f6;font-weight:600}}
.track-status.playing{{background:#14532d;color:#86efac;border-color:#22c55e}}
.player-ctrl{{display:flex;flex-wrap:wrap;align-items:center;gap:8px}}
.p-btn{{background:#1d4ed8;color:#ffffff;border:1px solid #60a5fa;border-radius:10px;padding:8px 14px;font-weight:700;font-size:13px;cursor:pointer}}
.p-btn:hover{{background:#2563eb}}
.p-btn.sec{{background:#162442;color:#f1f5f9;border-color:#3b558a}}
.p-btn.sec:hover{{background:#1e335c}}
.p-btn.on{{background:#15803d;border-color:#4ade80;color:#ffffff}}
.seek-wrap{{flex:1;min-width:200px;display:flex;align-items:center;gap:10px}}
.p-range{{-webkit-appearance:none;appearance:none;width:100%;height:8px;border-radius:999px;background:#1e325c;outline:none;cursor:pointer;border:1px solid #35589c;padding:0}}
.p-range::-webkit-slider-thumb{{-webkit-appearance:none;appearance:none;width:16px;height:16px;border-radius:50%;background:#60a5fa;border:2px solid #ffffff;cursor:pointer}}
.p-range::-moz-range-thumb{{width:16px;height:16px;border-radius:50%;background:#60a5fa;border:2px solid #ffffff;cursor:pointer}}
.time-txt{{font-family:ui-monospace,monospace;font-size:13px;font-weight:700;color:#f8fafc;min-width:102px;text-align:right}}
.vol-wrap{{display:flex;align-items:center;gap:6px;min-width:130px;color:#e2e8f0;font-size:12.5px;font-weight:600}}
.hist-row{{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:7px 10px;border-bottom:1px solid #1e325c;background:#0a1326;border-radius:8px;margin-bottom:6px}}
.hist-row:hover{{background:#12203d}}
.tea-grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
@media(max-width:900px){{.tea-grid{{grid-template-columns:1fr}}}}
.yt-box{{width:100%;min-height:170px;background:#050b18;border:1px solid #2b447a;border-radius:12px;padding:16px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:#cbd5e1;font-size:13px;text-align:center}}
.chip-btn{{background:#162442;color:#dbeafe;border:1px solid #2f4c85;border-radius:999px;padding:5px 11px;font-size:12px;cursor:pointer}}
.chip-btn:hover{{background:#1d4ed8;color:#fff}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🎵 뉴 쿠글 · 모듈 4 AI 음악 & 차와 음악 (v{M4_VERSION})</strong>
<span class="badge" style="color:#4ade80">한국 가요 12장르 작사·작곡 + 유튜브·라디오</span></div>
<div class="row">
<span id="tea-timer-badge" class="badge" title="차와 음악 티타임 자동 종료 타이머">🍵 타이머: 꺼짐</span>
<button type="button" onclick="document.getElementById('lyria-modal').hidden=false">🎼 구글 Lyria(선택)</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>

<div class="tabs">
  <button type="button" id="tbtn-compose" class="tab active" onclick="swTab('compose')">🎹 한국 가요 작사·작곡</button>
  <button type="button" id="tbtn-offline" class="tab" onclick="swTab('offline')">💿 오프라인 음악 플레이어</button>
  <button type="button" id="tbtn-online" class="tab" onclick="swTab('online')">🌐 온라인 음악 플레이어</button>
  <button type="button" id="tbtn-tea" class="tab" onclick="swTab('tea')">🍵 차와 음악 (유튜브 · 라디오)</button>
</div>

<div id="tab-compose">
<div class="panel">
<div class="row" style="margin-bottom:8px;flex-wrap:wrap">
  <label class="badge">장르
    <select id="m-genre" onchange="onGenreChange()" style="min-width:230px">{_GENRE_OPTIONS_HTML}</select>
  </label>
  <span id="m-key-badge" class="badge">C Major · 서정적·애틋한 감성</span>
  <label class="badge">BPM <input id="m-bpm" type="number" value="74" min="55" max="170" style="width:66px"></label>
  <label class="badge">마디 <input id="m-bars" type="number" value="16" min="4" max="96" style="width:62px"></label>
</div>
<div class="row" style="margin-bottom:8px">
  <input id="m-topic" type="text" style="flex:1" placeholder="노래 주제·키워드 입력 (예: 비 오는 날 따뜻한 차 한 잔, 첫사랑, 밤바다 드라이브)">
  <button type="button" class="sec" onclick="genLyrics()">✍️ 장르 맞춤 작사</button>
  <button type="button" class="primary" onclick="genFree()">🎵 0원 무료 작곡</button>
  <button type="button" class="green" onclick="dl('wav')">📥 WAV</button>
  <button type="button" class="sec" onclick="dl('mid')">🎼 MIDI</button>
</div>
<textarea id="m-lyrics" rows="5" style="width:100%;font-size:13px;line-height:1.55;margin-bottom:8px" placeholder="[1절] / [후렴] 가사를 직접 쓰거나 [✍️ 장르 맞춤 작사]를 눌러 보세요."></textarea>

<audio id="player" preload="metadata" style="display:none"></audio>
<div class="player-card">
  <div class="player-top">
    <div id="p-title" class="track-name">🎶 곡을 선택하거나 [0원 무료 작곡]을 눌러 주세요</div>
    <span id="p-stat" class="track-status">대기 중</span>
  </div>
  <div class="player-ctrl">
    <button type="button" id="p-play" class="p-btn" onclick="togglePlay()">▶ 재생</button>
    <button type="button" class="p-btn sec" onclick="stopPlay()">⏹ 정지</button>
    <button type="button" class="p-btn sec" onclick="skipSec(-5)">⏮ 5초</button>
    <button type="button" class="p-btn sec" onclick="skipSec(5)">⏭ 5초</button>
    <button type="button" id="p-loop" class="p-btn sec" onclick="toggleLoop()">🔁 반복 OFF</button>
    <div class="seek-wrap">
      <input id="p-seek" class="p-range" type="range" min="0" max="1000" value="0" oninput="seekTo(this.value)">
      <span id="p-time" class="time-txt">00:00 / 00:00</span>
    </div>
    <div class="vol-wrap">
      <span>🔊</span>
      <input id="p-vol" class="p-range" type="range" min="0" max="100" value="85" oninput="setVol(this.value)" style="width:82px">
      <span id="p-vol-txt">85%</span>
    </div>
  </div>
</div>
</div>
<div class="panel"><strong>📂 최근 생성곡 (클릭하여 바로 재생)</strong><div id="hist" style="margin-top:8px;font-size:13px"></div></div>
</div>


<div id="tab-offline" hidden>
<div class="panel">
  <div class="row" style="justify-content:space-between;flex-wrap:wrap;margin-bottom:8px">
    <strong>💿 오프라인 음악 플레이어 (내 PC 음악 파일 · 폴더 바로 재생)</strong>
    <span id="off-count" class="badge">0곡</span>
  </div>
  <div class="row" style="margin-bottom:8px;flex-wrap:wrap">
    <label class="p-btn" style="display:inline-flex;align-items:center;gap:5px;cursor:pointer">
      📁 내 PC 파일 열기 (MP3·WAV·FLAC)
      <input id="off-file-inp" type="file" accept="audio/*" multiple style="display:none" onchange="loadBrowserFiles(this.files)">
    </label>
    <label class="p-btn sec" style="display:inline-flex;align-items:center;gap:5px;cursor:pointer">
      📂 내 PC 폴더 통째로 열기
      <input id="off-dir-inp" type="file" webkitdirectory multiple style="display:none" onchange="loadBrowserFiles(this.files)">
    </label>
    <button type="button" class="sec" onclick="importGeneratedToOffline()">🎹 내가 작곡한 곡 불러오기</button>
    <button type="button" class="sec" onclick="clearBrowserOffline()">✕ 목록 비우기</button>
  </div>
  <div class="row" style="margin-bottom:10px">
    <input id="off-dir-path" type="text" style="flex:1" placeholder="PC 로컬 음악 폴더 경로 저장/스캔 (예: ~/Music 또는 /home/user/음악)">
    <button type="button" class="primary" onclick="scanLocalDir()">🔍 폴더 스캔·저장</button>
  </div>

  <audio id="off-au" preload="metadata" style="display:none"></audio>
  <div class="player-card" style="margin-bottom:10px">
    <div class="player-top">
      <div id="off-title" class="track-name">💿 재생할 오프라인 음악을 선택해 주세요</div>
      <span id="off-stat" class="track-status">대기 중</span>
    </div>
    <div class="player-ctrl">
      <button type="button" class="p-btn sec" onclick="offPrev()">⏮ 이전곡</button>
      <button type="button" id="off-play" class="p-btn" onclick="offTogglePlay()">▶ 재생</button>
      <button type="button" class="p-btn sec" onclick="offStop()">⏹ 정지</button>
      <button type="button" class="p-btn sec" onclick="offNext()">⏭ 다음곡</button>
      <button type="button" id="off-shuf" class="p-btn sec" onclick="offToggleShuffle()">🔀 셔플 OFF</button>
      <button type="button" id="off-rep" class="p-btn on" onclick="offToggleRepeat()">🔁 전체반복</button>
      <div class="seek-wrap">
        <input id="off-seek" class="p-range" type="range" min="0" max="1000" value="0" oninput="offSeek(this.value)">
        <span id="off-time" class="time-txt">00:00 / 00:00</span>
      </div>
      <div class="vol-wrap">
        <span>🔊</span>
        <input id="off-vol" class="p-range" type="range" min="0" max="100" value="85" oninput="offSetVol(this.value)" style="width:82px">
        <span id="off-vol-txt">85%</span>
      </div>
    </div>
  </div>
  <div id="off-list" style="max-height:320px;overflow:auto"></div>
</div>
</div>

<div id="tab-online" hidden>
<div class="panel">
  <div class="row" style="justify-content:space-between;flex-wrap:wrap;margin-bottom:8px">
    <strong>🌐 온라인 음악 플레이어 (실시간 오디오 스트림 · 유튜브 재생목록)</strong>
    <span id="onl-count" class="badge">0곡</span>
  </div>
  <div class="row" style="margin-bottom:8px;flex-wrap:wrap">
    <input id="onl-add-title" type="text" style="width:170px" placeholder="곡/채널 제목">
    <input id="onl-add-url" type="text" style="flex:1" placeholder="온라인 오디오(.mp3/.ogg/스트림) 또는 유튜브 URL (https://...)">
    <input id="onl-add-tag" type="text" style="width:100px" placeholder="장르/태그">
    <button type="button" class="primary" onclick="addOnlineTrack()">+ 플레이리스트 추가</button>
  </div>

  <audio id="onl-au" preload="none" style="display:none"></audio>
  <div class="player-card" style="margin-bottom:10px">
    <div class="player-top">
      <div id="onl-title" class="track-name">🌐 재생할 온라인 스트림이나 트랙을 선택해 주세요</div>
      <span id="onl-stat" class="track-status">대기 중</span>
    </div>
    <div class="player-ctrl">
      <button type="button" class="p-btn sec" onclick="onlPrev()">⏮ 이전</button>
      <button type="button" id="onl-play" class="p-btn" onclick="onlTogglePlay()">▶ 재생</button>
      <button type="button" class="p-btn sec" onclick="onlStop()">⏹ 정지</button>
      <button type="button" class="p-btn sec" onclick="onlNext()">⏭ 다음</button>
      <button type="button" id="onl-shuf" class="p-btn sec" onclick="onlToggleShuffle()">🔀 셔플 OFF</button>
      <div class="vol-wrap">
        <span>🔊</span>
        <input id="onl-vol" class="p-range" type="range" min="0" max="100" value="85" oninput="onlSetVol(this.value)" style="width:90px">
        <span id="onl-vol-txt">85%</span>
      </div>
    </div>
  </div>
  <div id="onl-list" style="max-height:320px;overflow:auto"></div>
</div>
</div>

<div id="tab-tea" hidden>
<div class="panel" style="margin-bottom:10px">
  <div class="row" style="justify-content:space-between;flex-wrap:wrap">
    <strong>🍵 차와 음악 — 언제나 즐기는 나만의 휴식 라운지</strong>
    <div class="row">
      <span class="badge">티타임 자동 정지:</span>
      <button type="button" class="chip-btn" onclick="setTeaTimer(15)">15분</button>
      <button type="button" class="chip-btn" onclick="setTeaTimer(30)">30분</button>
      <button type="button" class="chip-btn" onclick="setTeaTimer(60)">60분</button>
      <button type="button" class="chip-btn" onclick="setTeaTimer(0)">해제</button>
    </div>
  </div>
</div>
<div class="tea-grid">
  <div class="panel">
    <strong>📻 인터넷 라디오 & 국내 방송 연결</strong>
    <audio id="radio-au" preload="none" style="display:none"></audio>
    <div class="player-card" style="margin-bottom:10px">
      <div class="player-top">
        <div id="r-title" class="track-name">📻 라디오 채널을 선택해 주세요</div>
        <span id="r-stat" class="track-status">대기 중</span>
      </div>
      <div class="player-ctrl">
        <button type="button" id="r-play" class="p-btn" onclick="toggleRadio()">▶ 라디오 켜기</button>
        <button type="button" class="p-btn sec" onclick="stopRadio()">⏹ 끄기</button>
        <div class="vol-wrap"><span>🔊</span><input id="r-vol" class="p-range" type="range" min="0" max="100" value="80" oninput="setRadioVol(this.value)" style="width:90px"></div>
      </div>
    </div>
    <div id="radio-list" style="margin-bottom:10px"></div>
    <div class="row" style="margin-bottom:8px">
      <input id="r-add-name" type="text" placeholder="채널명" style="width:110px">
      <input id="r-add-url" type="text" placeholder="라디오 스트림 URL (https://...)" style="flex:1">
      <button type="button" class="sec" onclick="addRadio()">+ 추가</button>
    </div>
    <div style="font-size:12px;color:#93c5fd;margin-bottom:6px"><b>🇰🇷 국내 지상파 라디오 공식 웹 플레이어</b></div>
    <div id="kr-portals" class="row" style="flex-wrap:wrap"></div>
  </div>

  <div class="panel">
    <strong>▶️ 유튜브 음악 감상실 (URL 바로 재생 & 장르 추천)</strong>
    <div class="row" style="margin:8px 0">
      <input id="yt-inp" type="text" style="flex:1" placeholder="유튜브 URL, 영상 ID 또는 검색어 입력..." onkeydown="if(event.key==='Enter')openYtInput()">
      <button type="button" class="primary" onclick="openYtInput()">▶ 재생/검색</button>
      <button type="button" class="sec" onclick="openYtGenreSearch()">🔍 현재 장르 추천</button>
    </div>
    <div id="yt-presets" class="row" style="flex-wrap:wrap;margin-bottom:10px"></div>
    <div id="yt-wrap" class="yt-box">
      <div>🍵 차 한 잔과 함께 듣고 싶은 테마를 누르거나, 위 입력창에 유튜브 URL·검색어를 입력해 주세요.</div>
      <div style="font-size:12px;color:#94a3b8">저작권 차단 없는 유튜브 공식 플레이어 탭으로 바로 연결됩니다.</div>
    </div>
    <div class="row" style="margin-top:8px;justify-content:space-between">
      <span id="yt-now" class="badge">대기 중</span>
      <button type="button" id="yt-ext-btn" class="sec" onclick="openYtExternal()" hidden>↗ 유튜브 다시 열기</button>
    </div>
  </div>
</div>
</div>
</div>

<div id="lyria-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🎼 구글 Lyria (선택·유료 API · 캐시/예산 가드)</strong><button type="button" onclick="document.getElementById('lyria-modal').hidden=true">닫기</button></div>
<div class="row" style="margin-bottom:8px"><input id="ly-key" type="password" style="flex:1" placeholder="Gemini API 키 (ENC1 암호화 저장)"><input id="ly-bud" type="number" step="0.1" value="1.0" style="width:90px" title="일일 예산($)"><button type="button" onclick="saveLy()">키/예산 저장</button></div>
<div class="row"><input id="ly-p" type="text" style="flex:1" placeholder="추가 분위기 프롬프트 입력 (선택한 장르·가사 자동 포함)"><button type="button" class="primary" onclick="runLy()">생성</button></div></div></div>

<script>{core.COMMON_TIP_AND_HELP_JS}
const GENRE_META={_GENRE_META_JSON};
const DEFAULT_RADIOS={_DEFAULT_RADIOS_JSON};
const KR_PORTALS={_KR_PORTALS_JSON};
const YT_PRESETS={_YT_PRESETS_JSON};
let LAST_W='', LAST_M='', CUR_RADIO_URL='', CUR_YT_EXT='', TEA_TID=null, TEA_END=0;
const au=document.getElementById('player');
const rau=document.getElementById('radio-au');
au.volume=0.85; rau.volume=0.80;
function hdr(){{return {{'Content-Type':'application/json'}};}}
function swTab(name){{
  ['compose','offline','online','tea'].forEach(t=>{{
    document.getElementById('tab-'+t).hidden=(name!==t);
    document.getElementById('tbtn-'+t).classList.toggle('active',name===t);
  }});
}}
function stopAllAudioExcept(keep){{
  if(keep!=='compose'){{au.pause();syncPlayerUI();}}
  if(keep!=='radio'){{stopRadio();}}
  if(keep!=='offline'){{offAu.pause();syncOffUI();}}
  if(keep!=='online'){{onlAu.pause();syncOnlUI();}}
}}
function onGenreChange(){{
  const g=document.getElementById('m-genre').value;
  const m=GENRE_META[g];
  if(m){{
    document.getElementById('m-bpm').value=m.bpm;
    document.getElementById('m-key-badge').textContent=`${{m.key}} · ${{m.mood}}`;
  }}
}}
function fmtSec(s){{if(!isFinite(s)||s<0)return '00:00';const m=Math.floor(s/60),r=Math.floor(s%60);return String(m).padStart(2,'0')+':'+String(r).padStart(2,'0');}}
function syncPlayerUI(){{
  const pb=document.getElementById('p-play'), st=document.getElementById('p-stat');
  if(au.paused){{pb.textContent='▶ 재생';st.textContent=au.src?(au.currentTime>0?'⏸ 일시정지':'준비 완료'):'대기 중';st.className='track-status';}}
  else{{pb.textContent='⏸ 일시정지';st.textContent='🎵 재생 중';st.className='track-status playing';}}
  const dur=isFinite(au.duration)&&au.duration>0?au.duration:0;
  const cur=isFinite(au.currentTime)?au.currentTime:0;
  document.getElementById('p-time').textContent=fmtSec(cur)+' / '+fmtSec(dur);
  document.getElementById('p-seek').value=dur?Math.round((cur/dur)*1000):0;
}}
au.addEventListener('timeupdate',syncPlayerUI);
au.addEventListener('loadedmetadata',syncPlayerUI);
au.addEventListener('play',syncPlayerUI);
au.addEventListener('pause',syncPlayerUI);
au.addEventListener('ended',syncPlayerUI);
function playFile(fname,title,autoPlay){{
  if(!fname)return;
  LAST_W=fname;
  au.src='/api/m4/dl?file='+encodeURIComponent(fname);
  document.getElementById('p-title').textContent='🎵 '+(title||fname);
  syncPlayerUI();
  if(autoPlay){{stopAllAudioExcept('compose');au.play().catch(()=>{{}});}}
}}
function togglePlay(){{
  if(!au.src){{if(LAST_W)playFile(LAST_W,LAST_W,true);else toast('먼저 작곡을 실행하거나 곡을 선택하세요.');return;}}
  if(au.paused){{stopAllAudioExcept('compose');au.play().catch(e=>toast('재생 실패: '+e.message));}}else au.pause();
}}
function stopPlay(){{au.pause();au.currentTime=0;syncPlayerUI();}}
function skipSec(d){{if(!au.src)return;au.currentTime=Math.max(0,Math.min(au.duration||0,(au.currentTime||0)+d));syncPlayerUI();}}
function seekTo(v){{if(!au.duration)return;au.currentTime=(Number(v)/1000)*au.duration;syncPlayerUI();}}
function setVol(v){{au.volume=Math.max(0,Math.min(1,Number(v)/100));document.getElementById('p-vol-txt').textContent=v+'%';}}
function toggleLoop(){{au.loop=!au.loop;const b=document.getElementById('p-loop');b.textContent=au.loop?'🔁 반복 ON':'🔁 반복 OFF';b.className='p-btn '+(au.loop?'on':'sec');}}

async function genLyrics(){{
  toast('장르 맞춤 가사 작사 중...');
  const d=await apiJson('/api/m4/lyrics',{{method:'POST',headers:hdr(),body:JSON.stringify({{genre:document.getElementById('m-genre').value,topic:document.getElementById('m-topic').value}})}});
  document.getElementById('m-lyrics').value=d.lyrics||'';
  document.getElementById('m-bpm').value=d.bpm||92;
  document.getElementById('m-key-badge').textContent=`${{d.key}} · ${{d.mood}}`;
  toast(d.message);
}}
async function genFree(){{
  toast('선택한 장르·가사로 0원 무료 작곡 중...');
  const d=await apiJson('/api/m4/free',{{method:'POST',headers:hdr(),body:JSON.stringify({{genre:document.getElementById('m-genre').value,bpm:Number(document.getElementById('m-bpm').value),bars:Number(document.getElementById('m-bars').value),lyrics:document.getElementById('m-lyrics').value,topic:document.getElementById('m-topic').value}})}});
  toast(d.message);await load();if(d.wav)playFile(d.wav,d.title||d.wav,true);
}}
function dl(k){{const f=k==='wav'?LAST_W:LAST_M;if(!f){{toast('먼저 작곡을 실행하세요.');return;}}location.href='/api/m4/dl?file='+encodeURIComponent(f)+'&attach=1';}}
async function saveLy(){{await apiJson('/api/m4/lyria_cfg',{{method:'POST',headers:hdr(),body:JSON.stringify({{api_key:document.getElementById('ly-key').value,budget:Number(document.getElementById('ly-bud').value)}})}});toast('저장 완료');}}
async function runLy(){{if(!confirm("유료 API 호출 및 외부 전송을 승인합니까?"))return;try{{const d=await apiJson('/api/m4/lyria_gen',{{method:'POST',headers:hdr(),body:JSON.stringify({{approved:true,prompt:document.getElementById('ly-p').value,genre:document.getElementById('m-genre').value,lyrics:document.getElementById('m-lyrics').value}})}});toast(d.message);await load();if(d.file)playFile(d.file,d.file,true);}}catch(e){{toast(e.message);}}}}

function renderRadios(customs){{
  const list=[...DEFAULT_RADIOS,...(customs||[])];
  document.getElementById('radio-list').innerHTML=list.map(r=>`<div class="hist-row"><div><b>${{esc(r.name)}}</b> <span class="badge">${{esc(r.category||'라디오')}}</span></div><button type="button" class="p-btn" style="padding:4px 10px;font-size:12px" onclick="playRadio('${{esc(r.url)}}','${{esc(r.name)}}')">▶ 듣기</button></div>`).join('');
  document.getElementById('kr-portals').innerHTML=KR_PORTALS.map(p=>`<button type="button" class="chip-btn" onclick="window.open('${{esc(p.url)}}','_blank','noopener,noreferrer')">📻 ${{esc(p.name)}}</button>`).join('');
}}
function playRadio(url,name){{
  stopAllAudioExcept('radio');
  CUR_RADIO_URL=url;
  rau.src=url;
  document.getElementById('r-title').textContent='📻 '+name;
  document.getElementById('r-stat').textContent='연결 중...';
  rau.play().then(()=>{{document.getElementById('r-stat').textContent='📻 생방송 중';document.getElementById('r-stat').className='track-status playing';document.getElementById('r-play').textContent='⏸ 일시정지';}}).catch(()=>{{document.getElementById('r-stat').textContent='재생 불가(스트림 확인)';}});
}}
function toggleRadio(){{
  if(!CUR_RADIO_URL){{playRadio(DEFAULT_RADIOS[0].url,DEFAULT_RADIOS[0].name);return;}}
  if(rau.paused){{stopAllAudioExcept('radio');rau.play().then(()=>{{document.getElementById('r-stat').textContent='📻 생방송 중';document.getElementById('r-stat').className='track-status playing';document.getElementById('r-play').textContent='⏸ 일시정지';}}).catch(()=>{{}});}}
  else{{rau.pause();document.getElementById('r-stat').textContent='⏸ 일시정지';document.getElementById('r-stat').className='track-status';document.getElementById('r-play').textContent='▶ 라디오 켜기';}}
}}
function stopRadio(){{rau.pause();rau.removeAttribute('src');document.getElementById('r-stat').textContent='대기 중';document.getElementById('r-stat').className='track-status';document.getElementById('r-play').textContent='▶ 라디오 켜기';}}
function setRadioVol(v){{rau.volume=Math.max(0,Math.min(1,Number(v)/100));}}
async function addRadio(){{
  const name=document.getElementById('r-add-name').value.trim()||'내 라디오';
  const url=document.getElementById('r-add-url').value.trim();
  if(!url)return toast('라디오 스트림 URL을 입력해 주세요.');
  try{{await apiJson('/api/m4/radio_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{name,url}})}});document.getElementById('r-add-name').value='';document.getElementById('r-add-url').value='';toast('라디오 채널 추가됨');load();}}catch(e){{toast(e.message);}}
}}

function renderYtPresets(){{
  const box=document.getElementById('yt-presets');
  box.textContent='';
  YT_PRESETS.forEach(p=>{{
    const b=document.createElement('button');
    b.type='button'; b.className='chip-btn'; b.textContent=p.label;
    b.onclick=()=>searchYt(p.query);
    box.appendChild(b);
  }});
}}
function searchYt(q){{
  CUR_YT_EXT=q;
  document.getElementById('yt-wrap').textContent='🔍 유튜브 음악 검색: '+q;
  document.getElementById('yt-now').textContent='🔍 유튜브 검색: '+q;
  document.getElementById('yt-ext-btn').hidden=false;
  window.open('https://www.youtube.com/results?search_query='+encodeURIComponent(q),'_blank','noopener,noreferrer');
}}
function openYtInput(){{
  const v=document.getElementById('yt-inp').value.trim();
  if(!v)return toast('유튜브 검색어나 곡명을 입력해 주세요.');
  searchYt(v);
}}
function openYtGenreSearch(){{
  const g=document.getElementById('m-genre').value;
  const m=GENRE_META[g];
  searchYt((m&&m.yt_query)||g+' 명곡 모음');
}}
function openYtExternal(){{
  if(CUR_YT_EXT)window.open('https://www.youtube.com/results?search_query='+encodeURIComponent(CUR_YT_EXT),'_blank','noopener,noreferrer');
}}

function setTeaTimer(mins){{
  if(TEA_TID){{clearInterval(TEA_TID);TEA_TID=null;}}
  if(!mins){{document.getElementById('tea-timer-badge').textContent='🍵 타이머: 꺼짐';toast('타이머 해제됨');return;}}
  TEA_END=Date.now()+mins*60000;
  toast(`🍵 ${{mins}}분 후 음악이 자동 정지됩니다.`);
  const tick=()=>{{
    const rem=Math.max(0,Math.ceil((TEA_END-Date.now())/1000));
    if(rem<=0){{clearInterval(TEA_TID);TEA_TID=null;stopAllAudioExcept('');document.getElementById('tea-timer-badge').textContent='🍵 타이머: 완료';toast('🍵 티타임이 종료되어 음악을 정지했습니다.');return;}}
    const mm=Math.floor(rem/60),ss=rem%60;
    document.getElementById('tea-timer-badge').textContent=`🍵 남은 시간 ${{mm}}:${{String(ss).padStart(2,'0')}}`;
  }};
  tick();TEA_TID=setInterval(tick,1000);
}}


const offAu=document.getElementById('off-au');
const onlAu=document.getElementById('onl-au');
offAu.volume=0.85; onlAu.volume=0.85;
let OFF_BROWSER_TRACKS=[], OFF_SERVER_TRACKS=[], OFF_ALL=[], OFF_IDX=-1, OFF_SHUF=false, OFF_REP='all';
let ONL_TRACKS=[], ONL_IDX=-1, ONL_SHUF=false;

function syncOffUI(){{
  const pb=document.getElementById('off-play'), st=document.getElementById('off-stat');
  if(offAu.paused){{pb.textContent='▶ 재생';st.textContent=offAu.src?(offAu.currentTime>0?'⏸ 일시정지':'준비 완료'):'대기 중';st.className='track-status';}}
  else{{pb.textContent='⏸ 일시정지';st.textContent='💿 재생 중';st.className='track-status playing';}}
  const dur=isFinite(offAu.duration)&&offAu.duration>0?offAu.duration:0;
  const cur=isFinite(offAu.currentTime)?offAu.currentTime:0;
  document.getElementById('off-time').textContent=fmtSec(cur)+' / '+fmtSec(dur);
  document.getElementById('off-seek').value=dur?Math.round((cur/dur)*1000):0;
}}
offAu.addEventListener('timeupdate',syncOffUI);
offAu.addEventListener('loadedmetadata',syncOffUI);
offAu.addEventListener('play',syncOffUI);
offAu.addEventListener('pause',syncOffUI);
offAu.addEventListener('ended',()=>{{
  if(OFF_REP==='one'){{offAu.currentTime=0;offAu.play().catch(()=>{{}});}}
  else if(OFF_REP==='all'||OFF_IDX+1<OFF_ALL.length){{offNext();}}
  else{{syncOffUI();}}
}});

function rebuildOffList(){{
  OFF_ALL=[...OFF_BROWSER_TRACKS,...OFF_SERVER_TRACKS];
  document.getElementById('off-count').textContent=OFF_ALL.length+'곡';
  const box=document.getElementById('off-list');
  box.innerHTML=OFF_ALL.map((t,i)=>{{
    const active=(i===OFF_IDX);
    const badge=t.srcType==='browser'?'내 PC 선택':(t.srcType==='generated'?'작곡 파일':'폴더 스캔');
    return `<div class="hist-row" style="${{active?'border:1px solid #60a5fa;background:#132548':''}}"><div><strong style="color:#f8fafc">${{i+1}}. ${{esc(t.name)}}</strong> <span class="badge">${{esc(badge)}}</span> <span style="color:#94a3b8;font-size:12px">${{esc(t.meta||'')}}</span></div><button type="button" class="p-btn" style="padding:4px 10px;font-size:12px" onclick="playOffIdx(${{i}})">${{active&&!offAu.paused?'🔊 재생중':'▶ 재생'}}</button></div>`;
  }}).join('')||'<div style="color:#94a3b8;padding:8px">상단 [📁 내 PC 파일 열기] 또는 [🔍 폴더 스캔·저장]으로 음악을 불러오세요.</div>';
}}
function loadBrowserFiles(fileList){{
  const arr=Array.from(fileList||[]).filter(f=>/\\.(mp3|wav|ogg|flac|m4a|aac|opus|webm)$/i.test(f.name)||String(f.type||'').startsWith('audio/'));
  if(!arr.length)return toast('오디오 파일(MP3/WAV/FLAC 등)이 없습니다.');
  arr.sort((a,b)=>a.name.localeCompare(b.name,'ko'));
  OFF_BROWSER_TRACKS=arr.map(f=>({{
    name:f.name.replace(/\\.[^.]+$/,''),
    url:URL.createObjectURL(f),
    srcType:'browser',
    meta:(f.size/1048576).toFixed(1)+'MB',
  }}));
  rebuildOffList();
  toast(`💿 PC 음악 ${{OFF_BROWSER_TRACKS.length}}곡을 불러왔습니다.`);
  if(OFF_IDX<0&&OFF_ALL.length>0)playOffIdx(0);
}}
function clearBrowserOffline(){{
  OFF_BROWSER_TRACKS.forEach(t=>{{try{{URL.revokeObjectURL(t.url);}}catch(e){{}}}});
  OFF_BROWSER_TRACKS=[]; OFF_IDX=-1; offStop(); rebuildOffList();
}}
async function scanLocalDir(){{
  const dir=document.getElementById('off-dir-path').value.trim();
  if(!dir)return toast('로컬 음악 폴더 경로를 입력해 주세요.');
  toast('로컬 폴더 스캔 중...');
  try{{
    const d=await apiJson('/api/m4/local_scan',{{method:'POST',headers:hdr(),body:JSON.stringify({{dir}})}});
    toast(d.message);
    await load();
  }}catch(e){{toast(e.message);}}
}}
async function importGeneratedToOffline(){{
  const d=await apiJson('/api/m4/state',{{headers:hdr()}});
  const rows=d.songs_history||[];
  if(!rows.length)return toast('생성된 작곡 파일이 아직 없습니다.');
  const genTracks=rows.map(s=>({{name:s.title,url:'/api/m4/dl?file='+encodeURIComponent(s.wav),srcType:'generated',meta:s.dur||''}}));
  OFF_BROWSER_TRACKS=[...genTracks,...OFF_BROWSER_TRACKS.filter(x=>x.srcType!=='generated')];
  rebuildOffList();
  toast(`🎹 작곡한 ${{genTracks.length}}곡을 오프라인 플레이어에 추가했습니다.`);
}}
function playOffIdx(i){{
  if(i<0||i>=OFF_ALL.length)return;
  stopAllAudioExcept('offline');
  OFF_IDX=i;
  const t=OFF_ALL[i];
  offAu.src=t.url;
  document.getElementById('off-title').textContent='💿 '+t.name;
  offAu.play().then(()=>rebuildOffList()).catch(e=>toast('재생 오류: '+e.message));
  rebuildOffList();
}}
function offTogglePlay(){{
  if(!offAu.src){{if(OFF_ALL.length)playOffIdx(0);else toast('먼저 오프라인 음악을 불러오세요.');return;}}
  if(offAu.paused){{stopAllAudioExcept('offline');offAu.play().catch(()=>{{}});}}else offAu.pause();
}}
function offStop(){{offAu.pause();if(offAu.src)offAu.currentTime=0;syncOffUI();}}
function offNext(){{
  if(!OFF_ALL.length)return;
  const nxt=OFF_SHUF?Math.floor(Math.random()*OFF_ALL.length):((OFF_IDX+1)%OFF_ALL.length);
  playOffIdx(nxt);
}}
function offPrev(){{
  if(!OFF_ALL.length)return;
  const prv=OFF_SHUF?Math.floor(Math.random()*OFF_ALL.length):((OFF_IDX-1+OFF_ALL.length)%OFF_ALL.length);
  playOffIdx(prv);
}}
function offSeek(v){{if(offAu.duration)offAu.currentTime=(Number(v)/1000)*offAu.duration;syncOffUI();}}
function offSetVol(v){{offAu.volume=Math.max(0,Math.min(1,Number(v)/100));document.getElementById('off-vol-txt').textContent=v+'%';}}
function offToggleShuffle(){{OFF_SHUF=!OFF_SHUF;const b=document.getElementById('off-shuf');b.textContent=OFF_SHUF?'🔀 셔플 ON':'🔀 셔플 OFF';b.className='p-btn '+(OFF_SHUF?'on':'sec');}}
function offToggleRepeat(){{
  OFF_REP=OFF_REP==='all'?'one':(OFF_REP==='one'?'off':'all');
  const b=document.getElementById('off-rep');
  b.textContent=OFF_REP==='all'?'🔁 전체반복':(OFF_REP==='one'?'🔂 1곡반복':'➡ 반복없음');
  b.className='p-btn '+(OFF_REP==='off'?'sec':'on');
}}

function syncOnlUI(){{
  const pb=document.getElementById('onl-play'), st=document.getElementById('onl-stat');
  if(onlAu.paused){{pb.textContent='▶ 재생';st.textContent=onlAu.src?(onlAu.currentTime>0?'⏸ 일시정지':'준비 완료'):'대기 중';st.className='track-status';}}
  else{{pb.textContent='⏸ 일시정지';st.textContent='🌐 스트리밍 중';st.className='track-status playing';}}
}}
onlAu.addEventListener('play',syncOnlUI);
onlAu.addEventListener('pause',syncOnlUI);
onlAu.addEventListener('ended',()=>onlNext());

function renderOnlineList(){{
  document.getElementById('onl-count').textContent=ONL_TRACKS.length+'곡';
  document.getElementById('onl-list').innerHTML=ONL_TRACKS.map((t,i)=>{{
    const active=(i===ONL_IDX);
    const isYt=(t.kind==='youtube')||/youtu(\\.be|be\\.com)/i.test(t.url||'');
    return `<div class="hist-row" style="${{active?'border:1px solid #60a5fa;background:#132548':''}}"><div><strong style="color:#f8fafc">${{i+1}}. ${{esc(t.title)}}</strong> <span class="badge">${{esc(t.tag||(isYt?'유튜브':'스트림'))}}</span></div><div class="row"><button type="button" class="p-btn" style="padding:4px 10px;font-size:12px" onclick="playOnlIdx(${{i}})">${{isYt?'↗ 유튜브 열기':(active&&!onlAu.paused?'🔊 재생중':'▶ 재생')}}</button><button type="button" class="p-btn sec" style="padding:4px 8px;font-size:11.5px" onclick="delOnlineTrack('${{esc(t.id||'')}}')">✕</button></div></div>`;
  }}).join('');
}}
function playOnlIdx(i){{
  if(i<0||i>=ONL_TRACKS.length)return;
  const t=ONL_TRACKS[i];
  const isYt=(t.kind==='youtube')||/youtu(\\.be|be\\.com)/i.test(t.url||'');
  if(isYt){{
    ONL_IDX=i; renderOnlineList();
    window.open(t.url,'_blank','noopener,noreferrer');
    return;
  }}
  stopAllAudioExcept('online');
  ONL_IDX=i;
  onlAu.src=t.url;
  document.getElementById('onl-title').textContent='🌐 '+t.title;
  document.getElementById('onl-stat').textContent='연결 중...';
  onlAu.play().then(()=>{{syncOnlUI();renderOnlineList();}}).catch(()=>{{document.getElementById('onl-stat').textContent='스트림 연결 실패';}});
  renderOnlineList();
}}
function onlTogglePlay(){{
  if(!onlAu.src){{if(ONL_TRACKS.length)playOnlIdx(0);return;}}
  if(onlAu.paused){{stopAllAudioExcept('online');onlAu.play().catch(()=>{{}});}}else onlAu.pause();
}}
function onlStop(){{onlAu.pause();onlAu.removeAttribute('src');syncOnlUI();}}
function onlNext(){{
  const audioIdxs=ONL_TRACKS.map((t,i)=>(t.kind!=='youtube'&&!/youtu(\\.be|be\\.com)/i.test(t.url||''))?i:-1).filter(i=>i>=0);
  if(!audioIdxs.length)return;
  if(ONL_SHUF){{playOnlIdx(audioIdxs[Math.floor(Math.random()*audioIdxs.length)]);return;}}
  const pos=audioIdxs.indexOf(ONL_IDX);
  playOnlIdx(audioIdxs[(pos+1)%audioIdxs.length]);
}}
function onlPrev(){{
  const audioIdxs=ONL_TRACKS.map((t,i)=>(t.kind!=='youtube'&&!/youtu(\\.be|be\\.com)/i.test(t.url||''))?i:-1).filter(i=>i>=0);
  if(!audioIdxs.length)return;
  const pos=audioIdxs.indexOf(ONL_IDX);
  playOnlIdx(audioIdxs[(pos-1+audioIdxs.length)%audioIdxs.length]);
}}
function onlSetVol(v){{onlAu.volume=Math.max(0,Math.min(1,Number(v)/100));document.getElementById('onl-vol-txt').textContent=v+'%';}}
function onlToggleShuffle(){{ONL_SHUF=!ONL_SHUF;const b=document.getElementById('onl-shuf');b.textContent=ONL_SHUF?'🔀 셔플 ON':'🔀 셔플 OFF';b.className='p-btn '+(ONL_SHUF?'on':'sec');}}
async function addOnlineTrack(){{
  const title=document.getElementById('onl-add-title').value.trim();
  const url=document.getElementById('onl-add-url').value.trim();
  const tag=document.getElementById('onl-add-tag').value.trim();
  if(!url)return toast('온라인 음악 또는 유튜브 URL을 입력해 주세요.');
  try{{
    await apiJson('/api/m4/online_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{title,url,tag}})}});
    document.getElementById('onl-add-title').value='';
    document.getElementById('onl-add-url').value='';
    document.getElementById('onl-add-tag').value='';
    toast('온라인 플레이리스트에 추가되었습니다.');
    load();
  }}catch(e){{toast(e.message);}}
}}
async function delOnlineTrack(tid){{
  await apiJson('/api/m4/online_del',{{method:'POST',headers:hdr(),body:JSON.stringify({{id:tid}})}});
  load();
}}

async function load(initial=false){{
  const d=await apiJson('/api/m4/state',{{headers:hdr()}});
  if(d.genre&&GENRE_META[d.genre])document.getElementById('m-genre').value=d.genre;
  if(d.bpm)document.getElementById('m-bpm').value=d.bpm;
  if(d.bars)document.getElementById('m-bars').value=d.bars;
  if(initial){{document.getElementById('m-topic').value='';document.getElementById('m-lyrics').value='';}}
  else {{if(d.topic)document.getElementById('m-topic').value=d.topic;if(d.lyrics)document.getElementById('m-lyrics').value=d.lyrics;}}
  onGenreChange();
  if(!initial){{LAST_W=d.last_wav||'';LAST_M=d.last_mid||'';if(LAST_W&&!au.src)playFile(LAST_W,LAST_W,false);}}
  else {{LAST_W='';LAST_M='';}}
  const rows=(d.songs_history||[]);
  document.getElementById('hist').innerHTML=rows.map(s=>`<div class="hist-row"><div><strong style="color:#f8fafc">${{esc(s.title)}}</strong> <span class="badge">${{esc(s.dur)}}</span> <span style="color:#93c5fd;font-size:12px">${{esc(s.wav)}}</span></div><button type="button" class="p-btn" style="padding:5px 11px;font-size:12px" onclick="playFile('${{esc(s.wav)}}','${{esc(s.title)}}',true)">▶ 재생</button></div>`).join('')||'<div style="color:#94a3b8">아직 생성된 곡이 없습니다.</div>';
  renderRadios(d.custom_radios||[]);
  renderYtPresets();
  if(d.local_music_dir)document.getElementById('off-dir-path').value=d.local_music_dir;
  OFF_SERVER_TRACKS=(d.local_tracks||[]).map((t,idx)=>({{
    name:t.name||t.filename,
    url:'/api/m4/local_stream?idx='+idx,
    srcType:'server',
    meta:(t.ext||'')+' '+(t.size_kb?Math.round(t.size_kb/1024*10)/10+'MB':''),
  }}));
  rebuildOffList();
  ONL_TRACKS=(d.online_tracks&&d.online_tracks.length)?d.online_tracks:{_DEFAULT_ONLINE_TRACKS_JSON};
  renderOnlineList();
}}
load(true);
</script></body></html>"""

class M4Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8" if "text" in ctype or "json" in ctype else ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        u = urlsplit(self.path)
        if u.path == "/":
            page = core.inject_help_and_tip(HTML_M4, "모듈 4 · AI 음악 & 차와 음악", [
                "한국 가요 12개 장르를 선택하면 음계·코드진행·리듬·비브라토·가사 문체까지 반영되어 0원 무료 작사·작곡(WAV/MIDI)이 실행됩니다.",
                "[💿 오프라인 음악 플레이어]에서 PC 음악 파일/폴더를 바로 재생하고 폴더 경로 스캔·저장 및 구간 이동이 가능합니다.",
                "[🌐 온라인 음악 플레이어]와 [🍵 차와 음악]에서 실시간 라디오·국내 지상파(KBS/MBC/SBS/EBS)·유튜브·티타임 타이머를 이용할 수 있습니다.",
                "선택형 유료 구글 Lyria(lyria-4 / lyria-3.5 등)는 SHA-256 캐시와 일일 예산 가드로 보호됩니다.",
            ])
            return self._reply(200, page, "text/html")
        if u.path == "/api/m4/state":
            with LOCK:
                st = _load_state()
            st.pop("lyria_api_key_enc", None)
            return self._json(200, {"ok": True, **st})
        if u.path == "/api/m4/dl":
            qs = parse_qs(u.query)
            fname = Path((qs.get("file") or [""])[0]).name
            fp = OUT_MUSIC_DIR / fname
            if not fname or not fp.exists():
                return self._reply(404, "파일 없음", "text/plain")
            raw = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav" if fname.endswith(".wav") else "audio/midi")
            if (qs.get("attach") or ["0"])[0] == "1":
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if u.path == "/api/m4/local_stream":
            qs = parse_qs(u.query)
            try:
                idx = int((qs.get("idx") or ["-1"])[0])
            except Exception:
                idx = -1
            with LOCK:
                tracks = list(_load_state().get("local_tracks") or [])
            if idx < 0 or idx >= len(tracks):
                return self._reply(404, "트랙 없음", "text/plain")
            fp = Path(tracks[idx].get("path") or "")
            if not fp.exists() or not fp.is_file() or fp.suffix.lower() not in AUDIO_EXTS:
                return self._reply(404, "오디오 파일 없음", "text/plain")
            total = fp.stat().st_size
            ctype = _audio_mime(fp.suffix)
            rng = self.headers.get("Range") or ""
            m_r = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m_r:
                start = int(m_r.group(1)) if m_r.group(1) else 0
                end = int(m_r.group(2)) if m_r.group(2) else total - 1
                end = min(end, total - 1)
                if start > end or start >= total:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{total}")
                    self.end_headers()
                    return
                length = end - start + 1
                with fp.open("rb") as f:
                    f.seek(start)
                    chunk = f.read(length)
                self.send_response(206)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
                self.send_header("Content-Length", str(len(chunk)))
                self.end_headers()
                self.wfile.write(chunk)
                return
            raw = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m4/lyrics":
                return self._json(200, generate_genre_lyrics(body.get("genre", ""), body.get("topic", "")))
            if p == "/api/m4/free":
                return self._json(200, generate_free_song(body.get("genre", ""), int(body.get("bpm") or 0), int(body.get("bars") or 0), body.get("lyrics", ""), body.get("topic", "")))
            if p == "/api/m4/radio_add":
                r_url = str(body.get("url") or "").strip()
                r_name = str(body.get("name") or "내 라디오").strip()[:40]
                ok_u, err_u = core.is_safe_public_url(r_url)
                if not ok_u:
                    return self._json(400, {"ok": False, "error": err_u or "허용되지 않는 URL"})
                with LOCK:
                    st = _load_state()
                    cr = list(st.get("custom_radios") or [])
                    cr.append({"name": "📻 " + r_name, "url": r_url, "category": "사용자 추가"})
                    st["custom_radios"] = cr[-15:]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/local_scan":
                r = scan_local_music_dir(body.get("dir", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m4/online_add":
                o_url = str(body.get("url") or "").strip()
                o_tit = str(body.get("title") or "").strip()[:60]
                o_tag = str(body.get("tag") or "").strip()[:20]
                ok_u, err_u = core.is_safe_public_url(o_url)
                if not ok_u:
                    return self._json(400, {"ok": False, "error": err_u or "허용되지 않는 URL"})
                is_yt = bool(re.search(r"youtu(\.be|be\.com)", o_url, re.I))
                with LOCK:
                    st = _load_state()
                    ot = list(st.get("online_tracks") or list(DEFAULT_ONLINE_TRACKS))
                    ot.insert(0, {
                        "id": "onl-" + uuid.uuid4().hex[:6],
                        "title": o_tit or ("유튜브 음악" if is_yt else "온라인 스트림"),
                        "url": o_url,
                        "kind": "youtube" if is_yt else "audio",
                        "tag": o_tag or ("유튜브" if is_yt else "스트림"),
                    })
                    st["online_tracks"] = ot[:40]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/online_del":
                tid = str(body.get("id") or "").strip()
                with LOCK:
                    st = _load_state()
                    ot = list(st.get("online_tracks") or list(DEFAULT_ONLINE_TRACKS))
                    st["online_tracks"] = [x for x in ot if x.get("id") != tid]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/lyria_cfg":
                with LOCK:
                    st = _load_state()
                    if body.get("api_key"):
                        st["lyria_api_key_enc"] = core.vault_encrypt(str(body["api_key"]).strip())
                    if body.get("budget"):
                        st["lyria_daily_budget_usd"] = max(0.05, float(body["budget"]))
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/lyria_gen":
                r = generate_lyria_optimized(body.get("prompt", ""), body.get("model", ""), bool(body.get("force_new")), body.get("genre", ""), body.get("lyrics", ""), approved=body.get("approved") is True)
                return self._json(200 if r.get("ok") else 400, r)
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 4")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    OUT_MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M4Handler)
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M4 v{M4_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== new_koogle_m5_security.py =====
FILES['new_koogle_m5_security.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 5 · 철통 보안·백신·무결성 감시 엔진 (new_koogle_m5_security.py, 포트 8895)
================================================================================
- 정적 YARA 스타일 탐지 (위험 실행코드·난독화·원격 다운로드)
- 샤논 엔트로피(>=7.2) · 매직 바이트 위장(MZ/PK/ELF) · 평문 API 키 유출 탐지
- URL 피싱/타이포스쿼팅/SSRF 검사 · 전 모듈 SHA-256 무결성 감시
================================================================================
"""

import argparse
import json
import os
import math
import re
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import new_koogle_core as core

M5_VERSION = "39.9-test"
DEFAULT_PORT = core.PORTS["m5"]
BASELINE_PATH = core.BASE_DIR / "new_koogle_m5_baseline.json"
QUARANTINE_DIR = core.BASE_DIR / "new_koogle_quarantine"
SERVER_REF = {"server": None}

YARA_PATTERNS = [
    ("RCE_EVAL_EXEC", re.compile(rb"(?:eval|exec)\s*\(\s*base64\.b64decode", re.I)),
    ("HIDDEN_POWERSHELL", re.compile(rb"powershell\s+.*-(?:enc|encodedcommand|w\s+hidden)", re.I)),
    ("PLAIN_API_KEY", re.compile(rb"(?:AIza[0-9A-Za-z\-_]{35}|sk-[0-9A-Za-z]{20,})")),
    ("DOUBLE_EXT_LURE", re.compile(rb"\.(?:pdf|txt|jpg)\.(?:exe|bat|cmd|ps1|vbs)", re.I)),
]


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return round(-sum((c / n) * math.log2(c / n) for c in counts.values()), 3)


def scan_file_static(path: Path) -> dict:
    if not path.exists() or not path.is_file():
        return {"ok": False, "error": "파일을 찾을 수 없습니다."}
    raw = path.read_bytes()
    ent = shannon_entropy(raw[:200_000])
    findings = []
    if ent >= 7.2:
        findings.append(f"고엔트로피({ent} >= 7.2: 암호화/패킹 의심)")
    if path.suffix.lower() in (".txt", ".py", ".json", ".md") and (raw[:2] in (b"MZ", b"PK") or raw[:4] == b"\x7fELF"):
        findings.append("텍스트/스크립트 확장자에 바이너리 실행 헤더 위장 감지")
    for name, pat in YARA_PATTERNS:
        if pat.search(raw):
            findings.append(f"YARA 규칙 탐지: {name}")
    return {"ok": True, "file": path.name, "size": len(raw), "entropy": ent, "clean": len(findings) == 0, "findings": findings}


def check_url_safety(url: str) -> dict:
    from new_koogle_updates import setting
    domain=(urlsplit(url).hostname or "").lower().rstrip(".")
    if any(domain==d or domain.endswith("."+d) for d in setting("m5")):
        return {"ok":True,"safe":False,"reason":"검증된 차단 목록"}
    ok_u, err_u = core.is_safe_public_url(url)
    if not ok_u:
        return {"ok": True, "safe": False, "reason": err_u}
    u = urlsplit(url)
    host = (u.hostname or "").lower()
    if any(x in host for x in ("g00gle", "toss1nvest", "paypa1", "xn--")):
        return {"ok": True, "safe": False, "reason": "타이포스쿼팅/피싱 의심 도메인"}
    return {"ok": True, "safe": True, "reason": "안전한 공개 URL"}


def verify_modules_integrity(reset_baseline: bool = False) -> dict:
    cur_hashes = {}
    missing = []
    for m in core.MODULE_REGISTRY + [{"id": "core", "file": "new_koogle_core.py"}]:
        p = core.BASE_DIR / m["file"]
        if p.exists():
            cur_hashes[m["file"]] = core.sha256_file(p)
        else:
            missing.append(m["file"])
    for name in ("new_koogle_help.py", "new_koogle_updates.py", "new_koogle_rates.py", "new_koogle_launcher.py", "nk_windows_quickstart.py", "nk_dependencies.py", "tv_m2/server.py", "tv_m2/web/tv_page.py"):
        p = core.BASE_DIR / name
        if p.is_file():
            cur_hashes[name] = core.sha256_file(p)
        else:
            missing.append(name)
    for folder in ("core", "web"):
        for p in (core.BASE_DIR / "tv_m2" / folder).glob("*.py"):
            cur_hashes[p.relative_to(core.BASE_DIR).as_posix()] = core.sha256_file(p)
    base = core.read_json_safe(BASELINE_PATH, {})
    missing.extend(sorted(set(base.get("hashes", {})) - set(cur_hashes) - set(missing)))
    if missing:
        return {"ok": True, "status": "changed", "count": len(cur_hashes), "mismatches": missing}

    if reset_baseline or not base:
        core.atomic_write_json(BASELINE_PATH, {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "hashes": cur_hashes})
        return {"ok": True, "status": "baseline_saved", "count": len(cur_hashes), "mismatches": []}
    old_h = base.get("hashes") or {}
    mismatches = [f for f, h in cur_hashes.items() if old_h.get(f) != h]
    return {"ok": True, "status": "verified" if not mismatches else "changed", "count": len(cur_hashes), "mismatches": mismatches}


HTML_M5 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 5 철통 보안</title>
<style>{core.COMMON_CSS}</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🛡 뉴 쿠글 · 모듈 5 철통 보안 · 무결성 감시 (v{M5_VERSION})</strong></div>
<div class="row"><button type="button" onclick="verifyInt(false)" class="primary">🔍 모듈 무결성 점검</button>
<button type="button" onclick="verifyInt(true)">📌 기준선 갱신</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>
<div class="grid-2"><div class="panel"><strong>🔗 URL 피싱 · SSRF 안전 검사</strong>
<div class="row" style="margin:8px 0"><input id="u-chk" type="text" style="flex:1" placeholder="https://..."><button type="button" class="primary" onclick="chkUrl()">검사</button></div>
<div id="u-out" class="badge">대기 중</div></div>
<div class="panel"><strong>🔒 전 모듈 SHA-256 무결성 상태</strong><div id="int-out" style="margin-top:8px;font-size:12.5px"></div></div></div></div>
<script>{core.COMMON_TIP_AND_HELP_JS}
async function verifyInt(rst){{const d=await apiJson('/api/m5/integrity',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{reset:rst}})}});document.getElementById('int-out').textContent=`상태: ${{d.status}} | 감시 파일 ${{d.count}}개 | 변조 ${{d.mismatches.length}}건`;toast('무결성 점검 완료');}}
async function chkUrl(){{const d=await apiJson('/api/m5/check_url',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{url:document.getElementById('u-chk').value}})}});document.getElementById('u-out').textContent=(d.safe?'✅ 안전: ':'⚠️ 차단: ')+d.reason;}}
verifyInt(false);
</script></body></html>"""


class M5Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        if urlsplit(self.path).path == "/":
            page = core.inject_help_and_tip(HTML_M5, "모듈 5 · 철통 보안", [
                "YARA 패턴, 샤논 엔트로피(>=7.2), 텍스트 확장자 위장 실행 헤더(MZ/PK/ELF)를 정적 검사합니다.",
                "URL 피싱·타이포스쿼팅·사설망(SSRF) 차단 검사를 즉시 실행할 수 있습니다.",
                "전 모듈 SHA-256 무결성 해시를 비교하고 [기준선 갱신]으로 정상 업데이트 상태를 고정할 수 있습니다.",
            ])
            return self._reply(200, page, "text/html")
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m5/integrity":
                return self._json(200, verify_modules_integrity(bool(body.get("reset"))))
            if p == "/api/m5/check_url":
                return self._json(200, check_url_safety(body.get("url", "")))
            if p == "/api/m5/scan":
                return self._json(200, scan_file_static(core.BASE_DIR / Path(body.get("file", "")).name))
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 5")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M5Handler)
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M5 v{M5_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()

def verify_rate_signature(key, message, signature):
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(key,validate=True))
    pub.verify(base64.b64decode(signature,validate=True),message)

'''[1:-1]

# ===== new_koogle_m6_updater.py =====
FILES['new_koogle_m6_updater.py'] = r'''
# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 6 · 개인용 로컬 업데이트 & 주간/월간 이력 관리 (new_koogle_m6_updater.py, 포트 8896)
================================================================================
- 주간(7일) / 월간(30일) 최신 웹 문서 반영 주기 추적 및 알림
- 스테이징 문법 검증(py_compile) -> 백업(_latest_good) -> 안전 교체 -> 원클릭 롤백
================================================================================
"""

import argparse
import json
import os
import py_compile
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import new_koogle_core as core
import new_koogle_updates as updates
import new_koogle_rates as rates

M6_VERSION = "39.9-test"
DEFAULT_PORT = core.PORTS["m6"]
SERVER_REF = {"server": None}


def export_all_to_txt() -> dict:
    """뉴 쿠글 전 모듈(.py)을 동일한 .txt 사본으로 일괄 생성/동기화합니다."""
    exported = []
    for p in sorted(core.BASE_DIR.glob("new_koogle_*.py")):
        txt_p = p.with_suffix(".txt")
        core.atomic_write_bytes(txt_p, p.read_bytes())
        exported.append(txt_p.name)
    return {"ok": True, "count": len(exported), "files": exported}


def stage_and_apply_local(filename: str, new_code: str, note: str = "로컬 수동 업데이트") -> dict:
    fname = Path(filename).name
    if not fname.startswith("new_koogle_") or not fname.endswith(".py"):
        return {"ok": False, "error": "new_koogle_*.py 형식의 파일만 업데이트할 수 있습니다."}
    core.STAGING_DIR.mkdir(parents=True, exist_ok=True)
    stg = core.STAGING_DIR / fname
    core.atomic_write_bytes(stg, new_code.encode("utf-8"))
    try:
        py_compile.compile(str(stg), doraise=True)
    except Exception as e:
        return {"ok": False, "error": f"문법 검증 실패(적용 중단): {e}"}
    target = core.BASE_DIR / fname
    core.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.copy2(target, core.BACKUP_DIR / f"{fname}_latest_good")
        shutil.copy2(target, core.BACKUP_DIR / f"{fname}_{time.strftime('%Y%m%d_%H%M%S')}.bak")
    previous = target.read_bytes() if target.exists() else None
    mirror = target.with_suffix(".txt")
    previous_txt = mirror.read_bytes() if mirror.exists() else None
    try:
        core.atomic_write_bytes(target, stg.read_bytes())
        core.atomic_write_bytes(mirror, target.read_bytes())
    except Exception as e:
        for path, old in ((target, previous), (mirror, previous_txt)):
            if old is None:
                path.unlink(missing_ok=True)
            else:
                core.atomic_write_bytes(path, old)
        return {"ok": False, "error": f"교체 실패, 복구: {e}"}
    pol = core.record_update_event(M6_VERSION, f"{fname} 업데이트: {note}")
    return {"ok": True, "file": fname, "sha256": core.sha256_file(target)[:16], "policy": pol}


def rollback_module(filename: str) -> dict:
    fname = Path(filename).name
    bak = core.BACKUP_DIR / f"{fname}_latest_good"
    if not bak.exists():
        return {"ok": False, "error": f"{fname}의 직전 정상 백업본이 없습니다."}
    target = core.BASE_DIR / fname
    try:
        compile(bak.read_bytes(), fname, "exec")
    except Exception as e:
        return {"ok": False, "error": f"백업 문법 오류: {e}"}
    core.atomic_write_bytes(target, bak.read_bytes())
    core.atomic_write_bytes(target.with_suffix(".txt"), target.read_bytes())
    return {"ok": True, "message": f"{fname} 및 .txt 사본을 직전 백업으로 롤백했습니다."}


HTML_M6 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 6 업데이트</title>
<style>{core.COMMON_CSS}</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🔄 뉴 쿠글 · 모듈 6 전체 모듈 업데이트 (v{M6_VERSION})</strong></div>
<div class="row"><button type="button" class="primary" onclick="exportTxt()">📄 전 모듈 .TXT 일괄 생성</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>
<div class="panel"><strong>공식 자료 · 서명 설정 · 도움말</strong>
<button class="primary" id="check-news" onclick="checkNews(true)">전체 확인</button>
<p id="news-summary"></p>
<div style="overflow:auto"><table><thead><tr><th>공식 자료</th><th>최근 성공</th><th>상태</th><th>최근 변경 감지</th></tr></thead><tbody id="news-rows"></tbody></table></div>
<details><summary>설정 갱신 이력</summary><pre id="news-history"></pre></details>
<small>문서 변경은 검토 알림입니다. 서명이 확인된 설정만 적용하며 프로그램과 개인 구독은 덮어쓰지 않습니다.</small></div>
<div class="panel"><strong>장기요양 수가 · 제공일 자동 적용</strong>
<button onclick="rateCheck()">지금 확인</button>
<div id="rstate" style="white-space:pre-wrap;overflow-wrap:anywhere">확인 중</div></div>
<div class="panel"><div id="pol-info" class="badge" style="display:block;margin-bottom:10px">로딩 중...</div>
<div class="row" style="margin-bottom:10px;gap:8px;flex-wrap:wrap">
  <select id="rb-file" style="padding:6px 10px">
    <option value="new_koogle_m1_portal.py">모듈 1 · 통합 포털 (new_koogle_m1_portal.py)</option>
    <option value="new_koogle_m2_tv.py">모듈 2 · 스마트 TV</option>
    <option value="new_koogle_m6_updater.py">모듈 6 · 업데이트</option>
    <option value="new_koogle_m3_care.py">모듈 3 · 재가요양센터 (new_koogle_m3_care.py)</option>
    <option value="new_koogle_m4_music.py">모듈 4 · AI 음악 (new_koogle_m4_music.py)</option>
    <option value="new_koogle_m5_security.py">모듈 5 · 철통 보안 (new_koogle_m5_security.py)</option>
    <option value="new_koogle_hub.py">중앙 허브 (new_koogle_hub.py)</option>
    <option value="new_koogle_core.py">공통 코어 (new_koogle_core.py)</option>
  </select>
  <button type="button" onclick="doRollback()" title="직전 정상 백업본(_latest_good)으로 복원하고 .txt 사본도 함께 되돌립니다.">↩ 직전 백업 롤백</button>
</div>
<strong>📜 최근 업데이트 이력 (7일/30일 철칙 기록)</strong>
<div id="hist-box" style="margin-top:8px;font-size:12.5px"></div></div></div>
<script>{core.COMMON_TIP_AND_HELP_JS}
async function checkNews(run=false){{
 const btn=document.getElementById('check-news'), summary=document.getElementById('news-summary');
 if(run)btn.disabled=true;
 try{{
 const d=await apiJson('/api/m6/news',run?{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}}:{{}});
 const s=d.state;
 btn.disabled=s.busy||d.started;
 summary.textContent=[btn.disabled?'조회 중':'',s.message||'확인 대기','설정 v'+s.revision,s.note,s.stage,s.help].filter(Boolean).join(' · ');
 const root=document.getElementById('news-rows');root.replaceChildren();
 for(const item of d.items){{
 const tr=root.insertRow(),a=document.createElement('a');
 a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=item.label;a.style.color='#82b9ff';tr.insertCell().append(a);
 const row=(s.sources||{{}})[item.id]||{{}};
 for(const v of [row.success||'-',(row.result||'대기')+(row.token&&row.token.length<50?' · '+row.token:''),row.changed||'-'])tr.insertCell().textContent=v;
 }}
 document.getElementById('news-history').textContent=(s.history||[]).join('\\n');
 if(d.started)setTimeout(()=>checkNews(),1000);
 }}catch(e){{summary.textContent=e.message;btn.disabled=false;}}
}}
checkNews();setInterval(()=>checkNews(),10000);
async function rateCheck(manual=true){{const out=document.getElementById('rstate');try{{
const s=(await apiJson('/api/m6/rates',manual?{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}}:{{}})).rates;
out.textContent=[s.message||'첫 조회 대기','마지막 성공 '+(s.success||'없음')+' · 버전 '+(s.revision||0),s.law,s.notice,s.audit,...(s.tables||[]).map(t=>t.start+' '+t.notice+' '+t.source+' '+JSON.stringify(t.references||{{}}))].filter(Boolean).join('\\n');
}}catch(e){{out.textContent=e.message;}}}}
rateCheck(false);setInterval(()=>rateCheck(false),60000);
async function load(){{const d=await apiJson('/api/m6/state');const p=d.policy;document.getElementById('pol-info').textContent=`마지막 업데이트: ${{p.last_update_str}} | 주간(7일) 잔여: ${{p.weekly_remaining_days}}일 | 월간(30일) 잔여: ${{p.monthly_remaining_days}}일`;document.getElementById('hist-box').innerHTML=(p.history||[]).map(h=>`<div style="padding:4px 0;border-bottom:1px solid var(--line)">[${{h.ts}}] <b>${{h.ver}}</b> — ${{h.note}}</div>`).join('');}}
async function exportTxt(){{const d=await apiJson('/api/m6/export_txt',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(`.TXT 사본 ${{d.count}}개 동기화 완료`);}}
async function doRollback(){{const fn=document.getElementById('rb-file').value;if(!confirm(fn+' 파일을 직전 정상 백업본으로 롤백할까요?'))return;try{{const d=await apiJson('/api/m6/rollback',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{file:fn}})}});toast(d.message||'롤백 완료');load();}}catch(e){{toast(e.message);}}}}
load();
</script></body></html>"""


def news_state(started=False):
    return {"ok":True,"state":updates.status(),"started":started,
            "items":[{"id":k,"label":v[0],"url":v[1]} for k,v in updates.SOURCES.items()]}

class M6Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        if p == "/":
            page = core.inject_help_and_tip(HTML_M6, "모듈 6 · 전체 모듈 업데이트", [
                "전체 확인에서 최신 도움말, 설정, 수가와 문서 변경을 확인합니다.",
                "모든 수정 적용 전 py_compile 문법 검증과 _latest_good 자동 백업을 수행합니다.",
                "상단에서 모듈을 고른 뒤 [↩ 직전 백업 롤백] 버튼을 누르면 직전 정상 백업본과 .txt 사본을 함께 복원합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/m6/news":
            return self._json(200, news_state())
        if p == "/api/m6/rates":
            return self._json(200, {"ok":True,"rates":rates.status()})
        if p == "/api/m6/state":
            return self._json(200, {"ok": True, "policy": core.get_update_policy_status()})
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/m6/news":
                if self.client_address[0]!="127.0.0.1":
                    return self._json(403, {"ok":False,"error":"로컬 전용"})
                if not updates.LOCK.locked():
                    threading.Thread(target=updates.refresh,args=(True,),daemon=True).start()
                if not rates.LOCK.locked():
                    threading.Thread(target=rates.refresh,args=(True,),daemon=True).start()
                return self._json(200, news_state(True))
            if p == "/api/m6/rates":
                if self.client_address[0]!="127.0.0.1":
                    return self._json(403, {"ok":False,"error":"로컬 전용"})
                return self._json(200, {"ok":True,"rates":rates.refresh(True)})
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m6/export_txt":
                return self._json(200, export_all_to_txt())
            if p == "/api/m6/apply":
                return self._json(403, {"ok":False,"error":"웹에서 미서명 소스 적용은 중지되었습니다. 검증된 통합본을 사용하세요."})
            if p == "/api/m6/rollback":
                if self.client_address[0]!="127.0.0.1" or not self.headers.get("Content-Type","").startswith("application/json"):
                    return self._json(403, {"ok":False,"error":"로컬 전용"})
                r = rollback_module(body.get("file", ""))
                return self._json(200 if r.get("ok") else 400, r)
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 6")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M6Handler)
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M6 v{M6_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    threading.Thread(target=updates.scheduler,daemon=True).start()
    threading.Thread(target=rates.scheduler,daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()

'''[1:-1]

# ===== nk_dependencies.py =====
FILES['nk_dependencies.py'] = r'''
# -*- coding: utf-8 -*-
"""Windows dependency preflight for New KOOGLE v39.5. Does not modify original app source/data."""
from __future__ import annotations

import argparse
import concurrent.futures
import os
from pathlib import Path
import socket
import subprocess
import sys

BASE = Path(__file__).resolve().parent
PACKAGES = {"streamlink": "Streamlink.Streamlink", "ffmpeg": "Gyan.FFmpeg", "vlc": "VideoLAN.VLC"}
VLC_DOWNLOAD_URL = "https://www.videolan.org/vlc/download-windows.html"
VERSIONS = {"ffmpeg": ["-version"], "streamlink": ["--version"]}
PROBE_TIMEOUT = 4
INSTALL_TIMEOUT = 900
PORTS = range(8890, 8897)
APP_FILES = (
    "new_koogle_core.py", "new_koogle_launcher.py", "new_koogle_hub.py",
    "new_koogle_m1_portal.py", "new_koogle_m2_tv.py", "new_koogle_m3_care.py",
    "new_koogle_m4_music.py", "new_koogle_m5_security.py", "new_koogle_m6_updater.py",
)


def refresh_path():
    """Update process-only PATH; never write system/user PATH settings."""
    if os.name != "nt":
        return
    import winreg
    entries = [os.environ.get("PATH", "")]
    for root, key in (
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        (winreg.HKEY_CURRENT_USER, r"Environment"),
    ):
        try:
            with winreg.OpenKey(root, key) as k:
                value, _ = winreg.QueryValueEx(k, "Path")
                entries.append(os.path.expandvars(value))
        except OSError:
            pass
    local = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    program = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    entries.extend(str(p) for p in (
        local / "Microsoft" / "WinGet" / "Links",
        local / "Microsoft" / "WindowsApps",
        program / "WinGet" / "Links",
        program / "Streamlink" / "bin",
        local / "Programs" / "Streamlink" / "bin",
        BASE / "tools" / "ffmpeg" / "bin",
        BASE / "tools" / "streamlink" / "bin",
        Path(sys.executable).parent / "Scripts",
    ) if p.is_dir())
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(x for chunk in entries for x in chunk.split(os.pathsep) if x))


def candidates(name):
    """Search PATH directories explicitly; no execution from arbitrary current directory."""
    seen = set()
    ext = ".exe" if os.name == "nt" else ""
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        folder = folder.strip().strip('"')
        if not folder or not Path(folder).is_absolute():
            continue
        p = Path(folder) / (name + ext)
        key = os.path.normcase(str(p))
        if key not in seen and p.is_file():
            seen.add(key)
            yield p



def registry_vlc_locations():
    """Read known VLC registry keys in both registry views; never mutate the registry."""
    if os.name != "nt":
        return
    import winreg
    keys = (
        (r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\vlc.exe", ("",)),
        (r"SOFTWARE\VideoLAN\VLC", ("InstallDir", "")),
    )
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY, 0):
            for key, names in keys:
                try:
                    with winreg.OpenKey(root, key, 0, winreg.KEY_READ | view) as handle:
                        for name in names:
                            try:
                                val, _ = winreg.QueryValueEx(handle, name)
                                if isinstance(val, str) and val.strip():
                                    yield Path(os.path.expandvars(val.strip().strip('"')))
                            except OSError:
                                continue
                except OSError:
                    continue


def vlc_candidates():
    """Known installed/portable paths, then PATH. No full disk scan or GUI startup."""
    locations = list(registry_vlc_locations())
    for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
        raw = os.environ.get(name)
        if raw:
            locations.append(Path(raw) / "VideoLAN" / "VLC")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        locations.extend((Path(local) / "Programs" / "VideoLAN" / "VLC",
                          Path(local) / "Programs" / "VLC",
                          Path(local) / "VideoLAN" / "VLC"))
    locations.extend((BASE / "tools" / "vlc", BASE / "tools" / "vlc" / "bin",
                      BASE / "vlc", BASE / "VLC"))
    locations.extend(candidates("vlc"))
    seen = set()
    for loc in locations:
        try:
            p = loc if loc.name.lower() == "vlc.exe" else loc / "vlc.exe"
            key = os.path.normcase(os.path.normpath(str(p)))
            if p.is_absolute() and key not in seen and p.is_file():
                seen.add(key)
                yield p
        except OSError:
            continue


def windows_vlc_version(path):
    """Read PE version resources using Windows Version API. Does not run VLC."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes as w
    try:
        dll = ctypes.WinDLL("version.dll", use_last_error=True)
        size_fn = dll.GetFileVersionInfoSizeW
        size_fn.argtypes = [w.LPCWSTR, ctypes.POINTER(w.DWORD)]
        size_fn.restype = w.DWORD
        get_fn = dll.GetFileVersionInfoW
        get_fn.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p]
        get_fn.restype = w.BOOL
        query = dll.VerQueryValueW
        query.argtypes = [ctypes.c_void_p, w.LPCWSTR,
                          ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(w.UINT)]
        query.restype = w.BOOL
        dummy = w.DWORD()
        size = size_fn(str(path), ctypes.byref(dummy))
        if not size or size > 16 * 1024 * 1024:
            return None
        data = ctypes.create_string_buffer(size)
        if not get_fn(str(path), 0, size, data):
            return None

        def read_value(key):
            ptr, length = ctypes.c_void_p(), w.UINT()
            if query(data, key, ctypes.byref(ptr), ctypes.byref(length)) and ptr.value:
                return ptr.value, length.value
            return None, 0

        root, length = read_value("\\")
        if not root or length < 52:
            return None
        fixed = (ctypes.c_uint32 * 13).from_address(root)
        if fixed[0] != 0xFEEF04BD:
            return None
        ms, ls = fixed[2], fixed[3]
        version = f"{ms >> 16}.{ms & 0xffff}.{ls >> 16}.{ls & 0xffff}"
        translations = ["040904b0", "040904e4", "04090000"]
        ptr, count = read_value(r"\VarFileInfo\Translation")
        if ptr and 4 <= count <= 4096:
            pairs = (ctypes.c_uint16 * (count // 2)).from_address(ptr)
            translations = [f"{pairs[i]:04x}{pairs[i+1]:04x}"
                            for i in range(0, len(pairs)-1, 2)] + translations
        identity = []
        for lang in dict.fromkeys(translations):
            for field in ("ProductName", "FileDescription", "CompanyName"):
                ptr, chars = read_value(f"\\StringFileInfo\\{lang}\\{field}")
                if ptr and 0 < chars <= 4096:
                    identity.append(ctypes.wstring_at(ptr, chars).rstrip("\x00").casefold())
        if not any("vlc" in line or "videolan" in line for line in identity):
            return None
        if version == "0.0.0.0":
            return None
        return version
    except (OSError, ValueError, AttributeError, OverflowError):
        return None


def verify_vlc():
    # VLC is a Windows GUI executable; --version may open a window or emit no stdout.
    # Use the executable's version resource plus required installation files instead.
    for path in vlc_candidates():
        try:
            if not (path.parent / "libvlc.dll").is_file():
                continue
            if not (path.parent / "libvlccore.dll").is_file():
                continue
            if not (path.parent / "plugins").is_dir():
                continue
            version = windows_vlc_version(path)
            if version:
                return str(path), f"VLC {version} (file metadata + core files; playback untested)"
        except OSError:
            continue
    return None


def verify(name):
    """CLI version execution; VLC uses passive file and registry inspection."""
    if name == "vlc":
        return verify_vlc()
    for p in candidates(name):
        try:
            cp = subprocess.run([str(p), *VERSIONS[name]], capture_output=True,
                                timeout=PROBE_TIMEOUT, text=True, errors="replace")
        except (OSError, subprocess.TimeoutExpired):
            continue
        text = (cp.stdout + "\n" + cp.stderr).strip()
        if cp.returncode == 0 and name.lower() in text.lower():
            return str(p), text.splitlines()[0]
    return None


def check_tools():
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(PACKAGES)) as pool:
        values = pool.map(verify, PACKAGES)
        return dict(zip(PACKAGES, values))


def show(results):
    for name, value in results.items():
        print(f"[OK] {name}: {value[1]}\n     {value[0]}" if value else f"[MISSING/FAILED] {name}", flush=True)


def missing(results):
    return [name for name in PACKAGES if not results.get(name)]


def install(name, winget):
    """One attempt per missing package; never upgrade, uninstall, or loop."""
    print(f"[INSTALL] {PACKAGES[name]} (WinGet)", flush=True)
    try:
        result = subprocess.run([winget, "install", "--id", PACKAGES[name], "--exact",
             "--source", "winget", "--silent", "--no-upgrade", "--accept-source-agreements",
             "--accept-package-agreements", "--disable-interactivity"], timeout=INSTALL_TIMEOUT)
        print(f"[WinGet exit] {result.returncode}", flush=True)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[INSTALL FAILED] {exc}", flush=True)
    refresh_path()


def prioritize(results):
    # Child processes receive absolute discovered locations and process-local PATH.
    # The original TV backend is not present; these variables are provided for integration.
    for name, value in results.items():
        if value:
            os.environ["NK_" + name.upper() + "_EXE"] = value[0]
    paths = [str(Path(v[0]).parent) for v in results.values() if v]
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(paths + os.environ.get("PATH", "").split(os.pathsep)))


def preflight_sources():
    for name in APP_FILES:
        p = BASE / name
        if not p.is_file():
            print(f"[MISSING] {name}")
            return False
        try:
            compile(p.read_bytes(), str(p), "exec")
        except (SyntaxError, OSError) as exc:
            print(f"[ERROR] {name}: {exc}")
            return False
    return True


def busy_ports():
    ports=[]
    for port in PORTS:
        try:
            with socket.create_connection(("127.0.0.1",port),timeout=.2):
                ports.append(port)
        except OSError:
            pass
    return ports


def launch_hub(no_browser=False):
    ports=busy_ports()
    if ports:
        print(f"[STOP] Ports already in use: {ports}. Close the existing session; nothing was terminated.", flush=True)
        return 1
    print("[START] Local New KOOGLE hub http://127.0.0.1:8890/ (no LAN switch).", flush=True)
    os.environ.pop("NK_LAN_MODE",None)
    flags=["--no-browser"] if no_browser else []
    return subprocess.call([sys.executable, str(BASE / "new_koogle_hub.py"), *flags],cwd=str(BASE))


def continue_core(args):
    if args.install_only:
        return 1
    if input("Start other KOOGLE modules without Smart TV? [y/N] ").strip().lower() not in ("y","yes"):
        return 1
    print("[CORE ONLY] TV prerequisites not guaranteed.",flush=True)
    return launch_hub(args.no_browser)


def main():
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Read-only dependency and source inspection")
    modes.add_argument("--core-only", action="store_true", help="Launch core without installing media tools")
    modes.add_argument("--install-only", action="store_true", help="Install missing media tools; no hub")
    parser.add_argument("--approved",action="store_true",help="Installation consent collected in launcher")
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    print(f"[OK] Python {sys.version.split()[0]}: {sys.executable}", flush=True)
    print(f"[PYTHON MODE] {os.environ.get('NK_PYTHON_MODE','direct')}",flush=True)
    sources_ok=preflight_sources()
    tv_ok=(BASE / "tv_m2" / "server.py").is_file()
    if not tv_ok:
        print("[WARNING] tv_m2/server.py is missing. Smart TV cannot start; copy the original v39.5 tv_m2 folder.",flush=True)
    if not sources_ok:
        return 1
    if args.core_only:
        print("[CORE ONLY] No media installation. Do not start M2 until verified.",flush=True)
        return launch_hub(args.no_browser)
    refresh_path()
    results=check_tools()
    show(results)
    if args.check:
        print("[CHECK] CLI versions and VLC file metadata only; no actual TV stream has been tested.",flush=True)
        return 0 if tv_ok and not missing(results) else 2
    pending=missing(results)
    if pending:
        if not args.approved:
            print("Allow installation of missing dependencies via WinGet and acceptance of their package agreements?",flush=True)
            if input("Type Y to proceed: ").strip().lower() not in ("y","yes"):
                print("[CANCELLED] No installation performed.")
                return continue_core(args)
        winget=next(candidates("winget"),None)
        if not winget:
            print("[ERROR] WinGet is missing; automatic media installation unavailable.")
            if "vlc" in pending:
                print(f"[VLC official download] {VLC_DOWNLOAD_URL}")
            return continue_core(args)
        for name in pending:
            if not verify(name):
                install(name,str(winget))
            else:
                print(f"[SKIP] {name} is already working.")
        results=check_tools()
        show(results)
    prioritize(results)
    if missing(results):
        print("[ERROR] Not all media tools passed the preflight. No automatic reinstall loop.")
        if "vlc" in missing(results):
            print(f"[VLC official download] {VLC_DOWNLOAD_URL}")
        return continue_core(args)
    if args.install_only:
        print("[DONE] Media tools verified; hub was not started.",flush=True)
        return 0
    if not tv_ok:
        return continue_core(args)
    return launch_hub(args.no_browser)


if __name__=="__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt,EOFError):
        print("[CANCELLED]")
        sys.exit(1)

'''[1:-1]

# ===== nk_windows_quickstart.py =====
FILES['nk_windows_quickstart.py'] = r'''
# -*- coding: utf-8 -*-
"""Safe core-first launcher; logs startup failures without modifying app sources."""
from __future__ import annotations
import argparse
import contextlib
import os
from pathlib import Path
import runpy
import sys
import traceback
import http.client
import webbrowser
import nk_dependencies as deps

BASE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8890/"

class Tee:
    def __init__(self, console, log):
        self.console, self.log = console, log
    def write(self, value):
        self.log.write(value)
        self.log.flush()
        try:
            return self.console.write(value)
        except UnicodeEncodeError:
            enc = self.console.encoding or "ascii"
            return self.console.write(value.encode(enc, errors="replace").decode(enc))
    def flush(self):
        self.log.flush()
        self.console.flush()
    def __getattr__(self, name):
        return getattr(self.console, name)

def existing_hub() -> bool:
    try:
        # Only inspect a known local endpoint, without following redirects.
        conn = http.client.HTTPConnection("127.0.0.1", 8890, timeout=2)
        try:
            conn.request("GET", "/")
            resp = conn.getresponse()
            page = resp.read(128 * 1024).decode("utf-8", errors="replace")
            return resp.status == 200 and "<title>뉴 쿠글 중앙 허브</title>" in page
        finally:
            conn.close()
    except (OSError, http.client.HTTPException):
        return False

def main() -> int:
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--core-only", action="store_true")
    modes.add_argument("--check", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    print("[OS]", sys.platform)
    print("[PYTHON]", sys.version.split()[0], sys.executable)
    print("[APP FOLDER]", BASE)
    print("[SOURCE CHECK]")
    if not deps.preflight_sources():
        return 1
    print("[OK] All nine original source files present and parseable.")
    if not (BASE / "tv_m2" / "server.py").is_file():
        print("[NOTE] Smart TV payload tv_m2/server.py is absent. M2 will not be available.")
    ports = deps.busy_ports()
    print("[PORTS IN USE]", ports or "none")
    if args.check:
        if 8890 in ports:
            print("[EXISTING HUB]", existing_hub())
        deps.refresh_path()
        deps.show(deps.check_tools())
        print("[CHECK END] No installation, restart, or termination performed.")
        return 0
    if ports:
        if 8890 in ports and existing_hub():
            print("[EXISTING HUB] Open the already-running New KOOGLE:", URL)
            if not args.no_browser:
                webbrowser.open(URL, new=2)
            return 0
        print("[STOP] A required local port is busy. Close your previous application normally.")
        print("[SAFE] No other process was terminated by this launcher.")
        return 1
    os.environ.pop("NK_LAN_MODE", None)
    deps.refresh_path()
    print("[START] New KOOGLE local portal:", URL)
    print("[START] Media installation is separate; leave this window open.")
    # Execute the existing hub in this interpreter, preserving normal cleanup
    # and recording uncaught startup exceptions.
    sys.argv = [str(BASE / "new_koogle_hub.py")] + (["--no-browser"] if args.no_browser else [])
    runpy.run_path(str(BASE / "new_koogle_hub.py"), run_name="__main__")
    return 0

def run() -> int:
    log_path = Path(os.environ.get("NK_START_LOG", str(BASE / "NEW_KOOGLE_START_LOG.txt")))
    try:
        with log_path.open("a", encoding="utf-8", errors="replace") as log:
            with contextlib.redirect_stdout(Tee(sys.stdout, log)), contextlib.redirect_stderr(Tee(sys.stderr, log)):
                try:
                    return main()
                except KeyboardInterrupt:
                    print("[STOP] Interrupted by user.")
                    return 130
                except SystemExit as exc:
                    print("[EXIT] Hub exit:", exc.code)
                    return exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
                except Exception:
                    traceback.print_exc()
                    return 1
    except OSError as exc:
        print("[ERROR] Cannot write startup log:", exc, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(run())

'''[1:-1]

# ===== test_dependencies.py =====
FILES['test_dependencies.py'] = r'''
import contextlib
import ctypes
import io
import subprocess
import os
import tempfile
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import nk_dependencies as n


class DependencyTests(unittest.TestCase):
    def test_all_work_no_install(self):
        results={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":("c","VLC 3.0")}
        self.assertEqual(n.missing(results),[])
    def test_missing_only(self):
        self.assertEqual(n.missing({"ffmpeg":("a","ffmpeg version 1"),"streamlink":None,"vlc":("c","VLC 3.0")}),["streamlink"])
    @patch.object(n,"candidates",return_value=[Path("/test/ffmpeg")])
    @patch.object(n.subprocess,"run")
    def test_verify_valid(self,run,_):
        run.return_value=Mock(stdout="ffmpeg version 1",stderr="",returncode=0)
        self.assertEqual(n.verify("ffmpeg")[1],"ffmpeg version 1")
    @patch.object(n,"candidates",return_value=[Path("/test/ffmpeg")])
    @patch.object(n.subprocess,"run")
    def test_verify_wrong_output(self,run,_):
        run.return_value=Mock(stdout="something else",stderr="",returncode=0)
        self.assertIsNone(n.verify("ffmpeg"))
    @patch.object(n,"candidates",return_value=[Path("/test/ffmpeg")])
    @patch.object(n.subprocess,"run",side_effect=subprocess.TimeoutExpired("ffmpeg",4))
    def test_timeout(self,_,__):
        self.assertIsNone(n.verify("ffmpeg"))
    @patch.object(n,"refresh_path")
    @patch.object(n.subprocess,"run")
    def test_install_exact_no_upgrade(self,run,_):
        run.return_value=Mock(returncode=0)
        n.install("ffmpeg","winget.exe")
        run.assert_called_once()
        command=run.call_args.args[0]
        self.assertIn("Gyan.FFmpeg",command)
        self.assertIn("--no-upgrade",command)
        self.assertIn("--exact",command)
    def test_source_compile(self):
        self.assertTrue(n.preflight_sources())
    @patch.object(n,"busy_ports",return_value=[8890])
    @patch.object(n,"prioritize")
    @patch.object(n,"refresh_path")
    @patch.object(n,"check_tools",return_value={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":("c","VLC 3.0")})
    @patch.object(n,"install")
    @patch.object(n.subprocess,"call")
    @patch("builtins.input",return_value="y")
    @patch("sys.argv",["nk_dependencies.py"])
    def test_skip_install_and_fail_safe_busy_port(self,_,call,install,*rest):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),1)
        install.assert_not_called()
        call.assert_not_called()


    def test_registry_detection_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "vlc.exe"
            exe.touch()
            with patch.object(n, "registry_vlc_locations", return_value=[Path(tmp),exe]),                  patch.object(n, "candidates", return_value=[]):
                self.assertEqual(list(n.vlc_candidates()),[exe])

    def test_standard_program_files_detection_without_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "VideoLAN" / "VLC"
            folder.mkdir(parents=True)
            exe = folder / "vlc.exe"
            exe.touch()
            with patch.dict(os.environ, {"ProgramFiles":tmp},clear=True),                  patch.object(n, "registry_vlc_locations", return_value=[]),                  patch.object(n, "candidates", return_value=[]):
                self.assertEqual(list(n.vlc_candidates()),[exe])

    def test_portable_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "tools" / "vlc"
            folder.mkdir(parents=True)
            exe = folder / "vlc.exe"
            exe.touch()
            with patch.object(n,"BASE",Path(tmp)),                  patch.dict(os.environ,{},clear=True),                  patch.object(n,"registry_vlc_locations",return_value=[]),                  patch.object(n,"candidates",return_value=[]):
                self.assertEqual(list(n.vlc_candidates()),[exe])

    def test_vlc_metadata_and_payload_verified_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            exe=folder/"vlc.exe"
            for name in ("vlc.exe","libvlc.dll","libvlccore.dll"):
                (folder/name).touch()
            (folder/"plugins").mkdir()
            with patch.object(n,"vlc_candidates",return_value=[exe]),                  patch.object(n,"windows_vlc_version",return_value="3.0.23.0"),                  patch.object(n.subprocess,"run") as run:
                result=n.verify("vlc")
                self.assertEqual(result[0],str(exe))
                self.assertIn("3.0.23.0",result[1])
                run.assert_not_called()

    def test_vlc_incomplete_install_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"vlc.exe"
            exe.touch()
            with patch.object(n,"vlc_candidates",return_value=[exe]),                  patch.object(n,"windows_vlc_version") as ver:
                self.assertIsNone(n.verify("vlc"))
                ver.assert_not_called()

    def test_vlc_nonmatching_version_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); exe=folder/"vlc.exe"
            for name in ("vlc.exe","libvlc.dll","libvlccore.dll"):
                (folder/name).touch()
            (folder/"plugins").mkdir()
            with patch.object(n,"vlc_candidates",return_value=[exe]),                  patch.object(n,"windows_vlc_version",return_value=None):
                self.assertIsNone(n.verify("vlc"))

    def test_windows_version_resource_parsing(self):
        fixed=(ctypes.c_uint32 * 13)()
        fixed[0],fixed[2],fixed[3]=0xFEEF04BD,3 << 16,23 << 16
        identity=ctypes.create_unicode_buffer("VLC media player")
        translation=(ctypes.c_uint16*2)(0x0409,0x04b0)
        def query(_data,key,ptr,length):
            if key == "\\":
                item,count=fixed,ctypes.sizeof(fixed)
            elif key == r"\VarFileInfo\Translation":
                item,count=translation,ctypes.sizeof(translation)
            elif key == r"\StringFileInfo\040904b0\ProductName":
                item,count=identity,len(identity)
            else:
                return False
            ptr._obj.value=ctypes.addressof(item)
            length._obj.value=count
            return True
        dll=Mock()
        dll.GetFileVersionInfoSizeW.return_value=512
        dll.GetFileVersionInfoW.return_value=True
        dll.VerQueryValueW.side_effect=query
        with patch.object(n.os,"name","nt"), patch.object(ctypes,"WinDLL",return_value=dll,create=True):
            self.assertEqual(n.windows_vlc_version("C:/VLC/vlc.exe"),"3.0.23.0")

    def test_vlc_winget_id_and_no_upgrade(self):
        with patch.object(n,"refresh_path"),              patch.object(n.subprocess,"run",return_value=Mock(returncode=0)) as run:
            n.install("vlc","winget.exe")
            args=run.call_args.args[0]
            self.assertEqual(args[:5],["winget.exe","install","--id","VideoLAN.VLC","--exact"])
            self.assertIn("--no-upgrade",args)
            self.assertIn("--accept-package-agreements",args)
            self.assertNotIn("--ignore-security-hash",args)

    def test_only_vlc_installs_then_rechecks(self):
        good={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":("c","VLC 3.0")}
        before=dict(good,vlc=None)
        with patch("sys.argv",["nk_dependencies.py","--approved"]),              patch.object(n,"preflight_sources",return_value=True),              patch.object(n,"refresh_path"),              patch.object(n,"check_tools",side_effect=[before,good]),              patch.object(n,"candidates",side_effect=lambda _: iter([Path("winget.exe")])),              patch.object(n,"verify",return_value=None),              patch.object(n,"install") as install,              patch.object(n,"prioritize"),              patch.object(n,"busy_ports",return_value=[]),              patch("builtins.input",return_value="y"),              patch.object(n.subprocess,"call",return_value=0),              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),0)
            install.assert_called_once_with("vlc","winget.exe")

    def test_vlc_install_failure_no_loop(self):
        result={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":None}
        with patch("sys.argv",["nk_dependencies.py","--approved"]),              patch.object(n,"preflight_sources",return_value=True),              patch.object(n,"refresh_path"),              patch.object(n,"check_tools",return_value=result),              patch.object(n,"candidates",side_effect=lambda _: iter([Path("winget.exe")])),              patch.object(n,"verify",return_value=None),              patch.object(n,"install") as install,              patch.object(n.subprocess,"call") as start, patch("builtins.input",return_value="n"),              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),1)
            install.assert_called_once_with("vlc","winget.exe")
            start.assert_not_called()

    def test_check_only_no_install(self):
        result={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":None}
        with patch("sys.argv",["nk_dependencies.py","--check"]),              patch.object(n,"refresh_path"),              patch.object(n,"check_tools",return_value=result),              patch.object(n,"install") as install,              patch.object(n.subprocess,"call") as start,              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),2)
            install.assert_not_called()
            start.assert_not_called()

    def test_core_only_skips_install(self):
        with patch("sys.argv",["nk_dependencies.py","--core-only"]), \
             patch.object(n,"preflight_sources",return_value=True), \
             patch.object(n,"check_tools") as check, \
             patch.object(n,"install") as install, \
             patch.object(n,"launch_hub",return_value=0) as launch:
            self.assertEqual(n.main(),0)
            check.assert_not_called()
            install.assert_not_called()
            launch.assert_called_once_with(False)

    def test_environment_handoff(self):
        with patch.dict(os.environ,{},clear=True):
            n.prioritize({"vlc":("/some/folder/vlc.exe","VLC 3.0")})
            self.assertEqual(os.environ["NK_VLC_EXE"],"/some/folder/vlc.exe")
            self.assertEqual(os.environ["PATH"].split(os.pathsep)[0],"/some/folder")


if __name__=="__main__":
    unittest.main()

'''[1:-1]

# ===== test_dispatcher.py =====
FILES['test_dispatcher.py'] = r'''
import sys
import unittest
from unittest.mock import patch
import START_KOOGLE as d
class Dispatcher(unittest.TestCase):
    def test_detect_windows(self):
        with patch.object(d.sys,"platform","win32"), patch("sys.argv",["START_KOOGLE.py","--core-only"]), patch.object(d.subprocess,"call",return_value=0) as run:
            self.assertEqual(d.main(),0)
            cmd=run.call_args.args[0]
            self.assertIn("NK_START.cmd",cmd)
            self.assertIn("--core-only",cmd)
            self.assertEqual(run.call_args.kwargs["env"]["NK_PYTHON_EXE"],sys.executable)
    def test_detect_linux(self):
        with patch.object(d.sys,"platform","linux"), patch("sys.argv",["START_KOOGLE.py","--embedded"]), patch.object(d.subprocess,"call",return_value=0) as run:
            self.assertEqual(d.main(),0)
            cmd=run.call_args.args[0]
            self.assertEqual(cmd[0],"/bin/bash")
            self.assertIn("--embedded",cmd)
    def test_unsupported_no_install(self):
        with patch.object(d.sys,"platform","darwin"),patch("sys.argv",["START_KOOGLE.py"]),patch.object(d.subprocess,"call") as run:
            self.assertEqual(d.main(),2)
            run.assert_not_called()

if __name__=="__main__": unittest.main()

'''[1:-1]

# ===== tv_m2/config.json =====
FILES['tv_m2/config.json'] = r'''
{
  "port": 8892,
  "fixed_pin": "",
  "default_volume": 70,
  "auto_open_browser": true,
  "aspect_mode": "contain",
  "enable_ffmpeg_transcode": true,
  "live_only": true,
  "auto_install_streamlink": false,
  "auto_skip_broken": true,
  "news_ticker_enabled": true,
  "news_ticker_rss": "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko",
  "news_ticker_speed": "normal",
  "news_ticker_custom": []
}
'''[1:-1]

# ===== tv_m2/core/__init__.py =====
FILES['tv_m2/core/__init__.py'] = r'''
"""Core modules for Personal Internet TV."""

'''[1:-1]

# ===== tv_m2/core/config.py =====
FILES['tv_m2/core/config.py'] = r'''
"""Configuration loader and migration helper (preserves user settings across upgrades)."""

import json
import os
import socket
import sys

DEFAULT_CONFIG = {
    "port": 8080,
    "fixed_pin": "",
    "default_volume": 70,
    "auto_open_browser": True,
    "aspect_mode": "contain",
    "enable_ffmpeg_transcode": True,
    "live_only": True,
    "auto_install_streamlink": True,
    "auto_skip_broken": True,
    "news_ticker_enabled": True,
    "news_ticker_rss": "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko",
    "news_ticker_speed": "normal",
    "news_ticker_custom": [],
}


def get_base_dir() -> str:
    """Return writable base directory (works both in Python script and PyInstaller bundle)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_resource_dir() -> str:
    """Return bundled read-only resource directory (for presets.json, version.json inside PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return str(sys._MEIPASS)
    return get_base_dir()


def get_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def load_config(base_dir: str) -> dict:
    cfg_path = os.path.join(base_dir, "config.json")
    cfg = dict(DEFAULT_CONFIG)
    if os.path.isfile(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                cfg.update(user_cfg)
        except Exception:
            pass
    else:
        save_config(base_dir, cfg)

    env_port = os.environ.get("TV_PORT")
    if env_port and env_port.isdigit():
        cfg["port"] = int(env_port)
    for old, new in {"news_ticker_enabled":"ticker_enabled", "news_ticker_rss":"ticker_rss_url", "news_ticker_speed":"ticker_speed", "news_ticker_custom":"ticker_custom_items"}.items():
        cfg.setdefault(new, cfg.get(old))
    return cfg


def save_config(base_dir: str, cfg: dict) -> None:
    cfg_path = os.path.join(base_dir, "config.json")
    from core.safeio import atomic_json
    atomic_json(cfg_path, cfg)


def load_version(base_dir: str) -> dict:
    for d in (base_dir, get_resource_dir()):
        ver_path = os.path.join(d, "version.json")
        if os.path.isfile(ver_path):
            try:
                with open(ver_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {"app_name": "Personal Internet TV", "version": "6.3.0"}

'''[1:-1]

# ===== tv_m2/core/epg.py =====
FILES['tv_m2/core/epg.py'] = r'''
"""XMLTV EPG and unified channel scanner (live subscriptions + optional local media)."""

import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from core.subscriptions import detect_stream_type, load_subscriptions

BROWSER_VIDEO_EXTS = (".mp4", ".webm", ".mov", ".m4v")
TRANSCODE_VIDEO_EXTS = (".mkv", ".avi", ".ts")
SUPPORTED_EXTENSIONS = BROWSER_VIDEO_EXTS + TRANSCODE_VIDEO_EXTS
KST = timezone(timedelta(hours=9))


def _clean_title(filename: str) -> str:
    stem = os.path.splitext(filename)[0]
    cleaned = re.sub(r"^\d+[_-]+", "", stem)
    return cleaned.replace("_", " ").strip() or stem


def scan_channels(media_dir: str, sub_file: str | None = None, live_only: bool = True) -> list[dict]:
    channels: list[dict] = []
    fav_set: set[str] = set()

    if sub_file:
        sub_data = load_subscriptions(sub_file)
        fav_set = set(sub_data.get("favorites", []))
    else:
        sub_data = {"channels": [], "playlists": []}

    # 1. Direct live subscription channels
    for ch in sub_data.get("channels", []):
        num = len(channels) + 1
        url = ch.get("url", "")
        stype = ch.get("stream_type") or detect_stream_type(url)
        channels.append({
            "number": num,
            "id": ch.get("id", f"sub{num}.personal.tv"),
            "name": ch.get("name", f"구독 채널 {num}"),
            "type": "live",
            "category": ch.get("category", "구독 채널"),
            "filename": url,
            "url": url,
            "logo": ch.get("logo", ""),
            "user_agent": ch.get("user_agent", ""),
            "referer": ch.get("referer", ""),
            "use_proxy": bool(ch.get("use_proxy", False)) if stype != "rtsp" else False,
            "stream_type": stype,
            "favorite": url in fav_set,
        })

    # 2. M3U playlist channels
    for pl in sub_data.get("playlists", []):
        pl_name = pl.get("name", "M3U 구독")
        for ch in pl.get("channels", []):
            num = len(channels) + 1
            url = ch.get("url", "")
            stype = ch.get("stream_type") or detect_stream_type(url)
            channels.append({
                "number": num,
                "id": ch.get("id", f"m3u{num}.personal.tv"),
                "name": ch.get("name", f"M3U 채널 {num}"),
                "type": "live",
                "category": ch.get("category", pl_name),
                "filename": f"[{pl_name}] {url}",
                "url": url,
                "logo": ch.get("logo", ""),
                "user_agent": ch.get("user_agent", ""),
                "referer": ch.get("referer", ""),
                "use_proxy": bool(ch.get("use_proxy", pl.get("use_proxy", False))) if stype != "rtsp" else False,
                "stream_type": stype,
                "favorite": url in fav_set,
            })

    # 3. Optional local personal media channels (only when live_only is False)
    if not live_only and os.path.isdir(media_dir):
        files = sorted(
            f for f in os.listdir(media_dir)
            if not f.startswith(".") and f.lower().endswith(SUPPORTED_EXTENSIONS)
        )
        for filename in files:
            num = len(channels) + 1
            title = _clean_title(filename)
            url = f"/media/{filename}"
            needs_transcode = filename.lower().endswith(TRANSCODE_VIDEO_EXTS)
            channels.append({
                "number": num,
                "id": f"ch{num}.personal.tv",
                "name": title,
                "type": "local",
                "category": "개인 소장 TV",
                "filename": filename,
                "url": url,
                "logo": "",
                "use_proxy": False,
                "stream_type": "transcode_local" if needs_transcode else "local",
                "favorite": url in fav_set,
            })

    # Preserve subscription records; move known demo streams behind real channels.
    for ch in channels:
        ch["is_test"] = ch.get("id") in {"ch_starter_akamai", "ch_starter_unified"} or ch.get("url") in {
            "https://cph-p2p-msl.akamaized.net/hls/live/2000341/test/master.m3u8",
            "https://demo.unified-streaming.com/k8s/live/stable/live.isml/.m3u8",
        }
        if ch["is_test"]:
            ch["category"] = "시험용 방송"
            ch["name"] = "[시험용] " + ch["name"]
    channels.sort(key=lambda ch: ch["is_test"])
    for number, ch in enumerate(channels, 1):
        ch["number"] = number
    return channels


def build_epg_data(media_dir: str, sub_file: str | None = None, live_only: bool = True) -> dict:
    channels = scan_channels(media_dir, sub_file, live_only=live_only)
    now = datetime.now(KST).replace(minute=0, second=0, microsecond=0)

    programmes = []
    for ch in channels:
        is_live = ch.get("type") == "live"
        is_platform = ch.get("stream_type") == "streamlink"
        for hour_offset in range(0):
            start_dt = now + timedelta(hours=hour_offset)
            stop_dt = start_dt + timedelta(hours=1)
            part_num = (hour_offset % 4) + 1
            if is_platform:
                title = f"▶ {ch['name']} (플랫폼 실시간)"
                desc = f"유튜브/플랫폼 라이브 스트림 ({ch.get('category', 'LIVE')})"
            elif is_live:
                title = f"🔴 {ch['name']} (실시간)"
                desc = f"실시간 인터넷 스트림 구독 채널 ({ch.get('category', 'LIVE')})"
            else:
                title = f"{ch['name']} - 스페셜 #{part_num}"
                desc = f"개인 소장 미디어({ch['filename']}) 24시간 가상 리니어 편성"

            programmes.append({
                "channel": ch["id"],
                "channel_number": ch["number"],
                "channel_name": ch["name"],
                "start": start_dt.strftime("%Y%m%d%H%M%S +0900"),
                "stop": stop_dt.strftime("%Y%m%d%H%M%S +0900"),
                "start_ts": int(start_dt.timestamp()),
                "stop_ts": int(stop_dt.timestamp()),
                "start_label": start_dt.strftime("%H:%M"),
                "stop_label": stop_dt.strftime("%H:%M"),
                "title": title,
                "desc": desc,
                "category": ch.get("category", "Personal TV"),
            })

    return {
        "generated_at": datetime.now(KST).isoformat(),
        "channels": channels,
        "programmes": programmes,
    }


def generate_xmltv(media_dir: str, output_path: str | None = None, sub_file: str | None = None, live_only: bool = True) -> str:
    data = build_epg_data(media_dir, sub_file, live_only=live_only)
    tv = ET.Element("tv", {"generator-info-name": "PersonalInternetTV-EPG-v6"})

    for ch in data["channels"]:
        ch_el = ET.SubElement(tv, "channel", {"id": ch["id"]})
        dn = ET.SubElement(ch_el, "display-name", {"lang": "ko"})
        dn.text = f"{ch['number']} {ch['name']}"
        if ch.get("logo"):
            ET.SubElement(ch_el, "icon", {"src": ch["logo"]})

    for prog in data["programmes"]:
        p_el = ET.SubElement(
            tv,
            "programme",
            {"start": prog["start"], "stop": prog["stop"], "channel": prog["channel"]},
        )
        t_el = ET.SubElement(p_el, "title", {"lang": "ko"})
        t_el.text = prog["title"]
        d_el = ET.SubElement(p_el, "desc", {"lang": "ko"})
        d_el.text = prog["desc"]
        c_el = ET.SubElement(p_el, "category", {"lang": "ko"})
        c_el.text = prog["category"]

    ET.indent(tv, space="  ")
    xml_bytes = ET.tostring(tv, encoding="utf-8", xml_declaration=True)
    xml_str = xml_bytes.decode("utf-8")

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(xml_str)

    return xml_str

'''[1:-1]

# ===== tv_m2/core/news_ticker.py =====
FILES['tv_m2/core/news_ticker.py'] = r'''
"""Real-time News Ticker (RSS/Atom feed fetcher + custom announcements + cache)."""

import html
import re
import ssl
import threading
import time
import xml.etree.ElementTree as ET
from urllib.request import Request, urlopen

DEFAULT_RSS_URL = "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

RSS_PRESETS = [
    {
        "id": "google-kr",
        "name": "Google 뉴스 (한국 주요뉴스)",
        "url": "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko",
    },
    {
        "id": "google-kr-tech",
        "name": "Google 뉴스 (IT·과학)",
        "url": "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=ko&gl=KR&ceid=KR:ko",
    },
    {
        "id": "google-kr-world",
        "name": "Google 뉴스 (세계)",
        "url": "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ko&gl=KR&ceid=KR:ko",
    },
    {
        "id": "yonhap-tv",
        "name": "연합뉴스TV 최신 뉴스",
        "url": "https://www.yonhapnewstv.co.kr/browse/feed/",
    },
    {
        "id": "bbc-world",
        "name": "BBC World News (영문)",
        "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
    },
]


def _clean_text(raw: str) -> str:
    txt = html.unescape(raw or "")
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def parse_feed_xml(xml_bytes: bytes, limit: int = 15) -> tuple[str, list[str]]:
    """Parse RSS 2.0 or Atom XML bytes into (feed_title, [headline, ...])."""
    root = ET.fromstring(xml_bytes)
    titles: list[str] = []
    feed_title = ""

    # RSS 2.0
    channel = root.find("channel")
    if channel is not None:
        ft = channel.findtext("title")
        if ft:
            feed_title = _clean_text(ft)
        for item in channel.findall("item"):
            t = item.findtext("title")
            cleaned = _clean_text(t or "")
            if cleaned and cleaned not in titles:
                titles.append(cleaned)
                if len(titles) >= limit:
                    break
        return feed_title, titles

    # Atom or RDF fallback (namespace-agnostic)
    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag == "title" and not feed_title and elem.text:
            feed_title = _clean_text(elem.text)
        elif tag in ("item", "entry"):
            for child in elem:
                if child.tag.split("}")[-1].lower() == "title" and child.text:
                    cleaned = _clean_text(child.text)
                    if cleaned and cleaned not in titles:
                        titles.append(cleaned)
                    break
            if len(titles) >= limit:
                break

    return feed_title, titles


class NewsTickerManager:
    def __init__(self, config: dict, cache_ttl_sec: int = 300) -> None:
        self.config = config
        self.cache_ttl_sec = cache_ttl_sec
        self.lock = threading.Lock()
        self._headlines: list[str] = []
        self._feed_title: str = "실시간 뉴스"
        self._last_fetch: float = 0.0
        self._last_error: str = ""
        self._fetching: bool = False

    def _fetch_rss(self, url: str) -> tuple[str, list[str]]:
        req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
        try:
            with urlopen(req, timeout=10) as resp:
                raw = resp.read(2 * 1024 * 1024)
        except Exception:
            # Retry with relaxed SSL if system certificate store is missing
            ctx = ssl.create_default_context()
            with urlopen(req, timeout=10, context=ctx) as resp:
                raw = resp.read(2 * 1024 * 1024)
        return parse_feed_xml(raw, limit=15)

    def refresh(self, force: bool = False) -> dict:
        rss_url = str(self.config.get("ticker_rss_url") or DEFAULT_RSS_URL).strip()
        now = time.time()
        with self.lock:
            if not force and self._headlines and (now - self._last_fetch) < self.cache_ttl_sec:
                return self._build_payload_locked()
            if self._fetching and not force:
                return self._build_payload_locked()
            self._fetching = True

        feed_title = ""
        headlines: list[str] = []
        err = ""
        if rss_url.startswith(("http://", "https://")):
            try:
                feed_title, headlines = self._fetch_rss(rss_url)
            except Exception as exc:
                err = str(exc)

        with self.lock:
            self._fetching = False
            self._last_fetch = time.time()
            if headlines:
                self._headlines = headlines
                self._feed_title = feed_title or "실시간 뉴스"
                self._last_error = ""
            else:
                self._last_error = err
            return self._build_payload_locked()

    def _build_payload_locked(self) -> dict:
        custom_raw = self.config.get("ticker_custom_items") or []
        custom_items = [str(x).strip() for x in custom_raw if str(x).strip()]
        rss_items = list(self._headlines)

        if not rss_items and not custom_items:
            rss_items = [
                "개인용 인터넷 TV 실시간 뉴스 티커가 준비되었습니다 — 구독 관리(/subscribe)에서 RSS 뉴스 주소나 자막 문구를 변경할 수 있습니다",
                "리모컨 단축키 안내: ↑↓ 채널 변경 · ←→ 볼륨 · G 편성표 · T 뉴스 자막 켜기/끄기",
            ]

        combined = custom_items + rss_items
        return {
            "enabled": bool(self.config.get("ticker_enabled", True)),
            "speed": str(self.config.get("ticker_speed", "normal")),
            "rss_url": str(self.config.get("ticker_rss_url") or DEFAULT_RSS_URL),
            "custom_items": custom_items,
            "feed_title": self._feed_title or "실시간 뉴스",
            "items": combined,
            "updated_at": int(self._last_fetch) if self._last_fetch else 0,
            "error": self._last_error,
            "presets": RSS_PRESETS,
        }

    def get_ticker_data(self, allow_async_refresh: bool = True) -> dict:
        rss_url = str(self.config.get("ticker_rss_url") or DEFAULT_RSS_URL).strip()
        now = time.time()
        need_bg = False
        with self.lock:
            if allow_async_refresh and rss_url and (not self._headlines or (now - self._last_fetch) >= self.cache_ttl_sec):
                if not self._fetching:
                    need_bg = True
            payload = self._build_payload_locked()

        if need_bg:
            threading.Thread(target=self.refresh, kwargs={"force": True}, daemon=True).start()
        return payload

'''[1:-1]

# ===== tv_m2/core/presets.py =====
FILES['tv_m2/core/presets.py'] = r'''
"""Preset packs loader and 1-click installer."""

import json
import os
import time
import uuid

from core.config import get_resource_dir
from core.subscriptions import (
    add_m3u_playlist,
    detect_stream_type,
    filter_working_channels,
    load_subscriptions,
    refresh_playlist,
    save_subscriptions,
)


def load_presets(base_dir: str) -> list[dict]:
    for root in (base_dir, get_resource_dir()):
        preset_file = os.path.join(root, "presets.json")
        if os.path.isfile(preset_file):
            try:
                with open(preset_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    from new_koogle_updates import setting
                    channels=setting("m2")
                    if channels:
                        data.append({"id":"nk-reviewed","name":"검토된 추가 채널","kind":"channels",
                            "description":"구독을 선택할 때만 추가합니다.",
                            "channels":[dict(c,category="유튜브 뉴스",use_proxy=True) for c in channels]})
                    return data
            except Exception:
                pass
    return []


def apply_preset_pack(
    base_dir: str,
    sub_file: str,
    preset_id: str,
    only_working: bool = True,
    stream_resolver=None,
) -> dict:
    presets = load_presets(base_dir)
    preset = next((p for p in presets if p.get("id") == preset_id), None)
    if not preset:
        raise ValueError("알 수 없는 프리셋입니다.")

    if preset.get("kind") == "m3u_url":
        data = load_subscriptions(sub_file)
        existing = next((p for p in data["playlists"] if p.get("url") == preset["url"]), None)
        if existing:
            return refresh_playlist(
                sub_file,
                existing["id"],
                only_working=only_working,
                stream_resolver=stream_resolver,
            )
        return add_m3u_playlist(
            sub_file,
            name=preset["name"],
            url=preset["url"],
            use_proxy=preset.get("use_proxy", True),
            limit=preset.get("limit", 40),
            only_working=only_working,
            stream_resolver=stream_resolver,
        )

    data = load_subscriptions(sub_file)
    existing_urls = {c.get("url") for c in data["channels"]}
    candidates = []
    for item in preset.get("channels", []):
        if item["url"] not in existing_urls:
            candidates.append({
                "id": f"ch_{uuid.uuid4().hex[:8]}",
                "name": item["name"],
                "url": item["url"],
                "category": item.get("category", "실시간"),
                "use_proxy": bool(item.get("use_proxy", False)),
                "stream_type": detect_stream_type(item["url"]),
                "created_at": int(time.time()),
            })
    dropped = 0
    if only_working and candidates:
        working, dropped = filter_working_channels(candidates, stream_resolver=stream_resolver)
        if working:
            candidates = working
    data["channels"].extend(candidates)
    save_subscriptions(sub_file, data)
    return {"name": preset["name"], "added_count": len(candidates), "dropped_count": dropped}

'''[1:-1]

# ===== tv_m2/core/proxy.py =====
FILES['tv_m2/core/proxy.py'] = r'''
"""CORS-bypassing stream proxy for external HLS(.m3u8) and TS/fMP4 segments."""

import re
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit
import ipaddress
import socket
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler

MAX_PROXY_BYTES = 15 * 1024 * 1024  # 15MB safety limit per proxied segment
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def validate_public_url(url):
    p = urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password:
        raise ValueError('Invalid public stream URL')
    for info in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == 'https' else 80), type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError('Non-public stream destination blocked')

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def _open_with_ssl_fallback(req, timeout=15):
    validate_public_url(req.full_url)
    return build_opener(ProxyHandler({}), SafeRedirect(), HTTPSHandler(context=ssl.create_default_context())).open(req, timeout=timeout)


def _build_headers(user_agent: str = "", referer: str = "") -> dict[str, str]:
    headers = {
        "User-Agent": user_agent or DEFAULT_UA,
        "Accept": "*/*",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    if referer:
        headers["Referer"] = referer
    return headers


def rewrite_m3u8_playlists(
    text: str,
    base_url: str,
    user_agent: str = "",
    referer: str = "",
) -> str:
    extra_qs = ""
    if user_agent:
        extra_qs += f"&ua={quote(user_agent, safe='')}"
    if referer:
        extra_qs += f"&ref={quote(referer, safe='')}"

    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            lines.append(line)
            continue
        if stripped.startswith("#"):
            if "URI=" in stripped:
                def _repl(m: re.Match) -> str:
                    quote_char = m.group(1)
                    abs_u = urljoin(base_url, m.group(2))
                    return f'URI={quote_char}/api/proxy?url={quote(abs_u, safe="")}{extra_qs}{quote_char}'

                line = re.sub(r'URI=(["\'])([^"\']+)\1', _repl, line)
            lines.append(line)
        else:
            abs_url = urljoin(base_url, stripped)
            lines.append(f"/api/proxy?url={quote(abs_url, safe='')}{extra_qs}")
    return "\n".join(lines)


def fetch_proxied_stream(
    target_url: str,
    user_agent: str = "",
    referer: str = "",
) -> tuple[int, str, bytes]:
    req = Request(target_url, headers=_build_headers(user_agent, referer))
    try:
        with _open_with_ssl_fallback(req, timeout=15) as resp:
            status = getattr(resp, "status", 200)
            final_url = resp.geturl() or target_url
            ctype = resp.headers.get("Content-Type", "application/octet-stream")
            raw = resp.read(MAX_PROXY_BYTES + 1)
            if len(raw) > MAX_PROXY_BYTES:
                raise ValueError("Stream segment exceeds size limit")
    except HTTPError as exc:
        err_body = exc.read(4096) if hasattr(exc, "read") else b""
        return exc.code, "text/plain; charset=utf-8", err_body or str(exc).encode("utf-8")

    lower_url = final_url.lower()
    is_m3u8 = (
        "mpegurl" in ctype.lower()
        or ".m3u8" in lower_url
        or raw.lstrip().startswith(b"#EXTM3U")
    )
    if is_m3u8:
        text = raw.decode("utf-8-sig", errors="replace")
        if not text.lstrip().startswith("#EXTM3U"):
            raise ValueError("Upstream did not return an HLS playlist")
        rewritten = rewrite_m3u8_playlists(text, final_url, user_agent=user_agent, referer=referer)
        return status, "application/vnd.apple.mpegurl; charset=utf-8", rewritten.encode("utf-8")

    return status, ctype, raw


def check_stream_health(
    target_url: str,
    user_agent: str = "",
    referer: str = "",
    timeout: int = 6,
) -> dict:
    """Probe an external stream URL and verify it returns a playable playlist or media."""
    req = Request(target_url, headers=_build_headers(user_agent, referer))
    try:
        with _open_with_ssl_fallback(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            final_url = (resp.geturl() or target_url).lower()
            ctype = (resp.headers.get("Content-Type") or "").lower()
            sample = resp.read(4096)
            text_head = sample.decode("utf-8", errors="ignore").lstrip()

            if status >= 400:
                return {"ok": False, "status": status, "is_hls": False, "reason": f"HTTP {status}"}

            if "text/html" in ctype or text_head.startswith("<!doctype") or text_head.startswith("<html"):
                return {"ok": False, "status": status, "is_hls": False, "reason": "HTML 페이지 응답 (스트림 아님)"}

            is_hls = (
                "mpegurl" in ctype
                or ".m3u8" in final_url
                or text_head.startswith("#EXTM3U")
            )
            if is_hls:
                if "#EXTM3U" not in text_head:
                    return {"ok": False, "status": status, "is_hls": False, "reason": "잘못된 M3U8 응답"}
                has_entries = any(
                    tok in text_head
                    for tok in ("#EXTINF", "#EXT-X-STREAM-INF", "#EXT-X-TARGETDURATION", ".ts", ".m3u8", ".mp4", ".m4s")
                )
                if not has_entries:
                    return {"ok": False, "status": status, "is_hls": True, "reason": "빈 플레이리스트 (방송 중단)"}
            return {"ok": True, "status": status, "is_hls": is_hls, "reason": "주소 연결 확인 (영상 미검증)"}
    except HTTPError as exc:
        return {"ok": False, "status": exc.code, "is_hls": False, "reason": f"HTTP {exc.code}"}
    except URLError as exc:
        return {"ok": False, "status": 0, "is_hls": False, "reason": f"연결 실패 ({exc.reason})"}
    except Exception as exc:
        return {"ok": False, "status": 0, "is_hls": False, "reason": str(exc)[:60]}

'''[1:-1]

# ===== tv_m2/core/safeio.py =====
FILES['tv_m2/core/safeio.py'] = r'''
import json, os, tempfile, shutil, threading
lock = threading.RLock()
def atomic_json(path, data):
    with lock:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)))
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush(); os.fsync(f.fileno())
            if os.path.isfile(path):
                try:
                    with open(path, encoding='utf-8') as f: json.load(f)
                    shutil.copy2(path, path+'.bak')
                except (ValueError, OSError): pass
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

'''[1:-1]

# ===== tv_m2/core/state.py =====
FILES['tv_m2/core/state.py'] = r'''
"""Thread-safe TV State Manager with Persistent Channel Memory, News Ticker, Prev CH, Favorites, Aspect Mode, Sleep Timer & SSE."""

import json
import os
import queue
import secrets
import threading
import time

from core.epg import scan_channels
from core.subscriptions import toggle_favorite


class TVStateManager:
    def __init__(self, media_dir: str, sub_file: str, config: dict, state_file: str | None = None) -> None:
        self.media_dir = media_dir
        self.sub_file = sub_file
        self.config = config
        self.state_file = state_file or os.path.join(os.path.dirname(sub_file), "player_state.json")
        self.lock = threading.Lock()

        fixed_pin = str(config.get("fixed_pin", "")).strip()
        self.pin = fixed_pin if (len(fixed_pin) == 4 and fixed_pin.isdigit()) else f"{1000 + secrets.randbelow(9000)}"

        self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
        self.channel_index = 0
        self.prev_channel_index = 0
        self.volume = int(config.get("default_volume", 70))
        self.muted = False
        self.power = True
        self.guide_open = False
        self.aspect_mode = config.get("aspect_mode", "contain")  # contain | cover
        self.ticker_enabled = bool(config.get("ticker_enabled", True))
        self.sleep_until = 0.0  # epoch timestamp, 0 = off
        self.last_text = ""
        self.start_time = time.time()
        self.subscribers: list[queue.Queue] = []

        self._load_persisted_state()
        if self.channels and self.channels[self.channel_index].get("is_test"):
            self.channel_index = next((i for i, ch in enumerate(self.channels) if not ch.get("is_test")), self.channel_index)

        self._sleep_thread = threading.Thread(target=self._sleep_watchdog, daemon=True)
        self._sleep_thread.start()

    def _find_channel_index_by_url(self, url: str) -> int | None:
        if not url:
            return None
        for idx, ch in enumerate(self.channels):
            if ch.get("url") == url:
                return idx
        return None

    def _load_persisted_state(self) -> None:
        if not self.state_file or not os.path.isfile(self.state_file):
            return
        try:
            with open(self.state_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if not isinstance(saved, dict):
                return

            total = len(self.channels)
            if total > 0:
                idx = self._find_channel_index_by_url(str(saved.get("last_channel_url", "")))
                if idx is None:
                    num = int(saved.get("last_channel_number", 1) or 1)
                    idx = max(0, min(total - 1, num - 1))
                self.channel_index = idx

                prev_idx = self._find_channel_index_by_url(str(saved.get("prev_channel_url", "")))
                self.prev_channel_index = prev_idx if prev_idx is not None else self.channel_index

            if isinstance(saved.get("volume"), (int, float)):
                self.volume = max(0, min(100, int(saved["volume"])))
            if isinstance(saved.get("muted"), bool):
                self.muted = saved["muted"]
            if saved.get("aspect_mode") in ("contain", "cover"):
                self.aspect_mode = saved["aspect_mode"]
            if isinstance(saved.get("ticker_enabled"), bool):
                self.ticker_enabled = saved["ticker_enabled"]
                self.config["ticker_enabled"] = self.ticker_enabled
        except Exception:
            pass

    def _save_persisted_state(self) -> None:
        if not self.state_file:
            return
        try:
            ch_url = ""
            ch_num = 1
            prev_url = ""
            if 0 <= self.channel_index < len(self.channels):
                ch_url = self.channels[self.channel_index].get("url", "")
                ch_num = int(self.channels[self.channel_index].get("number", 1))
            if 0 <= self.prev_channel_index < len(self.channels):
                prev_url = self.channels[self.prev_channel_index].get("url", "")

            payload = {
                "last_channel_url": ch_url,
                "last_channel_number": ch_num,
                "prev_channel_url": prev_url,
                "volume": self.volume,
                "muted": self.muted,
                "aspect_mode": self.aspect_mode,
                "ticker_enabled": self.ticker_enabled,
                "live_only": bool(self.config.get("live_only", True)),
                "updated_at": int(time.time()),
            }
            from core.safeio import atomic_json
            atomic_json(self.state_file, payload)
        except Exception:
            pass

    def _sleep_watchdog(self) -> None:
        while True:
            time.sleep(2)
            should_power_off = False
            with self.lock:
                if self.sleep_until > 0 and time.time() >= self.sleep_until:
                    self.sleep_until = 0.0
                    if self.power:
                        self.power = False
                        self.guide_open = False
                        should_power_off = True
            if should_power_off:
                self.broadcast("command", self.get_snapshot(action="SLEEP_OFF"))

    def refresh_channels(self) -> list[dict]:
        with self.lock:
            cur_url = (
                self.channels[self.channel_index].get("url", "")
                if 0 <= self.channel_index < len(self.channels)
                else ""
            )
            self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
            matched = self._find_channel_index_by_url(cur_url)
            if matched is not None:
                self.channel_index = matched
            elif self.channel_index >= len(self.channels):
                self.channel_index = 0
            if self.prev_channel_index >= len(self.channels):
                self.prev_channel_index = 0
            self._save_persisted_state()
            channels_copy = list(self.channels)
        self.broadcast("channels_updated", self.get_snapshot(action="CHANNELS_UPDATED"))
        return channels_copy

    def notify_ticker_updated(self) -> None:
        with self.lock:
            self.ticker_enabled = bool(self.config.get("ticker_enabled", True))
            self._save_persisted_state()
        self.broadcast("ticker_updated", self.get_snapshot(action="TICKER_UPDATED"))

    def get_snapshot(self, action: str | None = None, value=None) -> dict:
        with self.lock:
            sleep_remaining = max(0, int(self.sleep_until - time.time())) if self.sleep_until > 0 else 0
            snap = {
                "power": self.power,
                "channel_index": self.channel_index,
                "prev_channel_index": self.prev_channel_index,
                "volume": self.volume,
                "muted": self.muted,
                "guide_open": self.guide_open,
                "aspect_mode": self.aspect_mode,
                "ticker_enabled": self.ticker_enabled,
                "ticker_speed": str(self.config.get("ticker_speed", "normal")),
                "live_only": bool(self.config.get("live_only", True)),
                "sleep_remaining_sec": sleep_remaining,
                "last_text": self.last_text,
                "channels": list(self.channels),
                "server_uptime": round(time.time() - self.start_time, 2),
            }
            if action is not None:
                snap["action"] = action
                snap["value"] = value
            return snap

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=50)
        with self.lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def broadcast(self, event_type: str, payload: dict) -> None:
        message = json.dumps({"type": event_type, "payload": payload}, ensure_ascii=False)
        with self.lock:
            dead = []
            for q in self.subscribers:
                try:
                    q.put_nowait(message)
                except queue.Full:
                    dead.append(q)
            for q in dead:
                self.subscribers.remove(q)

    def handle_command(self, action: str, value=None) -> dict:
        with self.lock:
            self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
            total = len(self.channels)
            should_save = False

            if action == "POWER":
                self.power = not self.power
                if not self.power:
                    self.sleep_until = 0.0
                    self.guide_open = False
            elif action == "MUTE":
                self.muted = not self.muted
                should_save = True
            elif action == "VOL_UP":
                self.muted = False
                self.volume = min(100, self.volume + 5)
                should_save = True
            elif action == "VOL_DOWN":
                self.muted = False
                self.volume = max(0, self.volume - 5)
                should_save = True
            elif action == "CH_UP" and total > 0:
                self.power = True
                self.prev_channel_index = self.channel_index
                self.channel_index = (self.channel_index + 1) % total
                should_save = True
            elif action == "CH_DOWN" and total > 0:
                self.power = True
                self.prev_channel_index = self.channel_index
                self.channel_index = (self.channel_index - 1) % total
                should_save = True
            elif action == "PREV_CH" and total > 0:
                self.power = True
                self.channel_index, self.prev_channel_index = self.prev_channel_index, self.channel_index
                self.guide_open = False
                should_save = True
            elif action == "CH_NUM" and total > 0:
                try:
                    num = int(value)
                    if 1 <= num <= total:
                        self.power = True
                        if self.channel_index != num - 1:
                            self.prev_channel_index = self.channel_index
                        self.channel_index = num - 1
                        self.guide_open = False
                        should_save = True
                except (TypeError, ValueError):
                    pass
            elif action == "GUIDE":
                self.power = True
                self.guide_open = not self.guide_open
            elif action == "BACK":
                if self.guide_open:
                    self.guide_open = False
            elif action == "ASPECT":
                self.aspect_mode = "cover" if self.aspect_mode == "contain" else "contain"
                should_save = True
            elif action == "TICKER_TOGGLE":
                self.ticker_enabled = not self.ticker_enabled if value is None else bool(value)
                self.config["ticker_enabled"] = self.ticker_enabled
                should_save = True
            elif action == "SLEEP":
                try:
                    mins = int(value or 0)
                    self.sleep_until = time.time() + mins * 60 if mins > 0 else 0.0
                except (TypeError, ValueError):
                    self.sleep_until = 0.0
            elif action == "FAV_TOGGLE" and total > 0:
                target_idx = self.channel_index
                if value is not None:
                    try:
                        n = int(value)
                        if 1 <= n <= total:
                            target_idx = n - 1
                    except (TypeError, ValueError):
                        pass
                ch_url = self.channels[target_idx]["url"]
                toggle_favorite(self.sub_file, ch_url)
                self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
            elif action == "TEXT_INPUT":
                self.last_text = str(value or "").strip()[:120]

            if should_save:
                self._save_persisted_state()

        snapshot = self.get_snapshot(action=action, value=value)
        self.broadcast("command", snapshot)
        return snapshot

'''[1:-1]

# ===== tv_m2/core/stream_resolver.py =====
FILES['tv_m2/core/stream_resolver.py'] = r'''
"""
Streamlink & yt-dlp Live Platform Resolver (v6.12)
- Supports:
  1. In-process Python `streamlink` library (works inside PyInstaller .exe without external binaries!)
  2. External `streamlink` CLI / `python -m streamlink`
  3. External `yt-dlp` fallback
  4. YouTube live video_id extraction for instant YouTube embed fallback
  5. Automatic background installation of `streamlink` when running from Python source.
"""

import re
import shutil
import ssl
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, quote, urlparse
from urllib.request import Request, urlopen

PLATFORM_HOSTS = (
    "youtube.com",
    "youtu.be",
    "twitch.tv",
    "dailymotion.com",
    "dai.ly",
    "kick.com",
    "chzzk.naver.com",
    "sooplive.co.kr",
    "afreecatv.com",
    "vimeo.com",
    "facebook.com",
    "fb.watch",
    "tiktok.com",
)


def is_platform_url(url: str) -> bool:
    low = (url or "").strip().lower()
    if low.startswith("streamlink://"):
        return True
    try:
        host = (urlparse(low).hostname or "").lower()
    except Exception:
        return False
    return any(host == h or host.endswith("." + h) for h in PLATFORM_HOSTS)


def is_youtube_url(url: str) -> bool:
    low = (url or "").strip().lower()
    try:
        host = (urlparse(low).hostname or "").lower()
    except Exception:
        return False
    return any(host == h or host.endswith("." + h) for h in ("youtube.com", "youtu.be"))


def normalize_platform_url(url: str) -> str:
    u = (url or "").strip()
    if u.lower().startswith("streamlink://"):
        return "https://" + u[len("streamlink://"):].lstrip("/")
    return u


def extract_youtube_video_id(url: str, timeout: int = 6) -> str:
    """Extract the active 11-char YouTube video_id from a watch, youtu.be, or /live URL."""
    u = normalize_platform_url(url)
    if not is_youtube_url(u):
        return ""
    parsed = urlparse(u)
    if parsed.hostname and parsed.hostname.endswith("youtu.be"):
        vid = parsed.path.strip("/").split("/")[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            return vid
    qs = parse_qs(parsed.query)
    if "v" in qs and qs["v"]:
        vid = qs["v"][0]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            return vid
    m_path = re.search(r"/(?:live|embed|shorts)/([A-Za-z0-9_-]{11})", parsed.path)
    if m_path:
        return m_path.group(1)

    # Fetch /live or channel page and inspect canonical / videoId
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    req = Request(u, headers=headers)
    try:
        try:
            resp = urlopen(req, timeout=timeout, context=ssl.create_default_context())
        except Exception:
            resp = urlopen(req, timeout=timeout, context=ssl.create_default_context())
        with resp:
            final_url = resp.geturl() or u
            m_fin = re.search(r"[?&]v=([A-Za-z0-9_-]{11})", final_url)
            if m_fin:
                return m_fin.group(1)
            html = resp.read(300_000).decode("utf-8", errors="ignore")
            m_can = re.search(r'rel="canonical"\s+href="https://www\.youtube\.com/watch\?v=([A-Za-z0-9_-]{11})"', html)
            if m_can:
                return m_can.group(1)
            m_vid = re.search(r'"videoId"\s*:\s*"([A-Za-z0-9_-]{11})"', html)
            if m_vid:
                return m_vid.group(1)
    except Exception:
        pass
    return ""


class StreamlinkResolver:
    def __init__(self, cache_ttl_sec: int = 180) -> None:
        self.cache_ttl_sec = cache_ttl_sec
        self.lock = threading.Lock()
        # url -> (timestamp, stream_url, user_agent, youtube_id)
        self._url_cache: dict[str, tuple[float, str, str, str]] = {}
        self.install_state = "idle"  # idle | installing | ready | failed
        self.install_message = ""

    def _has_inprocess_streamlink(self) -> bool:
        try:
            import streamlink  # noqa: F401
            return True
        except Exception:
            return False

    def _find_streamlink(self) -> list[str] | None:
        exe = shutil.which("streamlink")
        if exe:
            return [exe]
        if not getattr(sys, "frozen", False):
            try:
                res = subprocess.run(
                    [sys.executable, "-m", "streamlink", "--version"],
                    capture_output=True,
                    timeout=5,
                )
                if res.returncode == 0:
                    return [sys.executable, "-m", "streamlink"]
            except Exception:
                pass
        return None

    def _find_ytdlp(self) -> list[str] | None:
        exe = shutil.which("yt-dlp")
        if exe:
            return [exe]
        return None

    def get_status(self) -> dict:
        inproc = self._has_inprocess_streamlink()
        sl = self._find_streamlink()
        yd = self._find_ytdlp()
        any_ok = bool(inproc or sl or yd)
        binary = (
            "embedded streamlink"
            if inproc and not sl
            else (" ".join(sl) if sl else (" ".join(yd) if yd else "not installed"))
        )
        return {
            "streamlink_available": bool(inproc or sl),
            "embedded_available": inproc,
            "ytdlp_available": bool(yd),
            "any_available": any_ok,
            "installing": self.install_state == "installing",
            "install_state": self.install_state,
            "install_message": self.install_message,
            "binary": binary,
        }

    def ensure_installed_async(self, on_complete=None) -> bool:
        """Automatically install streamlink in background if missing (non-frozen Python mode)."""
        if self._has_inprocess_streamlink() or self._find_streamlink():
            self.install_state = "ready"
            self.install_message = "Streamlink 준비됨"
            if on_complete:
                on_complete(True, self.install_message)
            return True

        if getattr(sys, "frozen", False):
            self.install_state = "failed"
            self.install_message = "실행 파일 내장 Streamlink 로드 실패"
            if on_complete:
                on_complete(False, self.install_message)
            return False

        with self.lock:
            if self.install_state == "installing":
                return False
            self.install_state = "installing"
            self.install_message = "Streamlink 자동 설치 중..."

        def _worker() -> None:
            ok = False
            msg = ""
            try:
                res = subprocess.run(
                    [sys.executable, "-m", "pip", "install", "-U", "streamlink"],
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                ok = res.returncode == 0
                msg = (
                    "Streamlink 자동 설치 완료"
                    if ok
                    else f"Streamlink 설치 실패: {(res.stderr or res.stdout or '')[:120]}"
                )
            except Exception as exc:
                msg = f"Streamlink 설치 오류: {exc}"

            with self.lock:
                self.install_state = "ready" if ok else "failed"
                self.install_message = msg
            if on_complete:
                try:
                    on_complete(ok, msg)
                except Exception:
                    pass

        threading.Thread(target=_worker, daemon=True).start()
        return False

    def _resolve_inprocess(self, url: str, quality: str) -> tuple[str, str]:
        from streamlink import Streamlink  # type: ignore

        session = Streamlink()
        if "twitch.tv" in url.lower():
            session.set_option("twitch-disable-ads", True)
        ua = str(session.http.headers.get("User-Agent", "") or "")
        streams = session.streams(url)
        if not streams:
            raise RuntimeError("해당 채널이 현재 실시간 방송(라이브) 중이 아니거나 비공개 상태입니다.")

        candidates = [q.strip() for q in quality.split(",") if q.strip()]
        for q in candidates:
            if q in streams and hasattr(streams[q], "url"):
                return streams[q].url, ua
        for key in ("best", "720p", "720p60", "480p", "worst"):
            if key in streams and hasattr(streams[key], "url"):
                return streams[key].url, ua
        for s in streams.values():
            if hasattr(s, "url"):
                return s.url, ua
        raise RuntimeError("재생 가능한 스트림 URL을 찾지 못했습니다.")

    def _build_streamlink_args(self, base_cmd: list[str], url: str, quality: str) -> list[str]:
        args = list(base_cmd) + ["--stream-url"]
        if "twitch.tv" in url.lower():
            args.append("--twitch-disable-ads")
        args += [url, quality]
        return args

    def resolve_hls_details(self, raw_url: str, quality: str = "720p,best") -> tuple[str, str, str]:
        url = normalize_platform_url(raw_url)
        now = time.time()
        with self.lock:
            cached = self._url_cache.get(url)
            if cached and (now - cached[0]) < self.cache_ttl_sec:
                return cached[1], cached[2], cached[3]

        yt_id = extract_youtube_video_id(url) if is_youtube_url(url) else ""
        last_err = ""

        # 1. Try in-process Streamlink (works inside PyInstaller .exe and standard Python)
        if self._has_inprocess_streamlink():
            try:
                resolved, ua = self._resolve_inprocess(url, quality)
                if resolved and resolved.startswith("http"):
                    with self.lock:
                        self._url_cache[url] = (now, resolved, ua, yt_id)
                    return resolved, ua, yt_id
            except Exception as exc:
                last_err = str(exc)

        # 2. Try Streamlink CLI
        sl = self._find_streamlink()
        if sl:
            try:
                cmd = self._build_streamlink_args(sl, url, quality)
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                out = (res.stdout or "").strip()
                if res.returncode == 0 and out.startswith("http"):
                    resolved = out.splitlines()[-1].strip()
                    with self.lock:
                        self._url_cache[url] = (now, resolved, "", yt_id)
                    return resolved, "", yt_id
                last_err = (res.stderr or res.stdout or "").strip()
            except Exception as exc:
                last_err = str(exc)

        # 3. Try yt-dlp fallback
        yd = self._find_ytdlp()
        if yd:
            try:
                cmd = yd + ["--no-playlist", "-g", "-f", "best[protocol^=m3u8]/best", url]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                out = (res.stdout or "").strip()
                if res.returncode == 0 and out.startswith("http"):
                    resolved = out.splitlines()[0].strip()
                    with self.lock:
                        self._url_cache[url] = (now, resolved, "", yt_id)
                    return resolved, "", yt_id
                if not last_err:
                    last_err = (res.stderr or "").strip()
            except Exception as exc:
                if not last_err:
                    last_err = str(exc)

        if self.install_state == "installing":
            raise RuntimeError("INSTALLING:Streamlink 자동 설치 중입니다. 잠시 후 자동으로 다시 연결합니다.")
        if not self._has_inprocess_streamlink() and not sl and not yd:
            raise RuntimeError(
                "유튜브/플랫폼 라이브 재생을 위해 Streamlink가 필요합니다. "
                "제어판에서 'Streamlink 설치'를 진행해 주세요."
            )
        if "No playable streams found" in last_err or "Unable to find" in last_err:
            raise RuntimeError("해당 채널이 현재 실시간 방송(라이브) 중이 아니거나 비공개 상태입니다.")
        raise RuntimeError(f"플랫폼 스트림 추출 실패: {last_err[:140] or '알 수 없는 오류'}")

    def resolve_hls_url(self, raw_url: str, quality: str = "720p,best") -> str:
        resolved, _, _ = self.resolve_hls_details(raw_url, quality=quality)
        return resolved

    def resolve_for_player(self, raw_url: str, quality: str = "720p,best", use_proxy: bool = True) -> dict:
        yt_id = ""
        try:
            stream_url, ua, yt_id = self.resolve_hls_details(raw_url, quality=quality)
        except Exception as exc:
            # If YouTube video_id can still be extracted, allow direct YouTube embed fallback
            if is_youtube_url(raw_url):
                yt_id = extract_youtube_video_id(raw_url)
                if yt_id:
                    return {
                        "mode": "youtube_embed",
                        "url": f"https://www.youtube.com/embed/{yt_id}?autoplay=1&mute=1&playsinline=1&rel=0",
                        "direct_url": "",
                        "youtube_id": yt_id,
                        "embed_url": f"https://www.youtube.com/embed/{yt_id}?autoplay=1&mute=1&playsinline=1&rel=0",
                        "is_hls": False,
                    }
            raise exc

        is_hls = ".m3u8" in stream_url.lower() or "hls_playlist" in stream_url.lower()
        embed_url = (
            f"https://www.youtube.com/embed/{yt_id}?autoplay=1&mute=1&playsinline=1&rel=0"
            if yt_id
            else ""
        )
        if use_proxy:
            proxy_url = "/api/proxy?url=" + quote(stream_url, safe="")
            if ua:
                proxy_url += "&ua=" + quote(ua, safe="")
            return {
                "mode": "hls_url" if is_hls else "direct_video",
                "url": proxy_url,
                "direct_url": stream_url,
                "youtube_id": yt_id,
                "embed_url": embed_url,
                "is_hls": is_hls,
            }
        return {
            "mode": "hls_url" if is_hls else "direct_video",
            "url": stream_url,
            "direct_url": stream_url,
            "youtube_id": yt_id,
            "embed_url": embed_url,
            "is_hls": is_hls,
        }

    def check_health(self, raw_url: str, quality: str = "720p,best") -> dict:
        status = self.get_status()
        if status.get("installing"):
            return {"ok": False, "code": 0, "message": "⏳ Streamlink 자동 설치 중"}
        if not status["any_available"]:
            return {"ok": False, "code": 0, "message": "Streamlink 미설치 (설치 필요)"}
        try:
            self.resolve_hls_url(raw_url, quality=quality)
            return {"ok": True, "code": 200, "message": "방송 주소 확인 (영상 미검증)"}
        except Exception as exc:
            return {"ok": False, "code": 0, "message": str(exc)[:120]}

'''[1:-1]

# ===== tv_m2/core/subscriptions.py =====
FILES['tv_m2/core/subscriptions.py'] = r'''
"""Subscription manager: M3U parser, presets, custom live channels, and favorites."""

import json
import os
import re
import ssl
import time
import uuid
from urllib.error import URLError
from urllib.request import Request, urlopen

from core.config import get_resource_dir
from core.proxy import DEFAULT_UA
from core.stream_resolver import is_platform_url

ALLOWED_SCHEMES = ("http://", "https://", "rtsp://", "rtp://", "streamlink://")


def load_subscriptions(sub_file: str) -> dict:
    default_data = {"schema_version": 2, "playlists": [], "channels": [], "favorites": []}
    if not os.path.isfile(sub_file):
        bundled = os.path.join(get_resource_dir(), "subscriptions.json")
        if os.path.isfile(bundled) and os.path.abspath(bundled) != os.path.abspath(sub_file):
            try:
                with open(bundled, "r", encoding="utf-8") as bf:
                    seeded = json.load(bf)
                if isinstance(seeded, dict):
                    seeded.setdefault("schema_version", 2)
                    seeded.setdefault("playlists", [])
                    seeded.setdefault("channels", [])
                    seeded.setdefault("favorites", [])
                    save_subscriptions(sub_file, seeded)
                    return seeded
            except Exception:
                pass
        save_subscriptions(sub_file, default_data)
        return default_data
    try:
        with open(sub_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return default_data
        data.setdefault("schema_version", 2)
        data.setdefault("playlists", [])
        data.setdefault("channels", [])
        data.setdefault("favorites", [])
        return data
    except Exception:
        return default_data


def save_subscriptions(sub_file: str, data: dict) -> None:
    from core.safeio import atomic_json
    atomic_json(sub_file, data)


def detect_stream_type(url: str) -> str:
    if is_platform_url(url):
        return "streamlink"
    lower = (url or "").lower()
    if lower.startswith("rtsp://") or lower.startswith("rtp://"):
        return "rtsp"
    if ".m3u8" in lower or "mpegurl" in lower or "/hls/" in lower or "playlist" in lower:
        return "hls"
    return "video"


def _extract_tvhlink_url(line: str) -> str | None:
    """Extract target livestream URL if user pastes a TVHlink pipe:// streamlink line."""
    if not line.lower().startswith("pipe://"):
        return None
    m = re.search(r"https?://\S+", line)
    return m.group(0) if m else None


def parse_m3u_text(text: str, source_name: str = "M3U 구독", use_proxy: bool = False, limit: int = 80) -> list[dict]:
    items: list[dict] = []
    pending_name: str | None = None
    pending_group: str = source_name
    pending_logo: str = ""
    pending_tvg_id: str = ""
    pending_ua: str = ""
    pending_ref: str = ""

    for raw_line in text.lstrip("\ufeff").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            grp = re.search(r'group-title="([^"]*)"', line)
            pending_group = grp.group(1).strip() if grp and grp.group(1).strip() else source_name
            logo = re.search(r'tvg-logo="([^"]*)"', line)
            pending_logo = logo.group(1).strip() if logo else ""
            tid = re.search(r'tvg-id="([^"]*)"', line)
            pending_tvg_id = tid.group(1).strip() if tid else ""
            ua_m = re.search(r'http-user-agent="([^"]*)"', line)
            if ua_m:
                pending_ua = ua_m.group(1).strip()
            ref_m = re.search(r'http-referrer="([^"]*)"', line)
            if ref_m:
                pending_ref = ref_m.group(1).strip()
            if "," in line:
                pending_name = line.split(",", 1)[1].strip()
        elif line.startswith("#EXTGRP:"):
            grp_val = line.split(":", 1)[1].strip()
            if grp_val:
                pending_group = grp_val
        elif line.startswith("#EXTVLCOPT:"):
            opt = line.split(":", 1)[1].strip()
            if opt.lower().startswith("http-user-agent="):
                pending_ua = opt.split("=", 1)[1].strip()
            elif opt.lower().startswith("http-referrer="):
                pending_ref = opt.split("=", 1)[1].strip()
        elif line.startswith("#"):
            continue
        else:
            target_url = _extract_tvhlink_url(line) or (line if line.startswith(ALLOWED_SCHEMES) else None)
            if not target_url:
                continue
            name = pending_name or f"스트림 {len(items) + 1}"
            items.append({
                "id": f"sub_{uuid.uuid4().hex[:8]}",
                "name": name[:80],
                "url": target_url,
                "category": pending_group[:40],
                "logo": pending_logo,
                "tvg_id": pending_tvg_id,
                "user_agent": pending_ua,
                "referer": pending_ref,
                "use_proxy": bool(use_proxy),
                "stream_type": detect_stream_type(target_url),
            })
            pending_name = None
            pending_logo = ""
            pending_tvg_id = ""
            pending_ua = ""
            pending_ref = ""
            if len(items) >= limit:
                break
    return items


def fetch_m3u_url(url: str) -> str:
    req = Request(
        url,
        headers={
            "User-Agent": DEFAULT_UA,
            "Accept": "*/*",
        },
    )
    try:
        with urlopen(req, timeout=15) as resp:
            raw = resp.read(3 * 1024 * 1024)
    except URLError:
        ctx = ssl.create_default_context()
        with urlopen(req, timeout=15, context=ctx) as resp:
            raw = resp.read(3 * 1024 * 1024)
    return raw.decode("utf-8", errors="replace")


def add_single_channel(sub_file: str, name: str, url: str, category: str = "구독 채널", use_proxy: bool = False, logo: str = "") -> dict:
    data = load_subscriptions(sub_file)
    clean_url = url.strip()
    ch = {
        "id": f"ch_{uuid.uuid4().hex[:8]}",
        "name": name.strip()[:80],
        "url": clean_url,
        "category": (category or "구독 채널").strip()[:40],
        "logo": (logo or "").strip(),
        "user_agent": "",
        "referer": "",
        "use_proxy": bool(use_proxy),
        "stream_type": detect_stream_type(clean_url),
        "created_at": int(time.time()),
    }
    data["channels"].append(ch)
    save_subscriptions(sub_file, data)
    return ch


def add_m3u_playlist(
    sub_file: str,
    name: str,
    url: str = "",
    raw_text: str = "",
    use_proxy: bool = False,
    limit: int = 60,
    only_working: bool = False,
    stream_resolver=None,
) -> dict:
    text = raw_text.strip() if raw_text and raw_text.strip() else fetch_m3u_url(url.strip())
    parsed = parse_m3u_text(text, source_name=name or "M3U 구독", use_proxy=use_proxy, limit=limit)
    if not parsed:
        raise ValueError("M3U에서 재생 가능한 스트림 주소를 찾지 못했습니다.")

    dropped = 0
    if only_working:
        working, dropped = filter_working_channels(parsed, stream_resolver=stream_resolver)
        if not working:
            raise ValueError("불러온 목록 중 현재 시청 가능한(정상 연결) 실시간 채널이 없습니다.")
        parsed = working

    data = load_subscriptions(sub_file)
    pl = {
        "id": f"pl_{uuid.uuid4().hex[:8]}",
        "name": (name or "M3U 구독").strip()[:60],
        "url": url.strip(),
        "use_proxy": bool(use_proxy),
        "channels": parsed,
        "dropped_count": dropped,
        "updated_at": int(time.time()),
    }
    data["playlists"].append(pl)
    save_subscriptions(sub_file, data)
    return pl


def refresh_playlist(
    sub_file: str,
    playlist_id: str,
    only_working: bool = False,
    stream_resolver=None,
) -> dict:
    data = load_subscriptions(sub_file)
    for pl in data["playlists"]:
        if pl["id"] == playlist_id:
            if not pl.get("url"):
                raise ValueError("직접 붙여넣은 M3U는 URL 새로고침을 지원하지 않습니다.")
            text = fetch_m3u_url(pl["url"])
            parsed = parse_m3u_text(text, source_name=pl["name"], use_proxy=pl.get("use_proxy", False))
            if parsed:
                dropped = 0
                if only_working:
                    working, dropped = filter_working_channels(parsed, stream_resolver=stream_resolver)
                    if working:
                        parsed = working
                pl["channels"] = parsed
                pl["dropped_count"] = dropped
                pl["updated_at"] = int(time.time())
                save_subscriptions(sub_file, data)
            return pl
    raise ValueError("플레이리스트를 찾을 수 없습니다.")


def delete_subscription_item(sub_file: str, item_type: str, item_id: str) -> bool:
    data = load_subscriptions(sub_file)
    before = len(data["channels"]) + len(data["playlists"])
    if item_type == "channel":
        data["channels"] = [c for c in data["channels"] if c["id"] != item_id]
    elif item_type == "playlist":
        data["playlists"] = [p for p in data["playlists"] if p["id"] != item_id]
    after = len(data["channels"]) + len(data["playlists"])
    if before != after:
        save_subscriptions(sub_file, data)
        return True
    return False


def toggle_favorite(sub_file: str, channel_url: str) -> list[str]:
    data = load_subscriptions(sub_file)
    favs = list(data.get("favorites", []))
    if channel_url in favs:
        favs.remove(channel_url)
    else:
        favs.append(channel_url)
    data["favorites"] = favs
    save_subscriptions(sub_file, data)
    return favs


def filter_working_channels(items: list[dict], stream_resolver=None, max_workers: int = 16) -> tuple[list[dict], int]:
    """Keep only channels that respond as playable live streams."""
    if not items:
        return [], 0
    from concurrent.futures import ThreadPoolExecutor
    from core.proxy import check_stream_health

    def _probe(ch: dict) -> tuple[dict, bool]:
        stype = ch.get("stream_type") or detect_stream_type(ch.get("url", ""))
        if stype == "rtsp":
            return ch, True
        if stype == "streamlink":
            if stream_resolver is None:
                return ch, True
            res = stream_resolver.check_health(ch["url"])
            return ch, bool(res.get("ok"))
        res = check_stream_health(
            ch["url"],
            user_agent=ch.get("user_agent", ""),
            referer=ch.get("referer", ""),
            timeout=3,
        )
        return ch, bool(res.get("ok"))

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        checked = list(pool.map(_probe, items))

    working = [ch for ch, ok in checked if ok]
    dropped = len(items) - len(working)
    return working, dropped


def prune_dead_channels(sub_file: str, dead_urls: set[str] | list[str]) -> dict:
    """Remove dead/unplayable channel URLs from both single channels and playlists."""
    dead_set = {str(u).strip() for u in dead_urls if u}
    if not dead_set:
        data = load_subscriptions(sub_file)
        rem = len(data.get("channels", [])) + sum(len(p.get("channels", [])) for p in data.get("playlists", []))
        return {"removed": 0, "remaining": rem}

    data = load_subscriptions(sub_file)
    before = len(data.get("channels", [])) + sum(len(p.get("channels", [])) for p in data.get("playlists", []))

    data["channels"] = [c for c in data.get("channels", []) if c.get("url") not in dead_set]
    new_playlists = []
    for pl in data.get("playlists", []):
        pl["channels"] = [c for c in pl.get("channels", []) if c.get("url") not in dead_set]
        if pl["channels"]:
            new_playlists.append(pl)
    data["playlists"] = new_playlists
    data["favorites"] = [u for u in data.get("favorites", []) if u not in dead_set]

    after = len(data.get("channels", [])) + sum(len(p.get("channels", [])) for p in data.get("playlists", []))
    removed = max(0, before - after)
    if removed > 0:
        save_subscriptions(sub_file, data)
    return {"removed": removed, "remaining": after}


def remove_channel_by_url(sub_file: str, target_url: str) -> dict:
    return prune_dead_channels(sub_file, [target_url])

'''[1:-1]

# ===== tv_m2/core/transcoder.py =====
FILES['tv_m2/core/transcoder.py'] = r'''
"""
On-demand FFmpeg HLS Transcoder
- Converts non-browser local files (.mkv, .avi, .ts) or RTSP/SAT>IP streams
  into browser-playable HLS (.m3u8 + .ts) segments on demand.
"""

import hashlib
import os
import shutil
import subprocess
import threading
import time


class FFmpegTranscoder:
    def __init__(self, cache_dir: str) -> None:
        self.cache_dir = cache_dir
        self.ffmpeg_path = shutil.which("ffmpeg")
        self.lock = threading.Lock()
        self.active_procs: dict[str, dict] = {}
        os.makedirs(self.cache_dir, exist_ok=True)

    def is_available(self) -> bool:
        return bool(self.ffmpeg_path)

    def get_status(self) -> dict:
        return {
            "available": self.is_available(),
            "binary": self.ffmpeg_path or "not installed",
            "active_jobs": len(self.active_procs),
        }

    def start_hls_job(self, source_input: str) -> tuple[str, str]:
        if not self.ffmpeg_path:
            raise RuntimeError("FFmpeg가 설치되어 있지 않아 실시간 변환을 실행할 수 없습니다.")

        job_id = hashlib.md5(source_input.encode("utf-8")).hexdigest()[:12]
        job_dir = os.path.join(self.cache_dir, job_id)
        playlist_path = os.path.join(job_dir, "index.m3u8")

        with self.lock:
            existing = self.active_procs.get(job_id)
            if existing and existing["proc"].poll() is None and os.path.isfile(playlist_path):
                existing["last_access"] = time.time()
                return job_id, playlist_path

            # Stop other jobs to keep personal PC CPU usage light
            for old_id, info in list(self.active_procs.items()):
                if old_id != job_id:
                    try:
                        info["proc"].terminate()
                    except Exception:
                        pass
                    self.active_procs.pop(old_id, None)

            os.makedirs(job_dir, exist_ok=True)
            for fn in os.listdir(job_dir):
                try:
                    os.remove(os.path.join(job_dir, fn))
                except Exception:
                    pass

            cmd = [self.ffmpeg_path, "-nostdin", "-y", "-loglevel", "error"]
            if source_input.startswith("rtsp://"):
                cmd += ["-rtsp_transport", "tcp"]
            elif os.path.isfile(source_input):
                cmd += ["-re"]
            cmd += [
                "-i", source_input,
                "-map", "0:v:0", "-map", "0:a:0?",
                "-pix_fmt", "yuv420p", "-force_key_frames", "expr:gte(t,n_forced*2)",
                "-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
                "-c:a", "aac", "-ac", "2", "-b:a", "128k",
                "-f", "hls",
                "-hls_time", "2",
                "-hls_list_size", "6",
                "-hls_flags", "delete_segments+independent_segments+temp_file",
                os.path.join(job_dir, "index.m3u8"),
            ]
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.active_procs[job_id] = {"proc": proc, "dir": job_dir, "last_access": time.time()}

        # Wait briefly for index.m3u8 to appear
        for _ in range(100):
            if os.path.isfile(playlist_path):
                break
            if proc.poll() is not None:
                raise RuntimeError("FFmpeg 스트림 변환 시작에 실패했습니다.")
            time.sleep(0.25)

        if not os.path.isfile(playlist_path):
            proc.terminate()
            raise RuntimeError("FFmpeg HLS 준비 시간 초과")
        return job_id, playlist_path

    def get_segment_path(self, job_id: str, filename: str) -> str | None:
        safe_name = os.path.basename(filename)
        path = os.path.join(self.cache_dir, os.path.basename(job_id), safe_name)
        if os.path.isfile(path):
            with self.lock:
                if job_id in self.active_procs:
                    self.active_procs[job_id]["last_access"] = time.time()
            return path
        return None

    def stop_all(self) -> None:
        with self.lock:
            for info in self.active_procs.values():
                try:
                    info["proc"].terminate()
                except Exception:
                    pass
            self.active_procs.clear()

'''[1:-1]

# ===== tv_m2/presets.json =====
FILES['tv_m2/presets.json'] = r'''
[
  {
    "id": "youtube-news-pack",
    "name": "📰 유튜브 실시간 라이브 — 한국·글로벌 뉴스",
    "description": "YTN, 연합뉴스TV, KBS, MBC, SBS, JTBC 및 해외 24시간 유튜브 실시간 뉴스 (Streamlink)",
    "kind": "channels",
    "channels": [
      {
        "name": "YTN 24시간 뉴스 (유튜브 뉴스)",
        "url": "https://www.youtube.com/@ytnnews24/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "연합뉴스TV 24시간 뉴스 (유튜브 뉴스)",
        "url": "https://www.youtube.com/@yonhapnewstv23/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "KBS News 실시간 (유튜브 뉴스)",
        "url": "https://www.youtube.com/@newskbs/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "MBCNEWS 실시간 (유튜브 뉴스)",
        "url": "https://www.youtube.com/@MBCNEWS11/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "SBS 뉴스 실시간 (유튜브 뉴스)",
        "url": "https://www.youtube.com/@sbsnews8/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "JTBC News 실시간 (유튜브 뉴스)",
        "url": "https://www.youtube.com/@jtbc_news/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "France 24 English (유튜브 뉴스)",
        "url": "https://www.youtube.com/user/france24english/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "DW News (유튜브 뉴스)",
        "url": "https://www.youtube.com/user/deutschewelleenglish/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      },
      {
        "name": "Euronews English (유튜브 뉴스)",
        "url": "https://www.youtube.com/user/Euronews/live",
        "category": "유튜브 뉴스",
        "use_proxy": true
      }
    ]
  },
  {
    "id": "youtube-nature-pack",
    "name": "🌿 유튜브 실시간 라이브 — 자연·우주",
    "description": "Explore Nature 야생·자연 캠, NASA TV 실시간 우주 영상 등 24시간 힐링 라이브",
    "kind": "channels",
    "channels": [
      {
        "name": "Explore Live Nature Cams (유튜브 자연)",
        "url": "https://www.youtube.com/channel/UC-2KSeUU5SMCX6XLRD-AEvw/live",
        "category": "유튜브 자연",
        "use_proxy": true
      },
      {
        "name": "NASA TV Public Live (우주·지구)",
        "url": "https://ntv1.akamaized.net/hls/live/2014075/NASA-NTV1-HLS/master.m3u8",
        "category": "유튜브 자연",
        "use_proxy": false
      }
    ]
  },
  {
    "id": "kr-public-iptv",
    "name": "한국 공개 방송 (iptv-org)",
    "description": "KTV 국민방송, 아리랑 TV, EBS, 국회방송 등 공개된 국내 실시간 방송 목록",
    "kind": "m3u_url",
    "url": "https://iptv-org.github.io/iptv/countries/kr.m3u",
    "use_proxy": true,
    "limit": 50
  },
  {
    "id": "global-free-tv",
    "name": "글로벌 무료 FAST 채널 (Free-TV)",
    "description": "Plex TV, Pluto TV, Samsung TV Plus 및 각국 무료 지상파(FTA) HD 목록",
    "kind": "m3u_url",
    "url": "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8",
    "use_proxy": true,
    "limit": 50
  },
  {
    "id": "official-hls-tests",
    "name": "공식 HLS 테스트 스트림",
    "description": "Apple, Akamai, Unified Streaming 공식 HLS 실시간 테스트 스트림",
    "kind": "channels",
    "channels": [
      {
        "name": "Akamai 1080p Live Test",
        "url": "https://cph-p2p-msl.akamaized.net/hls/live/2000341/test/master.m3u8",
        "category": "HLS 테스트",
        "use_proxy": false
      },
      {
        "name": "Unified Streaming 24/7 Live",
        "url": "https://demo.unified-streaming.com/k8s/live/stable/live.isml/.m3u8",
        "category": "HLS 테스트",
        "use_proxy": false
      },
      {
        "name": "Apple BipBop 16:9",
        "url": "https://devstreaming-cdn.apple.com/videos/streaming/examples/bipbop_16x9/bipbop_16x9_variant.m3u8",
        "category": "HLS 테스트",
        "use_proxy": false
      }
    ]
  }
]

'''[1:-1]

# ===== tv_m2/server.py =====
FILES['tv_m2/server.py'] = r'''
#!/usr/bin/env python3
"""
Personal Internet TV v6 — Modular HTTP & SSE Server
"""

import json
import logging
import hmac
import mimetypes
import os
import queue
import re
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from core.config import get_base_dir, get_lan_ip, load_config, load_version, save_config
from core.epg import build_epg_data, generate_xmltv
from core.presets import apply_preset_pack, load_presets
from concurrent.futures import ThreadPoolExecutor
from core.proxy import check_stream_health, fetch_proxied_stream
from core.state import TVStateManager
from core.subscriptions import (
    ALLOWED_SCHEMES,
    add_m3u_playlist,
    add_single_channel,
    delete_subscription_item,
    load_subscriptions,
    prune_dead_channels,
    refresh_playlist,
    remove_channel_by_url,
)
from core.news_ticker import NewsTickerManager
from core.stream_resolver import StreamlinkResolver
from core.transcoder import FFmpegTranscoder
from web.remote_page import render_remote_html
from web.subscribe_page import render_subscribe_html
from web.tv_page import render_tv_html
from new_koogle_help import render as render_help


class TVServerContext:
    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = base_dir or get_base_dir()
        self.media_dir = os.path.join(self.base_dir, "media")
        self.sub_file = os.path.join(self.base_dir, "subscriptions.json")
        self.state_file = os.path.join(self.base_dir, "player_state.json")
        self.epg_file = os.path.join(self.base_dir, "epg.xml")
        os.makedirs(self.media_dir, exist_ok=True)

        self.config = load_config(self.base_dir)
        self.version_info = load_version(self.base_dir)
        self.port = int(self.config.get("port", 8080))
        self.lan_ip = "127.0.0.1"
        self.transcoder = FFmpegTranscoder(os.path.join(self.base_dir, ".transcode_cache"))
        self.stream_resolver = StreamlinkResolver()
        if bool(self.config.get("auto_install_streamlink", True)):
            self.stream_resolver.ensure_installed_async()
        self.state = TVStateManager(self.media_dir, self.sub_file, self.config, state_file=self.state_file)
        self.news_ticker = NewsTickerManager(self.config)
        if bool(self.config.get("ticker_enabled", True)):
            threading.Thread(target=self.news_ticker.refresh, daemon=True).start()
        generate_xmltv(self.media_dir, self.epg_file, self.sub_file, live_only=bool(self.config.get("live_only", True)))


def make_handler(ctx: TVServerContext):
    class PersonalTVHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            logging.info(format, *args)

        def _send_bytes(self, status: int, content_type: str, data: bytes) -> None:
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _send_json(self, status: int, obj: dict | list) -> None:
            self._send_bytes(
                status,
                "application/json; charset=utf-8",
                json.dumps(obj, ensure_ascii=False).encode("utf-8"),
            )

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 4 * 1024 * 1024 or length < 0:
                raise ValueError("Invalid body size")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            body = json.loads(raw.decode("utf-8"))
            if not isinstance(body, dict): raise ValueError("Expected object")
            return body

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path in ("/", "/tv"):
                remote_url = f"http://{ctx.lan_ip}:{ctx.port}/remote"
                html = render_help(render_tv_html(remote_url, ctx.state.pin),"m2")
                self._send_bytes(200, "text/html; charset=utf-8", html.encode("utf-8"))
            elif path == "/remote":
                self._send_bytes(200, "text/html; charset=utf-8", render_help(render_remote_html(),"remote").encode("utf-8"))
            elif path == "/subscribe":
                ver = ctx.version_info.get("version", "5.0.0")
                html = render_subscribe_html(ver, ctx.transcoder.is_available(), ctx.stream_resolver.get_status(), bool(ctx.config.get('live_only', True)))
                self._send_bytes(200, "text/html; charset=utf-8", render_help(html,"subscribe").encode("utf-8"))
            elif path == "/api/health":
                self._send_json(200, {
                    "ok": True,
                    "version": ctx.version_info,
                    "transcoder": ctx.transcoder.get_status(),
                    "streamlink": ctx.stream_resolver.get_status(),
                    "live_only": bool(ctx.config.get("live_only", True)),
                    "channels_count": len(ctx.state.channels),
                })
            elif path == "/api/state":
                self._send_json(200, ctx.state.get_snapshot())
            elif path == "/api/epg":
                self._send_json(200, build_epg_data(ctx.media_dir, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True))))
            elif path == "/epg.xml":
                xml_str = generate_xmltv(ctx.media_dir, sub_file=ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                self._send_bytes(200, "application/xml; charset=utf-8", xml_str.encode("utf-8"))
            elif path == "/api/subscriptions":
                self._send_json(200, load_subscriptions(ctx.sub_file))
            elif path == "/api/presets":
                self._send_json(200, {"presets": load_presets(ctx.base_dir)})
            elif path == "/api/ticker":
                self._send_json(200, ctx.news_ticker.get_ticker_data())
            elif path == "/api/proxy":
                qs = parse_qs(parsed.query)
                target = (qs.get("url") or [""])[0]
                if not target or not (target.startswith("http://") or target.startswith("https://")):
                    self._send_json(400, {"error": "Invalid proxy target URL"})
                    return
                ua = (qs.get("ua") or [""])[0]
                ref = (qs.get("ref") or [""])[0]
                try:
                    status, ctype, raw = fetch_proxied_stream(target, user_agent=ua, referer=ref)
                    self._send_bytes(status, ctype, raw)
                except Exception as exc:
                    self._send_json(502, {"error": f"Stream proxy failed: {exc}"})
            elif path.startswith("/transcode/"):
                parts = path[len("/transcode/"):].split("/", 1)
                if len(parts) != 2:
                    self._send_json(404, {"error": "Invalid transcode path"})
                    return
                seg_path = ctx.transcoder.get_segment_path(parts[0], parts[1])
                if not seg_path:
                    self._send_json(404, {"error": "Transcode segment not ready"})
                    return
                ctype = "application/vnd.apple.mpegurl" if seg_path.endswith(".m3u8") else "video/mp2t"
                with open(seg_path, "rb") as f:
                    self._send_bytes(200, ctype, f.read())
            elif path == "/api/events":
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                except (BrokenPipeError, ConnectionResetError):
                    return

                q = ctx.state.subscribe()
                try:
                    while True:
                        try:
                            msg = q.get(timeout=15)
                            self.wfile.write(f"data: {msg}\n\n".encode("utf-8"))
                            self.wfile.flush()
                        except queue.Empty:
                            self.wfile.write(b": keep-alive\n\n")
                            self.wfile.flush()
                except Exception:
                    pass
                finally:
                    ctx.state.unsubscribe(q)
            elif path.startswith("/media/"):
                self._serve_media(unquote(path[len("/media/"):]))
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._read_json()
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            if self.headers.get("Origin") and self.headers["Origin"] != "http://" + self.headers.get("Host", ""):
                self._send_json(403, {"error": "Origin denied"}); return
            if path == "/api/pair":
                if str(body.get("pin", "")).strip() == ctx.state.pin:
                    self._send_json(200, {"ok": True})
                else:
                    self._send_json(401, {"ok": False, "error": "Invalid PIN"})
            elif path == "/api/remote":
                if str(body.get("pin", "")).strip() != ctx.state.pin:
                    self._send_json(401, {"ok": False, "error": "Invalid PIN"})
                    return
                action = str(body.get("action", "")).upper()
                snapshot = ctx.state.handle_command(action, body.get("value"))
                if action == "TICKER_TOGGLE":
                    save_config(ctx.base_dir, ctx.config)
                self._send_json(200, {"ok": True, "state": snapshot})
            elif path == "/api/ticker/refresh":
                data = ctx.news_ticker.refresh(force=True)
                ctx.state.notify_ticker_updated()
                self._send_json(200, {"ok": True, "ticker": data})
            elif path == "/api/ticker/config":
                prev_rss = str(ctx.config.get("ticker_rss_url", ""))
                if "enabled" in body:
                    ctx.config["ticker_enabled"] = bool(body["enabled"])
                if body.get("speed") in ("slow", "normal", "fast"):
                    ctx.config["ticker_speed"] = body["speed"]
                if "rss_url" in body:
                    ctx.config["ticker_rss_url"] = str(body["rss_url"] or "").strip()
                if "custom_items" in body and isinstance(body["custom_items"], list):
                    ctx.config["ticker_custom_items"] = [str(x).strip() for x in body["custom_items"] if str(x).strip()][:20]
                save_config(ctx.base_dir, ctx.config)
                if ctx.config.get("ticker_rss_url") != prev_rss or body.get("refresh"):
                    ctx.news_ticker.refresh(force=True)
                ctx.state.notify_ticker_updated()
                self._send_json(200, {"ok": True, "ticker": ctx.news_ticker.get_ticker_data()})
            elif path == "/api/streamlink/resolve":
                url = str(body.get("url", "")).strip()
                quality = str(body.get("quality") or ctx.config.get("streamlink_quality", "720p,best"))
                use_proxy = bool(body.get("use_proxy", True))
                if not url:
                    self._send_json(400, {"error": "스트림 URL이 비어 있습니다."})
                    return
                try:
                    if body.get("local_hls"):
                        # Only configured platform channels may launch a local conversion.
                        if not any(c.get("url") == url for c in ctx.state.get_snapshot().get("channels", [])):
                            self._send_json(403, {"error": "등록된 방송만 변환할 수 있습니다."})
                            return
                        source = ctx.stream_resolver.resolve_hls_url(url, quality="best")
                        if urlparse(source).scheme not in ("http", "https"):
                            raise RuntimeError("지원하지 않는 미디어 주소")
                        job_id, _ = ctx.transcoder.start_hls_job(source)
                        resolved = {"url": f"/transcode/{job_id}/index.m3u8", "mode": "hls_url", "is_hls": True}
                    else:
                        resolved = ctx.stream_resolver.resolve_for_player(url, quality=quality, use_proxy=use_proxy)
                    self._send_json(200, {"ok": True, **resolved})
                except Exception as exc:
                    msg = str(exc)
                    if msg.startswith("INSTALLING:"):
                        self._send_json(503, {"error": msg.split(":", 1)[1], "installing": True})
                    else:
                        self._send_json(502, {"error": msg})
            elif path == "/api/config/live_only":
                live_only = bool(body.get("live_only", True))
                ctx.config["live_only"] = live_only
                save_config(ctx.base_dir, ctx.config)
                generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=live_only)
                ctx.state.refresh_channels()
                self._send_json(200, {"ok": True, "live_only": live_only})
            elif path == "/api/transcode/start":
                source_url = str(body.get("url", "")).strip()
                if not source_url:
                    self._send_json(400, {"error": "Missing source url"})
                    return
                if source_url.startswith("/media/"):
                    safe_name = os.path.basename(unquote(source_url[len("/media/"):]))
                    source_input = os.path.join(ctx.media_dir, safe_name)
                else:
                    source_input = source_url
                try:
                    job_id, _ = ctx.transcoder.start_hls_job(source_input)
                    self._send_json(200, {"ok": True, "hls_url": f"/transcode/{job_id}/index.m3u8"})
                except Exception as exc:
                    self._send_json(500, {"error": str(exc)})
            elif path == "/api/presets/apply":
                preset_id = str(body.get("id", "")).strip()
                only_working = bool(body.get("only_working", True))
                try:
                    res = apply_preset_pack(
                        ctx.base_dir,
                        ctx.sub_file,
                        preset_id,
                        only_working=only_working,
                        stream_resolver=ctx.stream_resolver,
                    )
                    generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                    ctx.state.refresh_channels()
                    self._send_json(200, {"ok": True, "result": res})
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
            elif path == "/api/subscriptions/channel":
                name = str(body.get("name", "")).strip()
                url = str(body.get("url", "")).strip()
                if not name or not url.startswith(ALLOWED_SCHEMES):
                    self._send_json(400, {"error": "채널 이름과 올바른 주소(http/https/rtsp)를 입력하세요."})
                    return
                ch = add_single_channel(
                    ctx.sub_file,
                    name=name,
                    url=url,
                    category=str(body.get("category", "구독 채널")),
                    use_proxy=bool(body.get("use_proxy", False)),
                    logo=str(body.get("logo", "")),
                )
                generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                ctx.state.refresh_channels()
                self._send_json(200, {"ok": True, "channel": ch})
            elif path == "/api/subscriptions/playlist":
                name = str(body.get("name", "")).strip()
                url = str(body.get("url", "")).strip()
                raw_text = str(body.get("raw_text", "")).strip()
                if not url and not raw_text:
                    self._send_json(400, {"error": "M3U URL 또는 M3U 텍스트를 입력하세요."})
                    return
                try:
                    pl = add_m3u_playlist(
                        ctx.sub_file,
                        name=name or "M3U 구독",
                        url=url,
                        raw_text=raw_text,
                        use_proxy=bool(body.get("use_proxy", False)),
                        only_working=bool(body.get("only_working", True)),
                        stream_resolver=ctx.stream_resolver,
                    )
                    generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                    ctx.state.refresh_channels()
                    self._send_json(200, {"ok": True, "playlist": pl})
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
            elif path == "/api/subscriptions/refresh":
                try:
                    pl = refresh_playlist(
                        ctx.sub_file,
                        str(body.get("id", "")),
                        only_working=bool(body.get("only_working", True)),
                        stream_resolver=ctx.stream_resolver,
                    )
                    generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                    ctx.state.refresh_channels()
                    self._send_json(200, {"ok": True, "playlist": pl})
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
            elif path == "/api/subscriptions/delete":
                if body.get("confirm") is not True:
                    self._send_json(400, {"error": "Confirmation required"}); return
                ok = delete_subscription_item(
                    ctx.sub_file,
                    str(body.get("type", "")),
                    str(body.get("id", "")),
                )
                if ok:
                    generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                    ctx.state.refresh_channels()
                self._send_json(200, {"ok": ok})
            elif path == "/api/subscriptions/check":
                channels = [c for c in ctx.state.get_snapshot()["channels"] if c.get("type") == "live"]
                retry_failed = body.get("retry_failed") is True
                def _probe(ch):
                    if ch.get("stream_type") == "streamlink":
                        res = ctx.stream_resolver.check_health(ch["url"])
                        return {
                            "number": ch["number"],
                            "name": ch["name"],
                            "url": ch["url"],
                            "ok": res["ok"],
                            "status": res["code"],
                            "is_hls": True,
                            "reason": res.get("message", "") or "실시간 연결",
                        }
                    res = check_stream_health(
                        ch["url"],
                        user_agent=ch.get("user_agent", ""),
                        referer=ch.get("referer", ""),
                    )
                    return {
                        "number": ch["number"],
                        "name": ch["name"],
                        "url": ch["url"],
                        **res,
                    }
                with ThreadPoolExecutor(max_workers=10) as pool:
                    results = list(pool.map(_probe, channels))
                    if retry_failed:
                        failed = [i for i, r in enumerate(results) if not r["ok"]]
                        for i, result in zip(failed, pool.map(_probe, [channels[i] for i in failed])):
                            results[i] = result
                pruned = {"removed": 0, "remaining": len(results)}
                self._send_json(200, {"ok": True, "results": results, "pruned": pruned})
            elif path == "/api/subscriptions/prune_one":
                target_url = str(body.get("url", "")).strip()
                if not target_url:
                    self._send_json(400, {"error": "Missing url"})
                    return
                if body.get("confirm") is not True:
                    self._send_json(400, {"error": "Confirmation required"}); return
                pruned = remove_channel_by_url(ctx.sub_file, target_url)
                if pruned.get("removed", 0) > 0:
                    generate_xmltv(ctx.media_dir, ctx.epg_file, ctx.sub_file, live_only=bool(ctx.config.get("live_only", True)))
                    ctx.state.refresh_channels()
                self._send_json(200, {"ok": True, **pruned})
            else:
                self._send_json(404, {"error": "Not found"})

        def _serve_media(self, filename: str) -> None:
            safe_name = os.path.basename(filename)
            file_path = os.path.join(ctx.media_dir, safe_name)
            if not os.path.isfile(file_path):
                self._send_json(404, {"error": "Media file not found"})
                return

            file_size = os.path.getsize(file_path)
            ctype = mimetypes.guess_type(file_path)[0] or "video/mp4"
            range_header = self.headers.get("Range")

            start = 0
            end = file_size - 1
            status = HTTPStatus.OK

            if range_header:
                m = re.match(r"bytes=(\d+)-(\d*)", range_header)
                if m:
                    start = int(m.group(1))
                    if m.group(2):
                        end = min(int(m.group(2)), file_size - 1)
                    if start >= file_size or end < start:
                        self._send_bytes(416, "text/plain", b"Range Not Satisfiable")
                        return
                    status = HTTPStatus.PARTIAL_CONTENT

            length = end - start + 1
            try:
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(length))
                if status == HTTPStatus.PARTIAL_CONTENT:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.end_headers()

                with open(file_path, "rb") as f:
                    f.seek(start)
                    remaining = length
                    while remaining > 0:
                        chunk = f.read(min(65536, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    return PersonalTVHandler


def create_server(base_dir: str | None = None, *, port: int | None = None) -> tuple[ThreadingHTTPServer, TVServerContext]:
    ctx = TVServerContext(base_dir)
    if port is not None:
        ctx.port = ctx.config["port"] = port
    handler = make_handler(ctx)
    server = ThreadingHTTPServer(("127.0.0.1", ctx.port), handler)
    return server, ctx


def run_cli_server() -> None:
    server, ctx = create_server()
    ver = ctx.version_info.get("version", "5.0.0")
    print("=" * 62)
    print(f"  📺 개인용 인터넷 TV & 웹 리모컨 v{ver} 서버 시작됨")
    print("=" * 62)
    print(f"  ▶ TV 시청 화면   : http://localhost:{ctx.port}/tv")
    print(f"  ▶ 모바일 TV 시청 : http://{ctx.lan_ip}:{ctx.port}/tv")
    print(f"  ▶ 스마트폰 리모컨: http://{ctx.lan_ip}:{ctx.port}/remote")
    print(f"  ▶ 채널 구독 관리 : http://localhost:{ctx.port}/subscribe")
    print(f"  ▶ XMLTV 편성표   : http://localhost:{ctx.port}/epg.xml")
    print(f"  🔑 페어링 PIN    : {ctx.state.pin}")
    print(f"  📁 미디어 폴더   : {ctx.media_dir}")
    print("  (종료하려면 Ctrl+C 를 누르세요)")
    print("=" * 62)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
    finally:
        ctx.transcoder.stop_all()
        server.server_close()


if __name__ == "__main__":
    run_cli_server()

'''[1:-1]

# ===== tv_m2/subscriptions.json =====
FILES['tv_m2/subscriptions.json'] = r'''
{
  "schema_version": 2,
  "playlists": [],
  "channels": [
    {
      "id": "ch_starter_akamai",
      "name": "Akamai 1080p 실시간 라이브",
      "url": "https://cph-p2p-msl.akamaized.net/hls/live/2000341/test/master.m3u8",
      "category": "실시간 라이브",
      "use_proxy": false,
      "stream_type": "hls",
      "created_at": 1735000000
    },
    {
      "id": "ch_starter_unified",
      "name": "Unified 24/7 실시간 시계",
      "url": "https://demo.unified-streaming.com/k8s/live/stable/live.isml/.m3u8",
      "category": "실시간 라이브",
      "use_proxy": false,
      "stream_type": "hls",
      "created_at": 1735000001
    },
    {
      "id": "ch_yt_ytn",
      "name": "YTN 24시간 뉴스 (유튜브 뉴스)",
      "url": "https://www.youtube.com/@ytnnews24/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000002
    },
    {
      "id": "ch_yt_yonhap",
      "name": "연합뉴스TV 24시간 뉴스 (유튜브 뉴스)",
      "url": "https://www.youtube.com/@yonhapnewstv23/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000003
    },
    {
      "id": "ch_yt_kbs",
      "name": "KBS News 실시간 (유튜브 뉴스)",
      "url": "https://www.youtube.com/@newskbs/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000004
    },
    {
      "id": "ch_yt_mbc",
      "name": "MBCNEWS 실시간 (유튜브 뉴스)",
      "url": "https://www.youtube.com/@MBCNEWS11/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000005
    },
    {
      "id": "ch_yt_sbs",
      "name": "SBS 뉴스 실시간 (유튜브 뉴스)",
      "url": "https://www.youtube.com/@sbsnews8/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000006
    },
    {
      "id": "ch_yt_jtbc",
      "name": "JTBC News 실시간 (유튜브 뉴스)",
      "url": "https://www.youtube.com/@jtbc_news/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000007
    },
    {
      "id": "ch_yt_france24",
      "name": "France 24 English (유튜브 뉴스)",
      "url": "https://www.youtube.com/user/france24english/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000008
    },
    {
      "id": "ch_yt_dwnews",
      "name": "DW News (유튜브 뉴스)",
      "url": "https://www.youtube.com/user/deutschewelleenglish/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000009
    },
    {
      "id": "ch_yt_euronews",
      "name": "Euronews English (유튜브 뉴스)",
      "url": "https://www.youtube.com/user/Euronews/live",
      "category": "유튜브 뉴스",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000010
    },
    {
      "id": "ch_yt_nature_explore",
      "name": "Explore Live Nature Cams (유튜브 자연)",
      "url": "https://www.youtube.com/channel/UC-2KSeUU5SMCX6XLRD-AEvw/live",
      "category": "유튜브 자연",
      "use_proxy": true,
      "stream_type": "streamlink",
      "created_at": 1735000011
    },
    {
      "id": "ch_nature_nasa",
      "name": "NASA TV Public Live (우주·지구)",
      "url": "https://ntv1.akamaized.net/hls/live/2014075/NASA-NTV1-HLS/master.m3u8",
      "category": "유튜브 자연",
      "use_proxy": false,
      "stream_type": "hls",
      "created_at": 1735000012
    }
  ],
  "favorites": []
}

'''[1:-1]

# ===== tv_m2/version.json =====
FILES['tv_m2/version.json'] = r'''
{
  "app_name": "Personal Internet TV",
  "version": "6.13.0-preview.15",
  "schema_version": 2,
  "preserve_on_upgrade": [
    "config.json",
    "subscriptions.json",
    "player_state.json",
    "media/"
  ]
}
'''[1:-1]

# ===== tv_m2/web/__init__.py =====
FILES['tv_m2/web/__init__.py'] = r'''
"""Web UI renderers for TV, Remote, and Subscription Manager."""

'''[1:-1]

# ===== tv_m2/web/remote_page.py =====
FILES['tv_m2/web/remote_page.py'] = r'''
"""Smartphone Web Remote Control UI (/remote) with 2-way SSE Sync & Now Playing Bar."""


def render_remote_html() -> str:
    return """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>TV 웹 리모컨 v5</title>
  <style>
    :root {
      --bg: #0b0f19;
      --card: #161d2f;
      --btn: #232d45;
      --btn-active: #38bdf8;
      --text: #f8fafc;
      --muted: #94a3b8;
      --danger: #ef4444;
      --gold: #facc15;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      display: flex;
      justify-content: center;
      min-height: 100vh;
      padding: 14px;
    }
    .shell {
      width: 100%;
      max-width: 400px;
      background: var(--card);
      border-radius: 26px;
      padding: 18px;
      border: 1px solid rgba(255,255,255,0.08);
      box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
    }
    .header h1 { font-size: 17px; font-weight: 800; }
    .status-dot { font-size: 12px; color: #4ade80; }
    .now-playing {
      background: rgba(56, 189, 248, 0.10);
      border: 1px solid rgba(56, 189, 248, 0.28);
      border-radius: 14px;
      padding: 10px 12px;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      gap: 8px;
    }
    .now-playing .np-ch { font-weight: 700; color: #7dd3fc; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .now-playing .np-vol { color: var(--muted); flex-shrink: 0; }
    button {
      border: none;
      background: var(--btn);
      color: var(--text);
      border-radius: 14px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      transition: transform 0.08s ease, background 0.12s ease;
    }
    button:active { transform: scale(0.95); background: var(--btn-active); color: #000; }
    .pin-box {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding: 24px 0;
      text-align: center;
    }
    .pin-box input {
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.2);
      color: var(--text);
      font-size: 28px;
      letter-spacing: 10px;
      text-align: center;
      padding: 14px;
      border-radius: 14px;
    }
    .pin-btn { padding: 14px; background: var(--btn-active); color: #000; font-size: 16px; }
    .top-row {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-bottom: 12px;
    }
    .top-row button { padding: 12px 6px; font-size: 13px; }
    .btn-power { background: rgba(239, 68, 68, 0.22); color: #fca5a5; }
    .rockers {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-bottom: 14px;
    }
    .rocker-col {
      background: rgba(255,255,255,0.04);
      border-radius: 18px;
      padding: 8px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      text-align: center;
    }
    .rocker-col span { font-size: 11px; color: var(--muted); }
    .rocker-col button { padding: 12px; font-size: 18px; }
    .dpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      max-width: 230px;
      margin: 0 auto 14px;
    }
    .dpad button { height: 52px; font-size: 17px; }
    .dpad .ok-btn { background: var(--btn-active); color: #000; border-radius: 50%; }
    .numpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-bottom: 12px;
    }
    .numpad button { padding: 11px; }
    .sleep-row {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
      margin-bottom: 12px;
    }
    .sleep-row button { padding: 8px 4px; font-size: 12px; background: rgba(255,255,255,0.06); }
    .text-send {
      display: flex;
      gap: 8px;
      margin-bottom: 12px;
    }
    .text-send input {
      flex: 1;
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.16);
      border-radius: 12px;
      padding: 10px 12px;
      color: var(--text);
      font-size: 13px;
    }
    .text-send button { padding: 10px 14px; background: var(--btn-active); color: #000; }
    .ch-tools {
      display: flex;
      gap: 6px;
      margin-bottom: 8px;
    }
    .ch-tools input {
      flex: 1;
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 10px;
      padding: 7px 10px;
      color: var(--text);
      font-size: 12px;
    }
    .ch-tools button { padding: 7px 10px; font-size: 12px; }
    .ch-tools button.active { background: var(--gold); color: #000; }
    .channels-quick {
      display: flex;
      flex-direction: column;
      gap: 6px;
      max-height: 180px;
      overflow-y: auto;
    }
    .channels-quick button {
      text-align: left;
      padding: 9px 12px;
      font-size: 13px;
      background: rgba(255,255,255,0.05);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .channels-quick button.current {
      border: 1px solid var(--btn-active);
      background: rgba(56, 189, 248, 0.14);
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="header">
      <h1>📱 스마트 TV 리모컨</h1>
      <div class="status-dot" id="conn-status">🔒 PIN 필요</div>
    </div>

    <div id="pin-view" class="pin-box">
      <div style="color:var(--muted);font-size:14px;">TV 화면 좌측 상단의 4자리 PIN 번호를 입력하세요</div>
      <input id="pin-input" type="tel" maxlength="4" placeholder="0000" />
      <button class="pin-btn" onclick="pairPin()">TV 연결하기</button>
      <div id="pin-error" style="color:var(--danger);font-size:13px;"></div>
    </div>

    <div id="remote-view" style="display:none;">
      <div class="now-playing">
        <div class="np-ch" id="np-ch">📺 채널 연결 중...</div>
        <div class="np-vol" id="np-vol">🔊 70</div>
      </div>

      <div class="top-row">
        <button class="btn-power" onclick="cmd('POWER')">⏻ 전원</button>
        <button onclick="cmd('GUIDE')">📺 편성표</button>
        <button onclick="cmd('MUTE')">🔇 음소거</button>
        <button onclick="cmd('ASPECT')">📐 비율</button>
      </div>

      <div class="rockers">
        <div class="rocker-col">
          <button onclick="cmd('VOL_UP')">+</button>
          <span>볼륨 (VOL)</span>
          <button onclick="cmd('VOL_DOWN')">-</button>
        </div>
        <div class="rocker-col">
          <button onclick="cmd('CH_UP')">▲</button>
          <span>채널 (CH)</span>
          <button onclick="cmd('CH_DOWN')">▼</button>
        </div>
      </div>

      <div class="dpad">
        <button onclick="cmd('PREV_CH')" style="font-size:12px;">↩ 이전</button>
        <button onclick="cmd('DPAD_UP')">▲</button>
        <button onclick="cmd('FAV_TOGGLE')" style="font-size:14px;color:var(--gold);">★ 즐겨</button>
        <button onclick="cmd('DPAD_LEFT')">◀</button>
        <button class="ok-btn" onclick="cmd('OK')">OK</button>
        <button onclick="cmd('DPAD_RIGHT')">▶</button>
        <button onclick="cmd('BACK')" style="font-size:12px;">뒤로</button>
        <button onclick="cmd('DPAD_DOWN')">▼</button>
        <button onclick="cmd('TICKER_TOGGLE')" style="font-size:12px;">📰 자막</button>
      </div>

      <div class="numpad">
        <button onclick="cmd('CH_NUM', 1)">1</button>
        <button onclick="cmd('CH_NUM', 2)">2</button>
        <button onclick="cmd('CH_NUM', 3)">3</button>
        <button onclick="cmd('CH_NUM', 4)">4</button>
        <button onclick="cmd('CH_NUM', 5)">5</button>
        <button onclick="cmd('CH_NUM', 6)">6</button>
        <button onclick="cmd('CH_NUM', 7)">7</button>
        <button onclick="cmd('CH_NUM', 8)">8</button>
        <button onclick="cmd('CH_NUM', 9)">9</button>
      </div>

      <div class="sleep-row">
        <button onclick="cmd('SLEEP', 0)">⏰ 끔</button>
        <button onclick="cmd('SLEEP', 30)">⏰ 30분</button>
        <button onclick="cmd('SLEEP', 60)">⏰ 60분</button>
        <button onclick="cmd('SLEEP', 90)">⏰ 90분</button>
      </div>

      <div class="text-send">
        <input id="tv-text" type="text" placeholder="TV 화면에 메시지 전송..." />
        <button onclick="sendText()">전송</button>
      </div>

      <div class="ch-tools">
        <input id="ch-search" type="text" placeholder="빠른 채널 검색..." oninput="renderQuickChannels()" />
        <button id="fav-filter-btn" onclick="toggleFavFilter()">★만</button>
        <a href="/subscribe" target="_blank" style="text-decoration:none;"><button type="button" style="background:rgba(56,189,248,0.2);color:#7dd3fc;">+구독</button></a>
      </div>
      <div id="channels-quick" class="channels-quick"></div>
    </div>
  </div>

  <script>
    let savedPin = sessionStorage.getItem("tv_pin") || "";
    let cachedState = null;
    let onlyFav = false;
    let evtSource = null;

    async function pairPin() {
      const pin = document.getElementById("pin-input").value.trim();
      const res = await fetch("/api/pair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin })
      });
      if (res.ok) {
        savedPin = pin;
        sessionStorage.setItem("tv_pin", pin);
        showRemote();
      } else {
        document.getElementById("pin-error").textContent = "PIN 번호가 일치하지 않습니다.";
      }
    }

    function toggleFavFilter() {
      onlyFav = !onlyFav;
      document.getElementById("fav-filter-btn").classList.toggle("active", onlyFav);
      renderQuickChannels();
    }

    function syncRemoteState(state) {
      cachedState = state;
      const channels = state.channels || [];
      const cur = channels[state.channel_index];
      document.getElementById("np-ch").textContent = state.power
        ? (cur ? `${cur.favorite ? "★ " : ""}CH ${cur.number} · ${cur.name}` : "채널 없음")
        : "⏻ 대기 모드 (Standby)";
      document.getElementById("np-vol").textContent = state.muted ? "🔇 음소거" : `🔊 ${state.volume}`;
      renderQuickChannels();
    }

    function renderQuickChannels() {
      const box = document.getElementById("channels-quick");
      const q = (document.getElementById("ch-search").value || "").trim().toLowerCase();
      const channels = (cachedState && cachedState.channels) || [];
      const curIdx = cachedState ? cachedState.channel_index : -1;
      box.innerHTML = "";
      channels.forEach((ch, idx) => {
        if (onlyFav && !ch.favorite) return;
        if (q && !ch.name.toLowerCase().includes(q)) return;
        const b = document.createElement("button");
        if (idx === curIdx) b.className = "current";
        const badge = ch.type === "live" ? "🔴" : "📁";
        const star = ch.favorite ? "★ " : "";
        b.innerHTML = `<span>${star}${badge} CH ${ch.number} · ${ch.name}</span><span style="color:var(--muted);font-size:11px;">${ch.category || ""}</span>`;
        b.onclick = () => cmd("CH_NUM", ch.number);
        box.appendChild(b);
      });
    }

    async function showRemote() {
      document.getElementById("pin-view").style.display = "none";
      document.getElementById("remote-view").style.display = "block";
      document.getElementById("conn-status").textContent = "🟢 연결됨";

      const res = await fetch("/api/state");
      const state = await res.json();
      syncRemoteState(state);

      if (!evtSource) {
        evtSource = new EventSource("/api/events");
        evtSource.onmessage = (e) => {
          const data = JSON.parse(e.data);
          if (data.payload) syncRemoteState(data.payload);
        };
      }
    }

    async function cmd(action, value = null) {
      const res = await fetch("/api/remote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin: savedPin, action, value })
      });
      if (res.status === 401) {
        sessionStorage.removeItem("tv_pin");
        location.reload();
        return;
      }
      const data = await res.json();
      if (data.state) syncRemoteState(data.state);
    }

    function sendText() {
      const el = document.getElementById("tv-text");
      if (!el.value.trim()) return;
      cmd("TEXT_INPUT", el.value.trim());
      el.value = "";
    }

    if (savedPin) {
      fetch("/api/pair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin: savedPin })
      }).then(r => { if (r.ok) showRemote(); });
    }
  </script>
</body>
</html>"""

'''[1:-1]

# ===== tv_m2/web/subscribe_page.py =====
FILES['tv_m2/web/subscribe_page.py'] = r'''
"""Personal Server Subscription Manager UI (/subscribe) with 1-Click Presets & RTSP/SAT>IP support."""


def render_subscribe_html(
    version: str = "6.0.0",
    ffmpeg_ok: bool = False,
    streamlink_status: dict | None = None,
    live_only: bool = True,
) -> str:
    ffmpeg_badge = (
        "✅ FFmpeg 감지됨 (RTSP/SAT>IP 지원)"
        if ffmpeg_ok
        else "ℹ️ FFmpeg 미설치 (기본 HLS 재생)"
    )
    sl_ok = bool((streamlink_status or {}).get("any_available", False))
    sl_badge = (
        "✅ Streamlink 감지됨 (유튜브/트위치/플랫폼 라이브 지원)"
        if sl_ok
        else "⚠️ Streamlink 미설치 (유튜브/트위치 재생 시 pip install streamlink 필요)"
    )
    live_checked = "checked" if live_only else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>개인 인터넷 TV v{version} · 구독 및 시스템 관리</title>
  <style>
    :root {{
      --bg: #07090f;
      --card: #111827;
      --border: rgba(255,255,255,0.1);
      --accent: #38bdf8;
      --text: #f8fafc;
      --muted: #94a3b8;
      --danger: #ef4444;
      --ok: #4ade80;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      padding: 24px 16px 60px;
      max-width: 960px;
      margin: 0 auto;
      line-height: 1.5;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 18px;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .topbar h1 {{ font-size: 22px; }}
    .nav-links {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .nav-links a {{
      color: var(--text);
      text-decoration: none;
      background: rgba(56, 189, 248, 0.16);
      border: 1px solid rgba(56, 189, 248, 0.35);
      padding: 8px 14px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 700;
    }}
    .sys-bar {{
      background: rgba(255,255,255,0.04);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 14px;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 18px;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .preset-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-top: 10px;
    }}
    @media (max-width: 760px) {{ .preset-grid {{ grid-template-columns: 1fr; }} }}
    .preset-card {{
      background: rgba(255,255,255,0.03);
      border: 1px solid rgba(56, 189, 248, 0.25);
      border-radius: 14px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 10px;
    }}
    .preset-card h3 {{ font-size: 14px; color: #7dd3fc; }}
    .preset-card p {{ font-size: 12px; color: var(--muted); }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin: 18px 0;
    }}
    @media (max-width: 760px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 20px;
    }}
    .card h2 {{ font-size: 16px; margin-bottom: 10px; color: var(--accent); }}
    label {{ display: block; font-size: 12px; color: var(--muted); margin: 10px 0 4px; }}
    input[type="text"], input[type="url"], select, textarea {{
      width: 100%;
      background: #07090f;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      color: var(--text);
      font-size: 13px;
    }}
    textarea {{ min-height: 78px; resize: vertical; }}
    .check-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 10px;
      font-size: 12px;
      color: #cbd5e1;
    }}
    button {{
      border: none;
      border-radius: 10px;
      padding: 10px 16px;
      font-weight: 700;
      cursor: pointer;
      font-size: 13px;
    }}
    .btn-primary {{ background: var(--accent); color: #000; margin-top: 14px; width: 100%; }}
    .btn-sm {{ padding: 6px 10px; font-size: 12px; background: rgba(255,255,255,0.1); color: var(--text); }}
    .btn-danger {{ background: rgba(239, 68, 68, 0.22); color: #fca5a5; }}
    .list-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 12px;
      border-radius: 12px;
      background: rgba(255,255,255,0.03);
      border: 1px solid rgba(255,255,255,0.06);
      margin-top: 10px;
    }}
    .list-item .meta {{ min-width: 0; flex: 1; }}
    .list-item .title {{ font-weight: 700; font-size: 14px; }}
    .list-item .url {{ font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .msg {{ margin-top: 10px; font-size: 13px; color: var(--ok); min-height: 18px; }}
    .msg.err {{ color: #fca5a5; }}
  </style>
</head>
<body>
  <div class="topbar">
    <h1>📡 개인 인터넷 TV · 채널 구독 관리</h1>
    <div class="nav-links">
      <a href="/tv">📺 TV 화면 열기</a>
      <a href="/remote">📱 리모컨 열기</a>
      <a href="/epg.xml" target="_blank">🗂 XMLTV 편성표</a>
    </div>
  </div>

  <div class="sys-bar">
    <span>버전: <b style="color:var(--text);">v{version}</b> (업그레이드 호환)</span>
    <span>{sl_badge}</span>
    <span>{ffmpeg_badge}</span>
    <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;color:var(--text);">
      <input id="live-only-toggle" type="checkbox" {live_checked} onchange="toggleLiveOnly(this.checked)" />
      <span>🔴 실시간 방송 전용 모드 (로컬 샘플 숨김)</span>
    </label>
  </div>

  <div class="card">
    <h2>⚡ 1클릭 추천 공개 채널 팩 (즉시 테스트)</h2>
    <p style="font-size:12px;color:var(--muted);">공개된 무료 인터넷 방송(iptv-org, Free-TV) 및 공식 HLS 테스트 스트림을 한 번에 불러옵니다.</p>
    <div id="preset-grid" class="preset-grid">불러오는 중...</div>
    <div id="preset-msg" class="msg"></div>
  </div>

  <div class="grid">
    <div class="card">
      <h2>1. 단일 실시간 채널 추가 (.m3u8 / 유튜브 / 트위치 / RTSP)</h2>
      <label>채널 이름</label>
      <input id="ch-name" type="text" placeholder="예: 공개 뉴스 채널 또는 SAT>IP 위성" />
      <label>스트림 주소 (HLS .m3u8, 유튜브 /live, 트위치, 데일리모션, rtsp://)</label>
      <input id="ch-url" type="url" placeholder="https://.../playlist.m3u8" />
      <label>카테고리</label>
      <input id="ch-cat" type="text" placeholder="예: 뉴스 / 음악 / 자연캠 / 게임 / 위성FTA" />
      <div class="check-row">
        <input id="ch-proxy" type="checkbox" checked />
        <span>CORS 차단 우회용 서버 프록시 경유 (외부 HLS 권장)</span>
      </div>
      <button class="btn-primary" onclick="addChannel()">+ 채널 구독 추가</button>
      <div id="ch-msg" class="msg"></div>
    </div>

    <div class="card">
      <h2>2. M3U / M3U8 플레이리스트 구독</h2>
      <label>구독 목록 이름</label>
      <input id="pl-name" type="text" placeholder="예: 한국 공개 방송 목록" />
      <label>M3U 플레이리스트 URL (권장)</label>
      <input id="pl-url" type="url" placeholder="https://.../playlist.m3u" />
      <label>또는 M3U 텍스트 직접 붙여넣기</label>
      <textarea id="pl-raw" placeholder="#EXTM3U&#10;#EXTINF:-1,채널명&#10;https://.../stream.m3u8"></textarea>
      <div class="check-row">
        <input id="pl-proxy" type="checkbox" checked />
        <span>플레이리스트 내 채널에 서버 프록시 적용</span>
      </div>
      <div class="check-row">
        <input id="pl-working-only" type="checkbox" checked />
        <span>시청 가능한(정상 연결) 채널만 필터링해서 가져오기</span>
      </div>
      <button class="btn-primary" onclick="addPlaylist()">+ M3U 플레이리스트 불러오기</button>
      <div id="pl-msg" class="msg"></div>
    </div>
  </div>

  <div class="card" style="margin-bottom:20px;">
    <h2>📰 하단 실시간 뉴스 티커 설정 (우측 → 좌측 스크롤)</h2>
    <div class="check-row" style="margin-top:4px;margin-bottom:10px;">
      <input id="tk-enabled" type="checkbox" checked />
      <span>TV 화면 맨 하단에 실시간 뉴스 티커 표시 (단축키: T)</span>
    </div>
    <div class="grid" style="margin-bottom:0;">
      <div>
        <label>추천 뉴스 RSS 피드 선택</label>
        <select id="tk-preset" onchange="onSelectRssPreset()">
          <option value="">-- 직접 입력 또는 아래에서 선택 --</option>
        </select>
        <label>RSS 뉴스 피드 주소 (URL)</label>
        <input id="tk-rss" type="url" placeholder="https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko" />
        <label>흐름 속도</label>
        <select id="tk-speed">
          <option value="slow">느리게</option>
          <option value="normal" selected>보통 (권장)</option>
          <option value="fast">빠르게</option>
        </select>
      </div>
      <div>
        <label>나만의 공지 / 커스텀 자막 문구 (한 줄에 하나씩, 선택)</label>
        <textarea id="tk-custom" style="min-height:132px;" placeholder="예: 오늘 밤 9시 특별 생방송 시청 예약&#10;우리집 개인 인터넷 TV 실시간 가동 중"></textarea>
      </div>
    </div>
    <div style="display:flex;gap:10px;margin-top:12px;flex-wrap:wrap;">
      <button class="btn-primary" style="flex:1;margin-top:0;" onclick="saveTickerConfig()">💾 뉴스 티커 저장 및 즉시 반영</button>
      <button class="btn-sm" style="padding:10px 16px;" onclick="refreshTickerNow()">🔄 뉴스 지금 새로고침</button>
    </div>
    <div id="tk-msg" class="msg"></div>
  </div>

  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
      <h2 style="margin:0;">📋 현재 구독 중인 채널 및 플레이리스트</h2>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn-sm" style="background:rgba(56,189,248,0.2);color:#7dd3fc;" onclick="checkChannels(false)">🩺 연결 상태 점검</button>
        <button class="btn-sm" style="background:rgba(239,68,68,0.22);color:#fca5a5;" onclick="checkChannels(true)">🔄 실패 채널 재점검</button>
      </div>
    </div>
    <div id="check-result" style="max-height:360px;overflow-y:auto;margin-top:10px;font-size:12px;"></div>
    <input id="channel-filter" placeholder="채널 검색" oninput="filterChannels()" style="margin-top:10px;width:100%;">
    <div id="sub-list" style="max-height:420px;overflow-y:auto;margin-top:8px;color:var(--muted);font-size:13px;">불러오는 중...</div>
  </div>

  <script>
    async function loadPresets() {{
      const res = await fetch("/api/presets");
      const data = await res.json();
      const grid = document.getElementById("preset-grid");
      const list = data.presets || [];
      if (!list.length) {{
        grid.innerHTML = "<div style='color:var(--muted);font-size:12px;'>등록된 프리셋이 없습니다.</div>";
        return;
      }}
      grid.innerHTML = list.map(p => `
        <div class="preset-card">
          <div>
            <h3>${{esc(p.name)}}</h3>
            <p style="margin-top:4px;">${{esc(p.description || "")}}</p>
          </div>
          <button class="btn-primary" style="margin-top:0;" onclick="applyPreset('${{p.id}}')">+ 1클릭 불러오기</button>
        </div>
      `).join("");
    }}

    async function applyPreset(id) {{
      const msg = document.getElementById("preset-msg");
      msg.className = "msg";
      msg.textContent = "시청 가능한 채널만 골라서 불러오는 중입니다 (약 5~10초 소요)...";
      const res = await fetch("/api/presets/apply", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ id }})
      }});
      const d = await res.json();
      if (res.ok) {{
        msg.textContent = "✅ 프리셋 채널이 추가되었습니다! TV 화면과 리모컨에 즉시 반영됩니다.";
        loadSubscriptions();
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ " + (d.error || "불러오기 실패 (인터넷 연결 확인)");
      }}
    }}

    let channelStatus = new Map();
    function esc(v) {{ return String(v ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;"); }}
    function filterChannels() {{
      const q = document.getElementById("channel-filter").value.toLowerCase();
      document.querySelectorAll("#sub-list .list-item").forEach(el => el.style.display = el.textContent.toLowerCase().includes(q) ? "" : "none");
    }}
    async function loadSubscriptions() {{
      const res = await fetch("/api/subscriptions");
      const data = await res.json();
      const box = document.getElementById("sub-list");
      const items = [];

      (data.playlists || []).forEach(pl => {{
        items.push(`
          <div class="list-item">
            <div class="meta">
              <div class="title">📂 [M3U] ${{esc(pl.name)}} (${{(pl.channels || []).length}}개 채널)</div>
              <div class="url">${{esc(pl.url || "직접 붙여넣기")}}</div>
            </div>
            <div style="display:flex;gap:6px;">
              ${{pl.url ? `<button class="btn-sm" onclick="refreshPl('${{pl.id}}')">🔄 새로고침</button>` : ""}}
              <button class="btn-sm btn-danger" onclick="delItem('playlist','${{pl.id}}')">삭제</button>
            </div>
          </div>
        `);
      }});

      (data.channels || []).forEach(ch => {{
        items.push(`
          <div class="list-item">
            <div class="meta">
              <div class="title">${{channelStatus.has(ch.url) ? (channelStatus.get(ch.url) ? "🟢" : "🔴") : "⚪"}} ${{esc(ch.name)}} <span style="color:var(--muted);font-size:12px;">${{ch.name.includes(ch.category || "") ? "" : esc(ch.category)}}</span></div>
              <div class="url">${{esc(ch.url)}}</div>
            </div>
            <button class="btn-sm btn-danger" onclick="delItem('channel','${{ch.id}}')">삭제</button>
          </div>
        `);
      }});

      box.innerHTML = items.length ? items.join("") : "아직 등록된 외부 구독 채널이 없습니다. 위 프리셋이나 .m3u8 주소를 추가해 보세요.";
      filterChannels();
    }}

    async function addChannel() {{
      const msg = document.getElementById("ch-msg");
      msg.className = "msg";
      msg.textContent = "등록 중...";
      const res = await fetch("/api/subscriptions/channel", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          name: document.getElementById("ch-name").value,
          url: document.getElementById("ch-url").value,
          category: document.getElementById("ch-cat").value,
          use_proxy: document.getElementById("ch-proxy").checked
        }})
      }});
      const d = await res.json();
      if (res.ok) {{
        msg.textContent = "✅ 채널이 추가되었습니다! TV 화면에 자동 반영됩니다.";
        document.getElementById("ch-name").value = "";
        document.getElementById("ch-url").value = "";
        loadSubscriptions();
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ " + (d.error || "등록 실패");
      }}
    }}

    async function addPlaylist() {{
      const msg = document.getElementById("pl-msg");
      msg.className = "msg";
      const workingOnly = document.getElementById("pl-working-only").checked;
      msg.textContent = workingOnly ? "M3U 목록을 불러와 시청 가능한 채널만 선별하는 중..." : "M3U 목록을 불러오는 중...";
      const res = await fetch("/api/subscriptions/playlist", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          name: document.getElementById("pl-name").value,
          url: document.getElementById("pl-url").value,
          raw_text: document.getElementById("pl-raw").value,
          use_proxy: document.getElementById("pl-proxy").checked,
          only_working: workingOnly
        }})
      }});
      const d = await res.json();
      if (res.ok) {{
        const dropped = d.playlist.dropped_count || 0;
        msg.textContent = dropped > 0
          ? `✅ 시청 가능한 ${{d.playlist.channels.length}}개 채널을 추가했습니다! (불통 ${{dropped}}개 자동 제외)`
          : `✅ ${{d.playlist.channels.length}}개 채널을 불러왔습니다!`;
        document.getElementById("pl-name").value = "";
        document.getElementById("pl-url").value = "";
        document.getElementById("pl-raw").value = "";
        loadSubscriptions();
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ " + (d.error || "불러오기 실패");
      }}
    }}

    async function refreshPl(id) {{
      await fetch("/api/subscriptions/refresh", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ id }})
      }});
      loadSubscriptions();
    }}

    async function delItem(type, id) {{
      if (!confirm("선택한 구독을 삭제할까요?")) return;
      await fetch("/api/subscriptions/delete", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ type, id, confirm: true }})
      }});
      loadSubscriptions();
    }}

    async function checkChannels(autoPrune = false) {{
      const box = document.getElementById("check-result");
      box.innerHTML = autoPrune
        ? '<span style="color:var(--muted);">⏳ 실패 채널을 재점검합니다 (삭제하지 않음)...</span>'
        : '<span style="color:var(--muted);">⏳ 구독 채널 연결 상태를 점검하는 중입니다...</span>';
      try {{
        const res = await fetch("/api/subscriptions/check", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ retry_failed: Boolean(autoPrune), auto_prune: false }})
        }});
        const d = await res.json();
        const rows = d.results || [];
        if (rows.length === 0) {{
          box.innerHTML = '<span style="color:var(--muted);">점검할 실시간 구독 채널이 없습니다.</span>';
          return;
        }}
        const okCount = rows.filter(r => r.ok).length;
        const pruned = d.pruned || {{}};
        const summary = autoPrune
          ? `재점검 완료: ${{okCount}}/${{rows.length}}개 연결 정상 · 삭제 없음`
          : `점검 완료: 총 ${{rows.length}}개 중 ${{okCount}}개 채널 연결 정상 (영상 재생 미검증)`;
        const html = rows.map(r => `
          <div style="display:flex;justify-content:space-between;gap:8px;padding:6px 10px;border-radius:8px;background:rgba(255,255,255,0.03);margin-top:4px;">
            <span>${{r.ok ? "🟢" : "🔴"}} <b>CH ${{r.number}}</b> · ${{esc(r.name)}}</span>
            <span style="color:${{r.ok ? "var(--ok)" : "#fca5a5"}};">${{esc(r.reason)}}</span>
          </div>
        `).join("");
        box.innerHTML = `<div style="margin-bottom:6px;font-weight:700;color:var(--accent);">${{summary}}</div>` + html;
        channelStatus = new Map(rows.map(r => [r.url, r.ok]));
        await loadSubscriptions();
      }} catch (e) {{
        box.innerHTML = '<span style="color:#fca5a5;">❌ 점검 중 오류가 발생했습니다.</span>';
      }}
    }}

    async function toggleLiveOnly(val) {{
      await fetch("/api/config/live_only", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ live_only: val }})
      }});
      alert(val ? "🔴 실시간 방송 전용 모드로 전환되었습니다." : "📁 로컬 미디어 파일도 채널에 함께 표시됩니다.");
    }}

    async function loadTickerConfig() {{
      try {{
        const res = await fetch("/api/ticker");
        const d = await res.json();
        document.getElementById("tk-enabled").checked = Boolean(d.enabled);
        document.getElementById("tk-speed").value = d.speed || "normal";
        document.getElementById("tk-rss").value = d.rss_url || "";
        document.getElementById("tk-custom").value = (d.custom_items || []).join("\\n");
        const sel = document.getElementById("tk-preset");
        if (d.presets && sel.options.length <= 1) {{
          d.presets.forEach(p => {{
            const opt = document.createElement("option");
            opt.value = p.url;
            opt.textContent = p.name;
            sel.appendChild(opt);
          }});
        }}
        sel.value = d.rss_url || "";
      }} catch (e) {{}}
    }}

    function onSelectRssPreset() {{
      const v = document.getElementById("tk-preset").value;
      if (v) document.getElementById("tk-rss").value = v;
    }}

    async function saveTickerConfig() {{
      const msg = document.getElementById("tk-msg");
      msg.className = "msg";
      msg.textContent = "저장 및 뉴스 불러오는 중...";
      const customLines = document.getElementById("tk-custom").value
        .split(/\\r?\\n/)
        .map(s => s.trim())
        .filter(Boolean);
      const res = await fetch("/api/ticker/config", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          enabled: document.getElementById("tk-enabled").checked,
          speed: document.getElementById("tk-speed").value,
          rss_url: document.getElementById("tk-rss").value.trim(),
          custom_items: customLines,
          refresh: true
        }})
      }});
      const d = await res.json();
      if (res.ok) {{
        const cnt = (d.ticker && d.ticker.items) ? d.ticker.items.length : 0;
        msg.textContent = `✅ 반영 완료! 현재 ${{cnt}}개 뉴스/자막 항목이 TV 하단에 표시됩니다.`;
      }} else {{
        msg.className = "msg err";
        msg.textContent = "❌ 저장 실패";
      }}
    }}

    async function refreshTickerNow() {{
      const msg = document.getElementById("tk-msg");
      msg.className = "msg";
      msg.textContent = "최신 뉴스를 새로고침 중...";
      const res = await fetch("/api/ticker/refresh", {{ method: "POST", headers: {{ "Content-Type": "application/json" }}, body: "{{}}" }});
      const d = await res.json();
      if (res.ok) {{
        const cnt = (d.ticker && d.ticker.items) ? d.ticker.items.length : 0;
        msg.textContent = `🔄 새로고침 완료 (${{cnt}}개 항목)`;
      }}
    }}

    loadPresets();
    loadTickerConfig();
    loadSubscriptions();
  </script>
</body>
</html>"""

'''[1:-1]

# ===== tv_m2/web/tv_page.py =====
FILES['tv_m2/web/tv_page.py'] = r'''
"""Responsive 10-foot & Mobile Touch TV Viewer UI (/tv) v5."""


def render_tv_html(remote_url: str, pin: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <title>Personal Internet TV v6.13 Preview 15</title>
  <script src="https://cdn.jsdelivr.net/npm/hls.js@1.5.18"></script>
  <script>
    if (typeof Hls === "undefined") {{
      document.write('<script src="https://unpkg.com/hls.js@1.5.18/dist/hls.min.js"><' + '/script>');
    }}
  </script>
  <style>
    :root {{
      --bg: #07090f;
      --panel: rgba(15, 20, 32, 0.90);
      --accent: #38bdf8;
      --accent-glow: rgba(56, 189, 248, 0.35);
      --live: #ef4444;
      --gold: #facc15;
      --text: #f8fafc;
      --muted: #94a3b8;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      overflow: hidden;
      height: 100vh;
      height: 100dvh;
      width: 100vw;
      user-select: none;
      touch-action: manipulation;
    }}
    #tv-stage {{
      position: relative;
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      background: #000;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    video {{
      width: 100%;
      height: 100%;
      object-fit: contain;
      background: #000;
    }}
    video.cover-mode {{ object-fit: cover; }}
    .watermark {{
      position: absolute;
      top: max(16px, env(safe-area-inset-top));
      right: max(16px, env(safe-area-inset-right));
      background: rgba(7, 9, 15, 0.72);
      backdrop-filter: blur(10px);
      border: 1px solid rgba(255,255,255,0.12);
      padding: 8px 14px;
      border-radius: 12px;
      text-align: right;
      z-index: 20;
    }}
    .watermark .ch-badge {{ font-size: 16px; font-weight: 700; color: var(--accent); }}
    .watermark .clock {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
    .pairing-badge {{
      position: absolute;
      top: max(16px, env(safe-area-inset-top));
      left: max(16px, env(safe-area-inset-left));
      background: rgba(7, 9, 15, 0.78);
      backdrop-filter: blur(10px);
      border: 1px solid rgba(56, 189, 248, 0.35);
      padding: 8px 14px;
      border-radius: 12px;
      z-index: 20;
      font-size: 13px;
      line-height: 1.55;
      max-width: calc(100vw - 180px);
    }}
    .pairing-badge strong {{ color: var(--accent); font-size: 15px; letter-spacing: 2px; }}
    .pairing-badge a, .pairing-badge button.mini-btn {{
      color: #7dd3fc;
      text-decoration: none;
      font-weight: 700;
      margin-left: 6px;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(56, 189, 248, 0.16);
      border: none;
      cursor: pointer;
      font-size: 12px;
      display: inline-block;
    }}
    .num-osd {{
      position: absolute;
      top: 84px;
      right: 32px;
      background: rgba(15, 23, 42, 0.92);
      border: 2px solid var(--accent);
      color: var(--accent);
      font-size: 36px;
      font-weight: 900;
      padding: 8px 20px;
      border-radius: 14px;
      z-index: 45;
      display: none;
    }}
    .num-osd.visible {{ display: block; }}
    .osd-banner {{
      position: absolute;
      bottom: 84px;
      left: 36px;
      right: 36px;
      background: var(--panel);
      backdrop-filter: blur(14px);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 18px;
      padding: 18px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      z-index: 30;
      opacity: 0;
      transform: translateY(18px);
      transition: opacity 0.25s ease, transform 0.25s ease;
      pointer-events: none;
    }}
    .osd-banner.visible {{ opacity: 1; transform: translateY(0); }}
    .osd-left .ch-num {{ font-size: 13px; font-weight: 700; color: var(--accent); letter-spacing: 1px; }}
    .osd-left .ch-num.is-live {{ color: #fca5a5; }}
    .osd-left .ch-name {{ font-size: 24px; font-weight: 800; margin: 4px 0; }}
    .osd-left .ch-prog {{ font-size: 14px; color: var(--muted); }}
    .osd-right {{
      text-align: right;
      font-size: 13px;
      color: var(--muted);
      max-width: 340px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .volume-osd {{
      position: absolute;
      right: 24px;
      top: 50%;
      transform: translateY(-50%);
      background: var(--panel);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 16px;
      padding: 16px 12px;
      width: 64px;
      text-align: center;
      z-index: 35;
      opacity: 0;
      transition: opacity 0.2s ease;
      pointer-events: none;
    }}
    .volume-osd.visible {{ opacity: 1; }}
    .vol-track {{
      width: 8px;
      height: 120px;
      background: rgba(255,255,255,0.15);
      border-radius: 99px;
      margin: 10px auto;
      position: relative;
      overflow: hidden;
    }}
    .vol-fill {{
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      background: var(--accent);
      border-radius: 99px;
      transition: height 0.15s ease;
    }}
    .touch-controls {{
      position: absolute;
      bottom: max(14px, env(safe-area-inset-bottom));
      left: 50%;
      transform: translateX(-50%);
      background: rgba(11, 15, 25, 0.84);
      backdrop-filter: blur(14px);
      border: 1px solid rgba(255,255,255,0.16);
      border-radius: 999px;
      padding: 6px 10px;
      display: flex;
      align-items: center;
      gap: 6px;
      z-index: 35;
      transition: opacity 0.25s ease, transform 0.25s ease;
      max-width: 96vw;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .touch-controls::-webkit-scrollbar {{ display: none; }}
    body.ticker-on .touch-controls {{
      bottom: max(48px, calc(44px + env(safe-area-inset-bottom)));
    }}
    body.ticker-on .osd-banner {{
      bottom: 108px;
    }}
    .touch-controls.hidden {{
      opacity: 0;
      pointer-events: none;
      transform: translateX(-50%) translateY(16px);
    }}
    .news-ticker-bar {{
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 36px;
      background: rgba(7, 10, 18, 0.90);
      backdrop-filter: blur(12px);
      border-top: 1px solid rgba(56, 189, 248, 0.38);
      display: flex;
      align-items: center;
      z-index: 32;
      overflow: hidden;
    }}
    .news-ticker-bar.hidden {{
      display: none;
    }}
    .ticker-badge {{
      flex-shrink: 0;
      height: 100%;
      padding: 0 14px;
      background: linear-gradient(90deg, #dc2626, #b91c1c);
      color: #fff;
      font-size: 12px;
      font-weight: 800;
      display: flex;
      align-items: center;
      gap: 6px;
      letter-spacing: 0.5px;
      z-index: 2;
      box-shadow: 4px 0 14px rgba(0,0,0,0.45);
    }}
    .ticker-viewport {{
      flex: 1;
      overflow: hidden;
      position: relative;
      height: 100%;
      display: flex;
      align-items: center;
    }}
    .ticker-track {{
      display: inline-flex;
      align-items: center;
      white-space: nowrap;
      will-change: transform;
      animation: tickerScroll var(--ticker-duration, 55s) linear infinite;
    }}
    .news-ticker-bar:hover .ticker-track {{
      animation-play-state: paused;
    }}
    @keyframes tickerScroll {{
      0% {{ transform: translateX(0); }}
      100% {{ transform: translateX(-50%); }}
    }}
    .ticker-item {{
      display: inline-flex;
      align-items: center;
      font-size: 14px;
      font-weight: 600;
      color: #f1f5f9;
      padding-right: 36px;
    }}
    .ticker-sep {{
      color: var(--accent);
      margin-right: 12px;
      font-weight: 800;
    }}
    .tc-btn {{
      border: none;
      background: rgba(255,255,255,0.08);
      color: var(--text);
      border-radius: 999px;
      padding: 9px 12px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .tc-btn:active {{ background: var(--accent); color: #000; }}
    .tc-btn.primary {{ background: rgba(56, 189, 248, 0.22); color: #7dd3fc; }}
    .tc-btn.danger {{ background: rgba(239, 68, 68, 0.22); color: #fca5a5; }}
    .guide-overlay {{
      position: absolute;
      inset: 0;
      background: rgba(6, 9, 16, 0.94);
      backdrop-filter: blur(18px);
      z-index: 40;
      padding: 28px 40px;
      display: none;
      flex-direction: column;
    }}
    .guide-overlay.open {{ display: flex; }}
    .guide-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
      border-bottom: 1px solid rgba(255,255,255,0.12);
      padding-bottom: 12px;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .guide-header h1 {{ font-size: 24px; }}
    .guide-toolbar {{
      display: flex;
      gap: 8px;
      margin-bottom: 14px;
      flex-wrap: wrap;
      align-items: center;
    }}
    .filter-tab {{
      border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.06);
      color: var(--text);
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
    }}
    .filter-tab.active {{ background: var(--accent); color: #000; border-color: var(--accent); }}
    .guide-search {{
      flex: 1;
      min-width: 180px;
      background: #0b0f19;
      border: 1px solid rgba(255,255,255,0.18);
      border-radius: 999px;
      padding: 8px 14px;
      color: var(--text);
      font-size: 13px;
    }}
    .guide-close-btn {{
      border: none;
      background: rgba(255,255,255,0.12);
      color: var(--text);
      padding: 8px 14px;
      border-radius: 10px;
      font-weight: 700;
      cursor: pointer;
      font-size: 14px;
    }}
    .guide-list {{ display: flex; flex-direction: column; gap: 10px; overflow-y: auto; padding-bottom: 20px; }}
    .guide-item {{
      display: grid;
      grid-template-columns: 76px 96px 200px 1fr 110px 44px;
      align-items: center;
      gap: 12px;
      padding: 14px 18px;
      border-radius: 14px;
      background: rgba(255,255,255,0.04);
      border: 2px solid transparent;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .guide-item.focused, .guide-item:hover {{
      background: rgba(56, 189, 248, 0.14);
      border-color: var(--accent);
      box-shadow: 0 0 20px var(--accent-glow);
    }}
    .guide-item .num {{ font-size: 20px; font-weight: 800; color: var(--accent); }}
    .guide-item .badge {{
      font-size: 11px;
      font-weight: 700;
      padding: 4px 8px;
      border-radius: 999px;
      text-align: center;
      background: rgba(56, 189, 248, 0.15);
      color: var(--accent);
    }}
    .guide-item .badge.live {{ background: rgba(239, 68, 68, 0.2); color: #fca5a5; }}
    .guide-item .name {{ font-size: 16px; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .guide-item .prog {{ font-size: 14px; color: #cbd5e1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .guide-item .time {{ font-size: 13px; color: var(--muted); text-align: right; }}
    .fav-btn {{ background: transparent; border: none; font-size: 20px; cursor: pointer; color: var(--muted); padding: 4px; }}
    .fav-btn.active {{ color: var(--gold); }}
    .standby-screen {{
      position: absolute;
      inset: 0;
      background: #020305;
      z-index: 60;
      display: none;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      gap: 12px;
      text-align: center;
      padding: 24px;
    }}
    .standby-screen.active {{ display: flex; }}
    .standby-wake-btn {{
      margin-top: 8px;
      border: 1px solid var(--accent);
      background: rgba(56, 189, 248, 0.16);
      color: var(--accent);
      padding: 12px 24px;
      border-radius: 999px;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
    }}
    .toast-msg {{
      position: absolute;
      top: 86px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.94);
      border: 1px solid var(--accent);
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 14px;
      z-index: 50;
      opacity: 0;
      transition: opacity 0.25s ease;
      pointer-events: none;
      max-width: 90vw;
      text-align: center;
    }}
    .toast-msg.visible {{ opacity: 1; }}
    .unmute-hint {{
      position: absolute;
      bottom: 155px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(234, 179, 8, 0.94);
      color: #000;
      font-weight: 700;
      padding: 10px 18px;
      border-radius: 999px;
      z-index: 45;
      cursor: pointer;
      display: none;
      font-size: 13px;
      white-space: nowrap;
    }}
    .center-overlay {{
      position: absolute;
      inset: 0;
      display: none;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 14px;
      background: rgba(7, 9, 15, 0.72);
      backdrop-filter: blur(8px);
      z-index: 42;
      padding: 24px;
      text-align: center;
    }}
    .center-overlay.visible {{ display: flex; }}
    .center-overlay .co-title {{ font-size: 20px; font-weight: 800; color: var(--text); }}
    .center-overlay .co-desc {{ font-size: 14px; color: var(--muted); max-width: 440px; line-height: 1.5; }}
    .center-overlay .co-actions {{ display: flex; gap: 10px; flex-wrap: wrap; justify-content: center; }}
    .center-overlay .co-btn {{
      border: none;
      border-radius: 999px;
      padding: 12px 22px;
      font-size: 14px;
      font-weight: 800;
      cursor: pointer;
      background: var(--accent);
      color: #000;
    }}
    .center-overlay .co-btn.secondary {{
      background: rgba(255,255,255,0.12);
      color: var(--text);
    }}
    @media (max-width: 768px) {{
      .pairing-badge {{
        top: max(10px, env(safe-area-inset-top));
        left: max(10px, env(safe-area-inset-left));
        padding: 6px 10px;
        font-size: 11px;
        max-width: calc(100vw - 130px);
      }}
      .pairing-badge .desktop-only {{ display: none; }}
      .watermark {{
        top: max(10px, env(safe-area-inset-top));
        right: max(10px, env(safe-area-inset-right));
        padding: 6px 10px;
      }}
      .watermark .ch-badge {{ font-size: 13px; }}
      .watermark .clock {{ font-size: 11px; }}
      .osd-banner {{
        left: 12px;
        right: 12px;
        bottom: 74px;
        padding: 12px 14px;
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
      }}
      .osd-left .ch-name {{ font-size: 18px; }}
      .osd-left .ch-prog {{ font-size: 12px; }}
      .osd-right {{ display: none; }}
      .guide-overlay {{ padding: 16px; }}
      .guide-header h1 {{ font-size: 18px; }}
      .guide-header .desktop-only {{ display: none; }}
      .guide-item {{ grid-template-columns: 58px 1fr 38px; gap: 6px 10px; padding: 12px; }}
      .guide-item .badge {{ grid-column: 1; font-size: 10px; }}
      .guide-item .name {{ grid-column: 2; font-size: 15px; }}
      .guide-item .fav-btn {{ grid-column: 3; grid-row: 1 / span 2; }}
      .guide-item .prog {{ grid-column: 1 / span 2; font-size: 12px; }}
      .guide-item .time {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div id="tv-stage">
    <video id="tv-player" autoplay muted playsinline></video>
    <canvas id="test-pattern-canvas" style="display:none;width:100%;height:100%;object-fit:contain;background:#000;"></canvas>
    <iframe id="yt-embed-player" style="display:none;width:100%;height:100%;border:none;background:#000;" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>

    <div class="pairing-badge">
      <div>
        📱 <span class="desktop-only">리모컨: <b>{remote_url}</b></span>
        <button class="mini-btn" onclick="copyRemoteUrl()">🔗 리모컨 주소복사</button>
        <button class="mini-btn" style="background:rgba(56,189,248,0.2);color:#7dd3fc;" onclick="selectYoutubeMenu('news')">📰 유튜브 뉴스</button>
        <button class="mini-btn" style="background:rgba(74,222,128,0.2);color:#86efac;" onclick="selectYoutubeMenu('nature')">🌿 유튜브 자연</button>
        <button class="mini-btn" style="background:rgba(250,204,21,0.2);color:#fde047;" onclick="playBuiltInTestBroadcast()">📺 시험용 방송</button>
        <button class="mini-btn" onclick="loadKrPreset()">🇰🇷 한국방송 불러오기</button>
        <a href="/subscribe" target="_blank">📡 구독 관리</a>
      </div>
      <div>🔑 PIN: <strong id="pin-display">{pin}</strong> <span id="sleep-badge" style="color:#facc15;font-weight:700;"></span> <span class="desktop-only">&nbsp;|&nbsp; ↑↓ 채널 · ←→ 볼륨 · 0 이전채널 · G 편성표</span></div>
    </div>

    <div class="watermark">
      <div class="ch-badge" id="wm-ch">CH 1</div>
      <div class="clock" id="wm-clock">--:--:--</div>
    </div>

    <div id="num-osd" class="num-osd"></div>

    <div id="center-overlay" class="center-overlay">
      <div id="co-title" class="co-title">📺 TV 재생 준비 중</div>
      <div id="co-desc" class="co-desc"></div>
      <div class="co-actions">
        <a id="official-live-link" class="co-btn" style="display:none" target="_blank" rel="noopener noreferrer">공식 방송 페이지 (Chrome 권장)</a>
        <button class="co-btn" onclick="retryCurrentBroadcast()">▶ 재생 / 다시 시도</button>
        <button id="btn-yt-embed" class="co-btn secondary" style="display:none;background:rgba(239,68,68,0.22);color:#fca5a5;" onclick="switchToYoutubeEmbed()">🎬 유튜브 공식 플레이어로 보기</button>
        <button class="co-btn secondary" onclick="sendLocalCommand('CH_UP')">⏭ 다음 채널</button>
        <button class="co-btn secondary" style="background:rgba(56,189,248,0.22);color:#7dd3fc;" onclick="runQuickDiag()">🩺 연결 점검</button>
        <button class="co-btn secondary" style="background:rgba(250,204,21,0.22);color:#fde047;" onclick="playBuiltInTestBroadcast()">📺 시험용 방송 보기</button>
        <button class="co-btn secondary" style="background:rgba(239,68,68,0.22);color:#fca5a5;" onclick="pruneCurrentBrokenChannel()">🗑 채널 삭제 (확인 필요)</button>
      </div>
    </div>

    <div id="unmute-hint" class="unmute-hint" onclick="enableAudio()">
      🔊 브라우저 정책으로 음소거됨 (터치하여 소리 켜기)
    </div>

    <div id="toast-msg" class="toast-msg"></div>

    <div id="osd-banner" class="osd-banner">
      <div class="osd-left">
        <div class="ch-num" id="osd-num">CH 01 · LIVE</div>
        <div class="ch-name" id="osd-name">채널 로딩 중...</div>
        <div class="ch-prog" id="osd-prog">편성 정보를 불러오는 중입니다</div>
      </div>
      <div class="osd-right">
        <div>XMLTV EPG 연동됨</div>
        <div id="osd-file" style="margin-top:4px;"></div>
      </div>
    </div>

    <div id="volume-osd" class="volume-osd">
      <div id="vol-icon">🔊</div>
      <div class="vol-track"><div id="vol-fill" class="vol-fill" style="height:70%"></div></div>
      <div id="vol-text" style="font-size:13px;font-weight:700;">70</div>
    </div>

    <div id="touch-controls" class="touch-controls">
      <button class="tc-btn" onclick="sendLocalCommand('PREV_CH')">↩ 이전</button>
      <button class="tc-btn" onclick="sendLocalCommand('CH_DOWN')">◀ CH-</button>
      <button class="tc-btn primary" onclick="sendLocalCommand('GUIDE')">📺 편성표</button>
      <button class="tc-btn" onclick="sendLocalCommand('CH_UP')">CH+ ▶</button>
      <button class="tc-btn" onclick="sendLocalCommand('VOL_DOWN')">🔉-</button>
      <button class="tc-btn" onclick="sendLocalCommand('VOL_UP')">🔊+</button>
      <button class="tc-btn" onclick="sendLocalCommand('MUTE')">🔇</button>
      <button class="tc-btn" onclick="sendLocalCommand('ASPECT')">📐 비율</button>
      <button class="tc-btn" onclick="sendLocalCommand('TICKER_TOGGLE')">📰 자막</button>
      <button class="tc-btn" onclick="toggleFullscreen()">⛶ 전체</button>
      <button class="tc-btn" onclick="saveSpeedReport()">속도 진단</button>
      <button class="tc-btn danger" onclick="sendLocalCommand('POWER')">⏻</button>
    </div>

    <div id="news-ticker-bar" class="news-ticker-bar">
      <div class="ticker-badge" id="ticker-badge">🔴 실시간 뉴스</div>
      <div class="ticker-viewport">
        <div class="ticker-track" id="ticker-track">
          <span class="ticker-item"><span class="ticker-sep">◆</span>실시간 뉴스 피드를 불러오는 중입니다...</span>
          <span class="ticker-item"><span class="ticker-sep">◆</span>실시간 뉴스 피드를 불러오는 중입니다...</span>
        </div>
      </div>
    </div>

    <div id="guide-overlay" class="guide-overlay">
      <div class="guide-header">
        <div>
          <h1>📺 TV 채널 편성표</h1>
          <span class="desktop-only" style="color:var(--muted);font-size:13px;">↑/↓ 이동 · ←/→ 필터 · Enter 시청 · G/Esc 닫기</span>
        </div>
        <button class="guide-close-btn" onclick="sendLocalCommand('BACK')">✕ 닫기</button>
      </div>
      <div class="guide-toolbar">
        <button class="filter-tab active" data-filter="all" onclick="setFilter('all', this)">전체</button>
        <button class="filter-tab" data-filter="fav" onclick="setFilter('fav', this)">★ 즐겨찾기</button>
        <button class="filter-tab" data-filter="live" onclick="setFilter('live', this)">🔴 LIVE</button>
        <button class="filter-tab" data-filter="yt_news" onclick="setFilter('yt_news', this)">📰 유튜브 뉴스</button>
        <button class="filter-tab" data-filter="yt_nature" onclick="setFilter('yt_nature', this)">🌿 유튜브 자연</button>
        <button class="filter-tab" data-filter="local" onclick="setFilter('local', this)">📁 로컬</button>
        <input id="guide-search" class="guide-search" type="text" placeholder="채널 이름 검색..." oninput="renderGuide()" />
      </div>
      <div id="guide-list" class="guide-list"></div>
    </div>

    <div id="standby-screen" class="standby-screen">
      <div style="font-size:48px;">⏻</div>
      <div style="font-size:20px;color:#e2e8f0;">TV 대기 모드 (Standby)</div>
      <div>리모컨의 전원 버튼(또는 P 키)을 눌러 다시 켜세요</div>
      <button class="standby-wake-btn" onclick="sendLocalCommand('POWER')">⏻ TV 전원 켜기</button>
    </div>
  </div>

  <script>
    const REMOTE_URL = "{remote_url}";
    const FILTERS = ["all", "fav", "live", "yt_news", "yt_nature", "local"];
    const player = document.getElementById("tv-player");
    const tvStage = document.getElementById("tv-stage");
    const osdBanner = document.getElementById("osd-banner");
    const volOsd = document.getElementById("volume-osd");
    const numOsd = document.getElementById("num-osd");
    const guideOverlay = document.getElementById("guide-overlay");
    const guideList = document.getElementById("guide-list");
    const standbyScreen = document.getElementById("standby-screen");
    const toastMsg = document.getElementById("toast-msg");
    const unmuteHint = document.getElementById("unmute-hint");
    const touchControls = document.getElementById("touch-controls");
    const newsTickerBar = document.getElementById("news-ticker-bar");
    const tickerTrack = document.getElementById("ticker-track");
    const tickerBadge = document.getElementById("ticker-badge");

    let tvState = null;
    let epgData = null;
    let focusedChannelNumber = 1;
    let guideFilter = "all";
    let osdTimer = null;
    let volTimer = null;
    let toastTimer = null;
    let controlsTimer = null;
    let numBuffer = "";
    let numTimer = null;
    let currentChannelKey = "";
    const centerOverlay = document.getElementById("center-overlay");
    const testCanvas = document.getElementById("test-pattern-canvas");
    const ytEmbedPlayer = document.getElementById("yt-embed-player");
    const btnYtEmbed = document.getElementById("btn-yt-embed");
    let currentYoutubeEmbedUrl = "";
    let testCanvasTimer = null;
    let hlsInstance = null;
    let autoplayMuted = true;
    let consecutiveFailures = 0;
    let autoSkipTimer = null;
    let stallTimer = null;

    function updateClock() {{
      const now = new Date();
      document.getElementById("wm-clock").textContent = now.toLocaleTimeString("ko-KR", {{ hour12: false }});
    }}
    setInterval(updateClock, 1000);
    updateClock();

    function isYoutubeCategory(ch, kind) {{
      const cat = (ch.category || "").toLowerCase();
      const name = (ch.name || "").toLowerCase();
      if (kind === "news") {{
        return cat.includes("뉴스") || cat.includes("news") || name.includes("뉴스") || name.includes("france 24") || name.includes("dw news") || name.includes("euronews");
      }}
      if (kind === "nature") {{
        return cat.includes("자연") || cat.includes("우주") || cat.includes("nature") || name.includes("자연") || name.includes("nature") || name.includes("nasa");
      }}
      return false;
    }}

    async function selectYoutubeMenu(kind) {{
      const label = kind === "news" ? "📰 유튜브 뉴스" : "🌿 유튜브 자연";
      const presetId = kind === "news" ? "youtube-news-pack" : "youtube-nature-pack";
      let matches = (tvState && tvState.channels) ? tvState.channels.filter(c => isYoutubeCategory(c, kind)) : [];
      if (!matches.length) {{
        showToast(`${{label}} 채널을 불러오는 중...`);
        try {{
          const res = await fetch("/api/presets/apply", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ id: presetId }})
          }});
          if (res.ok) {{
            const stateRes = await fetch("/api/state");
            tvState = await stateRes.json();
            matches = (tvState.channels || []).filter(c => isYoutubeCategory(c, kind));
          }}
        }} catch (e) {{}}
      }}
      if (!matches.length) {{
        showToast(`⚠️ ${{label}} 채널을 찾을 수 없습니다.`);
        return;
      }}
      setFilter(kind === "news" ? "yt_news" : "yt_nature", null);
      const curCh = tvState && tvState.channels ? tvState.channels[tvState.channel_index] : null;
      const curPos = curCh ? matches.findIndex(c => c.number === curCh.number) : -1;
      const target = curPos >= 0 ? matches[(curPos + 1) % matches.length] : matches[0];
      showToast(`${{label}} · CH ${{target.number}} ${{target.name}}`);
      sendLocalCommand("CH_NUM", target.number);
    }}

    async function loadKrPreset() {{
      showToast("📡 한국 공개 방송 목록을 불러오는 중...");
      try {{
        const res = await fetch("/api/presets/apply", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ id: "kr-public-iptv" }})
        }});
        const d = await res.json();
        if (res.ok) {{
          showToast("✅ 한국 공개 방송 불러오기 완료! 편성표(G)나 CH+로 시청하세요.");
        }} else {{
          showToast("⚠️ 불러오기 실패: " + (d.error || "인터넷 연결 확인"));
        }}
      }} catch (e) {{
        showToast("⚠️ 서버 연결 오류");
      }}
    }}

    function copyRemoteUrl() {{
      if (navigator.clipboard) {{
        navigator.clipboard.writeText(REMOTE_URL).then(() => showToast("🔗 리모컨 주소 복사됨: " + REMOTE_URL));
      }} else {{
        showToast("리모컨 주소: " + REMOTE_URL);
      }}
    }}

    function showTouchControls() {{
      touchControls.classList.remove("hidden");
      clearTimeout(controlsTimer);
      controlsTimer = setTimeout(() => touchControls.classList.add("hidden"), 4500);
    }}

    function toggleFullscreen() {{
      if (!document.fullscreenElement) {{
        (document.documentElement.requestFullscreen || tvStage.requestFullscreen).call(document.documentElement).catch(() => {{}});
      }} else {{
        document.exitFullscreen().catch(() => {{}});
      }}
    }}

    let touchStartY = null;
    tvStage.addEventListener("touchstart", (e) => {{
      if (e.target.closest("#guide-overlay") || e.target.closest("#touch-controls") || e.target.closest(".pairing-badge")) return;
      touchStartY = e.touches[0].clientY;
      showTouchControls();
    }}, {{ passive: true }});

    tvStage.addEventListener("touchend", (e) => {{
      if (touchStartY === null) return;
      const dy = e.changedTouches[0].clientY - touchStartY;
      touchStartY = null;
      if (Math.abs(dy) > 65 && !(tvState && tvState.guide_open)) {{
        sendLocalCommand(dy < 0 ? "CH_UP" : "CH_DOWN");
      }}
    }}, {{ passive: true }});

    player.addEventListener("click", () => {{
      if (player.paused && tvState && tvState.power && currentChannelKey !== "__BUILTIN_TEST__") {{
        manualPlayCurrent();
      }} else if (autoplayMuted && !(tvState && tvState.muted)) {{
        enableAudio();
      }}
    }});

    tvStage.addEventListener("mousemove", showTouchControls);
    showTouchControls();

    function showOsd() {{
      osdBanner.classList.add("visible");
      clearTimeout(osdTimer);
      osdTimer = setTimeout(() => osdBanner.classList.remove("visible"), 4000);
    }}

    function showVolOsd() {{
      volOsd.classList.add("visible");
      clearTimeout(volTimer);
      volTimer = setTimeout(() => volOsd.classList.remove("visible"), 2200);
    }}

    function showToast(msg) {{
      toastMsg.textContent = msg;
      toastMsg.classList.add("visible");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastMsg.classList.remove("visible"), 3800);
    }}

    function officialYoutubeUrl(ch) {{
      try {{
        const u = new URL(ch.url);
        if (u.protocol === "https:" && !u.username && !u.password && ["www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be"].includes(u.hostname)) return u.href;
      }} catch (e) {{}}
      return "";
    }}
    function retryCurrentBroadcast() {{
      const ch = tvState && tvState.channels[tvState.channel_index];
      if (ch && tvState.power) loadChannelStream(ch, tvState);
    }}
    function showCenterOverlay(title, desc) {{
      document.getElementById("co-title").textContent = title;
      document.getElementById("co-desc").textContent = desc || "";
      const link = document.getElementById("official-live-link");
      const ch = tvState && tvState.channels[tvState.channel_index];
      const official = ch ? officialYoutubeUrl(ch) : "";
      link.style.display = official ? "inline-block" : "none";
      if (official) link.href = official; else link.removeAttribute("href");
      centerOverlay.classList.add("visible");
    }}

    function hideCenterOverlay() {{
      centerOverlay.classList.remove("visible");
    }}

    function scheduleAutoSkip(failedCh) {{
      clearTimeout(autoSkipTimer);
      if (!tvState || !tvState.channels || tvState.channels.length <= 1) return;
      showCenterOverlay("⚠️ 방송 연결 실패", "채널을 보존합니다. 다시 시도하거나 다음 채널을 선택하세요.");
      return;
      consecutiveFailures += 1;
      if (consecutiveFailures >= tvState.channels.length) {{
        showToast("⚠️ 외부 실시간 채널에 연결할 수 없어 시험용 방송 화면으로 전환합니다.");
        playBuiltInTestBroadcast();
        return;
      }}
      showToast(`⏭ 연결되지 않는 채널(${{failedCh.name}}) 건너뛰는 중...`);
      autoSkipTimer = setTimeout(() => {{
        if (tvState && tvState.channels[tvState.channel_index] && tvState.channels[tvState.channel_index].url === failedCh.url) {{
          sendLocalCommand("CH_UP");
        }}
      }}, 2000);
    }}

    async function runQuickDiag() {{
      showCenterOverlay("🩺 실시간 채널 연결 점검 중...", "등록된 채널들이 현재 PC에서 접속 가능한지 확인하고 있습니다 (최대 8초)...");
      try {{
        const res = await fetch("/api/subscriptions/check", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ auto_prune: false }})
        }});
        const d = await res.json();
        const rows = d.results || [];
        const okRows = rows.filter(r => r.ok);
        if (!rows.length) {{
          showCenterOverlay("🩺 점검 결과", "등록된 실시간 채널이 없습니다. '📺 시험용 방송 보기' 또는 '📡 구독 관리'를 이용해 주세요.");
          return;
        }}
        if (!okRows.length) {{
          const firstErr = rows[0] ? `${{rows[0].name}}: ${{rows[0].reason}}` : "연결 실패";
          showCenterOverlay("⚠️ 모든 외부 채널 연결 실패 (0/" + rows.length + ")", "방화벽·백신·네트워크가 외부 방송 접속을 차단하고 있을 수 있습니다. (" + firstErr + ")");
          return;
        }}
        const firstOk = okRows[0];
        showToast(`🟢 ${{okRows.length}}개 채널 정상! CH ${{firstOk.number}} (${{firstOk.name}})로 이동합니다.`);
        hideCenterOverlay();
        sendLocalCommand("CH_NUM", firstOk.number);
      }} catch (e) {{
        showCenterOverlay("⚠️ 점검 오류", "서버와 통신하지 못했습니다.");
      }}
    }}

    async function pruneCurrentBrokenChannel() {{
      if (!tvState || !tvState.channels) return;
      const ch = tvState.channels[tvState.channel_index];
      if (!ch || !ch.url) return;
      if (!confirm("이 채널을 삭제할까요?")) return;
      clearTimeout(autoSkipTimer);
      const res = await fetch("/api/subscriptions/prune_one", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ url: ch.url, confirm: true }})
      }});
      if (res.ok) {{
        showToast(`🗑 '${{ch.name}}' 채널을 목록에서 삭제했습니다.`);
        hideCenterOverlay();
      }}
    }}

    player.addEventListener("playing", () => {{
      consecutiveFailures = 0;
      clearTimeout(autoSkipTimer);
      clearTimeout(stallTimer);
      hideCenterOverlay();
    }});
    player.addEventListener("canplay", () => {{
      if (player.readyState >= 2 && !player.paused) {{
        hideCenterOverlay();
      }}
    }});

    function enableAudio() {{
      autoplayMuted = false;
      player.muted = tvState ? tvState.muted : false;
      unmuteHint.style.display = "none";
      if (player.paused && tvState && tvState.power) {{
        player.play().catch(() => {{}});
      }}
    }}

    function manualPlayCurrent() {{
      autoplayMuted = false;
      player.muted = tvState ? tvState.muted : false;
      unmuteHint.style.display = "none";
      hideCenterOverlay();
      // If stream is already loaded/attached, play synchronously inside click gesture so Chrome allows it immediately
      if (hlsInstance || player.currentSrc || player.src) {{
        const p = player.play();
        if (p && typeof p.catch === "function") {{
          p.catch(() => {{
            player.muted = true;
            autoplayMuted = true;
            player.play().then(() => {{
              unmuteHint.style.display = "block";
            }}).catch(() => {{
              if (tvState && tvState.channels && tvState.channels[tvState.channel_index]) {{
                loadChannelStream(tvState.channels[tvState.channel_index], tvState);
              }}
            }});
          }});
        }}
        return;
      }}
      if (tvState && tvState.channels && tvState.channels[tvState.channel_index]) {{
        loadChannelStream(tvState.channels[tvState.channel_index], tvState);
      }}
    }}

    player.addEventListener("playing", () => {{
      hideCenterOverlay();
      if (autoplayMuted && !(tvState && tvState.muted)) {{
        unmuteHint.style.display = "block";
      }}
    }});

    player.addEventListener("error", () => {{
      if (tvState && tvState.power && currentChannelKey) {{
        showCenterOverlay("⚠️ 영상을 재생할 수 없습니다", "파일 형식이 지원되지 않거나 스트림 주소에 연결할 수 없습니다. 다음 채널로 이동하거나 다시 시도해 보세요.");
      }}
    }});

    function setFilter(f, btn) {{
      guideFilter = f;
      document.querySelectorAll(".filter-tab").forEach(el => {{
        el.classList.toggle("active", el.dataset.filter === f);
      }});
      const filtered = getFilteredChannels();
      if (filtered.length > 0 && !filtered.some(c => c.number === focusedChannelNumber)) {{
        focusedChannelNumber = filtered[0].number;
      }}
      renderGuide();
    }}

    function getFilteredChannels() {{
      if (!tvState || !tvState.channels) return [];
      const q = (document.getElementById("guide-search").value || "").trim().toLowerCase();
      return tvState.channels.filter(ch => {{
        if (guideFilter === "fav" && !ch.favorite) return false;
        if (guideFilter === "live" && ch.type !== "live") return false;
        if (guideFilter === "yt_news" && !isYoutubeCategory(ch, "news")) return false;
        if (guideFilter === "yt_nature" && !isYoutubeCategory(ch, "nature")) return false;
        if (guideFilter === "local" && ch.type !== "local") return false;
        if (q && !ch.name.toLowerCase().includes(q)) return false;
        return true;
      }});
    }}

    function findCurrentProgramme(channelId) {{
      if (!epgData || !epgData.programmes) return null;
      const nowSec = Math.floor(Date.now() / 1000);
      return (
        epgData.programmes.find(p => p.channel === channelId && p.start_ts <= nowSec && nowSec < p.stop_ts) ||
        epgData.programmes.find(p => p.channel === channelId) ||
        null
      );
    }}

    function renderGuide() {{
      if (!tvState || !tvState.channels) return;
      guideList.innerHTML = "";
      const filtered = getFilteredChannels();

      if (filtered.length === 0) {{
        guideList.innerHTML = '<div style="color:var(--muted);padding:24px;text-align:center;">표시할 채널이 없습니다.</div>';
        return;
      }}

      filtered.forEach((ch) => {{
        const prog = findCurrentProgramme(ch.id);
        const isLive = ch.type === "live";
        const item = document.createElement("div");
        const isFocused = ch.number === focusedChannelNumber;
        item.className = "guide-item" + (isFocused ? " focused" : "");
        item.innerHTML = `
          <div class="num">CH ${{String(ch.number).padStart(2, "0")}}</div>
          <div class="badge ${{isLive ? "live" : ""}}">${{isLive ? "🔴 LIVE" : "📁 로컬"}}</div>
          <div class="name">${{ch.name}}</div>
          <div class="prog">${{prog ? prog.title : ch.name}}</div>
          <div class="time">${{isLive ? "실시간" : (prog ? prog.start_label + "~" + prog.stop_label : "24H")}}</div>
          <button class="fav-btn ${{ch.favorite ? "active" : ""}}" title="즐겨찾기">${{ch.favorite ? "★" : "☆"}}</button>
        `;
        item.querySelector(".fav-btn").onclick = (ev) => {{
          ev.stopPropagation();
          sendLocalCommand("FAV_TOGGLE", ch.number);
        }};
        item.onclick = () => sendLocalCommand("CH_NUM", ch.number);
        guideList.appendChild(item);
        if (isFocused) {{
          item.scrollIntoView({{ block: "nearest" }});
        }}
      }});
    }}

    function buildProxyUrl(ch) {{
      let u = "/api/proxy?url=" + encodeURIComponent(ch.url);
      if (ch.user_agent) u += "&ua=" + encodeURIComponent(ch.user_agent);
      if (ch.referer) u += "&ref=" + encodeURIComponent(ch.referer);
      return u;
    }}

    async function resolvePlayableUrl(ch, forceProxy = null) {{
      if (ch.stream_type === "streamlink" || officialYoutubeUrl(ch)) {{
        showToast("🎬 유튜브/플랫폼 실시간 스트림 연결 중...");
        const useProxy = forceProxy !== null ? forceProxy : true;
        const res = await fetch("/api/streamlink/resolve", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ url: ch.url, use_proxy: useProxy, local_hls: true }})
        }});
        const d = await res.json();
        if (!res.ok) {{
          const err = new Error(d.error || "플랫폼 스트림 연결 실패");
          err.installing = Boolean(d.installing);
          throw err;
        }}
        return {{ url: d.url, mode: d.mode || "hls_url", isHls: d.is_hls !== undefined ? Boolean(d.is_hls) : true, embedUrl: d.embed_url || "", usedProxy: useProxy }};
      }}
      if (ch.stream_type === "rtsp" || ch.stream_type === "transcode_local") {{
        showToast("⚙️ FFmpeg 실시간 HLS 변환 시작 중...");
        const res = await fetch("/api/transcode/start", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ url: ch.url }})
        }});
        const d = await res.json();
        if (!res.ok) {{
          throw new Error(d.error || "FFmpeg 변환 실패");
        }}
        return {{ url: d.hls_url, isHls: true, usedProxy: false }};
      }}
      const useProxy = forceProxy !== null ? forceProxy : true;
      const isHlsGuess = ch.stream_type === "hls" || (ch.type === "live" && !/\\.(mp4|webm|mov|m4v)(\\?|$)/i.test(ch.url));
      if (ch.type === "live" && useProxy) {{
        return {{ url: buildProxyUrl(ch), isHls: isHlsGuess, usedProxy: true }};
      }}
      return {{ url: ch.url, isHls: isHlsGuess, usedProxy: false }};
    }}

    function safeStartPlay() {{
      player.muted = (tvState && tvState.muted) || autoplayMuted;
      const p = player.play();
      if (p && typeof p.catch === "function") {{
        p.catch((err) => {{
          if (err && err.name === "AbortError") return;
          player.muted = true;
          autoplayMuted = true;
          player.play().then(() => {{
            hideCenterOverlay();
            if (!(tvState && tvState.muted)) {{
              unmuteHint.style.display = "block";
            }}
          }}).catch((err2) => {{
            if (err2 && err2.name === "AbortError") return;
            showCenterOverlay("▶ TV 시청을 시작하려면 눌러주세요", "브라우저 자동 재생 제한으로 일시 정지되었습니다. 아래 '재생' 버튼을 눌러주세요.");
          }});
        }});
      }}
    }}

    function stopYoutubeEmbed() {{
      if (ytEmbedPlayer) {{
        ytEmbedPlayer.style.display = "none";
        if (ytEmbedPlayer.src && ytEmbedPlayer.src !== "about:blank") {{
          ytEmbedPlayer.src = "about:blank";
        }}
      }}
    }}

    function switchToYoutubeEmbed(embedUrl = null) {{
      const targetUrl = embedUrl || currentYoutubeEmbedUrl;
      if (!targetUrl) return false;
      clearTimeout(stallTimer);
      clearTimeout(autoSkipTimer);
      stopTestPattern();
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      player.pause();
      player.style.display = "none";
      hideCenterOverlay();
      unmuteHint.style.display = "none";
      ytEmbedPlayer.src = targetUrl;
      ytEmbedPlayer.style.display = "block";
      consecutiveFailures = 0;
      showToast("🎬 유튜브 공식 플레이어로 재생합니다 (음소거 시 화면 좌하단 스피커를 누르세요)");
      return true;
    }}

    function stopTestPattern() {{
      if (testCanvasTimer) {{
        clearInterval(testCanvasTimer);
        testCanvasTimer = null;
      }}
      testCanvas.style.display = "none";
      stopYoutubeEmbed();
      player.style.display = "block";
    }}

    function startCanvasTestPattern(reason = "내장 시험용 방송 화면") {{
      stopTestPattern();
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      player.pause();
      player.style.display = "none";
      testCanvas.style.display = "block";
      hideCenterOverlay();
      const ctx2d = testCanvas.getContext("2d");
      testCanvas.width = 1280;
      testCanvas.height = 720;
      const bars = ["#e2e8f0", "#facc15", "#22d3ee", "#4ade80", "#e879f9", "#ef4444", "#3b82f6"];
      const draw = () => {{
        const w = testCanvas.width;
        const h = testCanvas.height;
        const bw = w / bars.length;
        bars.forEach((c, i) => {{
          ctx2d.fillStyle = c;
          ctx2d.fillRect(i * bw, 0, bw + 1, h * 0.72);
        }});
        ctx2d.fillStyle = "#0b0f19";
        ctx2d.fillRect(0, h * 0.72, w, h * 0.28);
        ctx2d.fillStyle = "#38bdf8";
        ctx2d.font = "bold 38px sans-serif";
        ctx2d.textAlign = "center";
        ctx2d.fillText("PERSONAL INTERNET TV · 시험용 방송 테스트 화면 (정상 작동)", w / 2, h * 0.82);
        ctx2d.fillStyle = "#f8fafc";
        ctx2d.font = "24px monospace";
        ctx2d.fillText(reason + "  |  " + new Date().toLocaleTimeString("ko-KR", {{ hour12: false }}), w / 2, h * 0.90);
      }};
      draw();
      testCanvasTimer = setInterval(draw, 1000);
    }}

    function playBuiltInTestBroadcast() {{
      clearTimeout(autoSkipTimer);
      stopTestPattern();
      hideCenterOverlay();
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      playbackGeneration++;
      clearTimeout(stallTimer);
      currentChannelKey = "__BUILTIN_TEST__";
      document.getElementById("wm-ch").textContent = "TEST · 시험용 방송";
      document.getElementById("osd-num").textContent = "TEST · 내장 시험용 방송";
      document.getElementById("osd-name").textContent = "시험용 방송 화면 (로컬/컬러바)";
      document.getElementById("osd-prog").textContent = "인터넷/외부 스트림과 무관하게 TV 화면 동작을 확인합니다.";
      showOsd();
      player.loop = true;
      player.src = "/media/01_Sample_News_24.mp4";
      player.onerror = () => startCanvasTestPattern("로컬 샘플 대신 내장 컬러바 표시");
      player.play().then(() => {{
        showToast("📺 내장 시험용 방송(샘플 영상)을 재생합니다.");
      }}).catch(() => {{
        player.muted = true;
        player.play().then(() => {{
          unmuteHint.style.display = "block";
          showToast("📺 내장 시험용 방송(음소거)을 재생합니다.");
        }}).catch(() => startCanvasTestPattern("실시간 컬러바 테스트 패턴"));
      }});
    }}

    let playbackGeneration = 0;

    let speedCurrent = null;
    const speedHistory = [];
    function beginSpeed(ch, retry) {{
      if (retry && speedCurrent && speedCurrent.status === 'pending') {{ speedCurrent.retries++; return; }}
      if (speedCurrent && speedCurrent.status === 'pending') speedCurrent.status = 'interrupted';
      speedCurrent = {{channel: String(ch.number), name: String(ch.name), started: performance.now(), date: new Date().toISOString(), status: 'pending', resolveMs: null, firstFrameMs: null, playingMs: null, stalls: 0, stallMs: 0, stallStart: null, retries: 0, frameMethod: null}};
      speedHistory.push(speedCurrent);
      if (speedHistory.length > 100) speedHistory.shift();
    }}
    player.addEventListener('playing', () => {{
      const r = speedCurrent;
      if (!r || r.status === 'interrupted' || r.status === 'failed' || r.status === 'unmeasured') return;
      const t = performance.now();
      if (r.playingMs === null) {{
        r.playingMs = Math.round(t-r.started);
        r.status = 'playing';
        if (typeof player.requestVideoFrameCallback === 'function') {{
          const g = playbackGeneration;
          player.requestVideoFrameCallback(() => {{ if (speedCurrent === r && g === playbackGeneration) {{ r.firstFrameMs = Math.round(performance.now()-r.started); r.frameMethod = 'video frame callback'; }} }});
        }}
      }}
      if (r.stallStart !== null) {{ r.stallMs += t-r.stallStart; r.stallStart = null; }}
    }});
    player.addEventListener('waiting', () => {{
      const r = speedCurrent;
      if (r && r.status === 'playing' && r.stallStart === null && !player.paused) {{ r.stalls++; r.stallStart = performance.now(); }}
    }});
    function saveSpeedReport() {{
      const lines = ['PersonalTV Preview 15 speed diagnostic', new Date().toISOString(), 'Times in ms; playing event is not proof of displayed frame. CPU, RAM and broadcast-origin latency not measured.'];
      for (const r of speedHistory) {{
        const {{started, stallStart, ...out}} = r;
        out.stallMs = Math.round(r.stallMs + (stallStart === null || r !== speedCurrent ? 0 : performance.now()-stallStart));
        lines.push(JSON.stringify(out));
      }}
      const url = URL.createObjectURL(new Blob([lines.join('\\n')], {{type:'text/plain;charset=utf-8'}}));
      const a = document.createElement('a'); a.href=url; a.download='TV-speed-'+new Date().toISOString().replace(/[:.]/g,'-')+'.txt'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),10000);
    }}

    async function loadChannelStream(ch, state, forceProxy = null, isRetry = false) {{
      const generation = ++playbackGeneration;
      beginSpeed(ch, isRetry);
      const active = () => generation === playbackGeneration && tvState && tvState.power && currentChannelKey === `${{ch.number}}::${{ch.url}}::${{ch.use_proxy}}`;
      const fail = (reason) => {{
        if (!active()) return;
        clearTimeout(stallTimer);
        console.warn("TV playback:", ch.number, reason);
        if (!isRetry && ch.type === "live" && ch.stream_type !== "rtsp") {{
          loadChannelStream(ch, state, !(forceProxy !== null ? forceProxy : true), true);
          return;
        }}
        if (speedCurrent) speedCurrent.status = "failed";
        // Keep the error visible and let the viewer choose the official player or page.
        showCenterOverlay("⚠️ 방송 재생 실패", reason + " · 채널은 보존됩니다. 다시 시도하거나 다음 채널을 선택하세요.");
      }};
      stopTestPattern();
      clearTimeout(stallTimer);
      if (!isRetry) {{
        currentYoutubeEmbedUrl = "";
        if (btnYtEmbed) btnYtEmbed.style.display = "none";
      }}
      showCenterOverlay("📡 방송 신호 수신 중...", `CH ${{ch.number}} · ${{ch.name}} 연결을 시도하고 있습니다...`);
      if (hlsInstance) {{
        hlsInstance.destroy();
        hlsInstance = null;
      }}
      player.onloadedmetadata = null;
      player.onerror = null;
      player.pause();
      player.removeAttribute("src");
      player.load();

      let resolved;
      try {{
        resolved = await resolvePlayableUrl(ch, forceProxy);
      }} catch (err) {{
        fail(err.message || "방송 주소 확인 실패");
        return;
      }}
      if (!active()) return;
      if (speedCurrent) speedCurrent.resolveMs = Math.round(performance.now()-speedCurrent.started);
      stallTimer = setTimeout(() => {{
        if (active() && (player.readyState < 2 || player.paused)) fail("첫 영상 수신 시간 초과 (45초)");
      }}, 45000);

      if (resolved.embedUrl) {{
        currentYoutubeEmbedUrl = resolved.embedUrl;
        if (btnYtEmbed) btnYtEmbed.style.display = "inline-block";
      }}
      if (resolved.mode === "youtube_embed" && resolved.embedUrl) {{
        if (speedCurrent) speedCurrent.status = "unmeasured";
        switchToYoutubeEmbed(resolved.embedUrl);
        return;
      }}
      const playUrl = resolved.url;
      if (resolved.isHls && resolved.usedProxy && playUrl.startsWith("/api/proxy?")) {{
        try {{
          const probe = await fetch(playUrl, {{cache: "no-store", signal: AbortSignal.timeout(20000)}});
          if (!probe.ok) throw new Error("서버 프록시 HTTP " + probe.status);
          const manifest = await probe.text();
          if (!manifest.trimStart().startsWith("#EXTM3U")) throw new Error("서버 응답이 HLS 재생 목록이 아닙니다");
        }} catch (err) {{ fail(err.message); return; }}
        if (!active()) return;
      }}
      if (ch.type === "live" || resolved.isHls) {{
        player.loop = false;
        if (resolved.isHls) {{
          if (typeof Hls !== "undefined" && Hls.isSupported()) {{
            let mediaRecovered = false;
            hlsInstance = new Hls({{
              enableWorker: true,
              lowLatencyMode: false,
              manifestLoadingTimeOut: 15000,
              levelLoadingTimeOut: 15000,
              fragLoadingTimeOut: 20000
            }});
            hlsInstance.attachMedia(player);
            hlsInstance.loadSource(playUrl);
            hlsInstance.on(Hls.Events.MANIFEST_PARSED, () => {{
              showCenterOverlay("⏳ 영상 화면을 불러오는 중...", `CH ${{ch.number}} · ${{ch.name}} 첫 화면 수신 대기 중...`);
              safeStartPlay();
            }});
            hlsInstance.on(Hls.Events.ERROR, (event, data) => {{
              if (!active() || !data.fatal) return;
              if (data.type === Hls.ErrorTypes.MEDIA_ERROR && !mediaRecovered) {{
                mediaRecovered = true;
                hlsInstance.recoverMediaError();
                return;
              }}
              fail(`HLS ${{data.type}} / ${{data.details}}${{data.response ? " HTTP " + data.response.code : ""}}`);
            }});
            return;
          }} else if (player.canPlayType("application/vnd.apple.mpegurl")) {{
            player.src = playUrl;
          }} else {{
            showCenterOverlay("⚠️ HLS 플레이어를 불러오지 못했습니다", "인터넷 연결 또는 브라우저 HLS 지원 여부를 확인하세요.");
            return;
          }}
        }} else {{
          player.src = playUrl;
        }}
        player.onerror = () => fail("영상 오류 코드 " + (player.error ? player.error.code : "unknown"));
        safeStartPlay();
      }} else {{
        player.loop = true;
        player.src = playUrl;
        player.onloadedmetadata = () => {{
          try {{
            if (player.duration && isFinite(player.duration) && player.duration > 1) {{
              player.currentTime = state.server_uptime % player.duration;
            }}
          }} catch (e) {{}}
          safeStartPlay();
        }};
        player.load();
      }}
    }}

    function applyState(state, triggerAction = null) {{
      tvState = state;
      standbyScreen.classList.toggle("active", !state.power);
      player.classList.toggle("cover-mode", state.aspect_mode === "cover");
      const showTicker = state.power && Boolean(state.ticker_enabled);
      newsTickerBar.classList.toggle("hidden", !showTicker);
      document.body.classList.toggle("ticker-on", showTicker);

      const sleepBadge = document.getElementById("sleep-badge");
      if (state.sleep_remaining_sec > 0) {{
        const m = Math.ceil(state.sleep_remaining_sec / 60);
        sleepBadge.textContent = `⏰ ${{m}}분 후 꺼짐`;
      }} else {{
        sleepBadge.textContent = "";
      }}

      if (!state.power) {{
        playbackGeneration++;
        currentChannelKey = "";
        if (speedCurrent) {{ if (speedCurrent.stallStart !== null) {{ speedCurrent.stallMs += performance.now()-speedCurrent.stallStart; speedCurrent.stallStart = null; }} speedCurrent.status = "interrupted"; }}
        clearTimeout(stallTimer);
        player.pause();
        return;
      }}

      const ch = state.channels[state.channel_index];
      if (ch) {{
        const isLive = ch.type === "live";
        document.getElementById("wm-ch").textContent = `${{ch.favorite ? "★ " : ""}}CH ${{ch.number}} · ${{["ch_starter_akamai", "ch_starter_unified"].includes(ch.id) ? "[시험용] " : ""}}${{ch.name}}`;
        const osdNumEl = document.getElementById("osd-num");
        osdNumEl.textContent = isLive
          ? `CH ${{String(ch.number).padStart(2, "0")}} · 🔴 LIVE 실시간 구독`
          : `CH ${{String(ch.number).padStart(2, "0")}} · VIRTUAL LINEAR LIVE`;
        osdNumEl.classList.toggle("is-live", isLive);
        document.getElementById("osd-name").textContent = ch.name;
        const prog = findCurrentProgramme(ch.id);
        document.getElementById("osd-prog").textContent = prog
          ? `${{prog.start_label}}~${{prog.stop_label}} | ${{prog.title}}`
          : (isLive ? "실시간 스트리밍 채널" : "개인 소장 미디어 채널");
        document.getElementById("osd-file").textContent = ch.filename;

        const chKey = `${{ch.number}}::${{ch.url}}::${{ch.use_proxy}}`;
        if (currentChannelKey !== chKey) {{
          currentChannelKey = chKey;
          loadChannelStream(ch, state);
          showOsd();
        }} else if (player.paused) {{
          player.play().catch(() => {{}});
        }}
      }}

      player.volume = state.volume / 100;
      player.muted = state.muted || autoplayMuted;
      document.getElementById("vol-icon").textContent = state.muted ? "🔇" : "🔊";
      document.getElementById("vol-fill").style.height = (state.muted ? 0 : state.volume) + "%";
      document.getElementById("vol-text").textContent = state.muted ? "MUTE" : state.volume;

      if (["VOL_UP", "VOL_DOWN", "MUTE"].includes(triggerAction)) showVolOsd();
      if (["CH_UP", "CH_DOWN", "CH_NUM", "PREV_CH", "OK"].includes(triggerAction)) showOsd();
      if (triggerAction === "ASPECT") showToast(state.aspect_mode === "cover" ? "📐 화면: 꽉 채우기" : "📐 화면: 원본 맞춤");
      if (triggerAction === "TICKER_TOGGLE") showToast(state.ticker_enabled ? "📰 하단 실시간 뉴스 티커 켜짐" : "📰 하단 실시간 뉴스 티커 꺼짐");
      if (triggerAction === "SLEEP") showToast(state.sleep_remaining_sec > 0 ? "⏰ 수면 타이머 설정됨" : "⏰ 수면 타이머 해제");
      if (triggerAction === "TEXT_INPUT" && state.last_text) showToast("📱 리모컨 입력: " + state.last_text);
      if (triggerAction === "CHANNELS_UPDATED") showToast("📡 채널 목록이 업데이트되었습니다.");

      if (!state.guide_open && (triggerAction === "DPAD_LEFT" || triggerAction === "DPAD_RIGHT")) {{
        sendLocalCommand(triggerAction === "DPAD_RIGHT" ? "VOL_UP" : "VOL_DOWN");
        return;
      }}

      const localTab = document.querySelector('.filter-tab[data-filter="local"]');
      if (localTab) localTab.style.display = state.live_only ? "none" : "";
      guideOverlay.classList.toggle("open", state.guide_open);
      if (state.guide_open) {{
        const filtered = getFilteredChannels();
        if (triggerAction === "GUIDE" && ch) {{
          focusedChannelNumber = ch.number;
        }} else if (triggerAction === "DPAD_DOWN" && filtered.length > 0) {{
          const curPos = filtered.findIndex(c => c.number === focusedChannelNumber);
          focusedChannelNumber = filtered[(curPos + 1) % filtered.length].number;
        }} else if (triggerAction === "DPAD_UP" && filtered.length > 0) {{
          const curPos = filtered.findIndex(c => c.number === focusedChannelNumber);
          focusedChannelNumber = filtered[(curPos - 1 + filtered.length) % filtered.length].number;
        }} else if (triggerAction === "DPAD_RIGHT") {{
          const nextF = FILTERS[(FILTERS.indexOf(guideFilter) + 1) % FILTERS.length];
          setFilter(nextF, null);
          return;
        }} else if (triggerAction === "DPAD_LEFT") {{
          const prevF = FILTERS[(FILTERS.indexOf(guideFilter) - 1 + FILTERS.length) % FILTERS.length];
          setFilter(prevF, null);
          return;
        }} else if (triggerAction === "OK" && focusedChannelNumber) {{
          sendLocalCommand("CH_NUM", focusedChannelNumber);
          return;
        }}
        renderGuide();
      }}
    }}

    async function sendLocalCommand(action, value = null) {{
      await fetch("/api/remote", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ pin: "{pin}", action, value }})
      }});
    }}

    async function refreshEpgAndApply(state, action) {{
      try {{
        const epgRes = await fetch("/api/epg");
        epgData = await epgRes.json();
      }} catch (e) {{}}
      applyState(state, action);
    }}

    function escapeHtml(str) {{
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }}

    async function loadNewsTicker() {{
      try {{
        const res = await fetch("/api/ticker");
        const data = await res.json();
        const items = (data.items && data.items.length) ? data.items : ["실시간 뉴스 피드를 불러오는 중입니다"];
        const badgeLabel = data.feed_title ? `🔴 ${{data.feed_title.slice(0, 14)}}` : "🔴 실시간 뉴스";
        tickerBadge.textContent = badgeLabel;

        const unitHtml = items.map(t => `<span class="ticker-item"><span class="ticker-sep">◆</span>${{escapeHtml(t)}}</span>`).join("");
        tickerTrack.innerHTML = unitHtml + unitHtml;

        const totalChars = items.reduce((acc, s) => acc + s.length, 0);
        const speedFactor = data.speed === "fast" ? 0.13 : (data.speed === "slow" ? 0.30 : 0.20);
        const minSec = data.speed === "fast" ? 18 : (data.speed === "slow" ? 42 : 28);
        const durationSec = Math.max(minSec, Math.round(totalChars * speedFactor));
        tickerTrack.style.setProperty("--ticker-duration", durationSec + "s");

        // Restart CSS animation cleanly
        tickerTrack.style.animation = "none";
        void tickerTrack.offsetWidth;
        tickerTrack.style.animation = "";
      }} catch (e) {{}}
    }}

    async function init() {{
      try {{
        const [stateRes, epgRes] = await Promise.all([fetch("/api/state"), fetch("/api/epg")]);
        epgData = await epgRes.json();
        const initial = await stateRes.json();
        if (!initial.channels || initial.channels.length === 0) {{
          playBuiltInTestBroadcast();
          showToast("ℹ️ 등록된 실시간 채널이 없어 시험용 방송을 표시합니다.");
        }} else {{
          applyState(initial, "CH_NUM");
        }}
        loadNewsTicker();
        setInterval(loadNewsTicker, 300000);
        if (initial.channels && initial.channels[initial.channel_index] && initial.channel_index > 0) {{
          const resumed = initial.channels[initial.channel_index];
          showToast(`📺 이전 시청 채널(CH ${{resumed.number}} · ${{resumed.name}})로 이어서 재생합니다`);
        }}
      }} catch (err) {{
        startCanvasTestPattern("서버 연결 오류 — 내장 테스트 화면");
        return;
      }}

      const evtSource = new EventSource("/api/events");
      evtSource.onmessage = (e) => {{
        const data = JSON.parse(e.data);
        if (data.type === "command") applyState(data.payload, data.payload.action);
        else if (data.type === "channels_updated") refreshEpgAndApply(data.payload, "CHANNELS_UPDATED");
        else if (data.type === "ticker_updated") {{
          applyState(data.payload, "TICKER_UPDATED");
          loadNewsTicker();
        }}
      }};
    }}

    function pushDigit(d) {{
      numBuffer += d;
      numOsd.textContent = "CH " + numBuffer;
      numOsd.classList.add("visible");
      clearTimeout(numTimer);
      numTimer = setTimeout(() => {{
        const target = Number(numBuffer);
        numBuffer = "";
        numOsd.classList.remove("visible");
        if (target > 0) sendLocalCommand("CH_NUM", target);
      }}, 1000);
    }}

    window.addEventListener("keydown", (e) => {{
      if (document.activeElement && document.activeElement.id === "guide-search") {{
        if (e.key === "Escape") sendLocalCommand("BACK");
        return;
      }}
      if (e.key === "ArrowUp") {{
        e.preventDefault();
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_UP" : "CH_UP");
      }} else if (e.key === "ArrowDown") {{
        e.preventDefault();
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_DOWN" : "CH_DOWN");
      }} else if (e.key === "ArrowRight" || e.key === "+" || e.key === "=") {{
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_RIGHT" : "VOL_UP");
      }} else if (e.key === "ArrowLeft" || e.key === "-") {{
        sendLocalCommand(tvState && tvState.guide_open ? "DPAD_LEFT" : "VOL_DOWN");
      }} else if (e.key === "Enter") {{
        sendLocalCommand("OK");
      }} else if (e.key === "Escape" || e.key === "Backspace") {{
        sendLocalCommand("BACK");
      }} else if (e.key.toLowerCase() === "g") {{
        sendLocalCommand("GUIDE");
      }} else if (e.key.toLowerCase() === "m") {{
        sendLocalCommand("MUTE");
      }} else if (e.key.toLowerCase() === "p") {{
        sendLocalCommand("POWER");
      }} else if (e.key.toLowerCase() === "t") {{
        sendLocalCommand("TICKER_TOGGLE");
      }} else if (e.key === "0") {{
        if (numBuffer) pushDigit("0");
        else sendLocalCommand("PREV_CH");
      }} else if (/^[1-9]$/.test(e.key)) {{
        pushDigit(e.key);
      }}
    }});

    init();
  </script>
</body>
</html>"""

'''[1:-1]

# ===== new_koogle_help.py =====
FILES['new_koogle_help.py'] = r'''
"""Shared Korean help, keyboard navigation and signed plain-text supplements."""
import html
import json
import re
import new_koogle_core as core

GUIDES={
"hub":("중앙 허브",["전체 실행은 모듈 1·3·4·5·6을 시작합니다. TV는 모듈 2 탭을 열 때 시작합니다.","모듈을 닫지 않고 돌아가려면 허브 목록을 누르세요. 종료 전 입력 내용을 저장한 후 전체 중지를 누르세요.","사용설명서에서 직접 편집한 내용은 이 브라우저에만 저장됩니다. 인쇄 창에서 PDF로 저장할 수 있습니다."]),
"m1":("1 · 통합검색",["검색어에 그리고, 또는, 제외를 넣어 조건을 조합하세요. 예시로 중동 그리고 유가를 입력해 보세요.","본문이 필요하면 웹 문서 수집·색인 후 다시 검색하세요. 웹 제목과 본문은 판정 범위가 다릅니다.","A~E에 보관한 문서를 비교할 수 있습니다. 외부 요약 엔진을 선택할 때 개인정보가 담긴 문서는 제외하세요."]),
"m2":("2 · 스마트 TV",["위아래 방향키로 채널을 선택하고 좌우로 음량을 조절하세요. G는 편성표, M은 음소거, P는 전원입니다.","영상이 안 나오면 시험용 방송과 연결 점검을 차례로 실행하세요. 일부 방송은 FFmpeg와 Streamlink가 필요합니다.","방송이 일시 지연돼도 채널을 삭제할 필요는 없습니다. 유튜브는 공식 플레이어로 다시 시도할 수 있습니다."]),
"remote":("2 · TV 리모컨",["TV 화면에 표시된 주소를 같은 PC에서 열고 현재 PIN을 입력해 연결하세요. PIN은 다른 사람과 공유하지 마세요.","채널 번호나 방향 버튼을 사용하세요. 편성표에서는 방향 버튼으로 이동하고 OK로 선택합니다."]),
"subscribe":("2 · 채널 구독",["채널명과 공식 재생 주소를 입력하거나 추천 팩을 선택하세요. 목록 갱신은 기존 구독 삭제와 다릅니다.","연결 점검 후 실패 채널만 재검사할 수 있습니다. 삭제 전 채널명과 주소를 확인하세요.","뉴스 자막은 출처와 속도를 선택한 후 저장합니다. 신뢰하는 공개 주소만 사용하세요."]),
"m3":("3 · 재가요양센터",["서비스 제공일, 등급, 서비스 종류, 시간, 월 횟수와 부담 유형을 확인한 뒤 계산하세요.","2026년 내장값은 예시입니다. 미확정 연도와 미래 제공일은 계산을 차단합니다. 시행일이 다른 기간은 분리하세요.","모듈 6에서 수가표의 시행일과 고시 번호를 확인하세요. 실제 청구 전 공단 기준과 대조하세요. 로그인 없는 시험판에서는 예시 자료만 사용하세요."]),
"m4":("4 · 음악",["장르와 주제를 선택한 후 가사를 작성하거나 입력하세요. 로컬 생성과 외부 API 사용을 구분하세요.","Lyria를 사용하면 요금이 발생할 수 있습니다. 예산과 모델을 확인하고 승인하세요. 지원 종료 모델은 제한될 수 있습니다.","파일 또는 폴더를 선택하면 로컬 목록에서 재생합니다. 브라우저가 소리를 막으면 재생을 직접 누르세요."]),
"m5":("5 · 보안",["모듈 무결성 점검에서 변경되거나 누락된 파일을 확인하세요. 출처를 확인하기 전 기준선을 갱신하지 마세요.","주소 검사 결과는 참고용입니다. 검사 통과가 사이트나 내려받은 파일의 안전을 보장하지 않습니다."]),
"m6":("6 · 전체 업데이트",["전체 확인은 공식 자료 9개와 설정·수가·도움말을 조회합니다. 지금 확인은 수가만 조회합니다.","모듈 6을 실행해 두면 매일 설정과 도움말을 확인합니다. 문서 변경 알림은 적용 승인이 아닙니다. 서명이 맞지 않으면 기존 자료가 유지됩니다.","확인 후 열려 있는 모듈이나 설명서를 새로고침하세요. 프로그램은 별도 준비되며 전환에는 로컬 승인이 필요합니다.","직전 백업 롤백은 선택한 파일의 백업이 있어야 가능합니다. DB와 EXE를 복원하는 기능은 아닙니다."]),
"manual":("사용설명서",["화면 편집을 켜고 본문을 수정한 뒤 편집 내용 저장을 누르세요. 최신 안내는 별도로 유지됩니다.","기본 매뉴얼 복원은 저장한 편집 내용을 삭제합니다. 먼저 인쇄에서 PDF로 저장하세요."])
}
FIELDS=dict(line.split(" ",1) for line in """tip-enabled 마우스와 키보드로 보는 풍선 도움말을 켜거나 끕니다.
win-start Windows 로그인 때 허브를 자동으로 시작할지 선택합니다.
q-inp 검색어를 입력하세요. 그리고·또는·제외로 조건을 조합합니다.
default-site-select 검색에 사용할 기본 사이트를 고릅니다.
u-inp 본문을 수집할 공개 웹 주소를 입력하세요.
auto-explain-cb 검색 결과의 설명을 대화창에 자동 표시합니다.
cse-url 사용할 검색 서비스의 공개 주소를 입력합니다.
sa 왼쪽 비교 문서가 저장된 슬롯입니다.
sop 두 문서를 비교할 논리 연산을 고릅니다.
sb 오른쪽 비교 문서가 저장된 슬롯입니다.
nl-inp 요약하거나 비교할 내용을 문장으로 입력합니다.
ai-mode-sel 로컬 또는 외부 요약 방식을 선택합니다.
ai-ol-model 설치된 Ollama 모델 이름을 입력합니다.
ai-gm-model 사용할 Gemini 모델 이름을 입력합니다.
ai-gm-key Gemini 키를 입력합니다. 화면이나 로그에 공유하지 마세요.
guide-search 편성표에서 찾을 채널 이름을 입력합니다.
pin-input TV 화면에 표시된 연결 번호를 입력합니다.
tv-text TV로 보낼 문구를 입력합니다.
ch-search 리모컨에서 찾을 채널 이름을 입력합니다.
live-only-toggle 실시간 방송만 표시할지 선택합니다.
ch-name 목록에 표시할 채널 이름입니다.
ch-url 신뢰하는 방송의 공개 재생 주소를 입력하세요.
ch-cat 채널을 분류할 이름을 입력합니다.
ch-proxy 이 채널에 로컬 중계 기능을 사용할지 선택합니다.
pl-name 구독할 재생목록 이름을 입력합니다.
pl-url 공개 M3U 또는 M3U8 목록 주소를 입력합니다.
pl-raw 주소 대신 재생목록 원문을 붙여 넣습니다.
pl-proxy 목록에 로컬 중계 기능을 사용할지 선택합니다.
pl-working-only 연결 검사에 성공한 채널만 추가합니다.
tk-enabled 화면 아래 뉴스 자막을 표시합니다.
tk-preset 뉴스 자막 출처를 고릅니다.
tk-rss 뉴스 자막에 사용할 RSS 주소입니다.
tk-speed 자막 이동 속도를 선택합니다.
tk-custom 직접 표시할 자막 문구를 입력합니다.
channel-filter 구독 목록에서 채널을 찾습니다.
c-date 실제 서비스를 제공한 날짜를 선택합니다. 적용 수가가 달라질 수 있습니다.
c-grade 수급자의 장기요양 등급을 선택합니다.
c-svc 방문요양 또는 목욕 방식을 선택합니다.
c-min 방문요양 한 회의 제공 시간입니다.
c-bw 목욕에 참여한 요양보호사 인원입니다.
c-cnt 같은 단가로 계산할 월 이용 횟수입니다.
c-rate 대상자의 본인부담 유형을 고릅니다.
c-ext 추가 가산율을 퍼센트 단위로 입력합니다.
c-sev 중증 가산 요건을 확인한 경우에만 선택합니다.
d-1 욕구사정 실시일입니다.
d-2 급여제공계획 작성일입니다.
d-3 계획 확인일입니다.
d-4 계획 통보일입니다.
d-5 급여 제공 시작일입니다.
chk-nar 서술형 총평과 기피식품 기록을 확인합니다.
chk-cist 인지검사 원본 보관 여부를 확인합니다.
chk-chg 변경계획 서명과 통보 여부를 확인합니다.
flt-zero 미충족 시 점수 영향이 큰 지표만 봅니다.
meta-staff 평가 표본 계산에 사용할 직원 수입니다.
meta-prev 직전 평가 충족 여부를 확인합니다.
b-name 실명 대신 시험용 수급자 이름을 입력합니다.
b-grade 등록할 수급자의 등급을 고릅니다.
b-date 수급자의 서비스 시작일을 선택합니다.
s-name 시험용 직원 이름을 입력합니다.
s-st 현재 근무 또는 대직 가능 상태를 고릅니다.
s-yrs 근속 기간을 연 단위로 입력합니다.
s-by 보수교육 대상 확인용 출생 연도입니다.
s-sedu 선임 교육 이수 여부를 선택합니다.
s-rur 취약지역 해당 여부를 선택합니다.
nl-q 예시로 2026년 3등급 방문요양 180분 20회 계산을 입력하세요.
m-genre 음악 장르를 고릅니다.
m-bpm 분당 박자 수로 빠르기를 정합니다.
m-bars 곡의 마디 수를 선택합니다.
m-topic 가사에 담을 주제나 분위기를 입력합니다.
m-lyrics 사용할 가사를 작성하거나 편집합니다.
p-seek 생성된 곡의 재생 위치를 이동합니다.
p-vol 생성된 곡의 음량을 조절합니다.
off-file-inp PC에서 재생할 음악 파일을 선택합니다.
off-dir-inp 음악 파일이 담긴 폴더를 선택합니다.
off-dir-path 음악 파일을 찾을 폴더 경로입니다.
off-seek 내 PC 음악의 재생 위치를 이동합니다.
off-vol 내 PC 음악의 음량을 조절합니다.
onl-add-title 온라인 목록에 표시할 곡명입니다.
onl-add-url 재생 권한이 있는 음악의 주소를 입력합니다.
onl-add-tag 목록 분류에 사용할 태그입니다.
onl-vol 온라인 재생 음량을 조절합니다.
r-vol 라디오 음량을 조절합니다.
r-add-name 등록할 방송국 이름입니다.
r-add-url 라디오 스트림 주소를 입력합니다.
yt-inp 유튜브 주소 또는 검색어를 입력합니다.
ly-key 유료 서비스에 사용할 키입니다. 다른 사람에게 공유하지 마세요.
ly-bud 유료 생성의 하루 예산을 달러로 입력합니다.
ly-p 원하는 음악의 특징을 입력합니다.
u-chk 검사할 공개 주소를 입력합니다. 인증 정보는 제외하세요.
rb-file 직전 백업으로 되돌릴 모듈을 선택합니다.""".splitlines())
ACTIONS={"전체 확인":"공식 자료와 수가·설정·도움말을 조회합니다. 프로그램을 바로 실행하지 않습니다.",
"지금 확인":"장기요양 수가표와 고시 변경을 확인합니다.",
"전체 실행":"기본 모듈 5개를 시작합니다. TV는 탭에서 따로 엽니다.",
"전체 중지":"저장한 다음 누르세요. 실행 중인 모듈을 종료합니다.",
"종합 점검":"주요 파이썬 파일의 존재와 문법을 확인합니다.",
"편집 내용 저장":"설명서 수정본을 현재 브라우저에 저장합니다.",
"기본 매뉴얼 복원":"저장한 설명서 수정본을 지우고 기본 본문으로 돌아갑니다.",
"기준선 갱신":"현재 파일을 정상 기준으로 다시 기록합니다. 변경 원인을 먼저 확인하세요.",
"직전 백업 롤백":"선택한 모듈 소스와 TXT를 직전 백업본으로 되돌립니다.",
"계산":"제공일에 적용되는 수가로 예상 본인부담과 한도 초과액을 계산합니다.",
"생성":"모델과 예산을 확인하세요. 승인 후 유료 API 사용료가 발생할 수 있습니다.",
"속도 진단":"현재 방송의 연결과 재생 지연을 점검합니다.",
"도우미":"현재 화면의 사용법을 봅니다. F1로 열고 Esc로 닫습니다.",
"삭제":"선택한 항목을 제거합니다. 대상을 다시 확인하세요.",
"종결":"수급자의 서비스 종료일을 기록합니다.",
"✕":"이 항목을 목록에서 제거합니다.","★":"즐겨찾기에서 해제합니다.","☆":"즐겨찾기에 추가합니다.",
"🔇":"소리를 끄거나 다시 켭니다.","⏻":"TV 전원을 켜거나 끕니다."}

def validate(data):
    if set(data)!={"schema","revision","reviewed","pages"} or data["schema"]!="newkoogle/help-1" or data["reviewed"] is not True or type(data["revision"]) is not int or data["revision"]<1:
        raise ValueError("도움말 형식 오류")
    if set(data["pages"])!=set(GUIDES):
        raise ValueError("화면 누락")
    for page in data["pages"].values():
        if set(page)!={"lines","tips"} or not isinstance(page["lines"],list) or not isinstance(page["tips"],dict) or len(page["lines"])>15 or len(page["tips"])>200:
            raise ValueError("본문 형식 오류")
        for value in [*page["lines"], *page["tips"].values()]:
            if not isinstance(value,str) or not value.strip() or len(value)>400 or any(ord(c)<32 for c in value):
                raise ValueError("문구 오류")
        for key in page["tips"]:
            if not re.fullmatch(r"[가-힣A-Za-z0-9_ .()·-]{1,80}",key):
                raise ValueError("도움말 키 오류")
    return data

def verified(env):
    import new_koogle_updates as u
    from new_koogle_m5_security import verify_rate_signature
    pub=(u.ROOT/"publisher.pub").read_text(encoding="ascii").strip()
    verify_rate_signature(pub,u.canonical(env["data"]),env["signature"])
    return validate(env["data"])

def read():
    import new_koogle_updates as u
    f=u.ROOT/"help.json"
    return verified(json.loads(f.read_bytes())) if f.exists() else {}

def install(env):
    import new_koogle_updates as u
    old=read()
    if env=={"status":"pending"}:
        return "도움말 새 발행 대기"
    data=verified(env)
    if old==data:
        return "최신 도움말 유지"
    if data["revision"]<=old.get("revision",0):
        raise ValueError("이전 도움말 차단")
    path=u.ROOT/"help.json"
    previous=path.read_bytes() if old else None
    if previous:
        core.atomic_write_bytes(u.ROOT/"help.previous.json",previous)
    try:
        core.atomic_write_bytes(path,u.canonical(env))
        if read()!=data:
            raise ValueError("저장 확인 실패")
    except Exception:
        if previous:
            core.atomic_write_bytes(path,previous)
        else:
            path.unlink(missing_ok=True)
        raise
    return "도움말 갱신 완료 · 열린 화면을 새로고침하세요"

def check():
    import new_koogle_updates as u
    try:
        return install(json.loads(u.download(u.FEED.rsplit("/",1)[0]+"/help.json")))
    except Exception as e:
        return "도움말 갱신 실패 · 기존 안내 유지 ("+type(e).__name__+")"

def content():
    try:
        d=read()
        return "v39.9 · 안내 "+str(d.get("revision","기본")),d.get("pages",{})
    except Exception:
        return "도움말 검증 실패 · 기본 안내",{}

def section(key,pages):
    title,lines=GUIDES[key]
    more=pages.get(key,{}).get("lines",[])
    return "<h3>"+html.escape(title)+"</h3><ul>"+"".join("<li>"+html.escape(line)+"</li>" for line in lines+more)+"</ul>"

STYLE="""<style>
#help-modal{box-sizing:border-box;position:fixed;inset:0;margin:auto;padding:20px;width:min(94vw,630px);max-height:85vh;overflow:auto;border:1px solid #477d79;border-radius:14px;background:#112334;color:#f3f8fa;font:15px/1.65 sans-serif;text-align:left;user-select:text;z-index:2147483647}
#help-modal:not([open]){display:none}#help-modal::backdrop{background:#02080eb0}
#help-modal button,.nk-assist{cursor:pointer;border:1px solid #85bea9;border-radius:7px;color:#fff;background:#18573f;padding:5px 9px;font:13px sans-serif}
#help-modal button{float:right}#help-modal h3{margin:10px 0;color:#9fe7cb;font-size:18px}
#help-modal ul{padding-left:20px;list-style:disc}#help-modal li{margin:7px 0}
#nk-tip{position:fixed;pointer-events:none;box-sizing:border-box;max-width:min(330px,92vw);padding:9px 12px;background:#0c2435;color:#f6fffe;border:1px solid #79caab;border-radius:9px;box-shadow:0 4px 18px #0005;font:14px/1.5 sans-serif;text-align:left;overflow-wrap:anywhere;z-index:2147483646}
#nk-tip[hidden]{display:none}
@media print{#help-modal,#nk-tip,.nk-assist{display:none!important}}
</style>"""
JS=r"""
(()=>{
const cfg=JSON.parse(document.getElementById('nk-guide-data').textContent);
const modal=document.getElementById('help-modal'),tip=document.getElementById('nk-tip'),cb=document.getElementById('tip-enabled');
const pick='button,input:not([type=hidden]),textarea,select,[role=button],[title],[data-nktitle]';
const read=(o,k)=>Object.prototype.hasOwnProperty.call(o,k)?o[k]:'';
const remote={VOL_UP:'음량을 높입니다.',VOL_DOWN:'음량을 낮춥니다.',CH_UP:'다음 채널로 이동합니다.',CH_DOWN:'이전 채널로 이동합니다.',DPAD_UP:'위로 이동합니다.',DPAD_DOWN:'아래로 이동합니다.',DPAD_LEFT:'왼쪽으로 이동합니다.',DPAD_RIGHT:'오른쪽으로 이동합니다.',OK:'선택한 채널을 엽니다.',MUTE:'음소거를 켜거나 끕니다.'};
function describe(t){
 const label=(t.innerText||t.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,80);
 const plain=label.replace(/^[^ㄱ-힣A-Za-z0-9]+/u,'').trim();
 const cmd=(t.getAttribute('onclick')||'').match(/['"](VOL_UP|VOL_DOWN|CH_UP|CH_DOWN|DPAD_UP|DPAD_DOWN|DPAD_LEFT|DPAD_RIGHT|MUTE|OK)['"]/);
 const custom=read(cfg.tips,t.id)||read(cfg.tips,plain)||read(cfg.fields,t.id);
 if(custom)return custom;
 if(cmd)return remote[cmd[1]];
 if(t.tagName==='BUTTON'){
   if(/^\d$/.test(label))return '채널 번호 '+label+'을 입력합니다.';
   if(/^\d+분$/.test(plain))return plain+' 후 재생을 멈추도록 예약합니다.';
   if(plain==='5초')return label.includes('⏮')?'5초 뒤로 이동합니다.':'5초 앞으로 이동합니다.';
   if(plain.startsWith('모듈 '))return plain+' 화면으로 전환합니다.';
   if(/^P\d+$/.test(label))return label.slice(1)+'쪽의 검색 결과를 표시합니다.';
   if(plain==='열기')return (t.closest('tr')?.cells[0]?.innerText||'선택한 모듈')+' 화면을 엽니다.';
   const special=read(cfg.actions,plain)||read(cfg.actions,label);
   if(special)return special;
   if(plain.includes('도우미'))return cfg.actions['도우미'];
   if(plain==='저장된 키 삭제')return '저장된 외부 서비스 키를 삭제합니다. 다음 연결 때 다시 입력해야 합니다.';
   if(plain.includes('삭제'))return cfg.actions['삭제'];
 }
 const title=t.dataset.nktitle||t.getAttribute('title');
 if(title)return title;
 if(t.tagName==='SELECT')return '목록에서 적용할 항목을 선택합니다.';
 if(t.type==='checkbox')return '이 항목을 선택하거나 해제합니다.';
 if(['INPUT','TEXTAREA'].includes(t.tagName))return t.placeholder||'이 항목에 필요한 값을 입력합니다.';
 return label?'「'+label+'」 기능을 사용합니다.':'선택한 항목의 기능을 실행합니다.';
}
function prepare(node){
 if(node.nodeType!==1||node.closest('#manual-body'))return;
 for(const t of [node,...node.querySelectorAll('[title]')]){
  if(!t.closest('#manual-body')&&t.hasAttribute('title')&&t.tagName!=='IFRAME'){
   t.dataset.nktitle=t.getAttribute('title');t.removeAttribute('title');
  }
 }
}
prepare(document.body);
new MutationObserver(ms=>{for(const m of ms){if(m.type==='attributes')prepare(m.target);else for(const n of m.addedNodes)prepare(n)}}).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['title']});
let last=null;
function hide(){
 tip.hidden=true;
 if(last){const ids=(last.getAttribute('aria-describedby')||'').split(' ').filter(x=>x&&x!==tip.id);
 if(ids.length)last.setAttribute('aria-describedby',ids.join(' '));else last.removeAttribute('aria-describedby');last=null;}
}
function show(e){
 hide();
 const t=e.target.closest?.(pick);
 if(!t||t.tagName==='IFRAME'||modal.open||!cb.checked||t.closest('[contenteditable=true]'))return;
 tip.textContent=describe(t);tip.hidden=false;last=t;
 t.setAttribute('aria-describedby',((t.getAttribute('aria-describedby')||'')+' '+tip.id).trim());
 const r=t.getBoundingClientRect(),focus=e.type==='focusin';
 const x=focus?r.left:e.clientX,y=focus?r.bottom:e.clientY;
 tip.style.left=Math.max(4,Math.min(x+10,innerWidth-tip.offsetWidth-6))+'px';
 tip.style.top=Math.max(4,y+tip.offsetHeight+18>innerHeight?(focus?r.top:y)-tip.offsetHeight-10:y+14)+'px';
}
document.addEventListener('mouseover',show);
document.addEventListener('focusin',show);
for(const event of ['mouseout','focusout','scroll','pointerdown'])document.addEventListener(event,hide,true);
window.addEventListener('blur',hide);
try{cb.checked=localStorage.getItem('nk_tips')!=='off'}catch{}
cb.addEventListener('change',()=>{hide();try{localStorage.setItem('nk_tips',cb.checked?'on':'off')}catch{}});
function toggle(){hide();if(modal.open)modal.close();else modal.showModal()}
document.querySelectorAll('[data-nkhelp]').forEach(b=>b.addEventListener('click',toggle));
modal.querySelector('button').addEventListener('click',toggle);
window.addEventListener('message',e=>{
 if(e.source===window.parent&&window.parent!==window&&e.origin===location.protocol+'//'+location.hostname+':8890'&&e.data==='nk-guide-open')toggle();
});
window.addEventListener('keydown',e=>{
 const frame=document.getElementById('mod-frame');
 if(e.key==='F1'&&!modal.open&&frame&&frame.src&&!document.getElementById('ws-view').hidden){
   const dest=new URL(frame.src);
   if(dest.hostname===location.hostname&&/^889[1-6]$/.test(dest.port)){
    e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)frame.contentWindow.postMessage('nk-guide-open',dest.origin);return;
   }
 }
 if(e.key==='F1'||(modal.open&&e.key==='Escape')){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)toggle()}
 else if(modal.open)e.stopImmediatePropagation();else if(e.key==='Escape')hide();
},true);
})();
"""
def render(page,key,details=()):
    version,pages=content()
    is_tv=key in ("m2","subscribe","remote")
    if key=="manual":
        summary='<section class="sheet" id="nk-latest"><h2>최신 사용 안내 · '+html.escape(version)+'</h2><p>아래 개인 편집본과 별도로 갱신됩니다.</p>'
        summary+="".join(section(k,pages) for k in GUIDES if k!="manual")+"</section>"
        page=page.replace('<main id="manual-body"',summary+'<main id="manual-body"',1)
    button='<button type="button" class="nk-assist" data-nkhelp>도우미 F1</button>'
    if key=="m2":
        page=page.replace('<button class="mini-btn"',button+'<button class="mini-btn"',1)
    elif is_tv:
        page=page.replace('</h1>','</h1>'+button,1)
    elif key=="manual":
        page=page.replace('<button type="button" id="btn-edit"',button+'<button type="button" id="btn-edit"',1)
    page=page.replace("""onclick="document.getElementById('help-modal').hidden=false" """.strip(),'data-nkhelp')
    cb='' if 'id="tip-enabled"' in page else '<label><input type="checkbox" id="tip-enabled" checked> 풍선 도움말 사용</label>'
    data=json.dumps(dict(fields=FIELDS,actions=ACTIONS,tips=pages.get(key,{}).get("tips",{})),ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    more='<details><summary>기능별 상세 안내</summary><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in details)+'</ul></details>' if details else ''
    extra=STYLE+'<dialog id="help-modal" aria-label="화면별 도우미"><button type="button">닫기</button><strong>도우미 · F1</strong>'+section(key,pages)+more+cb+'<p>Esc로 닫기 · '+html.escape(version)+'</p></dialog><div id="nk-tip" role="tooltip" hidden></div><div hidden id="nk-guide-data">'+html.escape(data)+'</div><script>'+JS+'</script>'
    before,sep,after=page.rpartition("</body>")
    return before+extra+sep+after if sep else page+extra

ACTIONS.update(dict(l.split("|",1) for l in """TXT 동기화|현재 모듈의 파이썬 소스로 TXT 사본을 갱신합니다.
전 모듈 .TXT 일괄 생성|현재 모듈의 TXT 사본을 만듭니다. 같은 이름의 파일은 교체됩니다.
데이터 백업·정리|로컬 DB와 설정을 백업하고 오래된 임시 파일을 정리합니다.
바탕화면 아이콘|Windows 바탕화면에 허브 바로가기를 만듭니다.
사용설명서|별도 탭에서 안내를 읽거나 편집·인쇄합니다.
허브 목록|실행 중인 모듈을 유지하고 목록으로 돌아갑니다.
허브 목록으로|현재 모듈을 종료하지 않고 허브로 돌아갑니다.
새로고침|현재 화면을 다시 불러옵니다. 입력 중인 내용은 먼저 저장하세요.
화면 편집 켜기|개인 설명서 본문을 수정합니다. 최신 안내는 별도로 유지됩니다.
편집 완료|편집을 마칩니다. 변경 사항은 편집 내용 저장을 눌러 보관하세요.
인쇄 / PDF 저장|인쇄 창에서 프린터 또는 PDF 저장을 선택합니다.
요약 엔진|로컬 요약과 선택형 외부 서비스 설정을 확인합니다.
번역 안내|외국어 검색 결과를 읽는 방법을 확인합니다.
감시 링크 일괄 갱신|감시 목록의 주소를 다시 방문해 최신 내용을 수집합니다.
쿠글 결과 보기|검색 결과와 수집한 문서를 함께 확인합니다.
선택 사이트 검색|선택한 검색 사이트의 결과를 요청합니다.
웹 문서 수집·색인|공개 문서의 본문을 가져와 로컬 검색에 등록합니다.
슬롯|A~E에 저장한 자료에서 찾습니다.
히스토리|최근 검색 기록을 조회합니다.
감시|감시 중인 문서를 조회합니다.
기본 사이트 검색|저장한 기본 사이트에서 검색합니다.
검색 결과 (12건 · P1~)|검색 결과를 12건씩 나눠 봅니다.
기본 사이트 저장|다음 검색에 사용할 사이트를 기억합니다.
선택한 기본 사이트 결과 쿠글에 뿌리기|선택한 사이트의 결과를 뉴 쿠글 안에 표시합니다.
쿠글 통합검색(탭 2) 실행|입력한 검색어로 통합검색을 실행합니다.
현재 목록 한글 번역|현재 결과 목록을 한국어로 번역합니다.
A·B 논리연산|두 슬롯을 고른 뒤 공통점이나 차이를 비교합니다.
종합 요약·설명|선택한 자료를 요약해 설명을 표시합니다.
연산 실행|선택한 문서와 논리 조건으로 비교를 시작합니다.
상세 결과 창|비교 결과의 상세 내용을 봅니다.
큰 창으로 보기|현재 결과를 넓은 창에서 읽습니다.
비우기|선택한 목록이나 입력 내용을 지웁니다.
실행|입력한 질문을 처리하고 답변을 표시합니다.
닫기|현재 열린 안내 또는 창을 닫습니다.
설정 저장|선택한 요약 방식과 모델을 저장합니다.
링크 열기|원문 사이트로 이동합니다. 주소를 먼저 확인하세요.
슬롯 담기|비교에 사용할 자료를 슬롯에 보관합니다.
본문 수집|해당 주소에서 본문을 읽어 색인합니다.
모듈 5 검사|보안 모듈에 주소 점검을 요청합니다.
수집|문서를 가져와 다시 검색할 수 있게 저장합니다.
리모컨 주소복사|현재 TV와 연결할 리모컨 주소를 복사합니다.
유튜브 뉴스|뉴스 채널 목록을 확인합니다.
유튜브 자연|자연 영상 채널을 확인합니다.
시험용 방송|TV 재생 화면이 정상인지 확인합니다.
시험용 방송 보기|시험 화면으로 재생 문제를 구분합니다.
한국방송 불러오기|국내 방송 추천 목록을 불러옵니다.
재생 / 다시 시도|현재 방송의 연결을 다시 시도합니다.
유튜브 공식 플레이어로 보기|유튜브 제공 플레이어에서 현재 채널을 엽니다.
다음 채널|다음 등록 채널로 이동합니다.
연결 점검|현재 방송 주소와 연결 상태를 확인합니다.
편성표|채널 목록을 열어 검색하거나 방송을 선택합니다.
비율|영상이 화면에 맞게 표시되는 방식을 바꿉니다.
자막|하단 뉴스 자막을 켜거나 끕니다.
전체|현재 화면을 전체 크기로 보거나 전체 목록을 표시합니다.
즐겨찾기|즐겨찾기에 등록한 채널을 봅니다.
LIVE|실시간 방송 채널만 표시합니다.
로컬|PC에 저장된 자료를 봅니다.
TV 전원 켜기|TV 시청 화면으로 돌아갑니다.
TV 연결하기|현재 TV에 표시된 PIN으로 연결합니다.
전원|TV 시청 화면을 켜거나 끕니다.
음소거|방송 소리를 끄거나 복구합니다.
즐겨|현재 채널의 즐겨찾기 상태를 바꿉니다.
뒤로|현재 선택을 취소하거나 이전 화면으로 돌아갑니다.
끔|예약 종료를 취소합니다.
전송|입력한 문구를 연결한 TV로 보냅니다.
만|즐겨찾기 채널만 표시합니다.
구독|채널 구독 관리 화면을 엽니다.
채널 구독 추가|입력한 주소를 내 채널 목록에 등록합니다.
M3U 플레이리스트 불러오기|재생목록 주소 또는 원문에서 채널을 추가합니다.
뉴스 티커 저장 및 즉시 반영|뉴스 출처와 속도를 저장한 후 표시합니다.
뉴스 지금 새로고침|설정된 출처에서 최신 자막을 불러옵니다.
연결 상태 점검|구독 채널의 연결 여부를 확인합니다.
실패 채널 재점검|지난 검사에서 연결되지 않은 채널만 확인합니다.
1클릭 불러오기|선택한 추천 팩을 구독 목록에 추가합니다.
수가·중증가산·날짜|급여비용을 계산하거나 법정서식 날짜를 비교합니다.
2026 평가지표 26종|예시 평가지표의 충족 여부를 기록합니다.
반기·분기·교육 일정|의무 일정과 완료 기록을 봅니다.
수급자·직원처우·대직|등록 목록과 대직 후보를 확인합니다.
연동 사슬 검증|사정부터 급여 시작까지 날짜 순서와 서류를 점검합니다.
표본 계산|직원 수와 직전 평가를 기준으로 표본 수를 확인합니다.
등록|입력한 수급자 정보를 현재 PC에 저장합니다.
직원 등록|입력한 직원 정보를 현재 PC에 저장합니다.
긴급 대직 매칭|가능한 대체 근무자를 찾습니다. 실제 일정을 대조하세요.
완료체크|이 일정의 완료 여부를 변경합니다.
구글 Lyria(선택)|외부 음악 서비스의 모델과 예산을 확인합니다.
한국 가요 작사·작곡|가사 및 음악 생성 화면을 엽니다.
오프라인 음악 플레이어|내 PC에 있는 음악을 선택해 재생합니다.
온라인 음악 플레이어|온라인 재생목록을 관리합니다.
차와 음악 (유튜브 · 라디오)|라디오 또는 유튜브 재생 화면을 엽니다.
장르 맞춤 작사|입력한 주제와 장르로 가사 초안을 만듭니다.
0원 무료 작곡|로컬 엔진으로 음악을 만듭니다.
WAV|생성한 오디오 파일을 저장합니다.
MIDI|생성한 곡의 연주 데이터를 저장합니다.
재생|선택한 곡을 재생합니다.
정지|현재 재생을 멈춥니다.
반복 OFF|현재 곡의 반복 재생을 켭니다.
내가 작곡한 곡 불러오기|이 PC에서 만든 곡 목록을 표시합니다.
목록 비우기|현재 재생목록을 지웁니다.
폴더 스캔·저장|지정한 경로에서 음악을 찾아 목록으로 저장합니다.
이전곡|이전 곡을 재생합니다.
다음곡|다음 곡을 재생합니다.
셔플 OFF|재생 순서를 무작위로 바꿉니다.
전체반복|전체 재생목록의 반복 방식을 바꿉니다.
플레이리스트 추가|입력한 곡을 온라인 재생목록에 추가합니다.
이전|직전 항목으로 이동합니다.
다음|다음 항목으로 이동합니다.
해제|설정한 타이머를 해제합니다.
라디오 켜기|선택한 라디오 방송을 재생합니다.
끄기|라디오 재생을 종료합니다.
추가|입력한 방송 주소를 등록합니다.
재생/검색|입력한 주소로 재생하거나 검색어로 찾습니다.
현재 장르 추천|선택한 장르에 맞는 검색어를 제안합니다.
유튜브 다시 열기|유튜브 재생 창을 다시 엽니다.
키/예산 저장|키와 하루 사용 한도를 저장합니다. 사용료를 확인하세요.
듣기|생성된 결과를 재생합니다.
모듈 무결성 점검|저장한 기준과 현재 프로그램 파일을 비교합니다.
검사|입력한 주소의 위험 신호를 점검합니다.""".splitlines()))

'''[1:-1]

# ===== test_help.py =====
FILES['test_help.py'] = r'''
import base64
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as u
import new_koogle_help as guide
import new_koogle_hub as hub
import new_koogle_m1_portal as portal
import new_koogle_m3_care as care
import new_koogle_m4_music as music
import new_koogle_m5_security as security
import new_koogle_m6_updater as updater
from tv_m2.web.tv_page import render_tv_html
from tv_m2.web.remote_page import render_remote_html
from tv_m2.web.subscribe_page import render_subscribe_html

def pages():
    return dict(hub=hub.HTML_HUB,manual=hub.MANUAL_HTML,m1=portal.HTML_M1,m2=render_tv_html("http://127.0.0.1:8892/remote","0000"),
        remote=render_remote_html(),subscribe=render_subscribe_html(),m3=care.HTML_M3,m4=music.HTML_M4,m5=security.HTML_M5,m6=updater.HTML_M6)

class Controls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields=[]
        self.buttons=0
        self.triggers=0
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="button":
            self.buttons+=1
            if "data-nkhelp" in d:self.triggers+=1
        if tag in ("input","textarea","select") and d.get("type")!="hidden":
            self.fields.append(d.get("id",""))

class HelpTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher=patch.object(u,"ROOT",Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.key=Ed25519PrivateKey.generate()
        (u.ROOT/"publisher.pub").write_bytes(base64.b64encode(self.key.public_key().public_bytes_raw()))
    def env(self,revision=1):
        data={"schema":"newkoogle/help-1","reviewed":True,"revision":revision,
            "pages":{k:{"lines":["시험 문구 <script>"],"tips":{"c-date":"제공일 확인"}} for k in guide.GUIDES}}
        return {"data":data,"signature":base64.b64encode(self.key.sign(u.canonical(data))).decode()}
    def test_pages(self):
        self.assertEqual(set(pages()),set(guide.GUIDES))
        for key,src in pages().items():
            with self.subTest(key=key):
                out=guide.render(src,key)
                parsed=Controls()
                parsed.feed(out)
                self.assertEqual(parsed.triggers,1)
                self.assertEqual(out.count('id="help-modal"'),1)
                self.assertEqual(out.count('id="tip-enabled"'),1)
                self.assertFalse(set(parsed.fields)-set(guide.FIELDS),str(parsed.fields))
                self.assertIn("e.key==='F1'",out)
    def test_manual(self):
        out=guide.render(hub.MANUAL_HTML,"manual")
        self.assertLess(out.index('id="nk-latest"'),out.index('id="manual-body"'))
        self.assertIn('nk_manual_html_v1',out)
        self.assertIn('window.print()',out)
    def test_signed(self):
        guide.install(self.env())
        for key,src in pages().items():
            out=guide.render(src,key)
            self.assertIn("시험 문구 &lt;script&gt;",out)
            self.assertNotIn("시험 문구 <script>",out)
    def test_tampering(self):
        guide.install(self.env())
        x=self.env(2)
        x["data"]["pages"]["m6"]["lines"]=["altered"]
        with self.assertRaises(Exception):guide.install(x)
        self.assertEqual(guide.read()["revision"],1)
    def test_replay(self):
        guide.install(self.env())
        guide.install(self.env(2))
        with self.assertRaises(ValueError):guide.install(self.env())
        self.assertTrue((u.ROOT/"help.previous.json").exists())
    def test_partial_rejected(self):
        d=self.env()["data"]
        del d["pages"]["remote"]
        with self.assertRaises(ValueError):guide.validate(d)
    def test_offline(self):
        guide.install(self.env())
        with patch.object(u,"download",side_effect=OSError()):
            self.assertIn("실패",guide.check())
        self.assertEqual(guide.read()["revision"],1)
    def test_rollback(self):
        guide.install(self.env())
        with patch.object(guide,"read",side_effect=[self.env()["data"],ValueError()]):
            with self.assertRaises(ValueError):guide.install(self.env(2))
        self.assertEqual(guide.read()["revision"],1)

'''[1:-1]

# ===== updates/help.json =====
FILES['updates/help.json'] = r'''
{"status":"pending"}

'''[1:-1]

# ===== new_koogle_updates.py =====
FILES['new_koogle_updates.py'] = r'''
"""Shared, data-only, signed update channel for NEW KOOGLE."""
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import new_koogle_core as core
from new_koogle_rates import LAW, today, canonical, require, download

ROOT = core.BASE_DIR / ".nk_updates"
FEED = "https://raw.githubusercontent.com/viagnobar-commits/newkoogle/main/updates/catalog.json"
SOURCES = {
    "hub":("중앙 허브 · Python","https://www.python.org/downloads/"),
    "m1":("1 검색 · Google Search","https://developers.google.com/search/updates"),
    "m2":("2 TV · Streamlink","https://pypi.org/pypi/streamlink/json"),
    "ffmpeg":("2 TV · FFmpeg","https://ffmpeg.org/download.html"),
    "m3":("3 요양 · 장기요양 고시",LAW),
    "m4":("4 음악 · Gemini API","https://aistudio.google.com/docs/changelog"),
    "m5":("5 보안 · Python 보안 공지","https://api.github.com/repos/psf/advisory-database/commits?per_page=1"),
    "m6":("6 업데이트 · GitHub Releases","https://docs.github.com/en/rest/releases/releases"),
    "release":("뉴 쿠글 배포 목록","https://api.github.com/repos/viagnobar-commits/newkoogle/releases"),
}
DEFAULTS={"hub":3,"m1":5,"m2":[],"m4":[],"m5":[],"m6":7}
LOCK=threading.Lock()

def validate(data):
    require(set(data)-{"release"}=={"schema","revision","settings","reviewed","note"} and data["schema"]=="newkoogle/data-1" and data["reviewed"] is True,"검토된 설정만 허용")
    require(type(data["revision"]) is int and data["revision"]>0,"버전 오류")
    require(isinstance(data["note"],str) and 0<len(data["note"])<=300,"변경 설명 필요")
    if "release" in data:
        rel=data["release"]
        require(set(rel)=={"version","commit","sha256"} and re.fullmatch(r"[0-9]{1,3}(?:[.][0-9]{1,3}){1,2}",rel["version"]) and re.fullmatch("[0-9a-f]{40}",rel["commit"]) and re.fullmatch("[0-9a-f]{64}",rel["sha256"]),"배포 정보 오류")
    cfg=data["settings"]
    require(isinstance(cfg,dict) and set(cfg)==set(DEFAULTS),"설정 항목 오류")
    for k,lo,hi in (("hub",2,15),("m1",2,10),("m6",1,7)):
        require(type(cfg[k]) is int and lo<=cfg[k]<=hi,"범위 오류 "+k)
    for k,n in (("m2",100),("m4",100),("m5",5000)):
        require(isinstance(cfg[k],list) and len(cfg[k])<=n,"목록 오류")
    for item in cfg["m2"]:
        require(set(item)=={"name","url"} and re.fullmatch(r"[가-힣A-Za-z0-9 ._()-]{1,60}",item["name"]) and re.fullmatch(r"https://www\.youtube\.com/@[A-Za-z0-9_.-]{1,64}/live",item["url"]),"채널 주소 오류")
    for v in cfg["m4"]:
        require(re.fullmatch(r"lyria-[a-zA-Z0-9.-]{1,64}",v),"모델 오류")
    for v in cfg["m5"]:
        require(len(v)<=253 and re.fullmatch(r"(?:[a-z0-9-]{1,63}\.)+[a-z]{2,63}",v),"도메인 오류")
    return data

def verified(env):
    from new_koogle_m5_security import verify_rate_signature
    key=(ROOT/"publisher.pub").read_text(encoding="ascii").strip()
    verify_rate_signature(key,canonical(env["data"]),env["signature"])
    return validate(env["data"])

def active():
    f=ROOT/"active.json"
    return verified(json.loads(f.read_bytes())) if f.exists() else None

def setting(module):
    try:
        data=active()
        if data:
            return data["settings"][module]
    except Exception:
        # Never enable paid generation when the local restriction list is corrupt.
        if module=="m4":
            return ["*"]
    return DEFAULTS[module]

def apply(env):
    if env=={"status":"pending"}:
        require(not (ROOT/"active.json").exists(),"발행 자료 누락")
        return "서명 설정 발행 대기 · 기본 설정 유지"
    data=verified(env)
    old=active()
    if old==data:
        return "최신 설정 유지"
    require(not old or data["revision"]>old["revision"],"구버전 또는 재사용 버전 거부")
    path=ROOT/"active.json"
    prior=path.read_bytes() if old else None
    if prior:
        core.atomic_write_bytes(ROOT/("backup-%d.json"%old["revision"]),prior)
    else:
        core.atomic_write_json(ROOT/"defaults.json",DEFAULTS)
    try:
        core.atomic_write_bytes(path,canonical(env))
        require(active()==data,"저장 검증 실패")
    except Exception:
        if prior:
            core.atomic_write_bytes(path,prior)
        else:
            path.unlink(missing_ok=True)
        raise
    return "서명 검증·적용 완료"

def stage_release():
    data=active() or {}
    rel=data.get("release")
    if not rel:
        return "새 프로그램 발행 대기"
    name="NEW_KOOGLE_v"+rel["version"]+"_All_Source.py"
    path=ROOT/"staged"/(name+".txt")
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=rel["sha256"]:
        url=FEED.split("/main/")[0]+"/"+rel["commit"]+"/"+name
        b=download(url)
        require(hashlib.sha256(b).hexdigest()==rel["sha256"],"배포본 불일치")
        compile(b,name,"exec")
        core.atomic_write_bytes(path,b)
    return "검증된 통합본 준비 · "+path.name+" · 로컬 승인 필요"

def inspect_source(key,old):
    label,url=SOURCES[key]
    item=dict(old,label=label,url=url,checked=today().isoformat())
    try:
        raw=download(url)
        if key=="m2":
            token=json.loads(raw)["info"]["version"]
        elif key=="m5":
            token=json.loads(raw)[0]["sha"]
            require(re.fullmatch("[0-9a-f]{40}",token),"공지 데이터 오류")
        elif key=="release":
            releases=json.loads(raw)
            require(isinstance(releases,list),"배포 목록 오류")
            token=next((r["tag_name"] for r in releases if not r.get("draft")),"등록된 릴리스 없음")
        else:
            html=raw.decode("utf-8")
            require(len(html)>500 and ("<html" in html.lower() or (key=="m4" and "gemini" in html.lower() and "#" in html)),"문서 인식 오류")
            html=re.sub(r"(?is)<(script|style)\b.*?</\1>"," ",html)
            plain=" ".join(re.sub("<[^>]*>"," ",html).split())
            require(len(plain)>120,"본문 없음")
            if key=="m3":
                token=re.search(r"보건복지부고시\s*제\s*\d{4}\s*-\s*\d+호",plain).group()
            else:
                token=hashlib.sha256(plain.encode()).hexdigest()
        prev=old.get("token")
        changed=bool(prev and prev!=token)
        item.update(token=token,success=item["checked"],result="변경 감지" if changed else ("변동 없음" if prev else "최초 확인"))
        if changed:
            item["changed"]=item["checked"]
    except Exception as exc:
        item["result"]="연결·본문 확인 실패 ("+type(exc).__name__+")"
    return item

def status():
    st=core.read_json_safe(ROOT/"state.json",{})
    try:
        d=active() or {}
        st.update(revision=d.get("revision",0),note=d.get("note",""))
    except Exception:
        st["message"]="현재 설정 서명 확인 실패 · 검토 필요"
    st["busy"]=LOCK.locked()
    return st

def refresh(force=False):
    if not LOCK.acquire(False):
        return
    try:
        path=ROOT/"state.json"
        state=core.read_json_safe(path,{})
        day=today()
        stamp=day.isoformat()
        if force or state.get("day")!=stamp:
            try:
                env=json.loads(download(FEED))
                state["message"]=apply(env)
                state["success"]=stamp
                try:
                    state["stage"]=stage_release()
                except Exception as exc:
                    state["stage"]="통합본 준비 실패 · "+type(exc).__name__
            except FileNotFoundError:
                state["message"]="발행 공개 키 등록 필요 · 기존 설정 유지"
            except Exception as exc:
                state["message"]="갱신 실패 · 기존 설정 유지 ("+type(exc).__name__+")"
            import new_koogle_help as guide
            state["help"]=guide.check()
            state["day"]=stamp
            state["history"]=([stamp+" "+state["message"]+" · "+state["help"]]+state.get("history",[]))[:30]
            core.atomic_write_json(path,state)
        old=state.get("sources",{})
        due=[]
        interval=setting("m6")
        for k in SOURCES:
            last=old.get(k,{})
            wait_days=1 if k=="release" or "실패" in last.get("result","") else interval
            if force or day.toordinal()-int(last.get("ordinal",0))>=wait_days:
                due.append(k)
        if due:
            with ThreadPoolExecutor(max_workers=3) as ex:
                tasks={k:ex.submit(inspect_source,k,old.get(k,{})) for k in due}
                for k,f in tasks.items():
                    row=f.result()
                    row["ordinal"]=day.toordinal()
                    old[k]=row
                    state["sources"]=old
                    core.atomic_write_json(path,state)
    finally:
        LOCK.release()

def scheduler():
    while True:
        try:
            refresh()
        except Exception as exc:
            print("Catalog check:",type(exc).__name__)
        time.sleep(1800)

'''[1:-1]

# ===== test_updates.py =====
FILES['test_updates.py'] = r'''
import base64,copy,datetime,hashlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as u
from export_update import export

class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        f=patch.object(u,"ROOT",Path(tmp.name))
        f.start()
        self.addCleanup(f.stop)
        self.key=Ed25519PrivateKey.generate()
        (u.ROOT/"publisher.pub").write_bytes(base64.b64encode(self.key.public_key().public_bytes_raw()))
        self.data={"revision":1,"schema":"newkoogle/data-1","reviewed":True,"note":"TEST",
                   "settings":dict(u.DEFAULTS,m1=6,m2=[{"name":"TEST","url":"https://www.youtube.com/@example/live"}],
                                   m4=["lyria-3.5"],m5=["test.invalid"])}
    def bundle(self):
        return {"data":copy.deepcopy(self.data),"signature":base64.b64encode(self.key.sign(u.canonical(self.data))).decode()}
    def test_signed(self):
        u.apply(self.bundle())
        self.assertEqual(u.setting("m1"),6)
        self.assertEqual(u.setting("m2")[0]["name"],"TEST")
        self.assertEqual(u.setting("m4"),["lyria-3.5"])
        from new_koogle_m5_security import check_url_safety
        self.assertFalse(check_url_safety("https://a.test.invalid")["safe"])
    def test_key_absent(self):
        (u.ROOT/"publisher.pub").unlink()
        with self.assertRaises(FileNotFoundError):u.apply(self.bundle())
    def test_bad_signature(self):
        x=self.bundle()
        x["data"]["revision"]=2
        with self.assertRaises(Exception):u.apply(x)
        self.assertIsNone(u.active())
    def test_replay(self):
        u.apply(self.bundle())
        self.data["revision"]=2
        u.apply(self.bundle())
        self.data["revision"]=1
        with self.assertRaises(ValueError):u.apply(self.bundle())
        self.assertTrue((u.ROOT/"backup-1.json").is_file())
    def test_bad_settings(self):
        for k,v in (("m1",0),("m6",55),("m2",[{"name":"example","url":"http://localhost/"}]),("m5",["*"]),("m4",["x"])):
            self.data["settings"]=dict(u.DEFAULTS,**{k:v})
            with self.assertRaises(ValueError):u.apply(self.bundle())
    def test_rollback(self):
        u.apply(self.bundle())
        self.data["revision"]=2
        with patch.object(u,"active",side_effect=[{"revision":1},ValueError()]):
            with self.assertRaises(ValueError):u.apply(self.bundle())
        self.assertEqual(u.active()["revision"],1)
    def test_release(self):
        b=b"print('test')"
        self.data["release"]=dict(version="40.0",commit="a"*40,sha256=hashlib.sha256(b).hexdigest())
        u.apply(self.bundle())
        with patch.object(u,"download",return_value=b"bad"):
            with self.assertRaises(ValueError):u.stage_release()
        with patch.object(u,"download",return_value=b):
            u.stage_release()
        with self.assertRaises(ValueError):export("40.1",u.ROOT)
        self.assertEqual(export("40.0",u.ROOT).read_bytes(),b)
        with self.assertRaises(FileExistsError):export("40.0",u.ROOT)
    def test_offline(self):
        u.apply(self.bundle())
        with patch.object(u,"download",side_effect=OSError()):
            u.refresh()
        self.assertEqual(u.setting("m1"),6)
        self.assertTrue(all("실패" in item["result"] for item in u.status()["sources"].values()))
    def test_document_change(self):
        with patch.object(u,"download",side_effect=[b'{"info":{"version":"1"}}',b'{"info":{"version":"2"}}',OSError()]):
            x=u.inspect_source("m2",{})
            y=u.inspect_source("m2",x)
            self.assertEqual(y["result"],"변경 감지")
            self.assertEqual(u.inspect_source("m2",y)["token"],"2")
    def test_schedule(self):
        with patch.object(u,"today",return_value=datetime.date(2028,1,1)) as t,patch.object(u,"download",return_value=b'{"status":"pending"}'),patch.object(u,"inspect_source",return_value={"result":"최초 확인"}) as lookup:
            u.refresh()
            u.refresh()
            self.assertEqual(lookup.call_count,len(u.SOURCES))
            t.return_value+=datetime.timedelta(days=1)
            u.refresh()
            self.assertEqual(lookup.call_count,len(u.SOURCES)+1)

'''[1:-1]

# ===== sign_updates.py =====
FILES['sign_updates.py'] = r'''
"""Run only on the maintainer's offline signing machine."""
from pathlib import Path
from getpass import getpass
import argparse,base64,json
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as updates
import new_koogle_help as guide

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("key",type=Path)
    parser.add_argument("reviewed",type=Path)
    parser.add_argument("--help-data",action="store_true")
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    if args.key.resolve().is_relative_to(root):
        parser.error("저장소 밖의 키를 지정하세요.")
    data=(guide.validate if args.help_data else updates.validate)(json.loads(args.reviewed.read_bytes()))
    key=ser.load_pem_private_key(args.key.read_bytes(),getpass("키 암호: ").encode())
    if not isinstance(key,Ed25519PrivateKey):
        parser.error("Ed25519 키 필요")
    dest=root/"updates"/("help.json" if args.help_data else "catalog.json")
    prev=json.loads(dest.read_bytes())
    if prev!={"status":"pending"} and data["revision"]<=prev["data"]["revision"]:
        parser.error("revision을 올리세요.")
    out={"data":data,"signature":base64.b64encode(key.sign(updates.canonical(data))).decode()}
    updates.core.atomic_write_json(dest,out)
    print("공개 키",base64.b64encode(key.public_key().public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)).decode())
if __name__=="__main__":
    main()

'''[1:-1]

# ===== export_update.py =====
FILES['export_update.py'] = r'''
"""Export an approved, verified Python bundle without executing it."""
import argparse
import hashlib
from pathlib import Path
import new_koogle_updates as updates
from new_koogle_updates import active, require

def export(version,directory):
    rel=active()["release"]
    require(version==rel["version"],"승인 버전과 불일치")
    name="NEW_KOOGLE_v"+version+"_All_Source.py"
    raw=(updates.ROOT/"staged"/(name+".txt")).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==rel["sha256"],"파일 손상")
    compile(raw,name,"exec")
    dest=Path(directory)/name
    with dest.open("xb") as f:
        f.write(raw)
    return dest

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--approve",required=True)
    ap.add_argument("--directory",required=True)
    args=ap.parse_args()
    print(export(args.approve,args.directory))

'''[1:-1]

# ===== updates/catalog.json =====
FILES['updates/catalog.json'] = r'''
{"status":"pending"}

'''[1:-1]

# ===== new_koogle_rates.py =====
FILES['new_koogle_rates.py'] = r'''
"""Signed fee data only. No executable updates or client uploads."""
import datetime as dt
import hashlib
import json
import re
import sqlite3
import threading
import urllib.request
from urllib.parse import quote, urlsplit
import new_koogle_core as core
from new_koogle_m5_security import verify_rate_signature

ROOT = core.BASE_DIR / ".nk_rates"
FEED = "https://raw.githubusercontent.com/viagnobar-commits/newkoogle/main/rates/catalog.json"
TITLE = "장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시"
LAW = "https://www.law.go.kr/LSW/admRulLsInfoP.do?admRulNm=" + quote(TITLE)
KST = dt.timezone(dt.timedelta(hours=9))
LOCK = threading.Lock()
GRADES = [f"{i}등급" for i in range(1,6)] + ["인지지원등급"]
BATH = ["방문목욕(차량내)", "방문목욕(가정내)", "방문목욕(차량미이용)"]
GROUPS = ["일반", "감경40%", "감경60%", "기초수급"]
def today():
    return dt.datetime.now(KST).date()

def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False).encode()

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def validate(data):
    require(data["schema"] == 1 and type(data["revision"]) is int and data["revision"] > 0, "버전 오류")
    rows = data["tables"]
    require(isinstance(rows,list) and 0 < len(rows) <= 500, "수가표 누락")
    seen = set()
    for row in rows:
        day = dt.date.fromisoformat(row["start"])
        require(day.isoformat()==row["start"] and day.year>=2026 and day not in seen, "시행일 오류")
        seen.add(day)
        u = urlsplit(row["source"])
        require(u.scheme=="https" and u.hostname in ("www.law.go.kr","law.go.kr","www.mohw.go.kr","www.nhis.or.kr","www.longtermcare.or.kr") and not u.username and len(u.path)>1,"공식 출처 확인 필요")
        require(row["reviewed"] is True and isinstance(row["notice"],str) and row["notice"].strip(), "검토·고시 번호 누락")
        for key,names,low,high in [
            ("limits",GRADES,1,100000000),("care",list(map(str,range(30,241,30))),1,10000000),
            ("bath",BATH,1,10000000),("copay_bp",GROUPS,0,10000),
            ("extra",["60","120","180","bath_worker"],0,1000000)]:
            vals=row[key]
            require(isinstance(vals,dict) and set(vals)==set(names) and all(type(v) is int and low<=v<=high for v in vals.values()),key+" 항목 또는 금액 오류")
        require(type(row["insurance_bp100"]) is int and 0<row["insurance_bp100"]<=1000000, "보험료율 오류")
        if "staff_pay" in row:
            pay=row["staff_pay"]
            require(isinstance(pay,dict) and set(pay)=={"1","3","5","7","senior","rural"} and all(type(v) is int and 0<=v<=10000000 for v in pay.values()),"수당 오류")
        require(isinstance(row.get("references",{}),dict),"참고자료 오류")
        for name,link in row.get("references",{}).items():
            ref=urlsplit(link)
            require(name in ("수당","평가지표","법정서식") and ref.scheme=="https" and ref.hostname in ("www.law.go.kr","law.go.kr","www.mohw.go.kr","www.nhis.or.kr","www.longtermcare.or.kr"),"자료 출처 오류")
    return data

def verify(env):
    pin=ROOT/"publisher.pub"
    key=env["key"]
    if pin.exists():
        require(pin.read_text().strip()==key,"발행 키 변경 차단")
    verify_rate_signature(key,canonical(env["data"]),env["signature"])
    return validate(env["data"])

def current():
    p=ROOT/"active.json"
    if not p.exists():
        require(not (ROOT/"publisher.pub").exists(),"수가 파일 누락")
        return None
    require((ROOT/"publisher.pub").is_file(),"발행 키 누락")
    return verify(json.loads(p.read_bytes()))

def select(year=None, service_date=None):
    now=today()
    if service_date:
        day=dt.date.fromisoformat(service_date)
        require(not year or str(day.year)==str(year),"연도와 제공일 불일치")
    else:
        y=int(year or now.year)
        day=now if y==now.year else dt.date(y,1,1)
    require(day<=now,"미래 제공일은 시행 전이라 계산할 수 없습니다.")
    data=current()
    rows=[r for r in (data or {}).get("tables",[]) if r["start"][:4]==str(day.year)]
    require(service_date or not year or len(rows)<2,"연중 변경이 있어 서비스 제공일이 필요합니다.")
    usable=[r for r in rows if r["start"]<=day.isoformat()]
    if usable:
        return day,max(usable,key=lambda r:r["start"])
    require(day.year==2026 and not rows, f"{day.year}년 해당 제공일의 검증 수가표가 없습니다. 계산을 중단합니다.")
    return day,None

def install(env):
    if env=={"status":"pending"}:
        require(not (ROOT/"publisher.pub").exists(),"배포 목록이 비었습니다")
        return "신규 서명 수가표 발행 대기"
    data=verify(env)
    prev=current()
    active=ROOT/"active.json"
    if prev:
        if data==prev:
            return "최신 서명본 유지"
        require(data["revision"]>prev["revision"],"이전 버전 또는 동일 번호 변경 차단")
        require(all(r in data["tables"] for r in prev["tables"]),"기존 시행 이력 변경 차단")
    old=active.read_bytes() if prev else None
    backup=core.backup_all_data("rates")
    require(backup["ok"] and all(p.name in backup["files"] for p in core.BASE_DIR.glob("*.sqlite3")), "DB 백업 실패")
    if old:
        core.atomic_write_bytes(ROOT/("backup-%d.json"%prev["revision"]),old)
    pin=ROOT/"publisher.pub"
    try:
        if not prev:
            core.atomic_write_bytes(pin,env["key"].encode())
        core.atomic_write_bytes(active,canonical(env))
        require(current()==data,"저장 후 검증 실패")
    except Exception:
        if old:
            core.atomic_write_bytes(active,old)
        else:
            active.unlink(missing_ok=True)
            pin.unlink(missing_ok=True)
        raise
    return "서명 확인 및 저장 완료 · 제공일별 시행"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def download(url):
    with urllib.request.build_opener(NoRedirect()).open(url,timeout=8) as resp:
        block=resp.read(2000001)
        require(len(block)<=2000000,"크기 초과")
        return block

def status():
    st=core.read_json_safe(ROOT/"status.json",{})
    try:
        data=current() or {}
        st.update(revision=data.get("revision",0),tables=[{k:r.get(k) for k in ("start","notice","source","references")} for r in data.get("tables",[])])
    except Exception:
        st["message"]="서명본 손상 또는 검증 환경 오류 · 계산 중단"
    return st

def refresh(force=False):
    if not LOCK.acquire(False):
        return status()
    try:
        p=ROOT/"status.json"
        st=core.read_json_safe(p,{})
        d=today().isoformat()
        if force or st.get("checked")!=d:
            try:
                incoming=json.loads(download(FEED))
                if incoming!={"status":"pending"} and not (ROOT/"publisher.pub").exists():
                    # Bootstrap via the separate maintainer-published public key.
                    trusted=download(FEED.rsplit("/",1)[0]+"/publisher.pub").decode("ascii").strip()
                    require(incoming["key"]==trusted,"등록 발행 키 불일치")
                st["message"]=install(incoming)
                st["success"]=d
            except Exception as e:
                st["message"]="업데이트 실패 · 기존 자료 유지 · "+("cryptography 설치 필요" if isinstance(e, ImportError) else type(e).__name__)
            st["checked"]=d
            core.atomic_write_json(p,st)
        if force or st.get("weekly","") <= (today()-dt.timedelta(days=7)).isoformat():
            try:
                page=download(LAW).decode("utf-8")
                markers=re.findall(r'보건복지부고시\s*제\s*\d{4}\s*-\s*\d+호',page)
                require(markers and TITLE in page,"고시 식별 불가")
                st["law"]=markers[0]
                if st.get("previous")!=markers[0]:
                    st["notice"]="공식 고시 확인 필요 · "+markers[0]
                st["previous"]=markers[0]
            except Exception:
                st["law"]="공식 고시 조회 실패 · 직접 확인 필요"
            st["weekly"]=d
        if st.get("monthly","")!=d[:7]:
            try:
                current()
                for db in core.BASE_DIR.glob("*.sqlite3"):
                    con=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=3)
                    try:
                        require(con.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"DB 손상")
                    finally:
                        con.close()
                from new_koogle_m5_security import verify_modules_integrity
                res=verify_modules_integrity()
                st["audit"]="파일 변경·누락 점검 필요" if res["mismatches"] else "DB·수가 검사 완료 / "+res["status"]
            except Exception:
                st["audit"]="무결성 재점검 필요"
            st["monthly"]=d[:7]
        core.atomic_write_json(p,st)
        return status()
    finally:
        LOCK.release()

def scheduler():
    import time
    while True:
        try:
            refresh()
        except Exception as e:
            print("Rate check:",type(e).__name__)
        time.sleep(1800)

'''[1:-1]

# ===== sign_rates.py =====
FILES['sign_rates.py'] = r'''
"""Offline publisher. Keep encrypted private key outside the checkout."""
import argparse
import base64
from getpass import getpass
import json
import os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization as ser
import new_koogle_rates as rates

def sign(data, private):
    rates.validate(data)
    public=private.public_key().public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)
    return {"key":base64.b64encode(public).decode(),"data":data,
            "signature":base64.b64encode(private.sign(rates.canonical(data))).decode()}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("key",type=Path)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--init",action="store_true")
    group.add_argument("--reviewed",type=Path)
    args=ap.parse_args()
    root=Path(__file__).resolve().parent
    if args.key.resolve().is_relative_to(root):
        ap.error("발행 키는 저장소 밖에 보관하세요.")
    password=getpass("발행 키 암호: ").encode()
    if args.init:
        if not password or password!=getpass("암호 확인: ").encode():
            ap.error("암호를 확인하세요.")
        private=Ed25519PrivateKey.generate()
        pem=private.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(password))
        with os.fdopen(os.open(args.key,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f:
            f.write(pem)
        print(base64.b64encode(private.public_key().public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)).decode())
        return
    private=ser.load_pem_private_key(args.key.read_bytes(),password)
    if not isinstance(private,Ed25519PrivateKey):
        ap.error("Ed25519 키가 필요합니다.")
    data=json.loads(args.reviewed.read_bytes())
    dest=root/"rates"/"catalog.json"
    old=json.loads(dest.read_bytes())
    env=sign(data,private)
    if old!={"status":"pending"}:
        rates.require(old["key"]==env["key"],"기존 키와 다릅니다")
        prev=rates.verify(old)
        rates.require(data["revision"]>prev["revision"] and all(r in data["tables"] for r in prev["tables"]),"버전·이력 오류")
    rates.core.atomic_write_json(dest,env)

if __name__=="__main__":
    main()

'''[1:-1]

# ===== test_rates.py =====
FILES['test_rates.py'] = r'''
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_rates as r
import new_koogle_m3_care as m
from sign_rates import sign

def sample(day="2028-01-01",unit=12345):
    return dict(start=day,source=r.LAW,notice="TEST ONLY",reviewed=True,
        limits=dict.fromkeys(r.GRADES,1000000),care=dict.fromkeys(map(str,range(30,241,30)),unit),
        bath=dict.fromkeys(r.BATH,40000),extra=dict.fromkeys(["60","120","180","bath_worker"],1000),
        copay_bp=dict(zip(r.GROUPS,[1500,900,600,0])),insurance_bp100=1234)

class RateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.day=dt.date(2028,1,1)
        for obj,attr,val in [(r,"ROOT",root/"fees"),(r.core,"BASE_DIR",root),(r.core,"BACKUP_DIR",root/"backup"),(r,"today",lambda:self.day)]:
            p=patch.object(obj,attr,val)
            p.start()
            self.addCleanup(p.stop)
        self.key=Ed25519PrivateKey.generate()
        self.env=sign(dict(schema=1,revision=1,tables=[sample()]),self.key)
        self.next=sign(dict(schema=1,revision=2,tables=[sample(),sample("2028-06-01",20000)]),self.key)
    def calc(self,**kw):
        return m.calculate_care_fee("1등급","방문요양",180,2,"일반(15%)",**kw)
    def test_missing(self):
        self.assertFalse(self.calc(year="2028")["ok"])
        self.assertFalse(self.calc(year="2027")["ok"])
        self.assertEqual(self.calc(year="2026")["unit_fee"],57020)
    def test_nl(self):
        with patch.object(m,"get_care_state",return_value={}):
            self.assertIn("중단",m.run_nl_care("2028년 1등급 수가 계산")["reply"])
            r.install(self.env)
            self.assertIn("TEST ONLY",m.run_nl_care("2028년 1월 1일 1등급 계산")["reply"])
    def test_dates(self):
        self.day=dt.date(2027,12,31)
        r.install(self.next)
        self.assertFalse(self.calc(service_date="2028-01-01")["ok"])
        self.day=dt.date(2028,6,1)
        self.assertEqual(self.calc()["unit_fee"],20000)
        self.assertEqual(self.calc(service_date="2028-05-31")["unit_fee"],12345)
        self.assertFalse(self.calc(year=2028)["ok"])
        self.assertFalse(self.calc(service_date="2028-06-01",year=2026)["ok"])
    def test_amounts(self):
        r.install(self.env)
        result=self.calc(severe_add=True)
        self.assertEqual(result["total_fee"],26690)
        self.assertEqual(result["nhis_pay"]+result["copay"],26690)
        self.assertEqual(m.calculate_care_fee("1등급",r.BATH[0],60,1,"기초수급(0%)",severe_add=True)["total_fee"],42000)
    def test_tamper(self):
        self.env["data"]["tables"][0]["limits"]["1등급"]=1
        with self.assertRaises(Exception):r.install(self.env)
        self.assertIsNone(r.current())
    def test_keys(self):
        r.install(self.env)
        with self.assertRaises(ValueError):r.install(sign(self.next["data"],Ed25519PrivateKey.generate()))
    def test_replay(self):
        r.install(self.env)
        r.install(self.next)
        self.assertTrue((r.ROOT/"backup-1.json").exists())
        with self.assertRaises(ValueError):r.install(self.env)
    def test_invalid(self):
        for key,value in [("care",{}),("source","https://example.org/"),("reviewed",False),("start","2028-02-31")]:
            with self.assertRaises(ValueError):sign(dict(schema=1,revision=1,tables=[dict(sample(),**{key:value})]),self.key)
    def test_rollback(self):
        r.install(self.env)
        with patch.object(r,"current",side_effect=[self.env["data"],ValueError()]):
            with self.assertRaises(ValueError):r.install(self.next)
        self.assertEqual(r.current()["revision"],1)
    def test_offline(self):
        r.install(self.env)
        with patch.object(r,"download",side_effect=OSError()),patch("new_koogle_m5_security.verify_modules_integrity",return_value={"mismatches":[],"status":"verified"}):
            self.assertIn("실패",r.refresh()["message"])
            self.assertEqual(self.calc()["unit_fee"],12345)
    def test_periodic(self):
        def fake(url):
            if url.endswith("publisher.pub"):return self.env["key"].encode()
            if url==r.FEED:return r.canonical(self.env)
            return (r.TITLE+" 보건복지부고시 제2028-1호").encode()
        with patch.object(r,"download",side_effect=fake) as dl,patch("new_koogle_m5_security.verify_modules_integrity",return_value={"mismatches":[],"status":"verified"}) as audit:
            self.assertEqual(r.refresh()["revision"],1)
            r.refresh()
            self.assertEqual(dl.call_count,3)
            self.day+=dt.timedelta(days=7)
            r.refresh()
            self.assertEqual(dl.call_count,5)
            self.day=dt.date(2028,2,1)
            r.refresh()
            self.assertEqual(audit.call_count,2)

    def test_reject_unregistered(self):
        with patch.object(r,"download",side_effect=[r.canonical(self.env),b"untrusted",OSError()]),patch("new_koogle_m5_security.verify_modules_integrity",return_value={"mismatches":[],"status":"verified"}):
            self.assertIn("실패",r.refresh()["message"])
            self.assertIsNone(r.current())
    def test_staff(self):
        row=sample()
        row["staff_pay"]=dict.fromkeys(["1","3","5","7","senior","rural"],500)
        r.install(sign(dict(schema=1,revision=1,tables=[row]),self.key))
        self.assertEqual(m.calc_staff_allowances(5,1970,True,True,60)["total_allowance"],1500)
    def test_backup_error(self):
        with patch.object(r.core,"backup_all_data",return_value={"ok":False}):
            with self.assertRaises(ValueError):r.install(self.env)
        self.assertIsNone(r.current())

'''[1:-1]

# ===== rates/catalog.json =====
FILES['rates/catalog.json'] = r'''
{"status":"pending"}

'''[1:-1]

# ===== requirements.txt =====
FILES['requirements.txt'] = r'''
cryptography>=43

'''[1:-1]

def main():
    parser = argparse.ArgumentParser(description="NEW KOOGLE v39.9")
    parser.add_argument("--extract-only", action="store_true")
    args = parser.parse_args()
    dest = Path(__file__).resolve().parent / "NEW_KOOGLE_v39_9_Source"
    if not dest.exists():
        dest.mkdir()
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
