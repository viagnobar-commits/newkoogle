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
