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
