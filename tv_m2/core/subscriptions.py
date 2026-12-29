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
