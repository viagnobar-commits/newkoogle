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
