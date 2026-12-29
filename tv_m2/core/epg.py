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
