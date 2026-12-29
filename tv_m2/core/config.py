"""Configuration loader and migration helper (preserves user settings across upgrades)."""

import json
import os
import socket
import sys

DEFAULT_CONFIG = {
    "port": 8080,
    "fixed_pin": "",
    "default_volume": 70,
    "auto_open_browser": True,
    "aspect_mode": "contain",
    "enable_ffmpeg_transcode": True,
    "live_only": True,
    "auto_install_streamlink": True,
    "auto_skip_broken": True,
    "news_ticker_enabled": True,
    "news_ticker_rss": "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko",
    "news_ticker_speed": "normal",
    "news_ticker_custom": [],
}


def get_base_dir() -> str:
    """Return writable base directory (works both in Python script and PyInstaller bundle)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_resource_dir() -> str:
    """Return bundled read-only resource directory (for presets.json, version.json inside PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return str(sys._MEIPASS)
    return get_base_dir()


def get_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def load_config(base_dir: str) -> dict:
    cfg_path = os.path.join(base_dir, "config.json")
    cfg = dict(DEFAULT_CONFIG)
    if os.path.isfile(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                cfg.update(user_cfg)
        except Exception:
            pass
    else:
        save_config(base_dir, cfg)

    env_port = os.environ.get("TV_PORT")
    if env_port and env_port.isdigit():
        cfg["port"] = int(env_port)
    for old, new in {"news_ticker_enabled":"ticker_enabled", "news_ticker_rss":"ticker_rss_url", "news_ticker_speed":"ticker_speed", "news_ticker_custom":"ticker_custom_items"}.items():
        cfg.setdefault(new, cfg.get(old))
    return cfg


def save_config(base_dir: str, cfg: dict) -> None:
    cfg_path = os.path.join(base_dir, "config.json")
    from core.safeio import atomic_json
    atomic_json(cfg_path, cfg)


def load_version(base_dir: str) -> dict:
    for d in (base_dir, get_resource_dir()):
        ver_path = os.path.join(d, "version.json")
        if os.path.isfile(ver_path):
            try:
                with open(ver_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {"app_name": "Personal Internet TV", "version": "6.3.0"}
