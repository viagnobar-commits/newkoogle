# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 4 · AI 음악 & 차와 음악 스튜디오 (new_koogle_m4_music.py, 포트 8894)
================================================================================
- 12종 한국 가요 장르 프로필(발라드·K-Pop·트로트·세미트로트·한국록·K-힙합·K-R&B·인디포크·시티팝·7080·국악크로스오버·로파이카페)
- 장르별 자동 작사 + 음계/코드진행/리듬/포먼트 보컬이 실제 반영되는 0원 무료 로컬 WAV/MIDI 작곡
- 유튜브(임베드+장르별 추천 검색) & 인터넷 라디오(실시간 스트리밍+국내 방송 바로가기+티타임 타이머) 연동 '차와 음악' 감상실
- 선택형 구글 Lyria 최적화 엔진: Keep-Alive 커넥션, SHA-256 프롬프트 캐시, 일일 예산 가드
================================================================================
"""

import argparse
import array
import base64
import hashlib
import http.client
import json
import math
import os
import random
import re
import threading
import time
import urllib.parse
import uuid
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import new_koogle_core as core
import new_koogle_updates as updates

M4_VERSION = "2.4.1-player"
DEFAULT_PORT = core.PORTS["m4"]
STATE_PATH = core.BASE_DIR / "new_koogle_m4_state.json"
CACHE_PATH = core.BASE_DIR / "new_koogle_m4_lyria_cache.json"
OUT_MUSIC_DIR = core.BASE_DIR / "new_koogle_music_out"
LOCK = threading.Lock()
LYRIA_LOCK = threading.Lock()
IN_FLIGHT: dict[str, dict] = {}
SERVER_REF = {"server": None}

LYRIA_MODELS = {
    "lyria-4": {"label": "Lyria 4 (48kHz·최대 5분·곡당 $0.10)", "usd": 0.10},
    "lyria-3.5": {"label": "Lyria 3.5 (곡당 $0.08)", "usd": 0.08},
    "lyria-3-pro-preview": {"label": "Lyria 3 Pro Preview (곡당 $0.08)", "usd": 0.08},
    "lyria-3-clip-preview": {"label": "Lyria 3 Clip Preview (클립당 $0.04)", "usd": 0.04},
}

K_GENRES = {
    "한국 발라드 (감성 K-발라드)": {
        "mood": "서정적·애틋한 감성", "bpm": 74, "key": "C Major", "root_midi": 60,
        "scale": [0, 2, 4, 5, 7, 9, 11, 12], "chords": [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]],
        "rhythm": "ballad", "timbre": "piano_pad", "vibrato": 0.008, "yt_query": "한국 감성 발라드 명곡 모음", "lyric_style": "ballad",
    },
    "K-Pop 댄스 / 일렉트로팝": {
        "mood": "경쾌하고 세련된 에너지", "bpm": 122, "key": "A Minor", "root_midi": 57,
        "scale": [0, 2, 3, 5, 7, 8, 10, 12], "chords": [[0, 3, 7], [-4, 0, 3], [-2, 2, 5], [-5, -2, 2]],
        "rhythm": "dance", "timbre": "synth_pop", "vibrato": 0.004, "yt_query": "최신 K-POP 댄스 히트곡 플레이리스트", "lyric_style": "kpop",
    },
    "트로트 (전통 트로트 가요)": {
        "mood": "구성지고 흥겨운 정서", "bpm": 112, "key": "F Major (5음계)", "root_midi": 65,
        "scale": [0, 2, 4, 7, 9, 12], "chords": [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]],
        "rhythm": "trot", "timbre": "brass_trot", "vibrato": 0.014, "yt_query": "신나는 한국 트로트 명곡 메들리", "lyric_style": "trot",
    },
    "세미트로트 / 뉴트로": {
        "mood": "경쾌하고 발랄한 흥", "bpm": 118, "key": "G Major", "root_midi": 67,
        "scale": [0, 2, 4, 7, 9, 11, 12], "chords": [[0, 4, 7], [7, 11, 14], [-3, 0, 4], [5, 9, 12]],
        "rhythm": "trot", "timbre": "synth_pop", "vibrato": 0.011, "yt_query": "신나는 세미트로트 뉴트로 노래 모음", "lyric_style": "trot",
    },
    "한국 록 / 모던 록": {
        "mood": "강렬하고 시원한 밴드 사운드", "bpm": 132, "key": "E Minor", "root_midi": 64,
        "scale": [0, 2, 3, 5, 7, 10, 12], "chords": [[0, 7, 12], [-4, 3, 8], [-2, 5, 10], [-5, 2, 7]],
        "rhythm": "rock", "timbre": "rock_drive", "vibrato": 0.005, "yt_query": "한국 록 모던록 밴드 명곡 모음", "lyric_style": "rock",
    },
    "K-힙합 / 랩 (트랩·붐뱁)": {
        "mood": "리드미컬하고 직설적인 그루브", "bpm": 92, "key": "D Minor", "root_midi": 62,
        "scale": [0, 2, 3, 5, 7, 8, 10, 12], "chords": [[0, 3, 7], [0, 3, 7], [-2, 2, 5], [-4, 0, 3]],
        "rhythm": "hiphop", "timbre": "sub_808", "vibrato": 0.002, "yt_query": "감성 한국 힙합 붐뱁 플레이리스트", "lyric_style": "hiphop",
    },
    "K-R&B / 소울": {
        "mood": "부드럽고 세련된 야간 그루브", "bpm": 84, "key": "Eb Major", "root_midi": 63,
        "scale": [0, 2, 4, 7, 9, 11, 12], "chords": [[2, 5, 9, 12], [7, 11, 14, 17], [0, 4, 7, 11], [-3, 0, 4, 7]],
        "rhythm": "rnb", "timbre": "ep_warm", "vibrato": 0.009, "yt_query": "새벽 감성 한국 R&B 소울 플레이리스트", "lyric_style": "rnb",
    },
    "어쿠스틱 인디 / 포크": {
        "mood": "따뜻하고 담백한 일상 감성", "bpm": 96, "key": "G Major", "root_midi": 67,
        "scale": [0, 2, 4, 5, 7, 9, 11, 12], "chords": [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [5, 9, 12]],
        "rhythm": "folk", "timbre": "acoustic", "vibrato": 0.005, "yt_query": "따뜻한 한국 어쿠스틱 인디 음악 모음", "lyric_style": "folk",
    },
    "시티팝 (한국형 레트로 드라이브)": {
        "mood": "네온 야경과 낭만적인 드라이브", "bpm": 108, "key": "F Major", "root_midi": 65,
        "scale": [0, 2, 4, 5, 7, 9, 11, 12], "chords": [[5, 9, 12, 16], [7, 11, 14, 17], [4, 7, 11, 14], [9, 12, 16, 19]],
        "rhythm": "dance", "timbre": "ep_warm", "vibrato": 0.006, "yt_query": "한국 시티팝 야경 드라이브 플레이리스트", "lyric_style": "citypop",
    },
    "7080 포크·통기타 가요": {
        "mood": "아련한 추억과 낭만", "bpm": 88, "key": "C Major", "root_midi": 60,
        "scale": [0, 2, 4, 5, 7, 9, 12], "chords": [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]],
        "rhythm": "folk", "timbre": "acoustic", "vibrato": 0.007, "yt_query": "7080 통기타 포크 명곡 모음", "lyric_style": "7080",
    },
    "국악 크로스오버 (퓨전 민요·판소리)": {
        "mood": "한국적 한과 신명이 어우러진 울림", "bpm": 98, "key": "D 평조(5음계)", "root_midi": 62,
        "scale": [0, 2, 5, 7, 9, 12], "chords": [[0, 5, 7], [2, 7, 9], [-3, 2, 5], [0, 5, 7]],
        "rhythm": "gugak", "timbre": "gugak_fusion", "vibrato": 0.016, "yt_query": "퓨전 국악 크로스오버 힐링 연주", "lyric_style": "gugak",
    },
    "차와 음악 · 로파이 카페 BGM": {
        "mood": "차 한 잔과 함께하는 평온한 휴식", "bpm": 80, "key": "F Major", "root_midi": 65,
        "scale": [0, 2, 4, 7, 9, 11, 12], "chords": [[0, 4, 7, 11], [-3, 0, 4, 7], [2, 5, 9, 12], [-5, -1, 2, 5]],
        "rhythm": "rnb", "timbre": "ep_warm", "vibrato": 0.004, "yt_query": "비 오는 날 차 마시며 듣는 한국 로파이 재즈 피아노", "lyric_style": "tea",
    },
}
DEFAULT_RADIOS = [
    {"name": "🍵 SomaFM Groove Salad (라운지·카페 칠)", "url": "https://ice1.somafm.com/groovesalad-128-mp3", "category": "차와 음악"},
    {"name": "🌿 SomaFM Lush (따뜻한 보컬·감성)", "url": "https://ice1.somafm.com/lush-128-mp3", "category": "감성"},
    {"name": "🎷 SomaFM Illinois Street Lounge (재즈 라운지)", "url": "https://ice1.somafm.com/illstreet-128-mp3", "category": "재즈"},
    {"name": "🌙 SomaFM Drone Zone (명상·다도 앰비언트)", "url": "https://ice1.somafm.com/dronezone-128-mp3", "category": "명상"},
    {"name": "🎹 Radio Paradise Mellow Mix (어쿠스틱·소프트)", "url": "https://stream.radioparadise.com/mellow-128", "category": "어쿠스틱"},
]

KR_RADIO_PORTALS = [
    {"name": "KBS 라디오 (콩)", "url": "https://radio.kbs.co.kr/"},
    {"name": "MBC 라디오 (미니)", "url": "https://mini.imbc.com/"},
    {"name": "SBS 라디오", "url": "https://www.sbs.co.kr/radio"},
    {"name": "EBS 라디오 (반디)", "url": "https://www.ebs.co.kr/radio"},
]

DEFAULT_YT_PRESETS = [
    {"label": "🍵 차와 음악 · 감성 피아노/발라드", "query": "차 한잔과 함께 듣는 한국 감성 발라드 피아노"},
    {"label": "🎶 최신 K-Pop · 드라이브 명곡", "query": "한국 가요 드라이브 히트곡 플레이리스트"},
    {"label": "🎤 트로트 · 세미트로트 흥겨운 모음", "query": "신나는 한국 트로트 명곡 연속듣기"},
    {"label": "🎸 7080 통기타 · 어쿠스틱 포크", "query": "7080 통기타 포크 명곡 연속듣기"},
    {"label": "🌃 한국 시티팝 · R&B 야경", "query": "한국 시티팝 R&B 밤 드라이브 모음"},
    {"label": "🍃 퓨전 국악 · 다도 명상", "query": "차 마실 때 듣는 퓨전 국악 힐링 음악"},
]

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus", ".webm"}

DEFAULT_ONLINE_TRACKS = [
    {"id": "onl-1", "title": "🎹 클래식 피아노 · 비발디/쇼팽 스트림 (Classical)", "url": "https://stream.radioparadise.com/mellow-128", "kind": "audio", "tag": "클래식·피아노"},
    {"id": "onl-2", "title": "🍵 로파이 · 카페 칠아웃 스트림 (Groove Salad)", "url": "https://ice1.somafm.com/groovesalad-128-mp3", "kind": "audio", "tag": "로파이·카페"},
    {"id": "onl-3", "title": "🎷 재즈 · 라운지 스트림 (Illinois Street)", "url": "https://ice1.somafm.com/illstreet-128-mp3", "kind": "audio", "tag": "재즈·라운지"},
    {"id": "onl-4", "title": "🌿 감성 보컬 · 드림팝 스트림 (Lush)", "url": "https://ice1.somafm.com/lush-128-mp3", "kind": "audio", "tag": "보컬·감성"},
    {"id": "onl-5", "title": "▶️ 유튜브 · 한국 감성 발라드 명곡 모음", "url": "https://www.youtube.com/results?search_query=%ED%95%9C%EA%B5%AD+%EA%B0%90%EC%84%B1+%EB%B0%9C%EB%9D%BC%EB%93%9C+%EB%AA%85%EA%B3%A1+%EB%AA%A8%EC%9D%8C", "kind": "youtube", "tag": "유튜브"},
]


class _KeepAliveClient:
    def __init__(self, host: str = "generativelanguage.googleapis.com"):
        self.host = host
        self._conn = None
        self._lock = threading.Lock()

    def post_json(self, path: str, headers: dict, payload: dict, timeout: int = 90) -> tuple[int, dict, str]:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        with self._lock:
            for attempt in range(2):
                try:
                    if self._conn is None:
                        self._conn = http.client.HTTPSConnection(self.host, timeout=timeout)
                    self._conn.request("POST", path, body=body, headers=headers)
                    resp = self._conn.getresponse()
                    raw = resp.read().decode("utf-8", errors="ignore")
                    return resp.status, {k.lower(): v for k, v in resp.getheaders()}, raw
                except Exception:
                    try:
                        if self._conn:
                            self._conn.close()
                    except Exception:
                        pass
                    self._conn = None
                    if attempt == 1:
                        raise
        return 500, {}, ""


GOOGLE_CLIENT = _KeepAliveClient()


def _default_state() -> dict:
    return {
        "genre": "한국 발라드 (감성 K-발라드)",
        "mood": "서정적·애틋한 감성",
        "topic": "비 오는 날 따뜻한 차 한 잔과 추억",
        "bpm": 74,
        "key": "C Major",
        "bars": 16,
        "lyrics": "[1절]\n창밖엔 조용히 밤비가 내리고\n따뜻한 찻잔에 온기가 번지네\n[후렴]\n그리운 이름 불러보는 이 밤에\n우리의 노래가 바람에 실려가네",
        "lyria_api_key_enc": "",
        "lyria_model": "lyria-3.5",
        "lyria_daily_budget_usd": 1.0,
        "lyria_spent_date": time.strftime("%Y-%m-%d"),
        "lyria_spent_usd": 0.0,
        "lyria_saved_usd": 0.0,
        "last_wav": "",
        "last_mid": "",
        "songs_history": [],
        "custom_radios": [],
        "local_music_dir": "",
        "local_tracks": [],
        "online_tracks": list(DEFAULT_ONLINE_TRACKS),
    }


def _load_state() -> dict:
    st = _default_state()
    saved = core.read_json_safe(STATE_PATH, {})
    for k, v in saved.items():
        st[k] = v
    today = time.strftime("%Y-%m-%d")
    if st.get("lyria_spent_date") != today:
        st["lyria_spent_date"] = today
        st["lyria_spent_usd"] = 0.0
    return st


def _save_state(st: dict) -> None:
    core.atomic_write_json(STATE_PATH, st)


def _get_genre_profile(genre_name: str) -> dict:
    if genre_name in K_GENRES:
        return K_GENRES[genre_name]
    g_l = (genre_name or "").lower()
    for k, v in K_GENRES.items():
        if k.lower() in g_l or any(tok in g_l for tok in k.lower().replace("(", " ").replace(")", " ").split() if len(tok) >= 2):
            return v
    return K_GENRES["한국 발라드 (감성 K-발라드)"]


def generate_genre_lyrics(genre: str = "", topic: str = "") -> dict:
    """선택한 한국 가요 장르의 운율·정서·섹션 구조에 맞춘 0원 한국어 자동 작사."""
    with LOCK:
        st = _load_state()
        g = (genre or st.get("genre") or "한국 발라드 (감성 K-발라드)").strip()
        tp = (topic or st.get("topic") or "오늘의 마음과 풍경").strip()
    prof = _get_genre_profile(g)
    style = prof["lyric_style"]

    templates = {
        "ballad": (
            f"[Intro - 잔잔한 피아노]\n{tp} 앞에 서서 조용히 숨을 고르네\n\n"
            f"[1절]\n말없이 지나간 계절의 끝자락에서\n{tp} 떠올리면 가슴이 먹먹해져 와\n"
            f"희미한 불빛 아래 남겨진 발자국마다\n아직도 네 온기가 그대로 남아 있어\n\n"
            f"[후렴]\n사랑했기에 더 아팠던 시간들\n{tp} 노래로 불러 보내는 이 밤\n"
            f"언젠가 다시 마주할 그날까지\n내 마음 한켠에 너를 간직할게"
        ),
        "kpop": (
            f"[Intro - 신스 비트]\nYeah, 느껴봐 지금 이 리듬 ({tp})\n\n"
            f"[1절]\n멈추지 마 시선을 돌려봐 눈앞이 빛나\n{tp} 향해 달려가는 순간 심장이 뛰잖아\n"
            f"어제보다 더 선명해진 우리의 스포트라이트\n\n"
            f"[후렴]\nTurn it up! 오늘 밤 주인공은 우리야\n{tp} 위로 날아올라 자유롭게 춤춰\n"
            f"One, two, three 다 같이 손을 들어 올려\n빛나는 이 밤을 끝없이 노래해"
        ),
        "trot": (
            f"[전주 - 신명나는 브라스]\n얼씨구 좋다! {tp} 한 번 불러보자~\n\n"
            f"[1절]\n세월아 가지 마라 청춘이 흘러가네\n{tp} 붙잡고서 찻잔 앞에 웃어보네\n"
            f"굽이굽이 돌아온 내 인생길 구비마다\n정 하나 믿고서 여기까지 왔건만\n\n"
            f"[후렴]\n아~ 아~ 님아 내 사랑아 {tp} 둥실 떴네\n좋다 좋아 인생 뭐 있나 오늘이 최고로세\n"
            f"쿵짝 쿵짝 박자 맞춰서 한판 신나게 놀아보세"
        ),
        "rock": (
            f"[Intro - 일렉 기타 리프]\n(카운트! 하나 둘 셋 넷!)\n\n"
            f"[1절]\n답답한 벽을 부수고 거친 바람을 맞아\n{tp} 향한 외침이 하늘 끝까지 울려 퍼져\n"
            f"넘어져도 다시 일어나 땀방울을 닦아내\n\n"
            f"[후렴]\n소리쳐 봐! 세상이 다 들리도록\n{tp} 밝혀줄 뜨거운 우리의 심장\n"
            f"후회 없이 달려간다 저 태양을 향해서"
        ),
        "hiphop": (
            f"[Intro - 808 베이스]\nCheck, 1-2, 이건 내 이야기 ({tp})\n\n"
            f"[Verse 1]\n새벽 공기를 가르며 적어 내려간 라임\n{tp} 위에서 증명해 냈지 나의 프라임 타임\n"
            f"남들 시선 따윈 접어두고 직진하는 페이스\n거친 비트 위에 새겨 놓는 나만의 트랙\n\n"
            f"[Hook]\nHands up, 흔들리지 않아 내 중심은 단단해\n{tp} 끝에서 웃는 건 결국 나일 테니까"
        ),
        "rnb": (
            f"[Intro - 일렉트릭 피아노]\nMmm, 늦은 밤 너와 나의 시간\n\n"
            f"[1절]\n은은한 조명 아래 흐르는 멜로디처럼\n{tp} 감싸 안은 공기마저 달콤하게 번져\n"
            f"서두르지 않아도 돼 우리 밤은 아직 기니까\n\n"
            f"[후렴]\nBaby, {tp} 속에 녹아드는 이 순간\n너의 숨결에 맞춰 천천히 스며들어\n말보다 깊은 눈빛으로 우릴 채워가"
        ),
        "folk": (
            f"[Intro - 통기타 아르페지오]\n살랑이는 바람결에 콧노래가 나오네\n\n"
            f"[1절]\n골목길 모퉁이 작은 찻집 창가에 앉아\n{tp} 바라보며 오늘 하루를 쉬어 가네\n"
            f"크지 않아도 괜찮아 소박한 웃음 하나면\n\n"
            f"[후렴]\n라랄라 가벼운 발걸음으로 걸어가자\n{tp} 함께라면 어디든 포근한 길이 될 테니"
        ),
        "citypop": (
            f"[Intro - 레트로 EP & 베이스]\n네온사인 번진 서울의 밤거리\n\n"
            f"[1절]\n라디오에서 흘러나온 익숙한 80년대 멜로디\n{tp} 스쳐 지나가는 자동차 불빛이 반짝여\n"
            f"창문을 살짝 열면 선선한 밤바람이 불어와\n\n"
            f"[후렴]\nMidnight drive, {tp} 따라 끝없이 달려가\n도시의 불빛 아래 우리만의 낭만을 켜 줘"
        ),
        "7080": (
            f"[Intro - 추억의 통기타]\n그 시절 강변에 노을이 지던 날\n\n"
            f"[1절]\n청바지에 통기타 메고 모였던 벤치 위\n{tp} 이야기하며 밤새워 부르던 노래들\n"
            f"세월은 흘렀어도 그 노래만은 맑고 푸르네\n\n"
            f"[후렴]\n아름답던 그 시절 {tp} 잊지 못해\n오늘도 나지막이 옛 노래를 흥얼거리네"
        ),
        "gugak": (
            f"[도입 - 대금과 장구]\n어허야 디여라~ {tp}에 바람이 부네\n\n"
            f"[1절]\n청산은 말이 없고 흐르는 물만 정다운데\n{tp} 품에 안고서 한 고비 넘어가누나\n"
            f"깊이 담긴 사연일랑 강물에 띄워 보내고\n\n"
            f"[후렴]\n에헤야 어허야 신명 나게 울려라\n{tp} 따라 춤추는 우리 가락 천지간에 퍼지네"
        ),
        "tea": (
            f"[차와 음악 - 로파이 피아노]\n김이 모락모락 피어오르는 따뜻한 찻잔\n\n"
            f"[1절]\n바쁜 하루를 잠시 내려놓고 숨을 쉬어\n{tp} 곁에 두고 잔잔한 선율에 마음을 기대네\n"
            f"창밖의 풍경도 오늘따라 느리게 흘러가\n\n"
            f"[후렴]\n한 모금의 여유, {tp}과 함께하는 이 평온\n아무 걱정 없이 지금 이 순간을 음미해"
        ),
    }
    lyrics = templates.get(style, templates["ballad"])
    with LOCK:
        st = _load_state()
        st["genre"] = g
        st["topic"] = tp
        st["mood"] = prof["mood"]
        st["bpm"] = prof["bpm"]
        st["key"] = prof["key"]
        st["lyrics"] = lyrics
        _save_state(st)
    return {
        "ok": True,
        "genre": g,
        "bpm": prof["bpm"],
        "key": prof["key"],
        "mood": prof["mood"],
        "lyrics": lyrics,
        "message": f"✍️ [{g}] 스타일 가사 작사 완료!",
    }


def _midi_to_hz(m: int) -> float:
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _korean_syllable_formant(ch: str) -> tuple[float, float]:
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        jung = ((code - 0xAC00) % (21 * 28)) // 28
        if jung in (0, 1, 2, 3):
            return 1.0, 1.35
        if jung in (4, 5, 6, 7):
            return 0.92, 1.22
        if jung in (8, 9, 10, 11):
            return 0.85, 1.08
        if jung in (13, 14, 15, 16):
            return 0.80, 0.98
        return 1.08, 1.48
    return 1.0, 1.25


def _render_free_wav(out_path: Path, genre_name: str, bpm: int, bars: int, lyrics: str = "", include_vocal: bool = True) -> float:
    prof = _get_genre_profile(genre_name)
    sr = 22050
    bpm = max(55, min(170, int(bpm or prof["bpm"])))
    bars = max(4, min(96, int(bars or 16)))
    sec = min(180.0, max(4.0, (bars * 4.0 * 60.0) / bpm))
    n = int(sr * sec)

    root = prof["root_midi"]
    scale = prof["scale"]
    chords = prof["chords"]
    rhythm = prof["rhythm"]
    timbre = prof["timbre"]
    vib_depth = prof["vibrato"]

    syllables = [ch for ch in re.sub(r"\[[^\]]*\]", "", lyrics or "") if ch.strip() and not ch.isspace()]
    if not syllables:
        syllables = list("아라리요노래해요")

    seed_val = int(hashlib.md5(f"{genre_name}|{lyrics[:40]}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_val)
    melody_notes = []
    for step in range(bars * 4):
        bar_idx = step // 4
        chord = chords[bar_idx % len(chords)]
        if step % 4 == 0:
            deg = chord[0]
        elif step % 4 == 2:
            deg = chord[min(1, len(chord) - 1)]
        else:
            deg = rng.choice(scale)
        melody_notes.append(_midi_to_hz(root + 12 + deg))

    beat_samples = max(1, int(sr * (60.0 / bpm)))
    samples = array.array("h")
    noise_state = 1234567

    for i in range(n):
        t = i / sr
        beat_idx = i // beat_samples
        bar_idx = beat_idx // 4
        beat_in_bar = beat_idx % 4
        pos_in_beat = (i % beat_samples) / beat_samples

        chord = chords[bar_idx % len(chords)]
        bass_hz = _midi_to_hz(root - 12 + chord[0])
        lead_hz = melody_notes[beat_idx % len(melody_notes)]

        drum = 0.0
        if rhythm in ("dance", "rock"):
            if pos_in_beat < 0.16:
                k_freq = 120.0 * math.exp(-18.0 * pos_in_beat) + 42.0
                drum += 0.30 * math.exp(-12.0 * pos_in_beat) * math.sin(2 * math.pi * k_freq * t)
            if beat_in_bar in (1, 3) and pos_in_beat < 0.14:
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.16 * math.exp(-18.0 * pos_in_beat) * nz
        elif rhythm == "trot":
            if beat_in_bar in (0, 2) and pos_in_beat < 0.18:
                k_freq = 105.0 * math.exp(-15.0 * pos_in_beat) + 46.0
                drum += 0.28 * math.exp(-10.0 * pos_in_beat) * math.sin(2 * math.pi * k_freq * t)
            elif beat_in_bar in (1, 3) and pos_in_beat < 0.12:
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.14 * math.exp(-20.0 * pos_in_beat) * nz
        elif rhythm == "hiphop":
            if beat_in_bar in (0, 2) and pos_in_beat < 0.25:
                k_freq = 95.0 * math.exp(-12.0 * pos_in_beat) + 36.0
                drum += 0.34 * math.exp(-6.0 * pos_in_beat) * math.sin(2 * math.pi * k_freq * t)
            if pos_in_beat < 0.06 or (0.5 <= pos_in_beat < 0.56):
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.07 * nz
        elif rhythm == "gugak":
            if beat_in_bar == 0 and pos_in_beat < 0.22:
                drum += 0.30 * math.exp(-9.0 * pos_in_beat) * math.sin(2 * math.pi * 88.0 * t)
            elif beat_in_bar == 2 and pos_in_beat < 0.12:
                noise_state = (1103515245 * noise_state + 12345) & 0x7FFFFFFF
                nz = (noise_state / 0x3FFFFFFF) - 1.0
                drum += 0.15 * math.exp(-22.0 * pos_in_beat) * nz
        else:
            if beat_in_bar == 0 and pos_in_beat < 0.18:
                drum += 0.18 * math.exp(-12.0 * pos_in_beat) * math.sin(2 * math.pi * 65.0 * t)

        chord_val = 0.0
        chord_env = math.exp(-1.6 * pos_in_beat) if timbre in ("piano_pad", "acoustic", "ep_warm") else math.exp(-2.8 * pos_in_beat)
        for c_deg in chord[:3]:
            cf = _midi_to_hz(root + c_deg)
            chord_val += math.sin(2 * math.pi * cf * t)
        chord_val /= max(1, len(chord[:3]))

        if timbre == "rock_drive":
            chord_val = math.tanh(chord_val * 2.4) * 0.22 * chord_env
        elif timbre == "brass_trot":
            chord_val = (0.7 * chord_val + 0.3 * math.sin(4 * math.pi * _midi_to_hz(root + chord[0]) * t)) * 0.20 * chord_env
        elif timbre == "gugak_fusion":
            chord_val = (0.8 * chord_val + 0.2 * math.sin(6 * math.pi * _midi_to_hz(root + chord[0]) * t)) * 0.18 * math.exp(-3.5 * pos_in_beat)
        else:
            chord_val = chord_val * 0.18 * chord_env

        bass_val = 0.18 * math.exp(-2.2 * pos_in_beat) * math.sin(2 * math.pi * bass_hz * t)

        vocal_val = 0.0
        if include_vocal:
            syl = syllables[beat_idx % len(syllables)]
            f1_mul, f2_mul = _korean_syllable_formant(syl)
            vib = 1.0 + vib_depth * math.sin(2 * math.pi * 5.4 * t)
            mel_env = math.sin(min(1.0, pos_in_beat * 6.0) * (math.pi / 2.0)) * math.exp(-1.9 * pos_in_beat)
            f0 = lead_hz * vib
            vocal_val = mel_env * (
                0.22 * math.sin(2 * math.pi * f0 * t)
                + 0.09 * math.sin(2 * math.pi * (f0 * f1_mul * 2.0) * t)
                + 0.05 * math.sin(2 * math.pi * (f0 * f2_mul * 3.0) * t)
            )

        val = max(-0.95, min(0.95, drum + chord_val + bass_val + vocal_val))
        samples.append(int(val * 32767))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())
    return round(sec, 1)


def _vlq(v: int) -> bytes:
    buf = [v & 0x7F]
    v >>= 7
    while v:
        buf.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(buf))


def _render_free_midi(out_path: Path, genre_name: str, bpm: int, bars: int, lyrics: str = "") -> None:
    prof = _get_genre_profile(genre_name)
    tpq = 480
    bpm = max(55, min(170, int(bpm or prof["bpm"])))
    bars = max(4, min(96, int(bars or 16)))
    tempo_us = int(60_000_000 / bpm)
    root = prof["root_midi"]
    scale = prof["scale"]
    chords = prof["chords"]
    seed_val = int(hashlib.md5(f"{genre_name}|{lyrics[:40]}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_val)

    t0 = bytearray(b"\x00\xFF\x51\x03" + tempo_us.to_bytes(3, "big"))
    for step in range(bars * 4):
        chord = chords[(step // 4) % len(chords)]
        deg = chord[0] if step % 4 == 0 else (chord[min(1, len(chord) - 1)] if step % 4 == 2 else rng.choice(scale))
        note = max(36, min(96, root + 12 + deg))
        t0.extend(_vlq(0) + bytes([0x90, note, 92]))
        t0.extend(_vlq(tpq) + bytes([0x80, note, 0]))
    t0.extend(b"\x00\xFF\x2F\x00")

    t1 = bytearray()
    for b_idx in range(bars):
        chord = chords[b_idx % len(chords)]
        c_notes = [max(36, min(84, root + d)) for d in chord[:3]]
        for cn in c_notes:
            t1.extend(_vlq(0) + bytes([0x91, cn, 64]))
        for idx, cn in enumerate(c_notes):
            t1.extend(_vlq(tpq * 4 if idx == 0 else 0) + bytes([0x81, cn, 0]))
    t1.extend(b"\x00\xFF\x2F\x00")

    hdr = b"MThd\x00\x00\x00\x06\x00\x01\x00\x02" + tpq.to_bytes(2, "big")
    trk0 = b"MTrk" + len(t0).to_bytes(4, "big") + bytes(t0)
    trk1 = b"MTrk" + len(t1).to_bytes(4, "big") + bytes(t1)
    out_path.write_bytes(hdr + trk0 + trk1)


def generate_free_song(genre: str = "", bpm: int = 0, bars: int = 0, lyrics: str = "", topic: str = "") -> dict:
    with LOCK:
        st = _load_state()
        g = (genre or st.get("genre") or "한국 발라드 (감성 K-발라드)").strip()
        prof = _get_genre_profile(g)
        b = int(bpm or st.get("bpm") or prof["bpm"])
        br = int(bars or st.get("bars") or 16)
        lyr = (lyrics if lyrics is not None and lyrics.strip() else st.get("lyrics") or "").strip()
        tp = (topic if topic is not None and topic.strip() else st.get("topic") or "").strip()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    wav_name = f"new_koogle_free_{stamp}.wav"
    mid_name = f"new_koogle_free_{stamp}.mid"
    dur = _render_free_wav(OUT_MUSIC_DIR / wav_name, g, b, br, lyrics=lyr, include_vocal=True)
    _render_free_midi(OUT_MUSIC_DIR / mid_name, g, b, br, lyrics=lyr)
    title = f"[0원 · {g.split('(')[0].strip()}] {tp[:14] or '작곡'}"
    with LOCK:
        st = _load_state()
        st["genre"], st["bpm"], st["bars"], st["key"], st["mood"] = g, b, br, prof["key"], prof["mood"]
        if lyr:
            st["lyrics"] = lyr
        if tp:
            st["topic"] = tp
        st["last_wav"], st["last_mid"] = wav_name, mid_name
        hist = st.get("songs_history") or []
        hist.insert(0, {"title": title, "wav": wav_name, "mid": mid_name, "dur": f"{dur}초", "genre": g})
        st["songs_history"] = hist[:20]
        _save_state(st)
    return {"ok": True, "title": title, "wav": wav_name, "mid": mid_name, "dur": dur, "message": f"🎵 [{g.split('(')[0].strip()}] 0원 무료 작곡 완료 ({wav_name}, {dur}초)"}


def generate_lyria_optimized(prompt: str = "", model_id: str = "", force_new: bool = False, genre: str = "", lyrics: str = "", approved: bool = False) -> dict:
    if approved is not True:
        return {"ok": False, "error": "유료 API 호출 승인 필요"}
    with LOCK:
        st = _load_state()
        mdl = model_id if model_id in LYRIA_MODELS else st.get("lyria_model", "lyria-3.5")
        blocked=updates.setting("m4")
        if "*" in blocked or mdl in blocked or mdl not in LYRIA_MODELS:
            return {"ok":False,"error":"지원 종료 모델이거나 업데이트 서명이 유효하지 않습니다."}
        api_key = core.vault_decrypt(st.get("lyria_api_key_enc") or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()
        budget = float(st.get("lyria_daily_budget_usd") or 1.0)
        spent = float(st.get("lyria_spent_usd") or 0.0)
        g = genre or st["genre"]
        prof = _get_genre_profile(g)
        lyr = (lyrics or st.get("lyrics") or "")[:300]
        norm_p = re.sub(r"\s+", " ", f"[Korean Music Genre:{g}][Mood:{prof['mood']}][BPM:{st['bpm']}][Key:{prof['key']}] {prompt} | Lyrics:{lyr}".strip())
    if not api_key:
        return {"ok": False, "error": "구글 Lyria API 키가 없습니다. 0원 무료 작곡을 사용하거나 API 키를 먼저 등록하세요."}
    ckey = hashlib.sha256(f"{mdl}|{norm_p}".encode("utf-8")).hexdigest()[:24]
    cache = core.read_json_safe(CACHE_PATH, {})
    if not force_new and ckey in cache and (OUT_MUSIC_DIR / cache[ckey]["file"]).exists():
        saved_usd = LYRIA_MODELS[mdl]["usd"]
        with LOCK:
            st = _load_state()
            st["lyria_saved_usd"] = round(float(st.get("lyria_saved_usd") or 0.0) + saved_usd, 4)
            st["last_wav"] = cache[ckey]["file"]
            _save_state(st)
        return {"ok": True, "cached": True, "file": cache[ckey]["file"], "message": f"⚡ [구글 {mdl} · 캐시 즉시 반환] 0원(${saved_usd:.2f} 절감)"}
    cost = LYRIA_MODELS[mdl]["usd"]
    if spent + cost > budget + 1e-9:
        return {"ok": False, "error": f"일일 예산(${budget:.2f}) 초과 차단 (현재 ${spent:.2f})"}

    with LYRIA_LOCK:
        slot = IN_FLIGHT.get(ckey)
        if slot:
            ev = slot["ev"]
            wait_only = True
        else:
            ev = threading.Event()
            slot = {"ev": ev, "res": None}
            IN_FLIGHT[ckey] = slot
            wait_only = False
    if wait_only:
        ev.wait(timeout=120)
        return slot["res"] or {"ok": False, "error": "동시 요청 대기 시간 초과"}

    try:
        with LOCK:
            st = _load_state()
            budget = float(st.get("lyria_daily_budget_usd", 0))
            spent = float(st.get("lyria_spent_usd", 0))
            if not (0 <= spent <= budget and spent + cost <= budget + 1e-9):
                res = {"ok": False, "error": "예산 초과 차단"}
                return res
            st["lyria_spent_usd"] = round(spent + cost, 4)
            _save_state(st)
        path = f"/v1beta/models/{quote(mdl)}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key, "Connection": "keep-alive"}
        payload = {"contents": [{"role": "user", "parts": [{"text": norm_p}]}]}
        status, _, raw = GOOGLE_CLIENT.post_json(path, headers, payload)
        if status != 200:
            res = {"ok": False, "error": f"구글 Lyria API 오류 (HTTP {status})"}
        else:
            data = json.loads(raw)
            b64 = ""
            for cand in data.get("candidates") or []:
                for part in (cand.get("content") or {}).get("parts") or []:
                    idata = part.get("inlineData") or part.get("inline_data") or {}
                    if idata.get("data"):
                        b64 = idata["data"]
                        break
                if b64:
                    break
            if not b64:
                res = {"ok": False, "error": "응답에 오디오 데이터가 없습니다."}
            else:
                fname = f"new_koogle_lyria_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}.wav"
                OUT_MUSIC_DIR.mkdir(parents=True, exist_ok=True)
                (OUT_MUSIC_DIR / fname).write_bytes(base64.b64decode(b64))
                cache[ckey] = {"file": fname, "model": mdl, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
                core.atomic_write_json(CACHE_PATH, cache)
                with LOCK:
                    st = _load_state()
                    st["last_wav"] = fname
                    _save_state(st)
                res = {"ok": True, "cached": False, "file": fname, "message": f"🎼 [구글 {mdl}] 생성 완료: {fname}"}
    except Exception as e:
        res = {"ok": False, "error": f"호출 실패: {e}"}
    finally:
        with LYRIA_LOCK:
            slot["res"] = res
            ev.set()
            IN_FLIGHT.pop(ckey, None)
    return res

_GENRE_META_JSON = json.dumps(
    {k: {"bpm": v["bpm"], "key": v["key"], "mood": v["mood"], "yt_query": v["yt_query"]} for k, v in K_GENRES.items()},
    ensure_ascii=False,
)
_DEFAULT_RADIOS_JSON = json.dumps(DEFAULT_RADIOS, ensure_ascii=False)
_KR_PORTALS_JSON = json.dumps(KR_RADIO_PORTALS, ensure_ascii=False)

def _audio_mime(ext: str) -> str:
    return {
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".opus": "audio/opus",
        ".webm": "audio/webm",
    }.get(ext.lower(), "application/octet-stream")


def scan_local_music_dir(dir_path: str) -> dict:
    raw_dir = (dir_path or "").strip()
    if not raw_dir:
        return {"ok": False, "error": "로컬 음악 폴더 경로를 입력해 주세요."}
    try:
        target = Path(raw_dir).expanduser().resolve()
    except Exception as e:
        return {"ok": False, "error": f"잘못된 경로입니다: {e}"}
    if not target.exists() or not target.is_dir():
        return {"ok": False, "error": f"존재하지 않는 폴더입니다: {target}"}
    tracks = []
    try:
        for root, _, files in os.walk(target):
            for fn in sorted(files):
                ext = Path(fn).suffix.lower()
                if ext in AUDIO_EXTS:
                    fp = Path(root) / fn
                    try:
                        sz_kb = round(fp.stat().st_size / 1024.0, 1)
                    except Exception:
                        sz_kb = 0.0
                    tracks.append({
                        "name": fp.stem,
                        "filename": fn,
                        "path": str(fp),
                        "ext": ext,
                        "size_kb": sz_kb,
                    })
                    if len(tracks) >= 300:
                        break
            if len(tracks) >= 300:
                break
    except Exception as e:
        return {"ok": False, "error": f"폴더 스캔 오류: {e}"}
    with LOCK:
        st = _load_state()
        st["local_music_dir"] = str(target)
        st["local_tracks"] = tracks
        _save_state(st)
    return {"ok": True, "dir": str(target), "count": len(tracks), "tracks": tracks, "message": f"📂 로컬 음악 {len(tracks)}곡 스캔 완료"}


_DEFAULT_ONLINE_TRACKS_JSON = json.dumps(DEFAULT_ONLINE_TRACKS, ensure_ascii=False)

_YT_PRESETS_JSON = json.dumps(DEFAULT_YT_PRESETS, ensure_ascii=False)
_GENRE_OPTIONS_HTML = "".join(f'<option value="{g}">{g}</option>' for g in K_GENRES.keys())

HTML_M4 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 4 AI 음악 & 차와 음악</title>
<style>{core.COMMON_CSS}
.tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}}
.tab{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:10px;padding:8px 14px;cursor:pointer;font-size:13px;font-weight:600}}
.tab.active{{background:#2563eb;color:#fff;border-color:#60a5fa}}
.player-card{{background:linear-gradient(135deg,#0c1934,#0a1326);border:1px solid #35589c;border-radius:14px;padding:14px 16px;margin-top:8px;box-shadow:0 8px 24px rgba(0,0,0,.35)}}
.player-top{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}}
.track-name{{font-size:14.5px;font-weight:700;color:#ffffff}}
.track-status{{font-size:12px;padding:3px 10px;border-radius:999px;background:#162d59;color:#93c5fd;border:1px solid #3b82f6;font-weight:600}}
.track-status.playing{{background:#14532d;color:#86efac;border-color:#22c55e}}
.player-ctrl{{display:flex;flex-wrap:wrap;align-items:center;gap:8px}}
.p-btn{{background:#1d4ed8;color:#ffffff;border:1px solid #60a5fa;border-radius:10px;padding:8px 14px;font-weight:700;font-size:13px;cursor:pointer}}
.p-btn:hover{{background:#2563eb}}
.p-btn.sec{{background:#162442;color:#f1f5f9;border-color:#3b558a}}
.p-btn.sec:hover{{background:#1e335c}}
.p-btn.on{{background:#15803d;border-color:#4ade80;color:#ffffff}}
.seek-wrap{{flex:1;min-width:200px;display:flex;align-items:center;gap:10px}}
.p-range{{-webkit-appearance:none;appearance:none;width:100%;height:8px;border-radius:999px;background:#1e325c;outline:none;cursor:pointer;border:1px solid #35589c;padding:0}}
.p-range::-webkit-slider-thumb{{-webkit-appearance:none;appearance:none;width:16px;height:16px;border-radius:50%;background:#60a5fa;border:2px solid #ffffff;cursor:pointer}}
.p-range::-moz-range-thumb{{width:16px;height:16px;border-radius:50%;background:#60a5fa;border:2px solid #ffffff;cursor:pointer}}
.time-txt{{font-family:ui-monospace,monospace;font-size:13px;font-weight:700;color:#f8fafc;min-width:102px;text-align:right}}
.vol-wrap{{display:flex;align-items:center;gap:6px;min-width:130px;color:#e2e8f0;font-size:12.5px;font-weight:600}}
.hist-row{{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:7px 10px;border-bottom:1px solid #1e325c;background:#0a1326;border-radius:8px;margin-bottom:6px}}
.hist-row:hover{{background:#12203d}}
.tea-grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
@media(max-width:900px){{.tea-grid{{grid-template-columns:1fr}}}}
.yt-box{{width:100%;min-height:170px;background:#050b18;border:1px solid #2b447a;border-radius:12px;padding:16px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:#cbd5e1;font-size:13px;text-align:center}}
.chip-btn{{background:#162442;color:#dbeafe;border:1px solid #2f4c85;border-radius:999px;padding:5px 11px;font-size:12px;cursor:pointer}}
.chip-btn:hover{{background:#1d4ed8;color:#fff}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🎵 뉴 쿠글 · 모듈 4 AI 음악 & 차와 음악 (v{M4_VERSION})</strong>
<span class="badge" style="color:#4ade80">한국 가요 12장르 작사·작곡 + 유튜브·라디오</span></div>
<div class="row">
<span id="tea-timer-badge" class="badge" title="차와 음악 티타임 자동 종료 타이머">🍵 타이머: 꺼짐</span>
<button type="button" onclick="document.getElementById('lyria-modal').hidden=false">🎼 구글 Lyria(선택)</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>

<div class="tabs">
  <button type="button" id="tbtn-compose" class="tab active" onclick="swTab('compose')">🎹 한국 가요 작사·작곡</button>
  <button type="button" id="tbtn-offline" class="tab" onclick="swTab('offline')">💿 오프라인 음악 플레이어</button>
  <button type="button" id="tbtn-online" class="tab" onclick="swTab('online')">🌐 온라인 음악 플레이어</button>
  <button type="button" id="tbtn-tea" class="tab" onclick="swTab('tea')">🍵 차와 음악 (유튜브 · 라디오)</button>
</div>

<div id="tab-compose">
<div class="panel">
<div class="row" style="margin-bottom:8px;flex-wrap:wrap">
  <label class="badge">장르
    <select id="m-genre" onchange="onGenreChange()" style="min-width:230px">{_GENRE_OPTIONS_HTML}</select>
  </label>
  <span id="m-key-badge" class="badge">C Major · 서정적·애틋한 감성</span>
  <label class="badge">BPM <input id="m-bpm" type="number" value="74" min="55" max="170" style="width:66px"></label>
  <label class="badge">마디 <input id="m-bars" type="number" value="16" min="4" max="96" style="width:62px"></label>
</div>
<div class="row" style="margin-bottom:8px">
  <input id="m-topic" type="text" style="flex:1" placeholder="노래 주제·키워드 입력 (예: 비 오는 날 따뜻한 차 한 잔, 첫사랑, 밤바다 드라이브)">
  <button type="button" class="sec" onclick="genLyrics()">✍️ 장르 맞춤 작사</button>
  <button type="button" class="primary" onclick="genFree()">🎵 0원 무료 작곡</button>
  <button type="button" class="green" onclick="dl('wav')">📥 WAV</button>
  <button type="button" class="sec" onclick="dl('mid')">🎼 MIDI</button>
</div>
<textarea id="m-lyrics" rows="5" style="width:100%;font-size:13px;line-height:1.55;margin-bottom:8px" placeholder="[1절] / [후렴] 가사를 직접 쓰거나 [✍️ 장르 맞춤 작사]를 눌러 보세요."></textarea>

<audio id="player" preload="metadata" style="display:none"></audio>
<div class="player-card">
  <div class="player-top">
    <div id="p-title" class="track-name">🎶 곡을 선택하거나 [0원 무료 작곡]을 눌러 주세요</div>
    <span id="p-stat" class="track-status">대기 중</span>
  </div>
  <div class="player-ctrl">
    <button type="button" id="p-play" class="p-btn" onclick="togglePlay()">▶ 재생</button>
    <button type="button" class="p-btn sec" onclick="stopPlay()">⏹ 정지</button>
    <button type="button" class="p-btn sec" onclick="skipSec(-5)">⏮ 5초</button>
    <button type="button" class="p-btn sec" onclick="skipSec(5)">⏭ 5초</button>
    <button type="button" id="p-loop" class="p-btn sec" onclick="toggleLoop()">🔁 반복 OFF</button>
    <div class="seek-wrap">
      <input id="p-seek" class="p-range" type="range" min="0" max="1000" value="0" oninput="seekTo(this.value)">
      <span id="p-time" class="time-txt">00:00 / 00:00</span>
    </div>
    <div class="vol-wrap">
      <span>🔊</span>
      <input id="p-vol" class="p-range" type="range" min="0" max="100" value="85" oninput="setVol(this.value)" style="width:82px">
      <span id="p-vol-txt">85%</span>
    </div>
  </div>
</div>
</div>
<div class="panel"><strong>📂 최근 생성곡 (클릭하여 바로 재생)</strong><div id="hist" style="margin-top:8px;font-size:13px"></div></div>
</div>


<div id="tab-offline" hidden>
<div class="panel">
  <div class="row" style="justify-content:space-between;flex-wrap:wrap;margin-bottom:8px">
    <strong>💿 오프라인 음악 플레이어 (내 PC 음악 파일 · 폴더 바로 재생)</strong>
    <span id="off-count" class="badge">0곡</span>
  </div>
  <div class="row" style="margin-bottom:8px;flex-wrap:wrap">
    <label class="p-btn" style="display:inline-flex;align-items:center;gap:5px;cursor:pointer">
      📁 내 PC 파일 열기 (MP3·WAV·FLAC)
      <input id="off-file-inp" type="file" accept="audio/*" multiple style="display:none" onchange="loadBrowserFiles(this.files)">
    </label>
    <label class="p-btn sec" style="display:inline-flex;align-items:center;gap:5px;cursor:pointer">
      📂 내 PC 폴더 통째로 열기
      <input id="off-dir-inp" type="file" webkitdirectory multiple style="display:none" onchange="loadBrowserFiles(this.files)">
    </label>
    <button type="button" class="sec" onclick="importGeneratedToOffline()">🎹 내가 작곡한 곡 불러오기</button>
    <button type="button" class="sec" onclick="clearBrowserOffline()">✕ 목록 비우기</button>
  </div>
  <div class="row" style="margin-bottom:10px">
    <input id="off-dir-path" type="text" style="flex:1" placeholder="PC 로컬 음악 폴더 경로 저장/스캔 (예: ~/Music 또는 /home/user/음악)">
    <button type="button" class="primary" onclick="scanLocalDir()">🔍 폴더 스캔·저장</button>
  </div>

  <audio id="off-au" preload="metadata" style="display:none"></audio>
  <div class="player-card" style="margin-bottom:10px">
    <div class="player-top">
      <div id="off-title" class="track-name">💿 재생할 오프라인 음악을 선택해 주세요</div>
      <span id="off-stat" class="track-status">대기 중</span>
    </div>
    <div class="player-ctrl">
      <button type="button" class="p-btn sec" onclick="offPrev()">⏮ 이전곡</button>
      <button type="button" id="off-play" class="p-btn" onclick="offTogglePlay()">▶ 재생</button>
      <button type="button" class="p-btn sec" onclick="offStop()">⏹ 정지</button>
      <button type="button" class="p-btn sec" onclick="offNext()">⏭ 다음곡</button>
      <button type="button" id="off-shuf" class="p-btn sec" onclick="offToggleShuffle()">🔀 셔플 OFF</button>
      <button type="button" id="off-rep" class="p-btn on" onclick="offToggleRepeat()">🔁 전체반복</button>
      <div class="seek-wrap">
        <input id="off-seek" class="p-range" type="range" min="0" max="1000" value="0" oninput="offSeek(this.value)">
        <span id="off-time" class="time-txt">00:00 / 00:00</span>
      </div>
      <div class="vol-wrap">
        <span>🔊</span>
        <input id="off-vol" class="p-range" type="range" min="0" max="100" value="85" oninput="offSetVol(this.value)" style="width:82px">
        <span id="off-vol-txt">85%</span>
      </div>
    </div>
  </div>
  <div id="off-list" style="max-height:320px;overflow:auto"></div>
</div>
</div>

<div id="tab-online" hidden>
<div class="panel">
  <div class="row" style="justify-content:space-between;flex-wrap:wrap;margin-bottom:8px">
    <strong>🌐 온라인 음악 플레이어 (실시간 오디오 스트림 · 유튜브 재생목록)</strong>
    <span id="onl-count" class="badge">0곡</span>
  </div>
  <div class="row" style="margin-bottom:8px;flex-wrap:wrap">
    <input id="onl-add-title" type="text" style="width:170px" placeholder="곡/채널 제목">
    <input id="onl-add-url" type="text" style="flex:1" placeholder="온라인 오디오(.mp3/.ogg/스트림) 또는 유튜브 URL (https://...)">
    <input id="onl-add-tag" type="text" style="width:100px" placeholder="장르/태그">
    <button type="button" class="primary" onclick="addOnlineTrack()">+ 플레이리스트 추가</button>
  </div>

  <audio id="onl-au" preload="none" style="display:none"></audio>
  <div class="player-card" style="margin-bottom:10px">
    <div class="player-top">
      <div id="onl-title" class="track-name">🌐 재생할 온라인 스트림이나 트랙을 선택해 주세요</div>
      <span id="onl-stat" class="track-status">대기 중</span>
    </div>
    <div class="player-ctrl">
      <button type="button" class="p-btn sec" onclick="onlPrev()">⏮ 이전</button>
      <button type="button" id="onl-play" class="p-btn" onclick="onlTogglePlay()">▶ 재생</button>
      <button type="button" class="p-btn sec" onclick="onlStop()">⏹ 정지</button>
      <button type="button" class="p-btn sec" onclick="onlNext()">⏭ 다음</button>
      <button type="button" id="onl-shuf" class="p-btn sec" onclick="onlToggleShuffle()">🔀 셔플 OFF</button>
      <div class="vol-wrap">
        <span>🔊</span>
        <input id="onl-vol" class="p-range" type="range" min="0" max="100" value="85" oninput="onlSetVol(this.value)" style="width:90px">
        <span id="onl-vol-txt">85%</span>
      </div>
    </div>
  </div>
  <div id="onl-list" style="max-height:320px;overflow:auto"></div>
</div>
</div>

<div id="tab-tea" hidden>
<div class="panel" style="margin-bottom:10px">
  <div class="row" style="justify-content:space-between;flex-wrap:wrap">
    <strong>🍵 차와 음악 — 언제나 즐기는 나만의 휴식 라운지</strong>
    <div class="row">
      <span class="badge">티타임 자동 정지:</span>
      <button type="button" class="chip-btn" onclick="setTeaTimer(15)">15분</button>
      <button type="button" class="chip-btn" onclick="setTeaTimer(30)">30분</button>
      <button type="button" class="chip-btn" onclick="setTeaTimer(60)">60분</button>
      <button type="button" class="chip-btn" onclick="setTeaTimer(0)">해제</button>
    </div>
  </div>
</div>
<div class="tea-grid">
  <div class="panel">
    <strong>📻 인터넷 라디오 & 국내 방송 연결</strong>
    <audio id="radio-au" preload="none" style="display:none"></audio>
    <div class="player-card" style="margin-bottom:10px">
      <div class="player-top">
        <div id="r-title" class="track-name">📻 라디오 채널을 선택해 주세요</div>
        <span id="r-stat" class="track-status">대기 중</span>
      </div>
      <div class="player-ctrl">
        <button type="button" id="r-play" class="p-btn" onclick="toggleRadio()">▶ 라디오 켜기</button>
        <button type="button" class="p-btn sec" onclick="stopRadio()">⏹ 끄기</button>
        <div class="vol-wrap"><span>🔊</span><input id="r-vol" class="p-range" type="range" min="0" max="100" value="80" oninput="setRadioVol(this.value)" style="width:90px"></div>
      </div>
    </div>
    <div id="radio-list" style="margin-bottom:10px"></div>
    <div class="row" style="margin-bottom:8px">
      <input id="r-add-name" type="text" placeholder="채널명" style="width:110px">
      <input id="r-add-url" type="text" placeholder="라디오 스트림 URL (https://...)" style="flex:1">
      <button type="button" class="sec" onclick="addRadio()">+ 추가</button>
    </div>
    <div style="font-size:12px;color:#93c5fd;margin-bottom:6px"><b>🇰🇷 국내 지상파 라디오 공식 웹 플레이어</b></div>
    <div id="kr-portals" class="row" style="flex-wrap:wrap"></div>
  </div>

  <div class="panel">
    <strong>▶️ 유튜브 음악 감상실 (URL 바로 재생 & 장르 추천)</strong>
    <div class="row" style="margin:8px 0">
      <input id="yt-inp" type="text" style="flex:1" placeholder="유튜브 URL, 영상 ID 또는 검색어 입력..." onkeydown="if(event.key==='Enter')openYtInput()">
      <button type="button" class="primary" onclick="openYtInput()">▶ 재생/검색</button>
      <button type="button" class="sec" onclick="openYtGenreSearch()">🔍 현재 장르 추천</button>
    </div>
    <div id="yt-presets" class="row" style="flex-wrap:wrap;margin-bottom:10px"></div>
    <div id="yt-wrap" class="yt-box">
      <div>🍵 차 한 잔과 함께 듣고 싶은 테마를 누르거나, 위 입력창에 유튜브 URL·검색어를 입력해 주세요.</div>
      <div style="font-size:12px;color:#94a3b8">저작권 차단 없는 유튜브 공식 플레이어 탭으로 바로 연결됩니다.</div>
    </div>
    <div class="row" style="margin-top:8px;justify-content:space-between">
      <span id="yt-now" class="badge">대기 중</span>
      <button type="button" id="yt-ext-btn" class="sec" onclick="openYtExternal()" hidden>↗ 유튜브 다시 열기</button>
    </div>
  </div>
</div>
</div>
</div>

<div id="lyria-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🎼 구글 Lyria (선택·유료 API · 캐시/예산 가드)</strong><button type="button" onclick="document.getElementById('lyria-modal').hidden=true">닫기</button></div>
<div class="row" style="margin-bottom:8px"><input id="ly-key" type="password" style="flex:1" placeholder="Gemini API 키 (ENC1 암호화 저장)"><input id="ly-bud" type="number" step="0.1" value="1.0" style="width:90px" title="일일 예산($)"><button type="button" onclick="saveLy()">키/예산 저장</button></div>
<div class="row"><input id="ly-p" type="text" style="flex:1" placeholder="추가 분위기 프롬프트 입력 (선택한 장르·가사 자동 포함)"><button type="button" class="primary" onclick="runLy()">생성</button></div></div></div>

<script>{core.COMMON_TIP_AND_HELP_JS}
const GENRE_META={_GENRE_META_JSON};
const DEFAULT_RADIOS={_DEFAULT_RADIOS_JSON};
const KR_PORTALS={_KR_PORTALS_JSON};
const YT_PRESETS={_YT_PRESETS_JSON};
let LAST_W='', LAST_M='', CUR_RADIO_URL='', CUR_YT_EXT='', TEA_TID=null, TEA_END=0;
const au=document.getElementById('player');
const rau=document.getElementById('radio-au');
au.volume=0.85; rau.volume=0.80;
function hdr(){{return {{'Content-Type':'application/json'}};}}
function swTab(name){{
  ['compose','offline','online','tea'].forEach(t=>{{
    document.getElementById('tab-'+t).hidden=(name!==t);
    document.getElementById('tbtn-'+t).classList.toggle('active',name===t);
  }});
}}
function stopAllAudioExcept(keep){{
  if(keep!=='compose'){{au.pause();syncPlayerUI();}}
  if(keep!=='radio'){{stopRadio();}}
  if(keep!=='offline'){{offAu.pause();syncOffUI();}}
  if(keep!=='online'){{onlAu.pause();syncOnlUI();}}
}}
function onGenreChange(){{
  const g=document.getElementById('m-genre').value;
  const m=GENRE_META[g];
  if(m){{
    document.getElementById('m-bpm').value=m.bpm;
    document.getElementById('m-key-badge').textContent=`${{m.key}} · ${{m.mood}}`;
  }}
}}
function fmtSec(s){{if(!isFinite(s)||s<0)return '00:00';const m=Math.floor(s/60),r=Math.floor(s%60);return String(m).padStart(2,'0')+':'+String(r).padStart(2,'0');}}
function syncPlayerUI(){{
  const pb=document.getElementById('p-play'), st=document.getElementById('p-stat');
  if(au.paused){{pb.textContent='▶ 재생';st.textContent=au.src?(au.currentTime>0?'⏸ 일시정지':'준비 완료'):'대기 중';st.className='track-status';}}
  else{{pb.textContent='⏸ 일시정지';st.textContent='🎵 재생 중';st.className='track-status playing';}}
  const dur=isFinite(au.duration)&&au.duration>0?au.duration:0;
  const cur=isFinite(au.currentTime)?au.currentTime:0;
  document.getElementById('p-time').textContent=fmtSec(cur)+' / '+fmtSec(dur);
  document.getElementById('p-seek').value=dur?Math.round((cur/dur)*1000):0;
}}
au.addEventListener('timeupdate',syncPlayerUI);
au.addEventListener('loadedmetadata',syncPlayerUI);
au.addEventListener('play',syncPlayerUI);
au.addEventListener('pause',syncPlayerUI);
au.addEventListener('ended',syncPlayerUI);
function playFile(fname,title,autoPlay){{
  if(!fname)return;
  LAST_W=fname;
  au.src='/api/m4/dl?file='+encodeURIComponent(fname);
  document.getElementById('p-title').textContent='🎵 '+(title||fname);
  syncPlayerUI();
  if(autoPlay){{stopAllAudioExcept('compose');au.play().catch(()=>{{}});}}
}}
function togglePlay(){{
  if(!au.src){{if(LAST_W)playFile(LAST_W,LAST_W,true);else toast('먼저 작곡을 실행하거나 곡을 선택하세요.');return;}}
  if(au.paused){{stopAllAudioExcept('compose');au.play().catch(e=>toast('재생 실패: '+e.message));}}else au.pause();
}}
function stopPlay(){{au.pause();au.currentTime=0;syncPlayerUI();}}
function skipSec(d){{if(!au.src)return;au.currentTime=Math.max(0,Math.min(au.duration||0,(au.currentTime||0)+d));syncPlayerUI();}}
function seekTo(v){{if(!au.duration)return;au.currentTime=(Number(v)/1000)*au.duration;syncPlayerUI();}}
function setVol(v){{au.volume=Math.max(0,Math.min(1,Number(v)/100));document.getElementById('p-vol-txt').textContent=v+'%';}}
function toggleLoop(){{au.loop=!au.loop;const b=document.getElementById('p-loop');b.textContent=au.loop?'🔁 반복 ON':'🔁 반복 OFF';b.className='p-btn '+(au.loop?'on':'sec');}}

async function genLyrics(){{
  toast('장르 맞춤 가사 작사 중...');
  const d=await apiJson('/api/m4/lyrics',{{method:'POST',headers:hdr(),body:JSON.stringify({{genre:document.getElementById('m-genre').value,topic:document.getElementById('m-topic').value}})}});
  document.getElementById('m-lyrics').value=d.lyrics||'';
  document.getElementById('m-bpm').value=d.bpm||92;
  document.getElementById('m-key-badge').textContent=`${{d.key}} · ${{d.mood}}`;
  toast(d.message);
}}
async function genFree(){{
  toast('선택한 장르·가사로 0원 무료 작곡 중...');
  const d=await apiJson('/api/m4/free',{{method:'POST',headers:hdr(),body:JSON.stringify({{genre:document.getElementById('m-genre').value,bpm:Number(document.getElementById('m-bpm').value),bars:Number(document.getElementById('m-bars').value),lyrics:document.getElementById('m-lyrics').value,topic:document.getElementById('m-topic').value}})}});
  toast(d.message);await load();if(d.wav)playFile(d.wav,d.title||d.wav,true);
}}
function dl(k){{const f=k==='wav'?LAST_W:LAST_M;if(!f){{toast('먼저 작곡을 실행하세요.');return;}}location.href='/api/m4/dl?file='+encodeURIComponent(f)+'&attach=1';}}
async function saveLy(){{await apiJson('/api/m4/lyria_cfg',{{method:'POST',headers:hdr(),body:JSON.stringify({{api_key:document.getElementById('ly-key').value,budget:Number(document.getElementById('ly-bud').value)}})}});toast('저장 완료');}}
async function runLy(){{if(!confirm("유료 API 호출 및 외부 전송을 승인합니까?"))return;try{{const d=await apiJson('/api/m4/lyria_gen',{{method:'POST',headers:hdr(),body:JSON.stringify({{approved:true,prompt:document.getElementById('ly-p').value,genre:document.getElementById('m-genre').value,lyrics:document.getElementById('m-lyrics').value}})}});toast(d.message);await load();if(d.file)playFile(d.file,d.file,true);}}catch(e){{toast(e.message);}}}}

function renderRadios(customs){{
  const list=[...DEFAULT_RADIOS,...(customs||[])];
  document.getElementById('radio-list').innerHTML=list.map(r=>`<div class="hist-row"><div><b>${{esc(r.name)}}</b> <span class="badge">${{esc(r.category||'라디오')}}</span></div><button type="button" class="p-btn" style="padding:4px 10px;font-size:12px" onclick="playRadio('${{esc(r.url)}}','${{esc(r.name)}}')">▶ 듣기</button></div>`).join('');
  document.getElementById('kr-portals').innerHTML=KR_PORTALS.map(p=>`<button type="button" class="chip-btn" onclick="window.open('${{esc(p.url)}}','_blank','noopener,noreferrer')">📻 ${{esc(p.name)}}</button>`).join('');
}}
function playRadio(url,name){{
  stopAllAudioExcept('radio');
  CUR_RADIO_URL=url;
  rau.src=url;
  document.getElementById('r-title').textContent='📻 '+name;
  document.getElementById('r-stat').textContent='연결 중...';
  rau.play().then(()=>{{document.getElementById('r-stat').textContent='📻 생방송 중';document.getElementById('r-stat').className='track-status playing';document.getElementById('r-play').textContent='⏸ 일시정지';}}).catch(()=>{{document.getElementById('r-stat').textContent='재생 불가(스트림 확인)';}});
}}
function toggleRadio(){{
  if(!CUR_RADIO_URL){{playRadio(DEFAULT_RADIOS[0].url,DEFAULT_RADIOS[0].name);return;}}
  if(rau.paused){{stopAllAudioExcept('radio');rau.play().then(()=>{{document.getElementById('r-stat').textContent='📻 생방송 중';document.getElementById('r-stat').className='track-status playing';document.getElementById('r-play').textContent='⏸ 일시정지';}}).catch(()=>{{}});}}
  else{{rau.pause();document.getElementById('r-stat').textContent='⏸ 일시정지';document.getElementById('r-stat').className='track-status';document.getElementById('r-play').textContent='▶ 라디오 켜기';}}
}}
function stopRadio(){{rau.pause();rau.removeAttribute('src');document.getElementById('r-stat').textContent='대기 중';document.getElementById('r-stat').className='track-status';document.getElementById('r-play').textContent='▶ 라디오 켜기';}}
function setRadioVol(v){{rau.volume=Math.max(0,Math.min(1,Number(v)/100));}}
async function addRadio(){{
  const name=document.getElementById('r-add-name').value.trim()||'내 라디오';
  const url=document.getElementById('r-add-url').value.trim();
  if(!url)return toast('라디오 스트림 URL을 입력해 주세요.');
  try{{await apiJson('/api/m4/radio_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{name,url}})}});document.getElementById('r-add-name').value='';document.getElementById('r-add-url').value='';toast('라디오 채널 추가됨');load();}}catch(e){{toast(e.message);}}
}}

function renderYtPresets(){{
  const box=document.getElementById('yt-presets');
  box.textContent='';
  YT_PRESETS.forEach(p=>{{
    const b=document.createElement('button');
    b.type='button'; b.className='chip-btn'; b.textContent=p.label;
    b.onclick=()=>searchYt(p.query);
    box.appendChild(b);
  }});
}}
function searchYt(q){{
  CUR_YT_EXT=q;
  document.getElementById('yt-wrap').textContent='🔍 유튜브 음악 검색: '+q;
  document.getElementById('yt-now').textContent='🔍 유튜브 검색: '+q;
  document.getElementById('yt-ext-btn').hidden=false;
  window.open('https://www.youtube.com/results?search_query='+encodeURIComponent(q),'_blank','noopener,noreferrer');
}}
function openYtInput(){{
  const v=document.getElementById('yt-inp').value.trim();
  if(!v)return toast('유튜브 검색어나 곡명을 입력해 주세요.');
  searchYt(v);
}}
function openYtGenreSearch(){{
  const g=document.getElementById('m-genre').value;
  const m=GENRE_META[g];
  searchYt((m&&m.yt_query)||g+' 명곡 모음');
}}
function openYtExternal(){{
  if(CUR_YT_EXT)window.open('https://www.youtube.com/results?search_query='+encodeURIComponent(CUR_YT_EXT),'_blank','noopener,noreferrer');
}}

function setTeaTimer(mins){{
  if(TEA_TID){{clearInterval(TEA_TID);TEA_TID=null;}}
  if(!mins){{document.getElementById('tea-timer-badge').textContent='🍵 타이머: 꺼짐';toast('타이머 해제됨');return;}}
  TEA_END=Date.now()+mins*60000;
  toast(`🍵 ${{mins}}분 후 음악이 자동 정지됩니다.`);
  const tick=()=>{{
    const rem=Math.max(0,Math.ceil((TEA_END-Date.now())/1000));
    if(rem<=0){{clearInterval(TEA_TID);TEA_TID=null;stopAllAudioExcept('');document.getElementById('tea-timer-badge').textContent='🍵 타이머: 완료';toast('🍵 티타임이 종료되어 음악을 정지했습니다.');return;}}
    const mm=Math.floor(rem/60),ss=rem%60;
    document.getElementById('tea-timer-badge').textContent=`🍵 남은 시간 ${{mm}}:${{String(ss).padStart(2,'0')}}`;
  }};
  tick();TEA_TID=setInterval(tick,1000);
}}


const offAu=document.getElementById('off-au');
const onlAu=document.getElementById('onl-au');
offAu.volume=0.85; onlAu.volume=0.85;
let OFF_BROWSER_TRACKS=[], OFF_SERVER_TRACKS=[], OFF_ALL=[], OFF_IDX=-1, OFF_SHUF=false, OFF_REP='all';
let ONL_TRACKS=[], ONL_IDX=-1, ONL_SHUF=false;

function syncOffUI(){{
  const pb=document.getElementById('off-play'), st=document.getElementById('off-stat');
  if(offAu.paused){{pb.textContent='▶ 재생';st.textContent=offAu.src?(offAu.currentTime>0?'⏸ 일시정지':'준비 완료'):'대기 중';st.className='track-status';}}
  else{{pb.textContent='⏸ 일시정지';st.textContent='💿 재생 중';st.className='track-status playing';}}
  const dur=isFinite(offAu.duration)&&offAu.duration>0?offAu.duration:0;
  const cur=isFinite(offAu.currentTime)?offAu.currentTime:0;
  document.getElementById('off-time').textContent=fmtSec(cur)+' / '+fmtSec(dur);
  document.getElementById('off-seek').value=dur?Math.round((cur/dur)*1000):0;
}}
offAu.addEventListener('timeupdate',syncOffUI);
offAu.addEventListener('loadedmetadata',syncOffUI);
offAu.addEventListener('play',syncOffUI);
offAu.addEventListener('pause',syncOffUI);
offAu.addEventListener('ended',()=>{{
  if(OFF_REP==='one'){{offAu.currentTime=0;offAu.play().catch(()=>{{}});}}
  else if(OFF_REP==='all'||OFF_IDX+1<OFF_ALL.length){{offNext();}}
  else{{syncOffUI();}}
}});

function rebuildOffList(){{
  OFF_ALL=[...OFF_BROWSER_TRACKS,...OFF_SERVER_TRACKS];
  document.getElementById('off-count').textContent=OFF_ALL.length+'곡';
  const box=document.getElementById('off-list');
  box.innerHTML=OFF_ALL.map((t,i)=>{{
    const active=(i===OFF_IDX);
    const badge=t.srcType==='browser'?'내 PC 선택':(t.srcType==='generated'?'작곡 파일':'폴더 스캔');
    return `<div class="hist-row" style="${{active?'border:1px solid #60a5fa;background:#132548':''}}"><div><strong style="color:#f8fafc">${{i+1}}. ${{esc(t.name)}}</strong> <span class="badge">${{esc(badge)}}</span> <span style="color:#94a3b8;font-size:12px">${{esc(t.meta||'')}}</span></div><button type="button" class="p-btn" style="padding:4px 10px;font-size:12px" onclick="playOffIdx(${{i}})">${{active&&!offAu.paused?'🔊 재생중':'▶ 재생'}}</button></div>`;
  }}).join('')||'<div style="color:#94a3b8;padding:8px">상단 [📁 내 PC 파일 열기] 또는 [🔍 폴더 스캔·저장]으로 음악을 불러오세요.</div>';
}}
function loadBrowserFiles(fileList){{
  const arr=Array.from(fileList||[]).filter(f=>/\\.(mp3|wav|ogg|flac|m4a|aac|opus|webm)$/i.test(f.name)||String(f.type||'').startsWith('audio/'));
  if(!arr.length)return toast('오디오 파일(MP3/WAV/FLAC 등)이 없습니다.');
  arr.sort((a,b)=>a.name.localeCompare(b.name,'ko'));
  OFF_BROWSER_TRACKS=arr.map(f=>({{
    name:f.name.replace(/\\.[^.]+$/,''),
    url:URL.createObjectURL(f),
    srcType:'browser',
    meta:(f.size/1048576).toFixed(1)+'MB',
  }}));
  rebuildOffList();
  toast(`💿 PC 음악 ${{OFF_BROWSER_TRACKS.length}}곡을 불러왔습니다.`);
  if(OFF_IDX<0&&OFF_ALL.length>0)playOffIdx(0);
}}
function clearBrowserOffline(){{
  OFF_BROWSER_TRACKS.forEach(t=>{{try{{URL.revokeObjectURL(t.url);}}catch(e){{}}}});
  OFF_BROWSER_TRACKS=[]; OFF_IDX=-1; offStop(); rebuildOffList();
}}
async function scanLocalDir(){{
  const dir=document.getElementById('off-dir-path').value.trim();
  if(!dir)return toast('로컬 음악 폴더 경로를 입력해 주세요.');
  toast('로컬 폴더 스캔 중...');
  try{{
    const d=await apiJson('/api/m4/local_scan',{{method:'POST',headers:hdr(),body:JSON.stringify({{dir}})}});
    toast(d.message);
    await load();
  }}catch(e){{toast(e.message);}}
}}
async function importGeneratedToOffline(){{
  const d=await apiJson('/api/m4/state',{{headers:hdr()}});
  const rows=d.songs_history||[];
  if(!rows.length)return toast('생성된 작곡 파일이 아직 없습니다.');
  const genTracks=rows.map(s=>({{name:s.title,url:'/api/m4/dl?file='+encodeURIComponent(s.wav),srcType:'generated',meta:s.dur||''}}));
  OFF_BROWSER_TRACKS=[...genTracks,...OFF_BROWSER_TRACKS.filter(x=>x.srcType!=='generated')];
  rebuildOffList();
  toast(`🎹 작곡한 ${{genTracks.length}}곡을 오프라인 플레이어에 추가했습니다.`);
}}
function playOffIdx(i){{
  if(i<0||i>=OFF_ALL.length)return;
  stopAllAudioExcept('offline');
  OFF_IDX=i;
  const t=OFF_ALL[i];
  offAu.src=t.url;
  document.getElementById('off-title').textContent='💿 '+t.name;
  offAu.play().then(()=>rebuildOffList()).catch(e=>toast('재생 오류: '+e.message));
  rebuildOffList();
}}
function offTogglePlay(){{
  if(!offAu.src){{if(OFF_ALL.length)playOffIdx(0);else toast('먼저 오프라인 음악을 불러오세요.');return;}}
  if(offAu.paused){{stopAllAudioExcept('offline');offAu.play().catch(()=>{{}});}}else offAu.pause();
}}
function offStop(){{offAu.pause();if(offAu.src)offAu.currentTime=0;syncOffUI();}}
function offNext(){{
  if(!OFF_ALL.length)return;
  const nxt=OFF_SHUF?Math.floor(Math.random()*OFF_ALL.length):((OFF_IDX+1)%OFF_ALL.length);
  playOffIdx(nxt);
}}
function offPrev(){{
  if(!OFF_ALL.length)return;
  const prv=OFF_SHUF?Math.floor(Math.random()*OFF_ALL.length):((OFF_IDX-1+OFF_ALL.length)%OFF_ALL.length);
  playOffIdx(prv);
}}
function offSeek(v){{if(offAu.duration)offAu.currentTime=(Number(v)/1000)*offAu.duration;syncOffUI();}}
function offSetVol(v){{offAu.volume=Math.max(0,Math.min(1,Number(v)/100));document.getElementById('off-vol-txt').textContent=v+'%';}}
function offToggleShuffle(){{OFF_SHUF=!OFF_SHUF;const b=document.getElementById('off-shuf');b.textContent=OFF_SHUF?'🔀 셔플 ON':'🔀 셔플 OFF';b.className='p-btn '+(OFF_SHUF?'on':'sec');}}
function offToggleRepeat(){{
  OFF_REP=OFF_REP==='all'?'one':(OFF_REP==='one'?'off':'all');
  const b=document.getElementById('off-rep');
  b.textContent=OFF_REP==='all'?'🔁 전체반복':(OFF_REP==='one'?'🔂 1곡반복':'➡ 반복없음');
  b.className='p-btn '+(OFF_REP==='off'?'sec':'on');
}}

function syncOnlUI(){{
  const pb=document.getElementById('onl-play'), st=document.getElementById('onl-stat');
  if(onlAu.paused){{pb.textContent='▶ 재생';st.textContent=onlAu.src?(onlAu.currentTime>0?'⏸ 일시정지':'준비 완료'):'대기 중';st.className='track-status';}}
  else{{pb.textContent='⏸ 일시정지';st.textContent='🌐 스트리밍 중';st.className='track-status playing';}}
}}
onlAu.addEventListener('play',syncOnlUI);
onlAu.addEventListener('pause',syncOnlUI);
onlAu.addEventListener('ended',()=>onlNext());

function renderOnlineList(){{
  document.getElementById('onl-count').textContent=ONL_TRACKS.length+'곡';
  document.getElementById('onl-list').innerHTML=ONL_TRACKS.map((t,i)=>{{
    const active=(i===ONL_IDX);
    const isYt=(t.kind==='youtube')||/youtu(\\.be|be\\.com)/i.test(t.url||'');
    return `<div class="hist-row" style="${{active?'border:1px solid #60a5fa;background:#132548':''}}"><div><strong style="color:#f8fafc">${{i+1}}. ${{esc(t.title)}}</strong> <span class="badge">${{esc(t.tag||(isYt?'유튜브':'스트림'))}}</span></div><div class="row"><button type="button" class="p-btn" style="padding:4px 10px;font-size:12px" onclick="playOnlIdx(${{i}})">${{isYt?'↗ 유튜브 열기':(active&&!onlAu.paused?'🔊 재생중':'▶ 재생')}}</button><button type="button" class="p-btn sec" style="padding:4px 8px;font-size:11.5px" onclick="delOnlineTrack('${{esc(t.id||'')}}')">✕</button></div></div>`;
  }}).join('');
}}
function playOnlIdx(i){{
  if(i<0||i>=ONL_TRACKS.length)return;
  const t=ONL_TRACKS[i];
  const isYt=(t.kind==='youtube')||/youtu(\\.be|be\\.com)/i.test(t.url||'');
  if(isYt){{
    ONL_IDX=i; renderOnlineList();
    window.open(t.url,'_blank','noopener,noreferrer');
    return;
  }}
  stopAllAudioExcept('online');
  ONL_IDX=i;
  onlAu.src=t.url;
  document.getElementById('onl-title').textContent='🌐 '+t.title;
  document.getElementById('onl-stat').textContent='연결 중...';
  onlAu.play().then(()=>{{syncOnlUI();renderOnlineList();}}).catch(()=>{{document.getElementById('onl-stat').textContent='스트림 연결 실패';}});
  renderOnlineList();
}}
function onlTogglePlay(){{
  if(!onlAu.src){{if(ONL_TRACKS.length)playOnlIdx(0);return;}}
  if(onlAu.paused){{stopAllAudioExcept('online');onlAu.play().catch(()=>{{}});}}else onlAu.pause();
}}
function onlStop(){{onlAu.pause();onlAu.removeAttribute('src');syncOnlUI();}}
function onlNext(){{
  const audioIdxs=ONL_TRACKS.map((t,i)=>(t.kind!=='youtube'&&!/youtu(\\.be|be\\.com)/i.test(t.url||''))?i:-1).filter(i=>i>=0);
  if(!audioIdxs.length)return;
  if(ONL_SHUF){{playOnlIdx(audioIdxs[Math.floor(Math.random()*audioIdxs.length)]);return;}}
  const pos=audioIdxs.indexOf(ONL_IDX);
  playOnlIdx(audioIdxs[(pos+1)%audioIdxs.length]);
}}
function onlPrev(){{
  const audioIdxs=ONL_TRACKS.map((t,i)=>(t.kind!=='youtube'&&!/youtu(\\.be|be\\.com)/i.test(t.url||''))?i:-1).filter(i=>i>=0);
  if(!audioIdxs.length)return;
  const pos=audioIdxs.indexOf(ONL_IDX);
  playOnlIdx(audioIdxs[(pos-1+audioIdxs.length)%audioIdxs.length]);
}}
function onlSetVol(v){{onlAu.volume=Math.max(0,Math.min(1,Number(v)/100));document.getElementById('onl-vol-txt').textContent=v+'%';}}
function onlToggleShuffle(){{ONL_SHUF=!ONL_SHUF;const b=document.getElementById('onl-shuf');b.textContent=ONL_SHUF?'🔀 셔플 ON':'🔀 셔플 OFF';b.className='p-btn '+(ONL_SHUF?'on':'sec');}}
async function addOnlineTrack(){{
  const title=document.getElementById('onl-add-title').value.trim();
  const url=document.getElementById('onl-add-url').value.trim();
  const tag=document.getElementById('onl-add-tag').value.trim();
  if(!url)return toast('온라인 음악 또는 유튜브 URL을 입력해 주세요.');
  try{{
    await apiJson('/api/m4/online_add',{{method:'POST',headers:hdr(),body:JSON.stringify({{title,url,tag}})}});
    document.getElementById('onl-add-title').value='';
    document.getElementById('onl-add-url').value='';
    document.getElementById('onl-add-tag').value='';
    toast('온라인 플레이리스트에 추가되었습니다.');
    load();
  }}catch(e){{toast(e.message);}}
}}
async function delOnlineTrack(tid){{
  await apiJson('/api/m4/online_del',{{method:'POST',headers:hdr(),body:JSON.stringify({{id:tid}})}});
  load();
}}

async function load(initial=false){{
  const d=await apiJson('/api/m4/state',{{headers:hdr()}});
  if(d.genre&&GENRE_META[d.genre])document.getElementById('m-genre').value=d.genre;
  if(d.bpm)document.getElementById('m-bpm').value=d.bpm;
  if(d.bars)document.getElementById('m-bars').value=d.bars;
  if(initial){{document.getElementById('m-topic').value='';document.getElementById('m-lyrics').value='';}}
  else {{if(d.topic)document.getElementById('m-topic').value=d.topic;if(d.lyrics)document.getElementById('m-lyrics').value=d.lyrics;}}
  onGenreChange();
  if(!initial){{LAST_W=d.last_wav||'';LAST_M=d.last_mid||'';if(LAST_W&&!au.src)playFile(LAST_W,LAST_W,false);}}
  else {{LAST_W='';LAST_M='';}}
  const rows=(d.songs_history||[]);
  document.getElementById('hist').innerHTML=rows.map(s=>`<div class="hist-row"><div><strong style="color:#f8fafc">${{esc(s.title)}}</strong> <span class="badge">${{esc(s.dur)}}</span> <span style="color:#93c5fd;font-size:12px">${{esc(s.wav)}}</span></div><button type="button" class="p-btn" style="padding:5px 11px;font-size:12px" onclick="playFile('${{esc(s.wav)}}','${{esc(s.title)}}',true)">▶ 재생</button></div>`).join('')||'<div style="color:#94a3b8">아직 생성된 곡이 없습니다.</div>';
  renderRadios(d.custom_radios||[]);
  renderYtPresets();
  if(d.local_music_dir)document.getElementById('off-dir-path').value=d.local_music_dir;
  OFF_SERVER_TRACKS=(d.local_tracks||[]).map((t,idx)=>({{
    name:t.name||t.filename,
    url:'/api/m4/local_stream?idx='+idx,
    srcType:'server',
    meta:(t.ext||'')+' '+(t.size_kb?Math.round(t.size_kb/1024*10)/10+'MB':''),
  }}));
  rebuildOffList();
  ONL_TRACKS=(d.online_tracks&&d.online_tracks.length)?d.online_tracks:{_DEFAULT_ONLINE_TRACKS_JSON};
  renderOnlineList();
}}
load(true);
</script></body></html>"""

