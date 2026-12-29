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
