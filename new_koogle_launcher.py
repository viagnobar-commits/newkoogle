# -*- coding: utf-8 -*-
"""
늘 봄 · 원클릭 통합 실행기 (new_koogle_launcher.py)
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
    "new_koogle_m7_games.py",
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
    ap = argparse.ArgumentParser(description="늘 봄 통합 실행기")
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
    print("늘 봄 Hub started.")


if __name__ == "__main__":
    main()
