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
