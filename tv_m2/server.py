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
