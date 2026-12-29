"""Thread-safe TV State Manager with Persistent Channel Memory, News Ticker, Prev CH, Favorites, Aspect Mode, Sleep Timer & SSE."""

import json
import os
import queue
import secrets
import threading
import time

from core.epg import scan_channels
from core.subscriptions import toggle_favorite


class TVStateManager:
    def __init__(self, media_dir: str, sub_file: str, config: dict, state_file: str | None = None) -> None:
        self.media_dir = media_dir
        self.sub_file = sub_file
        self.config = config
        self.state_file = state_file or os.path.join(os.path.dirname(sub_file), "player_state.json")
        self.lock = threading.Lock()

        fixed_pin = str(config.get("fixed_pin", "")).strip()
        self.pin = fixed_pin if (len(fixed_pin) == 4 and fixed_pin.isdigit()) else f"{1000 + secrets.randbelow(9000)}"

        self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
        self.channel_index = 0
        self.prev_channel_index = 0
        self.volume = int(config.get("default_volume", 70))
        self.muted = False
        self.power = True
        self.guide_open = False
        self.aspect_mode = config.get("aspect_mode", "contain")  # contain | cover
        self.ticker_enabled = bool(config.get("ticker_enabled", True))
        self.sleep_until = 0.0  # epoch timestamp, 0 = off
        self.last_text = ""
        self.start_time = time.time()
        self.subscribers: list[queue.Queue] = []

        self._load_persisted_state()
        if self.channels and self.channels[self.channel_index].get("is_test"):
            self.channel_index = next((i for i, ch in enumerate(self.channels) if not ch.get("is_test")), self.channel_index)

        self._sleep_thread = threading.Thread(target=self._sleep_watchdog, daemon=True)
        self._sleep_thread.start()

    def _find_channel_index_by_url(self, url: str) -> int | None:
        if not url:
            return None
        for idx, ch in enumerate(self.channels):
            if ch.get("url") == url:
                return idx
        return None

    def _load_persisted_state(self) -> None:
        if not self.state_file or not os.path.isfile(self.state_file):
            return
        try:
            with open(self.state_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if not isinstance(saved, dict):
                return

            total = len(self.channels)
            if total > 0:
                idx = self._find_channel_index_by_url(str(saved.get("last_channel_url", "")))
                if idx is None:
                    num = int(saved.get("last_channel_number", 1) or 1)
                    idx = max(0, min(total - 1, num - 1))
                self.channel_index = idx

                prev_idx = self._find_channel_index_by_url(str(saved.get("prev_channel_url", "")))
                self.prev_channel_index = prev_idx if prev_idx is not None else self.channel_index

            if isinstance(saved.get("volume"), (int, float)):
                self.volume = max(0, min(100, int(saved["volume"])))
            if isinstance(saved.get("muted"), bool):
                self.muted = saved["muted"]
            if saved.get("aspect_mode") in ("contain", "cover"):
                self.aspect_mode = saved["aspect_mode"]
            if isinstance(saved.get("ticker_enabled"), bool):
                self.ticker_enabled = saved["ticker_enabled"]
                self.config["ticker_enabled"] = self.ticker_enabled
        except Exception:
            pass

    def _save_persisted_state(self) -> None:
        if not self.state_file:
            return
        try:
            ch_url = ""
            ch_num = 1
            prev_url = ""
            if 0 <= self.channel_index < len(self.channels):
                ch_url = self.channels[self.channel_index].get("url", "")
                ch_num = int(self.channels[self.channel_index].get("number", 1))
            if 0 <= self.prev_channel_index < len(self.channels):
                prev_url = self.channels[self.prev_channel_index].get("url", "")

            payload = {
                "last_channel_url": ch_url,
                "last_channel_number": ch_num,
                "prev_channel_url": prev_url,
                "volume": self.volume,
                "muted": self.muted,
                "aspect_mode": self.aspect_mode,
                "ticker_enabled": self.ticker_enabled,
                "live_only": bool(self.config.get("live_only", True)),
                "updated_at": int(time.time()),
            }
            from core.safeio import atomic_json
            atomic_json(self.state_file, payload)
        except Exception:
            pass

    def _sleep_watchdog(self) -> None:
        while True:
            time.sleep(2)
            should_power_off = False
            with self.lock:
                if self.sleep_until > 0 and time.time() >= self.sleep_until:
                    self.sleep_until = 0.0
                    if self.power:
                        self.power = False
                        self.guide_open = False
                        should_power_off = True
            if should_power_off:
                self.broadcast("command", self.get_snapshot(action="SLEEP_OFF"))

    def refresh_channels(self) -> list[dict]:
        with self.lock:
            cur_url = (
                self.channels[self.channel_index].get("url", "")
                if 0 <= self.channel_index < len(self.channels)
                else ""
            )
            self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
            matched = self._find_channel_index_by_url(cur_url)
            if matched is not None:
                self.channel_index = matched
            elif self.channel_index >= len(self.channels):
                self.channel_index = 0
            if self.prev_channel_index >= len(self.channels):
                self.prev_channel_index = 0
            self._save_persisted_state()
            channels_copy = list(self.channels)
        self.broadcast("channels_updated", self.get_snapshot(action="CHANNELS_UPDATED"))
        return channels_copy

    def notify_ticker_updated(self) -> None:
        with self.lock:
            self.ticker_enabled = bool(self.config.get("ticker_enabled", True))
            self._save_persisted_state()
        self.broadcast("ticker_updated", self.get_snapshot(action="TICKER_UPDATED"))

    def get_snapshot(self, action: str | None = None, value=None) -> dict:
        with self.lock:
            sleep_remaining = max(0, int(self.sleep_until - time.time())) if self.sleep_until > 0 else 0
            snap = {
                "power": self.power,
                "channel_index": self.channel_index,
                "prev_channel_index": self.prev_channel_index,
                "volume": self.volume,
                "muted": self.muted,
                "guide_open": self.guide_open,
                "aspect_mode": self.aspect_mode,
                "ticker_enabled": self.ticker_enabled,
                "ticker_speed": str(self.config.get("ticker_speed", "normal")),
                "live_only": bool(self.config.get("live_only", True)),
                "sleep_remaining_sec": sleep_remaining,
                "last_text": self.last_text,
                "channels": list(self.channels),
                "server_uptime": round(time.time() - self.start_time, 2),
            }
            if action is not None:
                snap["action"] = action
                snap["value"] = value
            return snap

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=50)
        with self.lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def broadcast(self, event_type: str, payload: dict) -> None:
        message = json.dumps({"type": event_type, "payload": payload}, ensure_ascii=False)
        with self.lock:
            dead = []
            for q in self.subscribers:
                try:
                    q.put_nowait(message)
                except queue.Full:
                    dead.append(q)
            for q in dead:
                self.subscribers.remove(q)

    def handle_command(self, action: str, value=None) -> dict:
        with self.lock:
            self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
            total = len(self.channels)
            should_save = False

            if action == "POWER":
                self.power = not self.power
                if not self.power:
                    self.sleep_until = 0.0
                    self.guide_open = False
            elif action == "MUTE":
                self.muted = not self.muted
                should_save = True
            elif action == "VOL_UP":
                self.muted = False
                self.volume = min(100, self.volume + 5)
                should_save = True
            elif action == "VOL_DOWN":
                self.muted = False
                self.volume = max(0, self.volume - 5)
                should_save = True
            elif action == "CH_UP" and total > 0:
                self.power = True
                self.prev_channel_index = self.channel_index
                self.channel_index = (self.channel_index + 1) % total
                should_save = True
            elif action == "CH_DOWN" and total > 0:
                self.power = True
                self.prev_channel_index = self.channel_index
                self.channel_index = (self.channel_index - 1) % total
                should_save = True
            elif action == "PREV_CH" and total > 0:
                self.power = True
                self.channel_index, self.prev_channel_index = self.prev_channel_index, self.channel_index
                self.guide_open = False
                should_save = True
            elif action == "CH_NUM" and total > 0:
                try:
                    num = int(value)
                    if 1 <= num <= total:
                        self.power = True
                        if self.channel_index != num - 1:
                            self.prev_channel_index = self.channel_index
                        self.channel_index = num - 1
                        self.guide_open = False
                        should_save = True
                except (TypeError, ValueError):
                    pass
            elif action == "GUIDE":
                self.power = True
                self.guide_open = not self.guide_open
            elif action == "BACK":
                if self.guide_open:
                    self.guide_open = False
            elif action == "ASPECT":
                self.aspect_mode = "cover" if self.aspect_mode == "contain" else "contain"
                should_save = True
            elif action == "TICKER_TOGGLE":
                self.ticker_enabled = not self.ticker_enabled if value is None else bool(value)
                self.config["ticker_enabled"] = self.ticker_enabled
                should_save = True
            elif action == "SLEEP":
                try:
                    mins = int(value or 0)
                    self.sleep_until = time.time() + mins * 60 if mins > 0 else 0.0
                except (TypeError, ValueError):
                    self.sleep_until = 0.0
            elif action == "FAV_TOGGLE" and total > 0:
                target_idx = self.channel_index
                if value is not None:
                    try:
                        n = int(value)
                        if 1 <= n <= total:
                            target_idx = n - 1
                    except (TypeError, ValueError):
                        pass
                ch_url = self.channels[target_idx]["url"]
                toggle_favorite(self.sub_file, ch_url)
                self.channels = scan_channels(self.media_dir, self.sub_file, live_only=bool(self.config.get("live_only", True)))
            elif action == "TEXT_INPUT":
                self.last_text = str(value or "").strip()[:120]

            if should_save:
                self._save_persisted_state()

        snapshot = self.get_snapshot(action=action, value=value)
        self.broadcast("command", snapshot)
        return snapshot
