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