class M4Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8" if "text" in ctype or "json" in ctype else ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code: int, obj: dict, cookie: str = ""):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        u = urlsplit(self.path)
        if u.path == "/":
            page = core.inject_help_and_tip(HTML_M4, "모듈 4 · AI 음악 & 차와 음악", [
                "한국 가요 12개 장르를 선택하면 음계·코드진행·리듬·비브라토·가사 문체까지 반영되어 0원 무료 작사·작곡(WAV/MIDI)이 실행됩니다.",
                "[💿 오프라인 음악 플레이어]에서 PC 음악 파일/폴더를 바로 재생하고 폴더 경로 스캔·저장 및 구간 이동이 가능합니다.",
                "[🌐 온라인 음악 플레이어]와 [🍵 차와 음악]에서 실시간 라디오·국내 지상파(KBS/MBC/SBS/EBS)·유튜브·티타임 타이머를 이용할 수 있습니다.",
                "선택형 유료 구글 Lyria(lyria-4 / lyria-3.5 등)는 SHA-256 캐시와 일일 예산 가드로 보호됩니다.",
            ])
            return self._reply(200, page, "text/html")
        if u.path == "/api/m4/state":
            with LOCK:
                st = _load_state()
            st.pop("lyria_api_key_enc", None)
            return self._json(200, {"ok": True, **st})
        if u.path == "/api/m4/dl":
            qs = parse_qs(u.query)
            fname = Path((qs.get("file") or [""])[0]).name
            fp = OUT_MUSIC_DIR / fname
            if not fname or not fp.exists():
                return self._reply(404, "파일 없음", "text/plain")
            raw = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav" if fname.endswith(".wav") else "audio/midi")
            if (qs.get("attach") or ["0"])[0] == "1":
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if u.path == "/api/m4/local_stream":
            qs = parse_qs(u.query)
            try:
                idx = int((qs.get("idx") or ["-1"])[0])
            except Exception:
                idx = -1
            with LOCK:
                tracks = list(_load_state().get("local_tracks") or [])
            if idx < 0 or idx >= len(tracks):
                return self._reply(404, "트랙 없음", "text/plain")
            fp = Path(tracks[idx].get("path") or "")
            if not fp.exists() or not fp.is_file() or fp.suffix.lower() not in AUDIO_EXTS:
                return self._reply(404, "오디오 파일 없음", "text/plain")
            total = fp.stat().st_size
            ctype = _audio_mime(fp.suffix)
            rng = self.headers.get("Range") or ""
            m_r = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m_r:
                start = int(m_r.group(1)) if m_r.group(1) else 0
                end = int(m_r.group(2)) if m_r.group(2) else total - 1
                end = min(end, total - 1)
                if start > end or start >= total:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{total}")
                    self.end_headers()
                    return
                length = end - start + 1
                with fp.open("rb") as f:
                    f.seek(start)
                    chunk = f.read(length)
                self.send_response(206)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
                self.send_header("Content-Length", str(len(chunk)))
                self.end_headers()
                self.wfile.write(chunk)
                return
            raw = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m4/lyrics":
                return self._json(200, generate_genre_lyrics(body.get("genre", ""), body.get("topic", "")))
            if p == "/api/m4/free":
                return self._json(200, generate_free_song(body.get("genre", ""), int(body.get("bpm") or 0), int(body.get("bars") or 0), body.get("lyrics", ""), body.get("topic", "")))
            if p == "/api/m4/radio_add":
                r_url = str(body.get("url") or "").strip()
                r_name = str(body.get("name") or "내 라디오").strip()[:40]
                ok_u, err_u = core.is_safe_public_url(r_url)
                if not ok_u:
                    return self._json(400, {"ok": False, "error": err_u or "허용되지 않는 URL"})
                with LOCK:
                    st = _load_state()
                    cr = list(st.get("custom_radios") or [])
                    cr.append({"name": "📻 " + r_name, "url": r_url, "category": "사용자 추가"})
                    st["custom_radios"] = cr[-15:]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/local_scan":
                r = scan_local_music_dir(body.get("dir", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m4/online_add":
                o_url = str(body.get("url") or "").strip()
                o_tit = str(body.get("title") or "").strip()[:60]
                o_tag = str(body.get("tag") or "").strip()[:20]
                ok_u, err_u = core.is_safe_public_url(o_url)
                if not ok_u:
                    return self._json(400, {"ok": False, "error": err_u or "허용되지 않는 URL"})
                is_yt = bool(re.search(r"youtu(\.be|be\.com)", o_url, re.I))
                with LOCK:
                    st = _load_state()
                    ot = list(st.get("online_tracks") or list(DEFAULT_ONLINE_TRACKS))
                    ot.insert(0, {
                        "id": "onl-" + uuid.uuid4().hex[:6],
                        "title": o_tit or ("유튜브 음악" if is_yt else "온라인 스트림"),
                        "url": o_url,
                        "kind": "youtube" if is_yt else "audio",
                        "tag": o_tag or ("유튜브" if is_yt else "스트림"),
                    })
                    st["online_tracks"] = ot[:40]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/online_del":
                tid = str(body.get("id") or "").strip()
                with LOCK:
                    st = _load_state()
                    ot = list(st.get("online_tracks") or list(DEFAULT_ONLINE_TRACKS))
                    st["online_tracks"] = [x for x in ot if x.get("id") != tid]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/lyria_cfg":
                with LOCK:
                    st = _load_state()
                    if body.get("api_key"):
                        st["lyria_api_key_enc"] = core.vault_encrypt(str(body["api_key"]).strip())
                    if body.get("budget"):
                        st["lyria_daily_budget_usd"] = max(0.05, float(body["budget"]))
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m4/lyria_gen":
                r = generate_lyria_optimized(body.get("prompt", ""), body.get("model", ""), bool(body.get("force_new")), body.get("genre", ""), body.get("lyrics", ""), approved=body.get("approved") is True)
                return self._json(200 if r.get("ok") else 400, r)
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 4")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    OUT_MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M4Handler)
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M4 v{M4_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
