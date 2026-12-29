# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 1 · 통합검색 · 웹 문서 수집 · 5슬롯 논리연산 (new_koogle_m1_portal.py, 포트 8891)
================================================================================
- 개인 전용 로컬 호스트(127.0.0.1:8891) 단독 실행
- k19.py 통합 결과 창(탭1 기본 사이트 검색 Google/Yahoo/Edge · 탭2 검색결과 12건 P1~ 페이지네이션) 복원
- 크로니엄(Chromium) Omnibox 스코프 검색(@슬롯 · @히스토리 · @감시) 및 URL 사전검사
- SQLite FTS5 + BM25 고속 색인 · 5슬롯(A~E) 담기/비우기 & 자카드 유사도 상세 해설 · 모듈 5 보안 연계
- 사설망(SSRF) 차단 공개 웹 문서/링크 수집 · 주간(7일)/월간(30일) 감시 링크 자동 갱신
================================================================================
"""

import argparse
import gzip
import hashlib
import html as html_lib
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import urllib.error
import unicodedata
import email.utils
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import new_koogle_core as core
import new_koogle_updates as updates

M1_VERSION = "2.5.7-v39.4"
DEFAULT_PORT = core.PORTS["m1"]
STATE_PATH = core.BASE_DIR / "new_koogle_m1_state.json"
DB_PATH = core.BASE_DIR / "new_koogle_m1.sqlite3"
LOCK = threading.Lock()
SERVER_REF = {"server": None}

DEFAULT_WATCH_LINKS = [
    {"title": "Python 공식 문서 (3.12)", "url": "https://docs.python.org/3/", "category": "개발"},
    {"title": "SQLite FTS5 공식 문서", "url": "https://www.sqlite.org/fts5.html", "category": "데이터베이스"},
    {"title": "Chromium Design Documents", "url": "https://www.chromium.org/developers/design-documents/", "category": "브라우저"},
]


def _init_db() -> None:
    with core.make_sqlite_conn(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS docs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, url TEXT UNIQUE, body TEXT,
                fetched_at TEXT, sha256 TEXT
            )"""
        )
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(title, body, content='docs', content_rowid='id')")
        conn.commit()


def _default_state() -> dict:
    return {
        "default_site": "google",
        "cse_url": "",
        "recent_queries": [],
        "slots": {k: {"title": "", "url": "", "text": "", "updated_at": ""} for k in ("A", "B", "C", "D", "E")},
        "last_results": [],
        "last_related_results": [],
        "last_engine_note": "",
        "last_search_scope": "",
        "last_query": "",
        "watch_links": DEFAULT_WATCH_LINKS,
        "chat_history": [],
        "ai_mode": "local_only",
        "ollama_model": "gemma3:4b",
        "gemini_model": "gemini-3.5-flash-lite",
        "gemini_api_key_enc": "",
    }


def _load_state() -> dict:
    st = _default_state()
    saved = core.read_json_safe(STATE_PATH, {})
    for k, v in saved.items():
        st[k] = v
    if "slots" not in st or not isinstance(st["slots"], dict):
        st["slots"] = _default_state()["slots"]
    for k in ("A", "B", "C", "D", "E"):
        st["slots"].setdefault(k, {"title": "", "url": "", "text": "", "updated_at": ""})
    return st


def _save_state(st: dict) -> None:
    core.atomic_write_json(STATE_PATH, st)


def reset_startup_workspace() -> None:
    """Reset transient workspace only; preserve a private recovery snapshot."""
    with LOCK:
        if STATE_PATH.exists():
            # Fail closed on unreadable state instead of overwriting it.
            saved = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if not isinstance(saved, dict):
                raise ValueError("Invalid workspace state")
        st = _load_state()
        defaults = _default_state()
        keys = ("slots", "last_results", "last_related_results", "last_engine_note", "last_search_scope", "last_query", "chat_history")
        if any(st.get(k) != defaults[k] for k in keys):
            backup = STATE_PATH.with_name(STATE_PATH.stem + "_workspace_backup.json")
            core.atomic_write_json(backup, {k: st.get(k) for k in keys})
            for k in keys:
                st[k] = defaults[k]
            _save_state(st)


_DANGEROUS_EXTS = (".exe", ".bat", ".cmd", ".scr", ".vbs", ".ps1", ".msi", ".dll", ".hta")


_JS_NOISE_RE = re.compile(
    r'(?:"use strict"|\'use strict\'|DotsSplashUi|default_DotsSplash|function\s*\(|'
    r'\bvar\s+window\s*=|\btypeof\s+[a-zA-Z_$]|Copyright\s+Google\s+LLC|'
    r'All\s+Rights\s+Reserved|window\.__|document\.createElement|'
    r'\breturn\s+function\b|=>\s*\{|\}\s*\)\s*\(\s*this\s*\))',
    re.I,
)


def _is_js_noise(text: str) -> bool:
    s = (text or "").strip()
    if not s:
        return False
    if _JS_NOISE_RE.search(s):
        return True
    # 기호({}, ;, =, ()) 비율이 비정상적으로 높으면 코드/스크립트 조각으로 간주
    sym_cnt = sum(s.count(c) for c in "{};=()")
    if len(s) >= 25 and sym_cnt >= 6 and (sym_cnt / len(s)) > 0.12:
        return True
    return False


def _strip_html(raw_html: str) -> tuple[str, str]:
    """크로니엄 렌더러 격리 참고: 위험 태그·미완결 스크립트·네비게이션·주석을 제거한 순수 텍스트만 추출."""
    m_t = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.I | re.S)
    title = html_lib.unescape(re.sub(r"\s+", " ", m_t.group(1)).strip()) if m_t else "제목 없음"
    cleaned = re.sub(r"<!--.*?-->", " ", raw_html, flags=re.S)
    cleaned = re.sub(
        r"<(script|style|noscript|iframe|object|embed|svg|form|nav|header|footer|aside)[^>]*>.*?</\1>",
        " ",
        cleaned,
        flags=re.I | re.S,
    )
    # 대용량 페이지가 중간에 잘려 닫는 태그(</script> 등)가 없는 미완결 스크립트/스타일 블록도 끝까지 제거
    cleaned = re.sub(r"<(script|style|noscript|svg)[^>]*>.*", " ", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"<(meta|link|base|input)[^>]*>", " ", cleaned, flags=re.I)
    cleaned = re.sub(r"(?:javascript|vbscript|data:text/html)\s*:", " ", cleaned, flags=re.I)
    # <article> 또는 <main> 본문이 충분하면 메뉴 잡음을 줄이기 위해 본문 영역 우선
    m_art = re.search(r"<article[^>]*>(.*?)</article>", cleaned, flags=re.I | re.S)
    if not m_art:
        m_art = re.search(r"<main[^>]*>(.*?)</main>", cleaned, flags=re.I | re.S)
    target_html = m_art.group(1) if m_art else cleaned
    target_html = re.sub(r"</?(p|div|li|br|h[1-6]|tr)[^>]*>", "\n", target_html, flags=re.I)
    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", target_html))
    lines = []
    for ln in text.splitlines():
        ln2 = re.sub(r"[ \t]+", " ", ln).strip()
        if ln2 and not _is_js_noise(ln2):
            lines.append(ln2)
    text = "\n".join(lines).strip()
    if len(text) < 120 and m_art:
        fallback_raw = re.sub(r"</?(p|div|li|br|h[1-6]|tr)[^>]*>", "\n", cleaned, flags=re.I)
        fallback_txt = html_lib.unescape(re.sub(r"<[^>]+>", " ", fallback_raw))
        fb_lines = [re.sub(r"[ \t]+", " ", x).strip() for x in fallback_txt.splitlines()]
        text = "\n".join(x for x in fb_lines if x and not _is_js_noise(x)).strip()
    return title[:180], text[:45000]


def _fetch_clean_web_text(url: str, timeout: int = 8) -> tuple[str, str]:
    """위키백과 공식 Extracts API 우선 사용 및 일반 웹페이지 정제 추출."""
    u_sp = urlsplit(url)
    host_l = (u_sp.hostname or "").lower()
    # Google News RSS 리디렉션 페이지는 JS 껍데기뿐이므로 HTML 스크래핑 생략
    if host_l == "news.google.com" or host_l.endswith(".news.google.com"):
        return "", ""
    # 위키백과 문서: 네비게이션/표 잡음 없이 공식 API로 도입부+본문 추출
    m_wiki = re.match(r"^([a-z]{2,3})\.wikipedia\.org$", host_l)
    if m_wiki and (u_sp.path or "").startswith("/wiki/"):
        lang = m_wiki.group(1)
        page_title = urllib.parse.unquote((u_sp.path or "")[6:]).replace("_", " ").strip()
        if page_title:
            try:
                api_u = urllib.parse.urlunsplit((
                    "https", f"{lang}.wikipedia.org", "/w/api.php",
                    urllib.parse.urlencode({
                        "action": "query",
                        "prop": "extracts",
                        "explaintext": 1,
                        "exsectionformat": "plain",
                        "titles": page_title,
                        "format": "json",
                        "utf8": 1,
                    }), "",
                ))
                req = urllib.request.Request(api_u, headers={"User-Agent": "NewKOOGLE-Desktop/2.4 (local-search)"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read(800_000).decode("utf-8", errors="ignore"))
                pages = (data.get("query") or {}).get("pages") or {}
                for _, pinfo in pages.items():
                    ext = (pinfo.get("extract") or "").strip()
                    tit = (pinfo.get("title") or page_title).strip()
                    if ext:
                        return tit[:180], ext[:45000]
            except Exception:
                pass
    raw = _decode_web_bytes(core.safe_fetch_url_bytes(url, timeout=timeout, max_bytes=1_500_000))
    return _strip_html(raw)


def _safe_browsing_precheck(url: str) -> dict:
    """Chromium Safe Browsing 스타일 URL 해시 프리픽스 + 피싱·위험 확장자 사전 검사."""
    ok_u, err_u = core.is_safe_public_url(url)
    prefix = hashlib.sha256((url or "").strip().encode("utf-8")).hexdigest()[:8]
    if not ok_u:
        return {"ok": False, "level": "차단", "reason": err_u, "prefix": prefix}
    u = urlsplit(url)
    host = (u.hostname or "").lower()
    path_l = (u.path or "").lower()
    warns = []
    if "@" in u.netloc:
        warns.append("사용자정보(@) 포함 위장 URL 주의")
    if "xn--" in host:
        warns.append("Punycode(xn--) IDN 유사도메인 주의")
    if host.count("-") >= 4:
        warns.append("다중 하이픈 의심 도메인 주의")
    if u.port and u.port not in (80, 443):
        warns.append(f"비표준 포트(:{u.port}) 주의")
    if any(path_l.endswith(ext) for ext in _DANGEROUS_EXTS):
        return {
            "ok": False,
            "level": "차단",
            "reason": "실행·스크립트 파일 직접 수집 차단",
            "prefix": prefix,
        }
    return {"ok": True, "level": "주의" if warns else "안전", "warnings": warns, "prefix": prefix}


def _decode_web_bytes(raw_bytes: bytes, content_type: str = "") -> str:
    data = raw_bytes or b""
    if data[:2] == b"\x1f\x8b":
        try:
            data = gzip.decompress(data)
        except Exception:
            pass
    enc = ""
    m_ct = re.search(r"charset\s*=\s*['\"]?([A-Za-z0-9_\-]+)", content_type or "", flags=re.I)
    if m_ct:
        enc = m_ct.group(1).strip().lower()
    if not enc:
        head = data[:4096].decode("ascii", errors="ignore")
        m_meta = re.search(r"charset\s*=\s*['\"]?([A-Za-z0-9_\-]+)", head, flags=re.I)
        if m_meta:
            enc = m_meta.group(1).strip().lower()
    if enc in ("ks_c_5601-1987", "ksc5601", "euc-kr", "euckr"):
        enc = "cp949"
    candidates = ([enc] if enc else []) + ["utf-8", "cp949", "latin-1"]
    for c in candidates:
        try:
            return data.decode(c)
        except Exception:
            continue
    return data.decode("utf-8", errors="ignore")


def _looks_like_url(raw: str) -> bool:
    s = (raw or "").strip()
    if not s or " " in s or "\t" in s:
        return False
    if s.lower().startswith(("http://", "https://")):
        return True
    # 스킴 없이 입력된 도메인/한글 도메인/경로 판별 (예: naver.com, 한글.한국, ko.wikipedia.org/wiki/이재명)
    host_part = s.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    return bool(re.match(r"^[A-Za-z0-9가-힣\-]+(?:\.[A-Za-z0-9가-힣\-]+)+(?::\d{1,5})?$", host_part))


def _normalize_public_url(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if not s.lower().startswith(("http://", "https://")):
        s = "https://" + s
    try:
        sp = urlsplit(s)
        host = (sp.hostname or "").strip()
        if not host:
            return s
        try:
            ascii_host = host.encode("idna").decode("ascii")
        except Exception:
            ascii_host = host
        netloc = ascii_host
        if sp.port:
            netloc = f"{ascii_host}:{sp.port}"
        if sp.username:
            auth = urllib.parse.quote(sp.username, safe="")
            if sp.password:
                auth += ":" + urllib.parse.quote(sp.password, safe="")
            netloc = f"{auth}@{netloc}"
        path = urllib.parse.quote(urllib.parse.unquote(sp.path or ""), safe="/%:@&=+$,;-._~!*()'[]")
        query = urllib.parse.quote(urllib.parse.unquote(sp.query or ""), safe="=&+%:@/$,;-._~!*()'[]?")
        frag = urllib.parse.quote(urllib.parse.unquote(sp.fragment or ""), safe="-._~")
        return urllib.parse.urlunsplit((sp.scheme.lower(), netloc, path, query, frag))
    except Exception:
        return s


def fetch_and_index_url(url: str) -> dict:
    url = _normalize_public_url(url)
    pre = _safe_browsing_precheck(url)
    if not pre.get("ok"):
        return {"ok": False, "error": pre.get("reason", "허용되지 않는 URL")}
    try:
        title, body = _fetch_clean_web_text(url, timeout=12)
        if not body:
            return {"ok": False, "error": "본문 텍스트를 추출하지 못했습니다."}
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        with core.make_sqlite_conn(DB_PATH) as conn:
            old = conn.execute("SELECT id, sha256 FROM docs WHERE url=?", (url,)).fetchone()
            changed = (not old) or (old["sha256"] != digest)
            if old:
                conn.execute("UPDATE docs SET title=?, body=?, fetched_at=?, sha256=? WHERE id=?", (title, body, now, digest, old["id"]))
                conn.execute("INSERT INTO docs_fts(docs_fts, rowid, title, body) VALUES('delete', ?, ?, ?)", (old["id"], title, body))
                conn.execute("INSERT INTO docs_fts(rowid, title, body) VALUES(?, ?, ?)", (old["id"], title, body))
            else:
                cur = conn.execute("INSERT INTO docs(title,url,body,fetched_at,sha256) VALUES(?,?,?,?,?)", (title, url, body, now, digest))
                conn.execute("INSERT INTO docs_fts(rowid, title, body) VALUES(?, ?, ?)", (cur.lastrowid, title, body))
            conn.commit()
        return {
            "ok": True,
            "title": title,
            "url": url,
            "changed": changed,
            "chars": len(body),
            "preview": body[:320],
            "body": body,
            "safety": pre,
        }
    except Exception as e:
        return {"ok": False, "error": f"수집 실패: {e}"}


def collect_public_web_input(raw_input: str) -> dict:
    """URL(한글 도메인/경로 포함) 또는 한글 키워드를 입력받아 다이렉트로 공개 웹 문서를 수집·색인합니다."""
    raw = (raw_input or "").strip()
    if not raw:
        return {"ok": False, "error": "수집할 공개 웹 URL 또는 한글 검색어를 입력하세요."}
    if _looks_like_url(raw):
        return fetch_and_index_url(raw)

    with LOCK:
        st = _load_state()
        active_site = (st.get("default_site") or "google").lower()

    rows, engine_note = search_public_web(raw, limit=12, site=active_site)
    if not rows:
        return {"ok": False, "error": f"'{raw}'에 대한 공개 웹 문서를 찾지 못했습니다. ({engine_note})"}

    readable = [r for r in rows if "news.google.com" not in (r.get("url") or "").lower()]
    targets = (readable or rows)[:3]

    from concurrent.futures import ThreadPoolExecutor
    collected = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(fetch_and_index_url, t["url"]) for t in targets if t.get("url")]
        for fut in futs:
            try:
                res = fut.result(timeout=10)
                if res.get("ok"):
                    collected.append(res)
            except Exception:
                pass

    with LOCK:
        st = _load_state()
        rq = [x for x in st.get("recent_queries", []) if x != raw]
        st["recent_queries"] = ([raw] + rq)[:20]
        st["last_results"] = rows[:60]
        st["last_related_results"] = []
        st["last_engine_note"] = engine_note
        st["last_search_scope"] = "keyword_direct"
        st["last_query"] = raw
        _save_state(st)

    total_chars = sum(int(c.get("chars") or 0) for c in collected)
    first_title = (collected[0].get("title") if collected else rows[0].get("title")) or raw
    if collected:
        msg = f"🌐 '{raw}' 다이렉트 수집·색인 완료 ({len(collected)}건, 총 {total_chars}자)"
    else:
        msg = f"🔍 '{raw}' 공개 웹 {len(rows)}건 연결 완료 (목록에서 개별 링크를 확인해 주세요)"
    return {
        "ok": True,
        "mode": "keyword_direct",
        "query": raw,
        "title": first_title,
        "chars": total_chars,
        "collected_count": len(collected),
        "rows": rows[:60],
        "engine_note": engine_note,
        "message": msg,
    }


def _recency_score(fetched_at: str) -> float:
    """발행일/수집일 기반 최신성 가산점 (최근 기사일수록 최상위 배치)."""
    s = (fetched_at or "").strip()
    if not s or s in ("-", "실시간 웹", "실시간 크롤링"):
        return 2.0 if "실시간" in s else 0.0
    dt = None
    try:
        dt = email.utils.parsedate_to_datetime(s)
    except Exception:
        pass
    if dt is None:
        m = re.search(r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})", s)
        if m:
            try:
                dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc)
            except Exception:
                dt = None
    if dt is None:
        return 0.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0)
    if age_days <= 7:
        return 12.0
    if age_days <= 30:
        return 8.0
    if age_days <= 90:
        return 5.0
    if age_days <= 365:
        return 2.5
    return 0.5


def _hqp_score_row(query: str, row: dict) -> float:
    """크로니엄 HQP(HistoryQuickProvider) 스타일 제목·URL·본문·전체구문 가중 점수화."""
    q_l = (query or "").strip().lower()
    if not q_l:
        return 0.0
    tit = (row.get("title") or "").lower()
    url = (row.get("url") or "").lower()
    snip = (row.get("snippet") or "").lower()
    score = 0.0
    if q_l in tit:
        score += 6.0
    if q_l in url:
        score += 3.5
    if q_l in snip:
        score += 2.0
    toks = [t for t in re.findall(r"[가-힣A-Za-z0-9]{1,}", q_l)]
    matched = 0
    for t in toks:
        hit = False
        if t in tit:
            score += 4.0
            hit = True
        if t in url:
            score += 2.0
            hit = True
        if t in snip:
            score += 1.0
            hit = True
        if hit:
            matched += 1
    if toks and matched == len(toks):
        score += 5.0
    return score


def search_local_fts(query: str, limit: int = 36) -> list[dict]:
    q = re.sub(r"[^\w가-힣\s]", " ", (query or "").strip())
    if not q:
        with core.make_sqlite_conn(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT id, title, url, substr(body,1,260) AS snippet, fetched_at FROM docs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
    tokens = [t for t in q.split() if len(t) >= 1][:8]
    fts_and = " AND ".join(f'"{t}"' for t in tokens)
    fts_or = " OR ".join(f'"{t}"' for t in tokens)
    merged: dict[int, dict] = {}
    with core.make_sqlite_conn(DB_PATH) as conn:
        for fq in (fts_and, fts_or):
            if not fq:
                continue
            try:
                rows = conn.execute(
                    "SELECT d.id, d.title, d.url, substr(d.body,1,260) AS snippet, d.fetched_at "
                    "FROM docs_fts JOIN docs d ON docs_fts.rowid = d.id WHERE docs_fts MATCH ? ORDER BY bm25(docs_fts) LIMIT ?",
                    (fq, limit),
                ).fetchall()
                for r in rows:
                    d = dict(r)
                    merged.setdefault(d["id"], d)
            except Exception:
                pass
        if not merged and tokens:
            rows = conn.execute(
                "SELECT id, title, url, substr(body,1,260) AS snippet, fetched_at FROM docs WHERE body LIKE ? OR title LIKE ? OR url LIKE ? LIMIT ?",
                (f"%{tokens[0]}%", f"%{tokens[0]}%", f"%{tokens[0]}%", limit),
            ).fetchall()
            for r in rows:
                d = dict(r)
                merged.setdefault(d["id"], d)
    ranked = sorted(merged.values(), key=lambda x: _hqp_score_row(query, x), reverse=True)
    return ranked[:limit]


def _unwrap_yahoo_url(href: str) -> str:
    u = html_lib.unescape((href or "").strip())
    m = re.search(r"/RU=([^/]+)/RK=", u)
    if m:
        try:
            return urllib.parse.unquote(m.group(1))
        except Exception:
            pass
    return u


def _clean_tag_text(raw_html: str) -> str:
    txt = raw_html or ""
    for _ in range(2):
        txt = re.sub(r"<[^>]+>", " ", txt)
        txt = html_lib.unescape(txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _parse_bing_html(raw_html: str, limit: int = 12) -> list[dict]:
    items = []
    blocks = re.findall(r'<li[^>]*class="[^"]*b_algo[^"]*"[^>]*>(.*?)</li>', raw_html, flags=re.I | re.S)
    for blk in blocks:
        m_a = re.search(r'<h2[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, flags=re.I | re.S)
        if not m_a:
            continue
        url = html_lib.unescape(m_a.group(1)).strip()
        title = _clean_tag_text(m_a.group(2))
        m_p = re.search(r"<p[^>]*>(.*?)</p>", blk, flags=re.I | re.S)
        snip = _clean_tag_text(m_p.group(1)) if m_p else ""
        if url.startswith(("http://", "https://")) and title:
            items.append({"source": "Edge/Bing", "title": title, "url": url, "snippet": snip})
        if len(items) >= limit:
            break
    return items


def _parse_yahoo_html(raw_html: str, limit: int = 12) -> list[dict]:
    items = []
    blocks = re.findall(r'<div[^>]*class="[^"]*\balgo\b[^"]*"[^>]*>(.*?)</div>\s*</div>', raw_html, flags=re.I | re.S)
    if not blocks:
        blocks = re.findall(r'<li[^>]*>.*?<h3[^>]*class="[^"]*title[^"]*"[^>]*>.*?</li>', raw_html, flags=re.I | re.S)
    for blk in blocks:
        m_a = re.search(r'<h3[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, flags=re.I | re.S)
        if not m_a:
            continue
        url = _unwrap_yahoo_url(m_a.group(1))
        title = _clean_tag_text(m_a.group(2))
        m_p = re.search(r'<p[^>]*class="[^"]*fz-ms[^"]*"[^>]*>(.*?)</p>', blk, flags=re.I | re.S)
        if not m_p:
            m_p = re.search(r"<p[^>]*>(.*?)</p>", blk, flags=re.I | re.S)
        snip = _clean_tag_text(m_p.group(1)) if m_p else ""
        if url.startswith(("http://", "https://")) and title:
            items.append({"source": "Yahoo", "title": title, "url": url, "snippet": snip})
        if len(items) >= limit:
            break
    return items


def _parse_ddg_html(raw_html: str, limit: int = 12) -> list[dict]:
    items = []
    links = re.findall(r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw_html, flags=re.I | re.S)
    snips = re.findall(r'<a[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</a>', raw_html, flags=re.I | re.S)
    for idx, (href, tit_html) in enumerate(links):
        u = html_lib.unescape(href).strip()
        if u.startswith("//"):
            u = "https:" + u
        m_uddg = re.search(r"[?&]uddg=([^&]+)", u)
        if m_uddg:
            u = urllib.parse.unquote(m_uddg.group(1))
        title = _clean_tag_text(tit_html)
        snip = _clean_tag_text(snips[idx]) if idx < len(snips) else ""
        if u.startswith(("http://", "https://")) and title:
            items.append({"source": "DuckDuckGo", "title": title, "url": u, "snippet": snip})
        if len(items) >= limit:
            break
    return items

def _parse_rss_xml(raw_xml: str, source_label: str, limit: int = 12) -> list[dict]:
    import xml.etree.ElementTree as ET
    items = []
    if not raw_xml or "<" not in raw_xml:
        return items
    try:
        root = ET.fromstring(raw_xml.strip())
    except Exception:
        return items
    for item in root.findall(".//item"):
        title = _clean_tag_text(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        desc = _clean_tag_text(item.findtext("description") or "")
        pub = (item.findtext("pubDate") or "").strip()[:25]
        if link.startswith(("http://", "https://")) and title:
            items.append({
                "source": source_label,
                "title": title[:180],
                "url": link,
                "snippet": desc[:260] or f"{source_label} 검색 결과",
                "fetched_at": pub or "실시간 웹",
            })
        if len(items) >= limit:
            break
    return items


_NL_Q_FILLERS = {
    "미치는", "미치", "대한", "관한", "관련", "어떻게", "무엇", "무엇인가", "무엇인가요",
    "인가요", "할까요", "있나요", "있을까", "있을까요", "알려줘", "설명해줘",
    "설명", "이유", "왜", "얼마나", "어때", "어떻", "정도", "등의", "같은",
    "것을", "것이", "하는", "되는", "된다", "올라간다", "올라가는지", "인하여",
    "통해", "따른", "위해", "대해",
}


def _extract_search_keywords(query: str) -> tuple[str, str]:
    """자연어 질문에서 검색엔진·위키백과용 핵심 키워드 쿼리(전체 키워드, 3어절 핵심)를 추출."""
    raw = re.sub(r"[?!.,~()\[\]{}]+", " ", (query or "").strip())
    raw = re.sub(r"\s+", " ", raw).strip()
    if not raw:
        return "", ""
    parts = raw.split()
    cleaned = []
    for w in parts:
        wl = w.lower()
        # 흔한 서술형 어미/조사 제거
        wl = re.sub(r"(인가요|할까요|있나요|있을까|입니까|합니까|는다|한다|된다|입니다)$", "", wl)
        if wl.endswith("적") and len(wl) >= 3: wl = wl[:-1]
        m_j = _KO_JOSA_RE.match(wl)
        if m_j:
            wl = m_j.group(1)
        if len(wl) < 2 or wl in _NL_Q_FILLERS or wl in _STOPWORDS_KO_EN:
            continue
        if wl not in cleaned:
            cleaned.append(wl)
    if not cleaned:
        return raw, raw
    full_kw = " ".join(cleaned[:7])
    short_kw = " ".join(cleaned[:3])
    return full_kw, short_kw


from concurrent.futures import wait as _wait_web
_WEB_POOL = ThreadPoolExecutor(max_workers=10, thread_name_prefix="web")


def search_public_web(query: str, limit: int = 20, site: str = "google", literal: bool = False, deadline=None) -> tuple[list[dict], str]:
    """선택 사이트(Edge/Yahoo/Google) + 위키백과 + Google뉴스 + DDG 병렬 검색."""
    q_raw = (query or "").strip()
    if not q_raw:
        return [], ""
    kw_q, short_q = (q_raw, q_raw) if literal else _extract_search_keywords(q_raw)
    q = kw_q or q_raw
    q_wiki = short_q or q
    browser_headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    api_headers = {
        "User-Agent": "NewKOOGLE-Desktop/2.3 (local-search) Python-urllib",
        "Accept": "application/json, application/xml, text/xml, */*",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    def _fetch_text(u: str, hdrs: dict, timeout: int = 5) -> str:
        req = urllib.request.Request(u, headers=hdrs)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ct = resp.headers.get("Content-Type", "")
            raw_b = resp.read(1_200_000)
            if (resp.headers.get("Content-Encoding", "") or "").lower() == "gzip" and raw_b[:2] == b"\x1f\x8b":
                try:
                    raw_b = gzip.decompress(raw_b)
                except Exception:
                    pass
            return _decode_web_bytes(raw_b, ct)

    sel = (site or "google").lower()

    def _job_wiki_ko():
        rows = []
        api_u = urllib.parse.urlunsplit((
            "https", "ko.wikipedia.org", "/w/api.php",
            urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q_wiki, "srlimit": 3, "format": "json", "utf8": 1}), "",
        ))
        data_kw = json.loads(_fetch_text(api_u, api_headers, 5))
        kw_titles = [str(it.get("title") or "").strip() for it in (data_kw.get("query", {}).get("search") or []) if str(it.get("title") or "").strip()]
        ext_map = {}
        if kw_titles:
            try:
                ext_u = urllib.parse.urlunsplit((
                    "https", "ko.wikipedia.org", "/w/api.php",
                    urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "titles": "|".join(kw_titles), "format": "json", "utf8": 1}), "",
                ))
                ext_data = json.loads(_fetch_text(ext_u, api_headers, 4))
                for _, pinfo in ((ext_data.get("query") or {}).get("pages") or {}).items():
                    pt = str(pinfo.get("title") or "").strip()
                    pe = re.sub(r"\s+", " ", str(pinfo.get("extract") or "")).strip()
                    if pt and pe:
                        ext_map[pt] = pe
            except Exception:
                pass
        for item in (data_kw.get("query", {}).get("search") or []):
            tit = str(item.get("title") or "").strip()
            if not tit:
                continue
            snip = ext_map.get(tit) or _clean_tag_text(str(item.get("snippet") or ""))
            page_u = "https://ko.wikipedia.org/wiki/" + urllib.parse.quote(tit.replace(" ", "_"))
            rows.append({"source": "위키백과", "title": tit, "url": page_u, "snippet": snip, "fetched_at": "실시간 웹"})
        return "위키백과", rows

    def _job_site():
        if sel == "yahoo":
            u_y = urllib.parse.urlunsplit(("https", "search.yahoo.com", "/search", urllib.parse.urlencode({"p": q}), ""))
            rows_y = _parse_yahoo_html(_fetch_text(u_y, browser_headers, 5), limit)
            for it in rows_y:
                it["fetched_at"] = "실시간 크롤링"
            return "Yahoo", rows_y
        u_b = urllib.parse.urlunsplit(("https", "www.bing.com", "/search", urllib.parse.urlencode({"q": q, "setlang": "ko"}), ""))
        rows_b = _parse_bing_html(_fetch_text(u_b, browser_headers, 5), limit)
        lbl = "Edge/Bing" if sel == "edge" else "Bing웹"
        for it in rows_b:
            it["source"] = lbl
            it["fetched_at"] = "실시간 크롤링"
        if not rows_b:
            u_br = urllib.parse.urlunsplit(("https", "www.bing.com", "/search", urllib.parse.urlencode({"q": q, "format": "rss", "setlang": "ko"}), ""))
            rows_b = _parse_rss_xml(_fetch_text(u_br, browser_headers, 5), "Bing RSS", limit)
            lbl = "BingRSS"
        return lbl, rows_b

    def _job_gnews():
        u_gn = urllib.parse.urlunsplit((
            "https", "news.google.com", "/rss/search",
            urllib.parse.urlencode({"q": q, "hl": "ko", "gl": "KR", "ceid": "KR:ko"}), "",
        ))
        return "Google뉴스", _parse_rss_xml(_fetch_text(u_gn, api_headers, 5), "Google뉴스", 8)

    def _job_ddg():
        u_d = urllib.parse.urlunsplit(("https", "html.duckduckgo.com", "/html/", urllib.parse.urlencode({"q": q}), ""))
        rows_d = _parse_ddg_html(_fetch_text(u_d, browser_headers, 5), 8)
        for it in rows_d:
            it["fetched_at"] = "실시간 크롤링"
        return "DuckDuckGo", rows_d

    def _job_wiki_en():
        api_u = urllib.parse.urlunsplit((
            "https", "en.wikipedia.org", "/w/api.php",
            urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q_wiki, "srlimit": 4, "format": "json", "utf8": 1}), "",
        ))
        data = json.loads(_fetch_text(api_u, api_headers, 5))
        rows = []
        for item in (data.get("query", {}).get("search") or []):
            tit = str(item.get("title") or "").strip()
            if not tit:
                continue
            snip = _clean_tag_text(str(item.get("snippet") or ""))
            page_u = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(tit.replace(" ", "_"))
            rows.append({"source": "Wikipedia", "title": tit, "url": page_u, "snippet": snip, "fetched_at": "실시간 웹"})
        return "Wikipedia", rows

    jobs = [("wiki_ko", _job_wiki_ko), ("site", _job_site), ("gnews", _job_gnews), ("ddg", _job_ddg), ("wiki_en", _job_wiki_en)]
    buckets = {}
    errs = []
    if deadline is None:
        deadline = time.monotonic() + updates.setting("m1")
    if time.monotonic() >= deadline:
        return [], "웹 검색 대기 시간 초과"
    futs = {_WEB_POOL.submit(fn): key for key, fn in jobs}
    done, pending = _wait_web(futs, timeout=max(0, deadline-time.monotonic()))
    for fut in pending:
        fut.cancel()
    for fut in done:
        try:
            lbl, rows = fut.result()
            buckets[futs[fut]] = (lbl, rows or [])
        except Exception as e:
            errs.append(f"{futs[fut]}:{type(e).__name__}")

    out: list[dict] = []
    seen: set[str] = set()
    used_sources: list[str] = []
    for key in ("wiki_ko", "site", "gnews", "ddg", "wiki_en"):
        lbl, rows = buckets.get(key, ("", []))
        added = 0
        for it in rows:
            u = (it.get("url") or "").strip()
            if not u or not u.startswith(("http://", "https://")) or u in seen:
                continue
            seen.add(u)
            out.append({
                "source": it.get("source") or lbl,
                "title": (it.get("title") or u)[:180],
                "url": u,
                "snippet": (it.get("snippet") or "웹 검색 결과입니다. [🌐 본문 수집]으로 로컬 색인할 수 있습니다.")[:260],
                "fetched_at": it.get("fetched_at") or "실시간 웹",
            })
            added += 1
            if len(out) >= limit:
                break
        if added:
            used_sources.append(f"{lbl} {added}건")
        if len(out) >= limit:
            break

    ranked_out = sorted(
        out,
        key=lambda r: _hqp_score_row(q, r) + _recency_score(r.get("fetched_at", "")),
        reverse=True,
    )
    note = " · ".join(used_sources) if used_sources else ("웹 결과 없음 (" + ", ".join(errs[:3]) + ")" if errs else "웹 결과 없음")
    if pending:
        note += f" · 웹 검색 시간 초과 {len(pending)}개 출처"
    return ranked_out[:limit], note


# v39.2: explicit boolean search. This is separate from the legacy FTS
# relevance search and does not change existing slot storage or layout.
_LOGIC_OPS = re.compile(r"(?<!\w)(AND|OR|NOT|그리고|및|또는|혹은|제외)(?!\w)", re.I)
_LOGIC_ALIASES = {"그리고": "AND", "및": "AND", "또는": "OR", "혹은": "OR", "제외": "NOT"}
_LOGIC_TOKEN = re.compile(r'"[^"]*"|[()]|(?<!\w)(?:AND|OR|NOT|그리고|및|또는|혹은|제외)(?!\w)|"', re.I)


def _logic_tokens(query: str) -> list[tuple[str, str]]:
    tokens = []
    pos = 0
    for match in _LOGIC_TOKEN.finditer(query):
        before = query[pos:match.start()].strip()
        if before:
            tokens.append(("TERM", before))
        value = match.group()
        if value == '"':
            tokens.append(("BADQUOTE", value))
        elif value.startswith('"'):
            tokens.append(("TERM", value[1:-1]))
        elif value in ("(", ")"):
            tokens.append((value, value))
        else:
            op = _LOGIC_ALIASES.get(value, value.upper())
            tokens.append((op, op))
        pos = match.end()
    rest = query[pos:].strip()
    if rest:
        tokens.append(("TERM", rest))
    return tokens


def _logic_text(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text or "")).casefold()).strip()


def parse_logic_query(query: str, required: bool = False):
    """Return a small expression tree, or None for ordinary search.
    NOT binds most tightly, then AND / binary NOT, then OR.
    Every disjunct must have a positive search anchor; no negative-only search.
    """
    query = str(query or "").strip()
    # Preserve existing scopes, URL inputs and ordinary natural language.
    if not required and (query.startswith("@") or query.startswith(("http://", "https://"))):
        return None
    if not _LOGIC_OPS.search(query):
        if required:
            raise ValueError("AND/OR/NOT 또는 그리고/또는/제외 연산자를 입력하세요.")
        return None
    if len(query) > 300:
        raise ValueError("논리식은 300자, 피연산자 최대 4개까지 입력할 수 있습니다.")
    tokens = _logic_tokens(query)
    if not any(k in ("AND", "OR", "NOT") for k, _ in tokens):
        if required:
            raise ValueError("AND/OR/NOT 또는 그리고/또는/제외 연산자를 입력하세요.")
        return None
    if len(tokens) > 32:
        raise ValueError("논리식은 300자, 피연산자 최대 4개까지 입력할 수 있습니다.")
    i = 0
    count = 0

    def peek():
        return tokens[i][0] if i < len(tokens) else "END"

    def take():
        nonlocal i
        token = tokens[i]
        i += 1
        return token

    def atom():
        nonlocal count
        kind = peek()
        if kind == "NOT":
            take()
            return ("NOT", atom())
        if kind == "(":
            take()
            expr = expr_or()
            if peek() != ")":
                raise ValueError("괄호의 짝을 확인하세요.")
            take()
            return expr
        if kind == "TERM":
            term = take()[1].strip()
            if not term:
                raise ValueError("빈 검색어는 사용할 수 없습니다.")
            count += 1
            if count > 4:
                raise ValueError("논리 검색은 피연산자 최대 4개까지 사용할 수 있습니다.")
            return ("TERM", term)
        raise ValueError("검색어·연산자·괄호의 순서를 확인하세요.")

    def expr_and():
        left = atom()
        while peek() in ("AND", "NOT"):
            op = take()[0]
            right = atom()
            left = ("AND", left, ("NOT", right) if op == "NOT" else right)
        return left

    def expr_or():
        left = expr_and()
        while peek() == "OR":
            take()
            left = ("OR", left, expr_and())
        return left

    tree = expr_or()
    if peek() != "END":
        raise ValueError("연산자 누락, 따옴표 또는 괄호를 확인하세요.")

    def anchored(node, negated=False):
        # Push NOT down using De Morgan's laws for the anchor check.
        if node[0] == "TERM":
            return not negated
        if node[0] == "NOT":
            return anchored(node[1], not negated)
        a, b = anchored(node[1], negated), anchored(node[2], negated)
        return (a or b) if (node[0] == "AND") != negated else (a and b)

    if not anchored(tree):
        raise ValueError("제외(NOT)만으로 검색할 수 없습니다. 각 OR 조건에 포함할 검색어를 넣으세요.")
    return tree


def _logic_match(tree, matches):
    if tree[0] == "TERM":
        return bool(matches(tree[1]))
    if tree[0] == "NOT":
        return not _logic_match(tree[1], matches)
    if tree[0] == "AND":
        return _logic_match(tree[1], matches) and _logic_match(tree[2], matches)
    return _logic_match(tree[1], matches) or _logic_match(tree[2], matches)


def _logic_terms(tree, positive_only=False, negated=False):
    if tree[0] == "TERM":
        return [tree[1]] if not positive_only or not negated else []
    if tree[0] == "NOT":
        return _logic_terms(tree[1], positive_only, not negated)
    return _logic_terms(tree[1], positive_only, negated) + _logic_terms(tree[2], positive_only, negated)


def _logic_label(tree):
    if tree[0] == "TERM":
        return '"' + tree[1] + '"'
    if tree[0] == "NOT":
        return "NOT " + _logic_label(tree[1])
    return "(" + _logic_label(tree[1]) + " " + tree[0] + " " + _logic_label(tree[2]) + ")"


def search_logic_local(tree, limit=24):
    """Check the full stored body, not just the 260-character display snippet."""
    terms = {t: _logic_text(t) for t in _logic_terms(tree)}
    with core.make_sqlite_conn(DB_PATH) as conn:
        def match_row(title, body):
            text = _logic_text((title or "") + " " + (body or ""))
            return int(_logic_match(tree, lambda t: terms[t] in text))
        conn.create_function("nk_logic_match", 2, match_row)
        rows = conn.execute(
            "SELECT id, title, url, substr(body,1,260) AS snippet, fetched_at "
            "FROM docs WHERE nk_logic_match(title,body)=1 ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [{"source": "로컬 본문·논리", **dict(r)} for r in rows]


def _logic_web_queries(tree):
    """Use positive terms from each OR branch together for better recall.
    Never send excluded terms as retrieval seeds. At most four requests.
    """
    def branches(node, negated=False):
        kind = node[0]
        if kind == "TERM":
            return [[]] if negated else [[node[1]]]
        if kind == "NOT":
            return branches(node[1], not negated)
        a, b = branches(node[1], negated), branches(node[2], negated)
        if (kind == "AND") != negated:
            return [x + y for x in a for y in b]
        return a + b
    groups = [list(dict.fromkeys(group)) for group in branches(tree) if group]
    grouped = [" ".join(group) for group in groups]
    # Try shorter keyword pairs before broad single terms.
    pairs = [a + " " + b for group in groups if len(group) > 2
             for i, a in enumerate(group) for b in group[i+1:]]
    positive = _logic_terms(tree, positive_only=True)
    return list(dict.fromkeys(grouped + pairs + positive))[:4]


def _logic_negative_terms(tree, negated=False):
    if tree[0] == "TERM":
        return [tree[1]] if negated else []
    if tree[0] == "NOT":
        return _logic_negative_terms(tree[1], not negated)
    return _logic_negative_terms(tree[1], negated) + _logic_negative_terms(tree[2], negated)


def _logic_evidence(tree):
    positives = list(dict.fromkeys(_logic_terms(tree, positive_only=True)))
    negatives = list(dict.fromkeys(_logic_negative_terms(tree)))
    norms = {t: _logic_text(t) for t in _logic_terms(tree)}
    return positives, negatives, norms


def _related_evidence(tree, text, evidence):
    positives, negatives, norms = evidence
    matches = lambda t: bool(norms[t]) and norms[t] in text
    # Partial results are NOT Boolean matches. Conservatively suppress all
    # explicit excluded terms, even where a different OR branch allows them.
    if _logic_match(tree, matches) or any(matches(t) for t in negatives):
        return []
    return [t for t in positives if matches(t)]


def search_logic_web(tree, site, limit=24, include_related=False):
    """Strict and related rows are separate; related rows never count as matches."""
    terms, negatives, norms = evidence = _logic_evidence(tree)
    queries = _logic_web_queries(tree)
    candidates, partial = {}, {}
    rejected_partial = set()
    notes = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        deadline = time.monotonic() + updates.setting("m1")
        futures = {term: executor.submit(search_public_web, term, 20, site, True, deadline) for term in queries}
        for term in queries:
            try:
                rows, note = futures[term].result()
                notes.append(f"{term}: {note or '응답 없음'}")
                for row in rows:
                    text = _logic_text((row.get("title") or "") + " " + (row.get("snippet") or ""))
                    url = str(row.get("url") or "")
                    if not url.startswith(("http://", "https://")):
                        continue
                    source = row.get("source") or "웹"
                    if _logic_match(tree, lambda t: norms[t] in text):
                        candidates.setdefault(url, {**row, "source": source + "·논리(제목/요약)"})
                    elif include_related:
                        if any(norms[t] in text for t in negatives):
                            rejected_partial.add(url)
                            continue
                        hits = _related_evidence(tree, text, evidence)
                        if hits:
                            entry = {**row, "source": source + "·관련(제목/요약)",
                                     "matched_terms": hits, "match_total": len(terms)}
                            if url not in partial or len(hits) > len(partial[url]["matched_terms"]):
                                partial[url] = entry
            except Exception as exc:
                notes.append(f"{term}: {type(exc).__name__}")
    rows = list(candidates.values())
    rows.sort(key=lambda r: sum(_hqp_score_row(t, r) for t in terms), reverse=True)
    note = " | ".join(notes)
    if not include_related:
        return rows[:limit], note
    related = [r for url, r in partial.items() if url not in candidates and url not in rejected_partial]
    related.sort(key=lambda r: (len(r["matched_terms"]), sum(_hqp_score_row(t, r) for t in r["matched_terms"])), reverse=True)
    return rows[:limit], note, related[:limit]


def search_related_local(tree, limit=12):
    """Only used when there are no strict matches; compare full local documents."""
    evidence = _logic_evidence(tree)
    with core.make_sqlite_conn(DB_PATH) as conn:
        def related_hits(title, body):
            txt = _logic_text((title or "") + " " + (body or ""))
            return json.dumps(_related_evidence(tree, txt, evidence), ensure_ascii=False)
        conn.create_function("nk_related_hits", 2, related_hits)
        rows = conn.execute(
            "SELECT id,title,url,substr(body,1,260) AS snippet,fetched_at, "
            "nk_related_hits(title,body) AS matched_json FROM docs WHERE matched_json!='[]' "
            "ORDER BY id DESC LIMIT 100"
        ).fetchall()
    related = []
    for r in rows:
        row = dict(r)
        hits = json.loads(row.pop("matched_json"))
        related.append({"source": "로컬 관련(본문)", **row, "matched_terms": hits,
                        "match_total": len(evidence[0])})
    related.sort(key=lambda r: len(r["matched_terms"]), reverse=True)
    return related[:limit]


def search_explicit_logic(tree, active_site, site_only):
    local_rows = search_logic_local(tree, 12 if site_only else 24)
    web_rows, web_note, partial_web = search_logic_web(tree, active_site, include_related=True)
    if web_rows:
        # Local documents can have been collected earlier; if we have them,
        # apply the same full-text condition instead of accepting a snippet.
        urls = [r["url"] for r in web_rows]
        placeholders = ",".join("?" for _ in urls)
        norms = {t: _logic_text(t) for t in _logic_terms(tree)}
        rejected = set()
        with core.make_sqlite_conn(DB_PATH) as conn:
            for r in conn.execute(
                f"SELECT url,title,body FROM docs WHERE url IN ({placeholders})", urls
            ):
                txt = _logic_text((r["title"] or "") + " " + (r["body"] or ""))
                if not _logic_match(tree, lambda t: norms[t] in txt):
                    rejected.add(r["url"])
        web_rows = [r for r in web_rows if r["url"] not in rejected]
    combined = web_rows + local_rows if site_only else local_rows + web_rows
    # Prefer full-body evidence even when the web view is selected.
    local_by_url = {r["url"]: r for r in local_rows}
    result = {}
    for r in combined:
        url = r["url"]
        result.setdefault(url, local_by_url.get(url, r))
    note = (f"논리식 {_logic_label(tree)} | 로컬: 수집된 제목·전체 본문 검사, "
            "웹: 제공된 제목·요약문만 검사(본문의 제외어/누락 여부 미확인). "
            f"웹 후보 {len(web_rows)}건 | {web_note}")
    related = []
    if not result:
        local_partial = search_related_local(tree)
        # Full stored text takes priority over a potentially stale snippet.
        urls = [r["url"] for r in partial_web]
        stored = set()
        if urls:
            placeholders = ",".join("?" for _ in urls)
            with core.make_sqlite_conn(DB_PATH) as conn:
                stored = {r["url"] for r in conn.execute(
                    f"SELECT url FROM docs WHERE url IN ({placeholders})", urls)}
        related_by_url = {}
        for r in local_partial + [r for r in partial_web if r["url"] not in stored]:
            related_by_url.setdefault(r["url"], r)
        related = sorted(related_by_url.values(), key=lambda r: len(r["matched_terms"]), reverse=True)[:12]
        note += f" | 정확 일치 0건 · 관련(부분 일치) {len(related)}건"
    return list(result.values()), note, related

def evaluate_multi_slot_logic(tree):
    ids = list(dict.fromkeys(t.upper() for t in _logic_terms(tree)))
    if any(k not in ("A", "B", "C", "D", "E") for k in ids):
        return "슬롯 논리식은 A~E 중 최대 4개 피연산자를 사용하세요."
    with LOCK:
        slots = _load_state()["slots"]
    words = {}
    all_tokens = []
    for k in ids:
        slot = slots.get(k, {})
        tokens = _tokenize_list(slot.get("text") or "")
        if not tokens:
            return f"슬롯 {k}의 본문 핵심어가 비어 있습니다. 먼저 문서를 담아 주세요."
        words[k] = set(tokens)
        all_tokens.extend(tokens)
    universe = set(all_tokens)
    selected = {w for w in universe if _logic_match(tree, lambda t: w in words[t.upper()])}
    top = _ranked_terms(all_tokens, selected, limit=30)
    sources = "\n".join(f"• {k}: {slots[k].get('title') or '문서'} ({slots[k].get('url') or 'URL 없음'})" for k in ids)
    return (f"논리식 {_logic_label(tree)}\n"
            f"핵심어 집합 연산: {len(selected)}개\n"
            f"주요 핵심어: {', '.join(top) or '(없음)'}\n"
            f"참조 슬롯:\n{sources}\n※ 키워드 집합 연산이며 문서의 사실 검증이나 의미적 동일성을 보장하지 않습니다.")



def search_unified(query: str, site: str = "", site_only: bool = False) -> dict:
    """로컬 FTS5 + 선택 사이트 크롤링 + 크로니엄 Omnibox 스코프(@슬롯/@히스토리/@감시) 통합 검색."""
    q_raw = (query or "").strip()
    try:
        logic_tree = parse_logic_query(q_raw)
    except ValueError as exc:
        return {"ok": False, "error": str(exc), "rows": []}
    results: list[dict] = []
    related_results: list[dict] = []
    scope = "local_fts"
    engine_note = ""

    with LOCK:
        st_snap = _load_state()
        active_site = (site or st_snap.get("default_site") or "google").lower()
        if q_raw:
            rq = [x for x in st_snap.get("recent_queries", []) if x != q_raw]
            st_snap["recent_queries"] = ([q_raw] + rq)[:20]
            _save_state(st_snap)

    if logic_tree is not None:
        scope = "logic_search"
        results, engine_note, related_results = search_explicit_logic(logic_tree, active_site, site_only)
    elif q_raw.startswith("@슬롯") or q_raw.lower().startswith("@slot"):
        scope = "slot_scope"
        sub = re.sub(r"^@(슬롯|slot)\s*", "", q_raw, flags=re.I).strip().lower()
        for k in ("A", "B", "C", "D", "E"):
            s = st_snap["slots"].get(k, {})
            txt = (s.get("text") or "").strip()
            tit = (s.get("title") or "").strip()
            if not txt and not tit:
                continue
            if not sub or all(tok in (tit + " " + txt).lower() for tok in sub.split()):
                results.append({
                    "source": f"슬롯 {k}",
                    "title": tit or f"슬롯 {k} 문서",
                    "url": s.get("url") or f"slot://{k}",
                    "snippet": txt[:260] or "(내용 없음)",
                    "fetched_at": s.get("updated_at") or "-",
                })
    elif q_raw.startswith("@히스토리") or q_raw.lower().startswith("@history"):
        scope = "history_scope"
        sub = re.sub(r"^@(히스토리|history)\s*", "", q_raw, flags=re.I).strip().lower()
        for hq in st_snap.get("recent_queries", []):
            if not sub or sub in hq.lower():
                results.append({
                    "source": "검색 히스토리",
                    "title": f"최근 검색어: {hq}",
                    "url": f"history://{hq}",
                    "snippet": f"클릭/수집 없이 바로 재검색 가능한 기록 ({hq})",
                    "fetched_at": "최근 기록",
                })
        for r in search_local_fts(sub, limit=24):
            results.append({"source": "수집 이력", **r})
    elif q_raw.startswith("@감시"):
        scope = "watch_scope"
        sub = re.sub(r"^@감시\s*", "", q_raw).strip().lower()
        for lk in st_snap.get("watch_links", []):
            if not sub or sub in (lk["title"] + " " + lk["url"]).lower():
                results.append({
                    "source": f"감시[{lk.get('category', '일반')}]",
                    "title": lk["title"],
                    "url": lk["url"],
                    "snippet": f"정기 감시 대상 웹 링크 ({lk['url']})",
                    "fetched_at": "감시 중",
                })
    else:
        seen_urls: set[str] = set()
        if site_only and q_raw:
            scope = f"site_{active_site}"
            web_rows, engine_note = search_public_web(q_raw, limit=20, site=active_site)
            for wr in web_rows:
                if wr["url"] not in seen_urls:
                    results.append(wr)
                    seen_urls.add(wr["url"])
            for r in search_local_fts(q_raw, limit=12):
                if r.get("url") not in seen_urls:
                    results.append({"source": "로컬 FTS5", **r})
                    seen_urls.add(r.get("url"))
        else:
            for r in search_local_fts(q_raw, limit=24):
                results.append({"source": "로컬 FTS5", **r})
                seen_urls.add(r.get("url"))
            if q_raw:
                ql = q_raw.lower()
                for lk in st_snap.get("watch_links", []):
                    if lk["url"] not in seen_urls and (ql in lk["title"].lower() or ql in lk["url"].lower()):
                        results.append({
                            "source": "감시 링크",
                            "title": lk["title"],
                            "url": lk["url"],
                            "snippet": "아직 수집 전인 감시 링크입니다. [🌐 본문 수집]으로 색인할 수 있습니다.",
                            "fetched_at": "-",
                        })
                        seen_urls.add(lk["url"])
                web_rows, engine_note = search_public_web(q_raw, limit=16, site=active_site)
                for wr in web_rows:
                    if wr["url"] not in seen_urls:
                        results.append(wr)
                        seen_urls.add(wr["url"])

    if q_raw and scope in ("local_fts", f"site_{active_site}"):
        kw_rank, _ = _extract_search_keywords(q_raw)
        rk = kw_rank or q_raw
        results.sort(
            key=lambda r: _hqp_score_row(rk, r) + _recency_score(r.get("fetched_at", "")),
            reverse=True,
        )
    with LOCK:
        st_save = _load_state()
        st_save["last_results"] = results[:60]
        st_save["last_related_results"] = related_results
        st_save["last_engine_note"] = engine_note
        st_save["last_search_scope"] = scope
        st_save["last_query"] = q_raw
        _save_state(st_save)

    return {"ok": True, "scope": scope, "site": active_site, "engine_note": engine_note, "query": q_raw, "count": len(results), "rows": results[:60], "related_rows": related_results}

_STOPWORDS_KO_EN = {
    "있는", "없는", "하는", "되는", "이다", "입니다", "습니다", "있습니다", "없습니다", "한다", "된다", "했다", "됐다",
    "대한", "대해", "위해", "위한", "통해", "통한", "관련", "경우", "때문", "것으로", "것이", "것은", "것을", "것도",
    "수집", "검색", "결과", "문서", "페이지", "위키백과", "백과사전", "우리", "모두의", "바로가기", "메뉴", "본문",
    "그리고", "하지만", "그러나", "또한", "또는", "및", "등이", "등을", "등의", "등은", "에서", "으로", "에게", "부터",
    "까지", "보다", "처럼", "같이", "이번", "지난", "올해", "최근", "오늘", "현재", "기자", "뉴스", "무단", "전재",
    "배포", "금지", "저작권", "로그인", "회원가입", "전체", "기사", "내용", "입력", "확인", "보기", "더보기",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "have", "has", "not", "but",
    "http", "https", "www", "com", "html", "org", "wiki",
    "return", "function", "var", "let", "const", "null", "void", "throw", "typeof",
    "undefined", "true", "false", "window", "document", "strict", "copyright", "google", "llc", "reserved",
}


_KO_JOSA_RE = re.compile(r"^([가-힣]{2,})(?:에서는|에서도|으로는|으로도|으로서|으로서의|에게서|에서|으로|부터|까지|처럼|보다|라고|이란|이라는|이며|이고|이나|이고도|에게|한테|은|는|이|가|을|를|의|에|로|과|와|도|만)$")


def _tokenize_list(text: str) -> list[str]:
    toks = []
    for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", text or ""):
        wl = w.lower()
        m_j = _KO_JOSA_RE.match(wl)
        if m_j:
            wl = m_j.group(1)
        if len(wl) < 2 or wl.isdigit() or wl in _STOPWORDS_KO_EN:
            continue
        toks.append(wl)
    return toks


def _tokenize(text: str) -> set[str]:
    return set(_tokenize_list(text))


def _ranked_terms(tokens_pool: list[str], allowed: set[str], limit: int = 30) -> list[str]:
    from collections import Counter
    if not allowed:
        return []
    cnt = Counter(t for t in tokens_pool if t in allowed)
    return [w for w, _ in cnt.most_common(limit)]





def _pick_key_sentences(text: str, focus_terms: list[str], max_sent: int = 2) -> list[str]:
    sents = _split_sentences(text)
    if not sents:
        t = re.sub(r"\s+", " ", (text or "").strip())
        return [t[:160]] if t else []
    focus = [f.lower() for f in focus_terms[:18] if f]
    scored = []
    seen = set()
    for idx, s in enumerate(sents[:45]):
        sl = s.lower()
        if sl in seen:
            continue
        seen.add(sl)
        hits = sum(1 for f in focus if f in sl)
        pos_bonus = 0.6 if idx < 3 else (0.3 if idx < 8 else 0.0)
        len_bonus = 0.2 if 30 <= len(s) <= 150 else 0.0
        scored.append((hits * 2.0 + pos_bonus + len_bonus, idx, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen = [x[2] for x in scored[:max_sent]]
    return chosen



_TOPIC_RULES = [
    ("📉 수출·산업·무역 파급", ("수출", "수입", "관세", "반도체", "자동차", "철강", "배터리", "제조", "무역", "흑자", "적자", "공급망", "기업", "산업", "타격", "경쟁력")),
    ("💸 세수·재정·국민 세금 부담", ("세금", "세수", "재정", "증세", "감세", "법인세", "소득세", "부가세", "보조금", "지원금", "예산", "국채", "적자재정", "납세", "조세", "세입")),
    ("🛒 물가·환율·민생 체감", ("물가", "인플레이션", "환율", "달러", "원화", "금리", "소비", "가계", "생활비", "실질소득", "서민", "경기", "성장률", "고용")),
    ("🏛️ 정치·정책·통상 대응", ("정치", "정부", "대통령", "국회", "의원", "정당", "여당", "야당", "민주당", "국민의힘", "정책", "법안", "행정", "협상", "대응", "FTA", "방위비", "보복")),
    ("🌐 외교·안보·국제 동향", ("외교", "정상", "회담", "미국", "중국", "일본", "러시아", "유럽", "국제", "안보", "국방", "동맹", "유엔", "해외", "트럼프")),
]

_CAUSAL_MARKERS = (
    "인해", "인하여", "따라", "영향", "파급", "우려", "부담", "인상", "증가", "감소",
    "하락", "상승", "타격", "위축", "악화", "개선", "때문", "결과", "전망", "가능성",
    "세수", "세금", "물가", "환율", "수출", "비용",
)


def _pick_question_sentences(text: str, q_terms: list[str], top_n: int = 4) -> list[str]:
    """질문 키워드 + 인과·파급 표현 + TextRank를 결합해 가장 설명력 있는 문장 추출."""
    sents = _split_sentences(text)
    if not sents:
        return []
    if len(sents) <= top_n:
        return sents
    q_low = [t.lower() for t in q_terms if len(t) >= 2]
    tr_pick = set(_textrank_sentences(text, top_n=min(6, len(sents))))
    scored = []
    for idx, s in enumerate(sents[:50]):
        sl = s.lower()
        q_hits = sum(1 for t in q_low if t in sl)
        c_hits = sum(1 for m in _CAUSAL_MARKERS if m in sl)
        tr_bonus = 1.5 if s in tr_pick else 0.0
        lead_bonus = 1.0 if idx == 0 else (0.4 if idx <= 2 else 0.0)
        score = q_hits * 2.5 + min(c_hits, 4) * 1.2 + tr_bonus + lead_bonus
        scored.append((score, idx, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen = sorted(scored[:top_n], key=lambda x: x[1])
    return [x[2] for x in chosen]


def _split_sentences(text: str) -> list[str]:
    raw_sents = re.split(r"(?<=[.!?])\s+|(?<=다\\.)\s+|(?<=요\\.)\s+|\n+", (text or "").strip())
    out = []
    seen = set()
    for s in raw_sents:
        s2 = re.sub(r"\s+", " ", s).strip(" -•·\t\r\n")
        if len(s2) < 15 or len(s2) > 280 or _is_js_noise(s2):
            continue
        if s2 not in seen:
            seen.add(s2)
            out.append(s2)
    return out


def _textrank_sentences(text: str, top_n: int = 4) -> list[str]:
    sents = _split_sentences(text)
    if len(sents) <= top_n:
        return sents
    sents = sents[:45]
    tok_sets = [set(_tokenize_list(s)) for s in sents]
    n = len(sents)
    adj = [[0.0] * n for _ in range(n)]
    for i in range(n):
        if not tok_sets[i]:
            continue
        for j in range(i + 1, n):
            if not tok_sets[j]:
                continue
            inter = len(tok_sets[i] & tok_sets[j])
            if inter:
                sim = inter / ((len(tok_sets[i]) ** 0.5) * (len(tok_sets[j]) ** 0.5) + 1e-6)
                adj[i][j] = sim
                adj[j][i] = sim
    scores = [1.0] * n
    d = 0.85
    for _ in range(12):
        nxt = [1.0 - d] * n
        for i in range(n):
            row_sum = sum(adj[i])
            if row_sum <= 0:
                continue
            for j in range(n):
                if adj[i][j] > 0:
                    nxt[j] += d * scores[i] * (adj[i][j] / row_sum)
        scores = nxt
    # 도입부 첫 문장(핵심 정의·소속·직위)은 항상 우선 확보 후 TextRank 상위 문장 결합
    chosen_idx = [0]
    if n > 1 and len(sents[0]) < 65:
        chosen_idx.append(1)
    others = sorted(
        [i for i in range(n) if i not in chosen_idx],
        key=lambda i: (scores[i] + (0.25 if i < 4 else 0.0)),
        reverse=True,
    )
    for i in others:
        if len(chosen_idx) >= top_n:
            break
        chosen_idx.append(i)
    chosen_idx.sort()
    return [sents[i] for i in chosen_idx]


def _classify_topic(sentence: str) -> str:
    sl = (sentence or "").lower()
    best_cat = "📰 주요 내용·동향"
    best_hits = 0
    for cat, kws in _TOPIC_RULES:
        hits = float(sum(1 for kw in kws if kw.lower() in sl))
        if cat.startswith("📉") and ("수출" in sl or "무역" in sl):
            hits += 1.5
        if cat.startswith("💸") and ("세금" in sl or "세수" in sl):
            hits += 2.0
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def _check_ollama_status(timeout: float = 1.0) -> dict:
    try:
        u = urllib.parse.urlunsplit(("http", "127.0.0.1:11434", "/api/tags", "", ""))
        req = urllib.request.Request(u, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read(200_000).decode("utf-8", errors="ignore"))
        models = [str(m.get("name") or "") for m in (data.get("models") or []) if m.get("name")]
        return {"running": True, "models": models}
    except Exception:
        return {"running": False, "models": []}


def _call_ollama_summary(prompt_text: str, model_name: str) -> tuple[bool, str, str]:
    st_ol = _check_ollama_status(timeout=1.2)
    if not st_ol["running"]:
        return False, "", "Ollama 미실행"
    models = st_ol["models"]
    use_model = model_name if (model_name and (not models or model_name in models)) else (models[0] if models else model_name or "gemma3:4b")
    payload = json.dumps({
        "model": use_model,
        "prompt": prompt_text,
        "stream": False,
        "options": {"temperature": 0.3, "num_predict": 700},
    }, ensure_ascii=False).encode("utf-8")
    u = urllib.parse.urlunsplit(("http", "127.0.0.1:11434", "/api/generate", "", ""))
    req = urllib.request.Request(u, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read(1_000_000).decode("utf-8", errors="ignore"))
        ans = str(data.get("response") or "").strip()
        if ans:
            return True, ans, f"로컬 Ollama ({use_model} · 0원)"
        return False, "", "Ollama 빈 응답"
    except Exception as e:
        return False, "", f"Ollama 오류: {type(e).__name__}"


def _call_gemini_summary(prompt_text: str, api_key: str, model_name: str, *, approved: bool = False) -> tuple[bool, str, str]:
    if approved is not True:
        return False, "", "Gemini 호출 잠금"
    key = (api_key or "").strip()
    if not key:
        return False, "", "Gemini API 키 없음"
    model = (model_name or "gemini-3.5-flash-lite").strip()
    if not re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,70}", model):
        return False, "", "Gemini 모델명 오류"
    url = urllib.parse.urlunsplit((
        "https",
        "generativelanguage.googleapis.com",
        f"/v1beta/models/{urllib.parse.quote(model)}:generateContent",
        "",
        "",
    ))
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 900},
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(req, timeout=18) as resp:
            data = json.loads(resp.read(1_000_000).decode("utf-8", errors="ignore"))
        cands = data.get("candidates") or []
        parts = (((cands[0].get("content") or {}).get("parts")) or []) if cands else []
        ans = "\n".join(str(x.get("text") or "") for x in parts if x.get("text")).strip()
        if ans:
            return True, ans, f"Gemini API ({model})"
        return False, "", "Gemini 빈 응답"
    except Exception as e:
        return False, "", f"Gemini 오류: {type(e).__name__}"


def _build_ai_prompt(filled_slots: list[tuple[str, dict]], user_question: str = "") -> str:
    blocks = []
    for k, s in filled_slots:
        tit = s.get("title") or f"문서 {k}"
        url = s.get("url") or ""
        src_name = s.get("source") or "웹"
        dt_str = s.get("fetched_at") or "최신"
        txt = (s.get("text") or "")[:3200]
        blocks.append(f"[{k}] ({src_name} | {dt_str}) 제목: {tit}\n출처: {url}\n본문:\n{txt}")
    joined = "\n\n---\n\n".join(blocks)
    q_line = f"사용자 입력(단어/질문): {user_question}\n" if user_question else ""
    return (
        "너는 뉴 쿠글(New KOOGLE)의 대화형 설명 주체다. 아래에 제공된 가장 관련 있고 최신인 자료들만 근거로, "
        "링크 목록을 나열하지 말고 사용자에게 직접 말하듯 자연스럽게 설명·요약·정리해 주어라. 없는 내용은 지어내지 마라.\n"
        f"{q_line}"
        "다음 구조로 알기 쉽게 답변하라:\n"
        "1) 핵심 설명 및 요약 (무엇/누구인지, 핵심 배경과 인과관계를 3~4문장으로 설명)\n"
        "2) 분야별·쟁점별 주요 내용 정리 (수출·산업 / 세수·국민 세금 부담 / 물가·환율 / 정치·외교·정책 등 근거가 있는 항목)\n"
        "3) 참조한 최상위 최신 출처(매체·날짜 표기, 문서에 직접 없는 세부 내용은 '문서에 직접 언급 없음'으로 구분)\n\n"
        f"{joined}"
    )


def _enrich_rows_for_qa(rows: list[dict], max_docs: int = 3) -> list[tuple[str, dict]]:
    """검색 결과 상위 웹 문서의 본문을 병렬로 빠르게 수집해 분석용 문서 리스트로 변환."""
    web_rows = [r for r in (rows or []) if str(r.get("url") or "").startswith(("http://", "https://"))]
    # Google 뉴스 리디렉션 URL 외에 실제 본문 수집이 가능한 언론사·웹 기사가 상위에 있으면 우선 혼합해 분석 품질 향상
    direct_rows = [r for r in web_rows if "news.google.com" not in str(r.get("url") or "").lower()]
    gnews_rows = [r for r in web_rows if "news.google.com" in str(r.get("url") or "").lower()]
    candidates = (direct_rows[:max_docs] + gnews_rows)[:max_docs]
    if not candidates:
        return []

    def _fetch_one(idx: int, row: dict):
        u = str(row.get("url") or "").strip()
        tit = str(row.get("title") or u).strip()
        snip = str(row.get("snippet") or "").strip()
        if _is_js_noise(snip) or snip in ("Google뉴스 검색 결과", "웹 검색 결과입니다. [🌐 본문 수집]으로 로컬 색인할 수 있습니다."):
            snip = ""
        txt = f"{tit}. {snip}".strip(". ") if snip else tit
        if "news.google.com" not in u.lower():
            if len(txt) < 400:
                with core.make_sqlite_conn(DB_PATH) as conn:
                    db_r = conn.execute("SELECT body FROM docs WHERE url=?", (u,)).fetchone()
                    if db_r and db_r["body"] and not _is_js_noise(db_r["body"]):
                        txt = db_r["body"][:20000]
            if len(txt) < 400:
                try:
                    pre = _safe_browsing_precheck(u)
                    if pre.get("ok"):
                        _, full_body = _fetch_clean_web_text(u, timeout=4)
                        if full_body and not _is_js_noise(full_body) and len(full_body) > len(txt):
                            txt = full_body[:20000]
                except Exception:
                    pass
        if _is_js_noise(txt):
            txt = tit
        return f"최상위{idx+1}", {"title": tit, "url": u, "source": row.get("source") or "웹", "fetched_at": row.get("fetched_at") or "최신", "text": txt}

    from concurrent.futures import ThreadPoolExecutor
    out_docs = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(_fetch_one, i, r) for i, r in enumerate(candidates)]
        for f in futs:
            try:
                out_docs.append(f.result(timeout=5))
            except Exception:
                pass
    return out_docs


def _analyze_docs_hybrid(
    docs: list[tuple[str, dict]],
    user_question: str = "",
    log_to_chat: bool = True,
    gemini_approved: bool = False,
) -> dict:
    if not docs:
        return {"ok": False, "error": "분석할 문서가 없습니다."}
    with LOCK:
        st = _load_state()
        ai_mode = (st.get("ai_mode") or "local_only").lower()
        ol_model = st.get("ollama_model") or "gemma3:4b"
        gm_model = st.get("gemini_model") or "gemini-3.5-flash-lite"
        gm_key = core.vault_decrypt(st.get("gemini_api_key_enc") or "")

    prompt_text = _build_ai_prompt(docs, user_question)
    used_engine = "로컬 질문·인과 분석 (0원)"
    ai_answer = ""

    if ai_mode in ("auto", "ollama"):
        ok_ol, ans_ol, eng_ol = _call_ollama_summary(prompt_text, ol_model)
        if ok_ol:
            ai_answer = ans_ol
            used_engine = eng_ol

    if not ai_answer and ai_mode == "gemini" and gemini_approved is True and gm_key:
        ok_gm, ans_gm, eng_gm = _call_gemini_summary(prompt_text, gm_key, gm_model, approved=True)
        if ok_gm:
            ai_answer = ans_gm
            used_engine = eng_gm

    if not ai_answer:
        q_kw_str, _ = _extract_search_keywords(user_question)
        q_terms = _tokenize_list(q_kw_str or user_question)
        all_toks: list[str] = []
        per_doc_toks: dict[str, set[str]] = {}
        topic_buckets: dict[str, list[str]] = {}
        core_sents: list[str] = []
        full_corpus_lower = ""

        for k, s in docs:
            txt = s.get("text") or ""
            tit = s.get("title") or ""
            full_corpus_lower += " " + tit.lower() + " " + txt.lower()
            toks = _tokenize_list(tit + " " + txt)
            lead_toks = _tokenize_list(" ".join(_split_sentences(txt)[:2]))
            all_toks.extend(toks)
            all_toks.extend(lead_toks)
            per_doc_toks[k] = set(toks)
            picked = _pick_question_sentences(txt, q_terms, top_n=3 if len(docs) >= 2 else 5)
            for sent in picked:
                core_sents.append(f"[{k}: {tit[:20]}] {sent}")
                cat = _classify_topic(sent)
                topic_buckets.setdefault(cat, []).append(f"[{k}] {sent}")

        top_kw = _ranked_terms(all_toks, set(all_toks), limit=10)
        common_kw: list[str] = []
        if len(docs) >= 2:
            common_set = set.intersection(*(per_doc_toks[k] for k, _ in docs))
            common_kw = _ranked_terms(all_toks, common_set, limit=8)

        q_disp = user_question.strip() or (docs[0][1].get("title") or "선택 문서")
        lines = [
            f"💬 뉴 쿠글 설명 · 요약 정리 — 「{q_disp}」",
            f"• 기준: 가장 관련도 높은 최신 자료 {len(docs)}건 ({used_engine})",
            f"• 핵심 키워드: {', '.join(top_kw[:8]) if top_kw else '-'}",
            "",
            "1️⃣ 핵심 설명 및 요약",
        ]
        if core_sents:
            for cs in core_sents[:5]:
                lines.append(f"  • {cs}")
        else:
            lines.append("  • 본문 문장이 짧아 요약할 내용이 부족합니다. [🌐 본문 수집] 후 다시 확인해 주세요.")

        lines.append("")
        lines.append("2️⃣ 분야별 · 쟁점별 정리")
        if topic_buckets:
            for cat, items in topic_buckets.items():
                lines.append(f"  ▸ {cat}")
                for it in items[:2]:
                    lines.append(f"    - {it}")
        else:
            lines.append("  • 분류 가능한 세부 문장이 부족합니다.")

        lines.append("")
        lines.append("3️⃣ 종합 정리 및 참조한 최상위 최신 출처")
        if len(docs) >= 2 and common_kw:
            lines.append(f"  • 여러 최신 자료는 '{', '.join(common_kw[:5])}' 등을 공통 축으로 다루고 있으며, 전반적으로 '{', '.join(top_kw[:5])}' 흐름으로 요약됩니다.")
        elif top_kw:
            lines.append(f"  • 최상위 최신 자료를 종합하면 '{', '.join(top_kw[:5])}' 내용을 중심으로 핵심 배경과 동향을 파악할 수 있습니다.")
        for k, s in docs:
            src_lbl = s.get("source") or "웹"
            dt_lbl = s.get("fetched_at") or "최신"
            lines.append(f"  - [{k} · {src_lbl} | {dt_lbl}] {(s.get('title') or '')[:46]}")

        missing_q = [t for t in q_terms if len(t) >= 2 and t not in full_corpus_lower]
        if missing_q:
            lines.append(
                f"  • ℹ️ 참고: 현재 최상위 문서 본문에서는 '{', '.join(missing_q[:4])}'에 대한 직접 언급이 확인되지 않았습니다."
            )
        ai_answer = "\n".join(lines)
    else:
        ai_answer = f"🧠 AI 심층 분석 · 설명 ({used_engine})\n\n" + ai_answer

    if log_to_chat:
        u_msg = user_question.strip() if user_question.strip() else f"📝 종합 요약·설명 요청 ({', '.join(k for k, _ in docs)})"
        with LOCK:
            st_c = _load_state()
            hist = list(st_c.get("chat_history") or [])
            hist = (hist + [
                {"role": "user", "text": u_msg},
                {"role": "bot", "text": ai_answer},
            ])[-30:]
            st_c["chat_history"] = hist
            _save_state(st_c)

    return {"ok": True, "engine": used_engine, "reply": ai_answer, "slots_count": len(docs)}


def summarize_slots_hybrid(user_question: str = "", log_to_chat: bool = True, gemini_approved: bool = False) -> dict:
    with LOCK:
        st = _load_state()
        slots = st.get("slots", {})
        last_results = list(st.get("last_results") or [])
        last_query = str(st.get("last_query") or "").strip()

    q_eff = (user_question or "").strip() or last_query
    filled = [
        (f"슬롯 {k}", slots[k])
        for k in ("A", "B", "C", "D", "E")
        if (slots.get(k, {}).get("text") or "").strip() or (slots.get(k, {}).get("title") or "").strip()
    ]
    if not filled:
        if not last_results:
            return {"ok": False, "error": "슬롯이나 검색 결과가 없습니다. 먼저 검색을 실행해 주세요."}
        filled = _enrich_rows_for_qa(last_results, max_docs=3)
        if not filled:
            return {"ok": False, "error": "분석할 웹 문서를 가져오지 못했습니다. 검색 결과에서 체크박스(☑)로 문서를 담아 주세요."}
    return _analyze_docs_hybrid(filled, user_question=q_eff, log_to_chat=log_to_chat, gemini_approved=gemini_approved)


def evaluate_slot_logic(slot_a: str, op: str, slot_b: str, log_to_chat: bool = False) -> dict:
    with LOCK:
        st = _load_state()
        sa = st["slots"].get(slot_a, {})
        sb = st["slots"].get(slot_b, {})
    txt_a, txt_b = sa.get("text", "") or "", sb.get("text", "") or ""
    la, lb = _tokenize_list(txt_a), _tokenize_list(txt_b)
    wa, wb = set(la), set(lb)
    op = (op or "AND").upper()
    if op == "AND":
        res = wa & wb
        desc = "두 문서에 공통으로 나타나는 핵심 주제와 교집합 개념을 중심으로 분석했습니다."
    elif op == "OR":
        res = wa | wb
        desc = "두 문서의 전체 내용을 하나로 통합해 핵심 흐름과 공통·개별 논점을 정리했습니다."
    elif op == "NOT":
        res = wa - wb
        desc = f"슬롯 {slot_a} 문서에는 강조되지만 슬롯 {slot_b} 문서에는 없는 고유 관점을 추출했습니다."
    elif op in ("EOR", "XOR"):
        res = wa ^ wb
        desc = "양쪽 문서 중 어느 한쪽에만 등장하는 차별화·대조 포인트를 추출했습니다."
    elif op == "EAND":
        res = (wa & wb) if (wa and wb) else set()
        desc = "두 슬롯이 모두 채워진 상태에서의 엄격 공통 핵심어를 추출했습니다."
    elif op == "NAND":
        res = (wa | wb) - (wa & wb)
        desc = "공통 배경을 제외하고 각 문서가 따로 다루는 주변·고유 요소를 정리했습니다."
    elif op == "NOR":
        res = set() if (wa or wb) else set()
        desc = "두 슬롯의 공백 여부를 점검하는 부정 논리합 결과입니다."
    else:
        return {"ok": False, "error": f"지원하지 않는 연산자: {op}"}

    union_n = len(wa | wb) or 1
    common_set = wa & wb
    only_a_set = wa - wb
    only_b_set = wb - wa
    jacc = round((len(common_set) / union_n) * 100.0, 1)

    top_terms = _ranked_terms(la + lb, res, limit=30)
    common_top = _ranked_terms(la + lb, common_set, limit=8)
    only_a_top = _ranked_terms(la, only_a_set, limit=6)
    only_b_top = _ranked_terms(lb, only_b_set, limit=6)

    ta = sa.get("title") or f"슬롯 {slot_a}"
    tb = sb.get("title") or f"슬롯 {slot_b}"

    if jacc >= 35.0:
        rel_msg = "매우 밀접함 (동일·유사 주제를 직접 공유)"
    elif jacc >= 15.0:
        rel_msg = "연관성 보통 (핵심 배경·키워드를 일부 공유)"
    elif common_set:
        rel_msg = "부분 연관 (일부 접점 외 각기 다른 시각·주제)"
    else:
        rel_msg = "독립적 (직접 겹치는 핵심어가 거의 없음)"

    # 핵심 문장 발췌 (공통 맥락 + 각 슬롯 요약)
    focus_common = common_top or top_terms
    sent_a_common = _pick_key_sentences(txt_a, focus_common, max_sent=2)
    sent_b_common = _pick_key_sentences(txt_b, focus_common, max_sent=2)
    sent_a_uniq = _pick_key_sentences(txt_a, only_a_top or la[:10], max_sent=1)
    sent_b_uniq = _pick_key_sentences(txt_b, only_b_top or lb[:10], max_sent=1)

    lines = [
        f"📊 [{ta}] vs [{tb}] · 자연어 논리 분석 ({op})",
        f"• 연관도: 자카드 유사도 {jacc}% — {rel_msg}",
        f"• 분석 방향: {desc}",
        "",
        "1️⃣ 공통점 및 핵심 요약",
    ]
    if common_top:
        lines.append(f"  - 공통 핵심어({len(common_set)}개): {', '.join(common_top)}")
    else:
        lines.append("  - 공통 핵심어: 뚜렷하게 겹치는 핵심 키워드가 없습니다.")
    if sent_a_common:
        lines.append(f"  - [슬롯 {slot_a}] 핵심 문맥: \"{' / '.join(sent_a_common)}\"")
    if sent_b_common:
        lines.append(f"  - [슬롯 {slot_b}] 핵심 문맥: \"{' / '.join(sent_b_common)}\"")

    lines.append("")
    lines.append("2️⃣ 차이점 및 문서별 고유 포인트")
    if only_a_top or sent_a_uniq:
        lines.append(f"  - [슬롯 {slot_a} 고유] {', '.join(only_a_top) if only_a_top else '(해당 없음)'}")
        if sent_a_uniq and sent_a_uniq != sent_a_common:
            lines.append(f"    ↳ \"{sent_a_uniq[0]}\"")
    if only_b_top or sent_b_uniq:
        lines.append(f"  - [슬롯 {slot_b} 고유] {', '.join(only_b_top) if only_b_top else '(해당 없음)'}")
        if sent_b_uniq and sent_b_uniq != sent_b_common:
            lines.append(f"    ↳ \"{sent_b_uniq[0]}\"")

    lines.append("")
    lines.append("3️⃣ 종합 정리 설명")
    if not txt_a.strip() or not txt_b.strip():
        lines.append("  - 한쪽 슬롯이 비어 있어 비교 분석이 제한적입니다. 문서 2개를 모두 담아 실행해 주세요.")
    elif op in ("AND", "EAND"):
        if common_top:
            lines.append(
                f"  - 두 문서는 '{', '.join(common_top[:4])}' 등을 공통 축으로 연결되며(유사도 {jacc}%), "
                f"슬롯 {slot_a}는 '{', '.join(only_a_top[:3]) or '전반적 맥락'}', "
                f"슬롯 {slot_b}는 '{', '.join(only_b_top[:3]) or '세부 관점'}'에 무게를 두고 있습니다."
            )
        else:
            lines.append(f"  - 두 문서는 서로 다른 영역({', '.join(only_a_top[:3])} vs {', '.join(only_b_top[:3])})을 다루고 있어 교집합이 적습니다.")
    elif op == "OR":
        lines.append(
            f"  - 두 문서를 통합하면 '{', '.join((common_top + top_terms)[:5])}' 주제를 아우르는 총 {len(res)}개 핵심 개념으로 정리됩니다."
        )
    elif op == "NOT":
        lines.append(
            f"  - 슬롯 {slot_b}와 겹치는 배경을 빼고 나면, 슬롯 {slot_a}만의 핵심 논점은 '{', '.join(only_a_top[:5]) or '특이사항 없음'}'({len(res)}개)입니다."
        )
    else:
        lines.append(
            f"  - 연산({op}) 결과 총 {len(res)}개 어휘가 도출되었으며, 주요 차별 키워드는 '{', '.join(top_terms[:5]) or '없음'}'입니다."
        )

    detail = "\n".join(lines)
    summary = f"슬롯 {slot_a}({len(wa)}어휘) {op} 슬롯 {slot_b}({len(wb)}어휘) → 결과 {len(res)}어휘 (유사도 {jacc}%)"
    if log_to_chat:
        with LOCK:
            st_c = _load_state()
            hist = list(st_c.get("chat_history") or [])
            hist = (hist + [
                {"role": "user", "text": f"🧮 자연어 논리 분석: 슬롯 {slot_a} {op} 슬롯 {slot_b}"},
                {"role": "bot", "text": detail},
            ])[-30:]
            st_c["chat_history"] = hist
            _save_state(st_c)
    return {
        "ok": True,
        "op": op,
        "slot_a": slot_a,
        "slot_b": slot_b,
        "title_a": ta,
        "title_b": tb,
        "count_a": len(wa),
        "count_b": len(wb),
        "count": len(res),
        "jaccard": jacc,
        "terms": top_terms,
        "summary": summary,
        "detail": detail,
    }


def _analyze_filled_slots_nl(query_text: str) -> str:
    with LOCK:
        st = _load_state()
        slots = st.get("slots", {})
    filled = [k for k in ("A", "B", "C", "D", "E") if (slots.get(k, {}).get("text") or "").strip() or (slots.get(k, {}).get("title") or "").strip()]
    if not filled:
        return "아직 슬롯에 담긴 문서가 없습니다. 먼저 검색 결과에서 체크박스(☑)로 문서 1~2개를 담아 주세요."
    if len(filled) == 1:
        k = filled[0]
        s = slots[k]
        txt = s.get("text", "")
        toks = _tokenize_list(txt)
        top_k = _ranked_terms(toks, set(toks), limit=8)
        sents = _pick_key_sentences(txt, top_k, max_sent=3)
        return (
            f"📝 [슬롯 {k}: {s.get('title') or '문서'}] 단독 요약 정리\n"
            f"• 분량: {len(txt)}자 ({len(set(toks))}개 핵심 어휘)\n"
            f"• 주요 키워드: {', '.join(top_k) if top_k else '-'}\n"
            + ("• 핵심 문장 요약:\n  - " + "\n  - ".join(sents) if sents else "• 본문 요약할 문장이 충분하지 않습니다. [🌐 본문 수집] 후 다시 담아 보세요.")
        )
    ql = (query_text or "").lower()
    if any(w in ql for w in ("차이", "다른", "비교 제외", "not")):
        op = "NOT"
    elif any(w in ql for w in ("전체", "통합", "모두", "합치", "or")):
        op = "OR"
    else:
        op = "AND"
    r = evaluate_slot_logic(filled[0], op, filled[1], log_to_chat=False)
    extra = ""
    if len(filled) > 2:
        others = ", ".join(f"슬롯 {x}({slots[x].get('title', '')[:18]})" for x in filled[2:])
        extra = f"\n\n📌 참고: 추가로 {others} 도 채워져 있습니다. (예: '논리 {filled[0]} AND {filled[2]}')"
    return r["detail"] + extra


def save_to_slot(slot_id: str, title: str, url: str, text: str, force: bool = False) -> dict:
    req_sid = (slot_id or "AUTO").strip().upper()
    if req_sid not in ("AUTO", "A", "B", "C", "D", "E"):
        return {"ok": False, "error": "슬롯은 AUTO 또는 A~E만 가능합니다."}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    txt = (text or "").strip()
    if url and len(txt) < 350 and not url.startswith(("slot://", "history://")):
        db_hit = ""
        with core.make_sqlite_conn(DB_PATH) as conn:
            row = conn.execute("SELECT body FROM docs WHERE url=?", (url,)).fetchone()
            if row and row["body"]:
                db_hit = row["body"][:20000]
        if db_hit:
            txt = db_hit
        else:
            # 자연어 분석 품질을 위해 공개 웹 본문을 빠르게 1회 보강 수집(실패 시 요약문 유지)
            try:
                pre = _safe_browsing_precheck(url)
                if pre.get("ok"):
                    _, full_body = _fetch_clean_web_text(url, timeout=5)
                    if len(full_body) > len(txt):
                        txt = full_body[:20000]
            except Exception:
                pass
    with LOCK:
        st = _load_state()
        slots = st["slots"]
        if req_sid == "AUTO":
            sid = ""
            for k in ("A", "B", "C", "D", "E"):
                cur = slots.get(k) or {}
                if not (cur.get("text") or "").strip() and not (cur.get("title") or "").strip():
                    sid = k
                    break
            if not sid:
                return {"ok": False, "error": "슬롯 A~E가 모두 고정되어 있습니다. [✕ 비우기] 후 담아 주세요."}
        else:
            sid = req_sid
            cur = slots.get(sid) or {}
            if not force and ((cur.get("text") or "").strip() or (cur.get("title") or "").strip()):
                return {
                    "ok": False,
                    "need_confirm": True,
                    "slot": sid,
                    "existing_title": cur.get("title") or f"슬롯 {sid}",
                    "error": f"슬롯 {sid}는 [{cur.get('title') or '기존 자료'}]로 고정되어 있습니다. 덮어쓰시겠습니까?",
                }
        slots[sid] = {"title": (title or f"슬롯 {sid}")[:160], "url": url or "", "text": txt[:25000], "updated_at": now}
        _save_state(st)
    return {"ok": True, "slot": sid, "chars": len(txt), "message": f"슬롯 {sid}에 [{title[:30]}] 고정 완료 ({len(txt)}자)"}


def clear_slot(slot_id: str) -> dict:
    sid = (slot_id or "A").upper()
    if sid not in ("A", "B", "C", "D", "E"):
        return {"ok": False, "error": "슬롯은 A~E만 가능합니다."}
    with LOCK:
        st = _load_state()
        st["slots"][sid] = {"title": "", "url": "", "text": "", "updated_at": ""}
        _save_state(st)
    return {"ok": True, "message": f"슬롯 {sid} 비우기 완료"}


def refresh_watch_links() -> dict:
    with LOCK:
        st = _load_state()
        links = list(st.get("watch_links") or [])
    ok_cnt, chg_cnt = 0, 0
    details = []
    for lk in links:
        r = fetch_and_index_url(lk["url"])
        if r.get("ok"):
            ok_cnt += 1
            if r.get("changed"):
                chg_cnt += 1
        details.append({"url": lk["url"], "ok": r.get("ok", False), "changed": r.get("changed", False)})
    pol = core.record_update_event(M1_VERSION, f"감시 웹 링크 {ok_cnt}/{len(links)}건 갱신 (변경 {chg_cnt}건)", [x["url"] for x in links])
    return {"ok": True, "checked": len(links), "success": ok_cnt, "changed": chg_cnt, "policy": pol, "details": details}


def check_url_with_m5(url: str) -> dict:
    """로컬 Safe Browsing 사전검사(해시 프리픽스 포함) + 모듈 5(:8895) 연계 확인."""
    pre = _safe_browsing_precheck(url)
    return {
        "ok": True,
        "url": url,
        "prefix": pre.get("prefix", ""),
        "level": pre.get("level", "안전") if pre.get("ok") else "차단",
        "warnings": pre.get("warnings") or ([pre.get("reason")] if not pre.get("ok") else []),
        "m5_port": core.PORTS["m5"],
    }


def _answer_search_query(q: str) -> str:
    r = search_unified(q)
    if not r.get("ok"):
        return r.get("error", "검색 실패")
    rows = r.get("rows", [])
    if r.get("scope") == "logic_search":
        lines = "\n".join(f"• [{x['source']}] {x['title']} — {x['url']}" for x in rows[:12])
        related = r.get("related_rows", [])
        extra = ""
        if related:
            extra = "\n\n관련 자료(부분 일치 · 정확 일치 아님)\n" + "\n".join(
                f"• [{', '.join(x['matched_terms'])}] {x['title']} — {x['url']}" for x in related[:12])
        return f"🔍 논리검색 결과 {len(rows)}건\n" + (lines or "조건에 맞는 결과 없음") + extra + "\n" + r.get("engine_note", "")
    if rows:
        docs = _enrich_rows_for_qa(rows, max_docs=3)
        if docs:
            ans = _analyze_docs_hybrid(docs, user_question=q, log_to_chat=False)
            return ans["reply"] if ans.get("ok") else ans.get("error", "")
        return f"🔍 「{q}」 최상위 검색 결과 ({len(rows)}건):\n" + "\n".join(f"• [{x['source']}] {x['title']}" for x in rows[:5])
    return f"🔍 「{q}」에 대한 최신 관련 자료를 찾지 못했습니다. 검색어를 조금 바꾸거나 공개 웹 URL을 직접 수집해 주세요."


def run_nl(cmd: str) -> dict:
    raw = (cmd or "").strip()
    if not raw:
        return {"ok": False, "error": "명령을 입력하세요."}
    with LOCK:
        st = _load_state()
        st["chat_history"] = (st.get("chat_history") or [])[-30:] + [{"role": "user", "text": raw}]
        _save_state(st)
    if raw.startswith("수집 "):
        r = collect_public_web_input(raw[3:].strip())
        if r.get("ok"):
            rep = r.get("message") or f"✅ 수집·색인 완료: {r.get('title')} ({r.get('chars')}자)"
        else:
            rep = r.get("error", "실패")
    elif raw.startswith("논리 "):
        expr = raw[3:].strip()
        m = re.fullmatch(r"([A-E])\s+(AND|OR|NOT|EOR|XOR|EAND|NAND|NOR)\s+([A-E])", expr, re.I)
        if m:
            result = evaluate_slot_logic(m.group(1).upper(), m.group(2).upper(), m.group(3).upper())
            rep = result.get("detail") or result.get("error", "연산 실패")
        else:
            try:
                tree = parse_logic_query(expr, required=True)
                if all(re.fullmatch(r"[A-Za-z]", t) for t in _logic_terms(tree)):
                    rep = evaluate_multi_slot_logic(tree)
                else:
                    rep = _answer_search_query(expr)
            except ValueError as exc:
                rep = str(exc)
    elif raw.startswith("검색 ") or (not raw.startswith("@") and _LOGIC_OPS.search(raw)):
        rep = _answer_search_query(raw[3:].strip() if raw.startswith("검색 ") else raw)
    elif "슬롯" in raw and ("현황" in raw or "상태" in raw):
        with LOCK:
            sl = _load_state()["slots"]
        lines = [f"- 슬롯 {k}: {sl[k]['title'] or '비어 있음'} ({len(sl[k]['text'])}자)" for k in ("A", "B", "C", "D", "E")]
        rep = "📦 현재 5슬롯 현황:\n" + "\n".join(lines)
    elif any(kw in raw for kw in ("요약", "정리", "해설", "설명")) and len(raw) <= 20:
        rs = summarize_slots_hybrid(raw, log_to_chat=False)
        rep = rs["reply"] if rs.get("ok") else rs.get("error", "분석 실패")
    elif any(kw in raw for kw in ("공통점", "차이점", "비교")) and len(raw) <= 20:
        rep = _analyze_filled_slots_nl(raw)
    elif "갱신" in raw or "업데이트" in raw:
        r = refresh_watch_links()
        rep = f"🔄 감시 웹 문서 {r['success']}/{r['checked']}건 점검 완료 (변경 {r['changed']}건)"
    elif "사용법" in raw or "도움" in raw:
        rep = "사용 가능 명령: '트럼프 관세가 한국에 미치는 파급력은?'(질문 자동 검색·분석), '공통점 분석', '요약 정리', '논리 A AND B', '논리 (A 또는 B) 그리고 C 제외 D', '검색 중동 그리고 유가 제외 선물', '@슬롯 키워드'"
    else:
        rep = _answer_search_query(raw)
    with LOCK:
        st = _load_state()
        st["chat_history"] = (st.get("chat_history") or [])[-30:] + [{"role": "bot", "text": rep}]
        _save_state(st)
    return {"ok": True, "reply": rep}


HTML_M1 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 1 통합 포털</title>
<style>{core.COMMON_CSS}
.tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}}
.tab{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px}}
.tab.active{{background:#2563eb;color:#fff;border-color:#3b82f6;font-weight:700}}
.slot-card{{background:#0a1326;border:1px solid var(--line);border-radius:8px;padding:8px;margin-bottom:6px}}
.chip{{display:inline-block;background:#162442;border:1px solid #2b447a;border-radius:999px;padding:2px 8px;margin:2px;font-size:11.5px}}
.res-item{{padding:8px;border:1px solid var(--line);border-radius:8px;margin-bottom:8px;background:#0a1326}}
.res-url{{display:block;font-size:11.5px;color:#60a5fa;text-decoration:none;word-break:break-all;margin:3px 0 4px 0}}
.res-url:hover{{text-decoration:underline;color:#93c5fd}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🔍 뉴 쿠글 · 모듈 1 통합 포털 (v{M1_VERSION})</strong>
<span id="pol-badge" class="badge">주간/월간 점검: -</span>
<span id="browser-badge" class="badge" title="현재 접속한 웹 브라우저와 기기 내 자동 번역 지원 여부를 표시합니다.">🌐 브라우저 확인 중...</span></div>
<div class="row"><button type="button" onclick="openAiModal()" title="0원 로컬 TextRank · PC 내장 Ollama · 선택형 Gemini API 요약 엔진 설정">🧠 요약 엔진</button>
<button type="button" onclick="openTranslateGuide()" title="현재 브라우저에 맞는 한국어 번역 방법과 조언을 봅니다.">🌐 번역 안내</button>
<button type="button" onclick="refreshWatch()" title="등록된 감시 웹 링크를 일괄 수집·색인합니다.">🔄 감시 링크 일괄 갱신</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false" title="F1 도우미">📘 도우미</button>
<label class="badge" title="풍선도움말 켜기/끄기"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>

<div class="panel">
<div class="row" style="margin-bottom:8px">
<input id="q-inp" list="omnibox-suggest" type="text" style="flex:1" placeholder="검색어 · 중동 그리고 유가 제외 선물 · @슬롯" onkeydown="if(event.key==='Enter')doSearch()" title="논리검색 최대 4개: 그리고(AND), 또는(OR), 제외(NOT), 괄호. 예: (중동 또는 유럽) 그리고 유가 제외 선물. 기존 @슬롯/@히스토리/@감시 지원">
<datalist id="omnibox-suggest"><option value="@슬롯 "><option value="@히스토리 "><option value="@감시 "></datalist>
<button type="button" class="primary" onclick="doSearch()">🔍 쿠글 결과 보기</button>
<select id="default-site-select" onchange="onSiteChange()" title="기본 외부 검색 사이트 선택 (변경 시 쿠글 결과창에 바로 반영)"><option value="google">구글 (Google/통합)</option><option value="yahoo">야후 (Yahoo 크롤링)</option><option value="edge">엣지 (Bing 크롤링)</option></select>
<button type="button" onclick="openExternalSite()" title="새 창으로 나가지 않고 선택한 사이트 결과를 크롤링해 쿠글 검색창에 바로 뿌립니다.">🌐 선택 사이트 검색</button>
</div>
<div class="row">
<input id="u-inp" type="text" style="flex:1" placeholder="수집할 공개 웹 URL (https://...) 또는 한글 키워드 직접 입력 (예: 이재명, 트럼프 관세)" onkeydown="if(event.key==='Enter')doFetch()" title="한글 도메인·경로 URL은 물론, 한글 검색어를 입력해도 관련 공개 웹 문서를 다이렉트로 찾아 자동 수집·색인합니다.">
<button type="button" class="green" onclick="doFetch()">🌐 웹 문서 수집·색인</button>
<label class="badge" title="검색 시 최상위 최신 결과를 바탕으로 대화창에 설명·요약·정리를 자동 작성합니다."><input id="auto-explain-cb" type="checkbox" checked> 검색 시 대화창 자동 설명</label>
<div class="row" style="font-size:11.5px"><button type="button" style="padding:2px 7px;font-size:11px" onclick="quickScope('@슬롯 ')">@슬롯</button><button type="button" style="padding:2px 7px;font-size:11px" onclick="quickScope('@히스토리 ')">@히스토리</button><button type="button" style="padding:2px 7px;font-size:11px" onclick="quickScope('@감시 ')">@감시</button><span id="recent-box" class="row" style="font-size:11.5px"></span></div>
</div>
</div>

<div class="grid-2">
<div>
<div class="panel">
<div class="row" style="justify-content:space-between"><strong>📄 통합 결과 창</strong><span id="res-meta" class="badge">대기 중</span></div>
<div class="tabs">
<button type="button" id="tab-btn-1" class="tab" onclick="swResTab(1)">🌐 기본 사이트 검색</button>
<button type="button" id="tab-btn-2" class="tab active" onclick="swResTab(2)">📋 검색 결과 (12건 · P1~)</button>
</div>
<div id="res-tab-1" hidden>
<div class="row" style="margin-bottom:8px">
<input id="cse-url" type="text" style="flex:1" placeholder="선택: 사용자 지정 검색 엔진 URL">
<button type="button" onclick="saveSiteCfg()">기본 사이트 저장</button>
</div>
<div class="row">
<button type="button" class="primary" onclick="openExternalSite()">🌐 선택한 기본 사이트 결과 쿠글에 뿌리기</button>
<button type="button" class="green" onclick="doSearch()">🔍 쿠글 통합검색(탭 2) 실행</button>
</div>
<div class="badge" style="margin-top:8px;display:block">크로니엄 Omnibox 팁: 검색창에 <b>@슬롯 키워드</b>, <b>@히스토리 키워드</b>, <b>@감시 키워드</b>를 입력해 범위를 즉시 좁힐 수 있습니다.</div>
</div>
<div id="res-tab-2">
<div class="row" style="margin-bottom:8px;justify-content:space-between">
<div class="row"><span id="auto-slot-badge" class="badge" title="체크박스(☑) 또는 [📥 슬롯 담기]를 누르면 비어 있는 슬롯(A→B→C→D→E)에 자동으로 순서대로 고정됩니다.">📥 자동 슬롯: A 대기</span>
<button type="button" id="btn-tr-all" style="padding:4px 9px;font-size:12px" onclick="translateAllVisible()" title="외부 서버 전송 없이 브라우저 내장 기기 번역으로 현재 페이지 외국어 결과를 한글로 변환합니다.">🇰🇷 현재 목록 한글 번역</button>
<button type="button" style="padding:4px 9px;font-size:12px" onclick="quickLogicAB()" title="슬롯 A와 B에 담긴 문서를 바로 논리연산합니다.">🧮 A·B 논리연산</button>
<button type="button" class="primary" style="padding:4px 9px;font-size:12px" onclick="runHybridSummary()" title="슬롯에 담긴 문서들을 바탕으로 핵심 배경·분야별 내용·공통점·종합 설명을 대화창에 정리합니다.">📝 종합 요약·설명</button></div>
<div id="pager" class="row"></div>
</div>
<div id="res-box" style="max-height:380px;overflow:auto"></div>
</div>
</div>

<div class="panel"><strong>🧮 5슬롯(A~E) 관리 & 자연어 논리연산</strong>
<div id="slots-box" style="margin:8px 0"></div>
<div class="row" style="margin:8px 0">
<select id="sa"><option>A</option><option>B</option><option>C</option><option>D</option><option>E</option></select>
<select id="sop"><option>AND</option><option>OR</option><option>NOT</option><option>EOR</option><option>EAND</option><option>NAND</option><option>NOR</option></select>
<select id="sb"><option>B</option><option>A</option><option>C</option><option>D</option><option>E</option></select>
<button type="button" class="primary" onclick="doLogic()">연산 실행</button>
<button type="button" class="green" onclick="runHybridSummary()">📝 종합 요약·설명</button>
<button type="button" onclick="openLogicModal()">🪟 상세 결과 창</button>
</div>
<div id="logic-out" class="badge" style="display:block;white-space:pre-wrap;line-height:1.5">연산 대기 중</div>
<div id="logic-chips" style="margin-top:6px"></div>
</div>
</div>

<div>
<div class="panel">
<div class="row" style="justify-content:space-between"><strong>💬 대화형 자연어 실행 창</strong>
<div class="row"><button type="button" onclick="openChatModal()">🪟 큰 창으로 보기</button><button type="button" onclick="clearChat()">비우기</button></div></div>
<div id="chat-feed" class="chat-feed" style="height:360px;margin:8px 0"></div>
<div class="row"><input id="nl-inp" type="text" style="flex:1" placeholder="질문 입력 시 자동 검색·분석! 예: 트럼프 관세가 한국에 미치는 파급력은?, 요약 정리" onkeydown="if(event.key==='Enter')sendNl()">
<button type="button" class="primary" onclick="sendNl()">실행</button></div>
</div>
<div class="panel"><strong>🔗 감시 웹 링크 (주간/월간 자동 점검)</strong>
<div id="watch-box" style="margin-top:8px;max-height:170px;overflow:auto;font-size:12.5px"></div></div>
</div>
</div></div>

<div id="logic-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🧮 5슬롯 논리연산 상세 해설</strong><button type="button" onclick="document.getElementById('logic-modal').hidden=true">닫기</button></div>
<pre id="logic-modal-body" style="white-space:pre-wrap;font-family:inherit;line-height:1.55;margin:0"></pre>
<div id="logic-modal-chips" style="margin-top:10px"></div>
</div></div>

<div id="chat-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win" style="width:min(820px,95vw)">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>💬 대화형 자연어 실행 창 (큰 창)</strong><button type="button" onclick="document.getElementById('chat-modal').hidden=true">닫기</button></div>
<div id="chat-feed-big" class="chat-feed" style="height:60vh"></div>
</div></div>

<div id="tr-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🌐 브라우저 감지 및 한국어 번역 조언</strong><button type="button" onclick="document.getElementById('tr-modal').hidden=true">닫기</button></div>
<div id="tr-guide-body" style="line-height:1.65;font-size:13px"></div>
</div></div>


<div id="ai-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true"><div class="modal-win">
<div class="row" style="justify-content:space-between;margin-bottom:8px"><strong>🧠 모듈 1 요약·설명 엔진 설정</strong><button type="button" onclick="document.getElementById('ai-modal').hidden=true">닫기</button></div>
<div class="slot-card" style="font-size:12.5px;line-height:1.55">
  <div><b>현재 로컬 AI(Ollama) 상태:</b> <span id="ai-ol-status">확인 중...</span></div>
  <div style="margin-top:4px"><b>저장된 Gemini 키:</b> <span id="ai-gm-status">-</span></div>
</div>
<div style="margin-top:10px;font-size:12.5px">
  <label style="display:block;margin-bottom:6px"><b>동작 방식 선택</b>
    <select id="ai-mode-sel" style="width:100%;margin-top:4px">
      <option value="auto">자동 (로컬 Ollama → 0원 로컬 TextRank)</option>
      <option value="local_only">0원 로컬 요약만 사용 (TextRank + 분야별 정리 · 외부 전송 0)</option>
      <option value="ollama">내 PC 무료 로컬 AI (Ollama) 우선 사용</option>
      <option value="gemini">선택형 Gemini API (수동 요약마다 전송·과금 승인 필요)</option>
    </select>
  </label>
  <label style="display:block;margin-bottom:6px"><b>Ollama 모델명 (선택)</b>
    <input id="ai-ol-model" type="text" style="width:100%;margin-top:4px" placeholder="예: gemma3:4b, qwen2.5:7b, llama3.2">
  </label>
  <label style="display:block;margin-bottom:6px"><b>Gemini 모델명 (선택 · 가장 저렴한 경량 모델 권장)</b>
    <input id="ai-gm-model" type="text" style="width:100%;margin-top:4px" placeholder="예: gemini-3.5-flash-lite">
  </label>
  <label style="display:block;margin-bottom:8px"><b>Gemini API 키 (선택 · 미입력 시 0원 로컬 요약으로 동작)</b>
    <input id="ai-gm-key" type="password" style="width:100%;margin-top:4px" placeholder="새로 입력할 때만 적으세요 (ENC1 암호화 저장)">
  </label>
</div>
<div class="row" style="justify-content:flex-end;gap:8px;margin-top:8px">
  <button type="button" onclick="clearGeminiKey()">저장된 키 삭제</button>
  <button type="button" class="primary" onclick="saveAiCfg()">설정 저장</button>
</div>
</div></div>

<script>{core.COMMON_TIP_AND_HELP_JS}
let STATE={{slots:{{}},last_results:[],last_related_results:[],recent_queries:[],watch_links:[],chat_history:[]}};
let CUR_PAGE=1;
const PAGE_SIZE=12;
let LAST_LOGIC=null;
let SEARCH_SEQ=0;
let LAST_ENGINE_NOTE='';

function swResTab(n){{
  document.getElementById('res-tab-1').hidden=(n!==1);
  document.getElementById('res-tab-2').hidden=(n!==2);
  document.getElementById('tab-btn-1').classList.toggle('active',n===1);
  document.getElementById('tab-btn-2').classList.toggle('active',n===2);
}}

async function load(){{
  const d=await apiJson('/api/m1/state');
  STATE=d;
  LAST_ENGINE_NOTE=d.last_engine_note||'';
  document.getElementById('pol-badge').textContent=`주간 D-${{d.policy.weekly_remaining_days}} · 월간 D-${{d.policy.monthly_remaining_days}}`;
  document.getElementById('default-site-select').value=d.default_site||'google';
  document.getElementById('cse-url').value=d.cse_url||'';
  document.getElementById('recent-box').innerHTML=(d.recent_queries||[]).slice(0,5).map(q=>`<button type="button" style="padding:2px 7px;font-size:11px" onclick="quickSearch('${{esc(q)}}')">${{esc(q)}}</button>`).join('');
  const dl=document.getElementById('omnibox-suggest');if(dl){{const base=['@슬롯 ','@히스토리 ','@감시 '];const rec=(d.recent_queries||[]).slice(0,8);dl.innerHTML=[...base,...rec].map(x=>`<option value="${{esc(x)}}">`).join('');}}
  renderSlots();
  renderResults();
  renderWatch();
  const chatHtml=(d.chat_history||[]).map(m=>`<div class="msg ${{m.role==='user'?'user':'bot'}}">${{esc(m.text)}}</div>`).join('');
  const cf=document.getElementById('chat-feed');
  const cfb=document.getElementById('chat-feed-big');
  if(cf){{cf.innerHTML=chatHtml;cf.scrollTop=cf.scrollHeight;}}
  if(cfb){{cfb.innerHTML=chatHtml;cfb.scrollTop=cfb.scrollHeight;}}
}}

function nextEmptySlot(){{
  const sl=STATE.slots||{{}};
  for(const k of ['A','B','C','D','E']){{
    const s=sl[k]||{{}};
    if(!(s.text||'').trim()&&!(s.title||'').trim())return k;
  }}
  return '';
}}
function renderSlots(){{
  const sl=STATE.slots||{{}};
  const nxt=nextEmptySlot();
  const ab=document.getElementById('auto-slot-badge');
  if(ab){{
    ab.textContent=nxt?`📥 자동 슬롯: 다음 ${{nxt}}`:'📥 자동 슬롯: 모두 고정됨';
    ab.style.color=nxt?'#60a5fa':'#fbbf24';
  }}
  document.getElementById('slots-box').innerHTML=['A','B','C','D','E'].map(k=>{{
    const s=sl[k]||{{}};
    const has=Boolean((s.text||'').trim()||(s.title||'').trim());
    const lockBadge=has?'<span class="badge" style="color:#4ade80">🔒 고정</span>':'<span class="badge">대기</span>';
    return `<div class="slot-card"><div class="row" style="justify-content:space-between"><span><b>슬롯 ${{k}}</b> ${{lockBadge}} · ${{esc(s.title||'비어 있음')}} <span class="badge">${{(s.text||'').length}}자</span></span>${{has?`<button type="button" style="padding:2px 8px;font-size:11.5px" onclick="clrSlot('${{k}}')">✕ 비우기</button>`:''}}</div></div>`;
  }}).join('');
}}

function fmtUrl(u){{
  try{{return decodeURIComponent(String(u||''));}}catch(e){{return String(u||'');}}
}}
function findSlotForResult(r){{
  if(!r)return '';
  const sl=STATE.slots||{{}};
  const ru=String(r.url||'').trim();
  const rt=String(r.title||'').trim();
  for(const k of ['A','B','C','D','E']){{
    const s=sl[k]||{{}};
    const su=String(s.url||'').trim();
    const st=String(s.title||'').trim();
    if(!st&&!(s.text||'').trim())continue;
    if(ru&&su&&ru===su)return k;
    if(!ru&&rt&&st&&rt===st)return k;
  }}
  return '';
}}
function renderResults(){{
  const rows=STATE.last_results||[];
  const totalPages=Math.max(1,Math.ceil(rows.length/PAGE_SIZE));
  if(CUR_PAGE>totalPages)CUR_PAGE=totalPages;
  const start=(CUR_PAGE-1)*PAGE_SIZE;
  const slice=rows.slice(start,start+PAGE_SIZE);
  document.getElementById('res-meta').textContent=`${{rows.length}}건 (P${{CUR_PAGE}}/${{totalPages}})`+(LAST_ENGINE_NOTE?` · ${{LAST_ENGINE_NOTE}}`:'');
  const related=STATE.last_related_results||[];
  const strict=STATE.last_search_scope==='logic_search';
  const meta=document.getElementById('res-meta');
  if(strict){{
    meta.textContent='정확 일치 '+rows.length+'건 (P'+CUR_PAGE+'/'+totalPages+')';
    meta.title=LAST_ENGINE_NOTE||'';
  }}else{{meta.title='';}}
  if(related.length)meta.textContent+=' · 관련 자료 '+related.length+'건 (별도)';
  let pg='';
  if(rows.length>0){{
    for(let i=1;i<=totalPages;i++){{
      pg+=`<button type="button" class="${{i===CUR_PAGE?'primary':''}}" style="padding:3px 8px;font-size:11.5px" onclick="CUR_PAGE=${{i}};renderResults()">P${{i}}</button>`;
    }}
  }}
  document.getElementById('pager').innerHTML=pg;
  document.getElementById('res-box').innerHTML=slice.map((r,idx)=>{{
    const gi=start+idx;
    const rawUrl=String(r.url||'').trim();
    const isWeb=rawUrl.startsWith('http://')||rawUrl.startsWith('https://');
    const prettyUrl=fmtUrl(rawUrl);
    const shortUrl=prettyUrl.length>88?(prettyUrl.slice(0,62)+'...'+prettyUrl.slice(-20)):prettyUrl;
    const urlHtml=isWeb
      ? `<a class="res-url" href="${{esc(rawUrl)}}" target="_blank" rel="noopener noreferrer" title="${{esc(prettyUrl)}}">🔗 ${{esc(shortUrl)}}</a>`
      : (rawUrl?`<div style="font-size:11.5px;color:var(--muted);margin:3px 0">${{esc(rawUrl)}}</div>`:'');
    const openBtn=isWeb?`<button type="button" style="padding:4px 8px;font-size:12px" onclick="openResUrl(${{gi}})">🔗 링크 열기</button>`:'';
    const showTit=r._tr_on&&r._tr_title?r._tr_title:r.title;
    const showSnip=r._tr_on&&r._tr_snippet?r._tr_snippet:r.snippet;
    const assignedSlot=findSlotForResult(r);
    const slotTag=assignedSlot?`<span class="badge" style="color:#4ade80;border-color:#22c55e;margin-right:4px">슬롯 ${{assignedSlot}}</span>`:'';
    const trBadge=r._tr_on?'<span class="badge" style="color:#4ade80;margin-left:4px">🇰🇷 번역됨</span>':'';
    const trBtnLabel=r._tr_on?'🌐 원문 보기':'🇰🇷 한글 번역';
    return `<div class="res-item">
      <div class="row" style="justify-content:space-between"><label class="row" style="cursor:pointer;gap:6px;flex:1;min-width:0"><input type="checkbox" style="width:16px;height:16px;cursor:pointer;accent-color:#3b82f6;flex-shrink:0" ${{assignedSlot?'checked':''}} onchange="toggleResultSlot(${{gi}},this)" title="체크하면 빈 슬롯(A→B→C→D→E)에 순서대로 고정되고, 해제하면 비워집니다.">${{slotTag}}<b>${{gi+1}}. [${{esc(r.source||'FTS5')}}] ${{esc(showTit)}}${{trBadge}}</b></label><span class="badge">${{esc(r.fetched_at||'-')}}</span></div>
      ${{urlHtml}}
      <div style="font-size:12px;color:var(--muted);margin:4px 0">${{esc(showSnip)}}</div>
      <div class="row" style="margin-top:6px">
        ${{openBtn}}
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="translateResult(${{gi}})">${{trBtnLabel}}</button>
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="putSlot(${{gi}})">📥 슬롯 담기</button>
        <select style="padding:3px 5px;font-size:11.5px" title="원하는 슬롯(A~E)에 바로 고정" onchange="if(this.value){{putSlot(${{gi}},this.value);this.value='';}}"><option value="">지정▾</option><option value="A">A</option><option value="B">B</option><option value="C">C</option><option value="D">D</option><option value="E">E</option></select>
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="fetchFromRes(${{gi}})">🌐 본문 수집</button>
        <button type="button" style="padding:4px 8px;font-size:12px" onclick="checkM5(${{gi}})">🛡️ 모듈 5 검사</button>
      </div>
    </div>`;
  }}).join('')||(strict?'<div class="badge">정확 일치 0건. 관련 자료는 전체 논리조건을 만족한 결과가 아닙니다.</div>':'<div class="badge">검색 결과가 없습니다. 검색어를 입력하거나 웹 문서를 수집해 주세요.</div>');
  if(!rows.length&&related.length){{
    const box=document.getElementById('res-box');
    const heading=document.createElement('div');
    heading.style.cssText='margin:10px 0 6px;color:#fbbf24;font-weight:bold';
    heading.textContent='관련 자료 · 부분 일치 (정확 일치와 별도)';
    box.appendChild(heading);
    for(const r of related){{
      const panel=document.createElement('div');
      panel.className='res-item';
      const title=document.createElement('b');
      title.textContent='['+(r.source||'관련')+'] '+(r.title||'');
      panel.appendChild(title);
      const hits=r.matched_terms||[];
      const evidence=document.createElement('div');
      evidence.className='badge';
      evidence.style.cssText='display:block;margin:4px 0;color:#fbbf24';
      evidence.textContent='확인된 포함어 '+hits.length+'/'+(Number(r.match_total)||0)+': '+hits.join(', ');
      panel.appendChild(evidence);
      const u=String(r.url||'');
      if(u.startsWith('https://')||u.startsWith('http://')){{
        const a=document.createElement('a');
        a.className='res-url';a.href=u;a.target='_blank';a.rel='noopener noreferrer';a.textContent=u;
        panel.appendChild(a);
      }}
      const snippet=document.createElement('div');
      snippet.style.cssText='font-size:12px;color:var(--muted)';
      snippet.textContent=r.snippet||'';
      panel.appendChild(snippet);
      if(u.startsWith('https://')||u.startsWith('http://')){{
        const btn=document.createElement('button');
        btn.type='button';btn.textContent='🌐 본문 수집';
        btn.style.marginTop='5px';btn.addEventListener('click',()=>fetchDirect(u));
        panel.appendChild(btn);
      }}
      box.appendChild(panel);
    }}
  }}
  if(strict&&LAST_ENGINE_NOTE){{
    const detail=document.createElement('details');
    detail.style.cssText='margin:8px 0;font-size:12px;color:var(--muted)';
    const label=document.createElement('summary');
    label.textContent='검색원 상세 및 논리식';
    const body=document.createElement('div');
    body.textContent=LAST_ENGINE_NOTE;
    detail.appendChild(label);detail.appendChild(body);
    document.getElementById('res-box').appendChild(detail);
  }}
}}

function renderWatch(){{
  document.getElementById('watch-box').innerHTML=(STATE.watch_links||[]).map(w=>`<div style="padding:5px 0;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:8px;align-items:center"><div><div><b>[${{esc(w.category||'일반')}}]</b> ${{esc(w.title)}}</div><a class="res-url" style="margin:2px 0 0 0" href="${{esc(w.url)}}" target="_blank" rel="noopener noreferrer">${{esc(w.url)}}</a></div><button type="button" style="padding:2px 8px;font-size:11.5px;flex-shrink:0" onclick="fetchDirect('${{esc(w.url)}}')">수집</button></div>`).join('');
}}
function openResUrl(gi){{
  const r=(STATE.last_results||[])[gi];
  const u=String((r&&r.url)||'').trim();
  if(!u||!(u.startsWith('http://')||u.startsWith('https://'))){{toast('열 수 있는 웹 링크가 없습니다.');return;}}
  window.open(u,'_blank','noopener,noreferrer');
}}

function quickSearch(q){{document.getElementById('q-inp').value=q;doSearch();}}
function quickScope(prefix){{const el=document.getElementById('q-inp');el.value=prefix;el.focus();doSearch();}}
async function saveSiteCfg(){{await apiJson('/api/m1/default_site',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{default_site:document.getElementById('default-site-select').value,cse_url:document.getElementById('cse-url').value}})}});toast('기본 검색 사이트 저장됨');}}
async function onSiteChange(){{
  await saveSiteCfg();
  if(document.getElementById('q-inp').value.trim()){{
    openExternalSite();
  }}
}}
async function _runSearchReq(q, site, siteOnly){{
  const seq=++SEARCH_SEQ;
  CUR_PAGE=1;
  swResTab(2);
  LAST_ENGINE_NOTE='';
  STATE.last_results=[];
  STATE.last_related_results=[];
  STATE.last_search_scope='';
  document.getElementById('pager').innerHTML='';
  const qLabel=String(q||'').trim();
  document.getElementById('res-meta').textContent=qLabel?`🔍 "${{qLabel}}" 검색 중...`:'목록 불러오는 중...';
  document.getElementById('res-box').innerHTML=qLabel
    ? `<div class="badge" style="padding:10px">🔍 <b>${{esc(qLabel)}}</b> 최신 결과를 가져오는 중입니다...</div>`
    : '<div class="badge" style="padding:10px">로컬 색인 문서를 불러오는 중...</div>';
  try{{
    const d=await apiJson('/api/m1/search',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{query:q,site,site_only:siteOnly}})}});
    if(seq!==SEARCH_SEQ)return;
    STATE.last_results=d.rows||[];
    STATE.last_related_results=d.related_rows||[];
    STATE.last_search_scope=d.scope||'';
    LAST_ENGINE_NOTE=d.engine_note||'';
    renderResults();
    if(STATE.last_results.length===0&&d.scope!=='logic_search'){{
      document.getElementById('res-box').innerHTML=`<div class="badge" style="padding:10px">🔍 <b>${{esc(qLabel||'검색어')}}</b>에 대한 결과가 없습니다.${{LAST_ENGINE_NOTE?` (${{esc(LAST_ENGINE_NOTE)}})`:''}}</div>`;
    }}
    await load();
    if(d.engine_note&&(siteOnly||STATE.last_results.length===0))toast(d.engine_note);
    const autoEx=document.getElementById('auto-explain-cb');
    if(autoEx&&autoEx.checked&&qLabel&&!qLabel.startsWith('@')&&d.scope!=='logic_search'&&STATE.last_results.length>0){{
      _autoExplainTop(qLabel, seq);
    }}
  }}catch(e){{
    if(seq!==SEARCH_SEQ)return;
    document.getElementById('res-meta').textContent='검색 오류';
    document.getElementById('res-box').innerHTML=`<div class="badge" style="padding:10px;color:#fca5a5">검색 오류: ${{esc(e.message)}}</div>`;
    toast('검색 오류: '+e.message);
  }}
}}

async function _autoExplainTop(qLabel, seq){{
  try{{
    const feed=document.getElementById('chat-feed');
    if(feed){{
      const tmp=document.createElement('div');
      tmp.className='msg bot';
      tmp.textContent=`✍️ "${{qLabel}}" 최상위 최신 자료를 분석해 설명·요약 정리 중입니다...`;
      feed.appendChild(tmp);
      feed.scrollTop=feed.scrollHeight;
    }}
    await apiJson('/api/m1/explain_top',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{query:qLabel}})}});
    if(seq===SEARCH_SEQ)await load();
  }}catch(e){{}}
}}

async function openExternalSite(){{
  const q=document.getElementById('q-inp').value.trim();
  if(!q){{toast('먼저 위 검색창에 검색어를 입력해 주세요.');document.getElementById('q-inp').focus();return;}}
  const site=document.getElementById('default-site-select').value;
  toast(`[${{site.toUpperCase()}}] 웹 검색 결과를 새로 가져오는 중...`);
  return _runSearchReq(q, site, true);
}}

async function doSearch(){{
  const q=document.getElementById('q-inp').value;
  const site=document.getElementById('default-site-select').value;
  return _runSearchReq(q, site, false);
}}

async function doFetch(){{return fetchDirect(document.getElementById('u-inp').value);}}
async function fetchFromRes(gi){{const r=(STATE.last_results||[])[gi];if(!r||!r.url||r.url.startsWith('slot://')||r.url.startsWith('history://'))return toast('수집 가능한 웹 URL이 아닙니다.');return fetchDirect(r.url);}}
async function fetchDirect(url){{
  const target=String(url||'').trim();
  if(!target){{toast('수집할 공개 웹 URL 또는 한글 검색어를 입력해 주세요.');document.getElementById('u-inp').focus();return;}}
  toast('한글/URL 검사 및 공개 웹 문서 수집 중...');
  try{{
    const d=await apiJson('/api/m1/fetch',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{url:target}})}});
    if(d.mode==='keyword_direct'){{
      toast(d.message||'다이렉트 수집 완료');
      if(d.rows){{
        STATE.last_results=d.rows;
        STATE.last_related_results=[];
        STATE.last_search_scope='keyword_direct';
        LAST_ENGINE_NOTE=d.engine_note||'';
        CUR_PAGE=1;
        swResTab(2);
        renderResults();
      }}
      await load();
    }}else{{
      toast('수집 완료: '+d.title+' ('+d.chars+'자)');
      doSearch();
    }}
  }}catch(e){{toast(e.message);}}
}}

async function toggleResultSlot(gi, cb){{
  const r=(STATE.last_results||[])[gi];if(!r)return;
  if(cb&&cb.checked){{
    const ok=await putSlot(gi, 'AUTO', false);
    if(!ok)cb.checked=false;
  }}else{{
    const sid=findSlotForResult(r);
    if(sid)await clrSlot(sid);
    else renderResults();
  }}
}}
async function quickLogicAB(){{
  const sl=STATE.slots||{{}};
  if(!((sl.A&&(sl.A.text||sl.A.title))&&(sl.B&&(sl.B.text||sl.B.title)))){{
    toast('먼저 문서 2개를 체크하거나 슬롯 A·B에 담아 주세요.');return;
  }}
  document.getElementById('sa').value='A';
  document.getElementById('sb').value='B';
  await doLogic();
  const el=document.getElementById('logic-out');
  if(el)el.scrollIntoView({{behavior:'smooth',block:'center'}});
}}
async function putSlot(gi, explicitSid, forceOverwrite){{
  const r=(STATE.last_results||[])[gi];if(!r)return false;
  const sid=explicitSid||'AUTO';
  try{{
    const d=await apiJson('/api/m1/slot',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{slot:sid,title:r.title,url:r.url,text:r.snippet,force:Boolean(forceOverwrite)}})}});
    toast(d.message);
    await load();
    const sl=STATE.slots||{{}};
    if((sl.A&&(sl.A.text||sl.A.title))&&(sl.B&&(sl.B.text||sl.B.title))&&d.slot==='B'){{
      toast('슬롯 A·B 고정 완료! 아래 5슬롯 논리연산 또는 [🧮 A·B 논리연산]으로 바로 실행하세요.');
    }}
    return true;
  }}catch(e){{
    if(sid!=='AUTO'&&e.message&&e.message.includes('덮어쓰시겠습니까')){{
      if(confirm(e.message)){{return await putSlot(gi, sid, true);}}
      return false;
    }}
    toast(e.message);
    return false;
  }}
}}
async function clrSlot(sid){{const d=await apiJson('/api/m1/slot_clear',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{slot:sid}})}});toast(d.message);load();}}

async function checkM5(gi){{
  const r=(STATE.last_results||[])[gi];if(!r)return;
  const d=await apiJson('/api/m1/check_m5',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{url:r.url||''}})}});
  toast(`사전검사 [${{d.level}}]`+(d.warnings&&d.warnings.length?': '+d.warnings.join(', '):' · 안전'));
}}


async function runHybridSummary(){{
  toast('슬롯 문서 요약·설명 보고서를 생성하는 중...');
  try{{
    const cfg=await apiJson('/api/m1/ai_status');
    const approved=cfg.ai_mode==='gemini' && cfg.has_gemini_key && confirm('선택 문서와 질문을 Google Gemini에 전송합니다. 과금 가능성이 있습니다. 이번 1회 호출을 승인하시겠습니까?');
    const d=await apiJson('/api/m1/summarize',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{gemini_approved:approved,question:(document.getElementById('q-inp')?document.getElementById('q-inp').value.trim():'')}})}});
    document.getElementById('logic-out').textContent=d.reply||'';
    await load();
    toast(`요약 완료 (${{d.engine||'로컬'}}) · 오른쪽 대화창에 기록됨`);
  }}catch(e){{toast(e.message);}}
}}
async function openAiModal(){{
  try{{
    const d=await apiJson('/api/m1/ai_status');
    document.getElementById('ai-mode-sel').value=d.ai_mode||'local_only';
    document.getElementById('ai-ol-model').value=d.ollama_model||'gemma3:4b';
    document.getElementById('ai-gm-model').value=d.gemini_model||'gemini-3.5-flash-lite';
    document.getElementById('ai-gm-key').value='';
    document.getElementById('ai-ol-status').innerHTML=d.ollama_running
      ? `<span style="color:#4ade80">🟢 실행 중</span> (${{(d.ollama_models||[]).slice(0,4).join(', ')||'모델 확인됨'}})`
      : '<span style="color:#fbbf24">⚪ 미실행</span> (미설치 시 자동으로 0원 로컬 TextRank 요약 사용)';
    document.getElementById('ai-gm-status').innerHTML=d.has_gemini_key
      ? '<span style="color:#4ade80">🔒 암호화 금고에 저장됨</span>'
      : '<span style="color:var(--muted)">미등록 (0원 모드)</span>';
    document.getElementById('ai-modal').hidden=false;
  }}catch(e){{toast(e.message);}}
}}
async function saveAiCfg(){{
  try{{
    const payload={{
      ai_mode:document.getElementById('ai-mode-sel').value,
      ollama_model:document.getElementById('ai-ol-model').value.trim(),
      gemini_model:document.getElementById('ai-gm-model').value.trim(),
      gemini_api_key:document.getElementById('ai-gm-key').value.trim(),
    }};
    const d=await apiJson('/api/m1/ai_config',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(payload)}});
    toast(d.message||'요약 엔진 설정 저장됨');
    document.getElementById('ai-modal').hidden=true;
  }}catch(e){{toast(e.message);}}
}}
async function clearGeminiKey(){{
  try{{
    const d=await apiJson('/api/m1/ai_config',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{clear_key:true}})}});
    toast(d.message||'저장된 API 키 삭제됨');
    openAiModal();
  }}catch(e){{toast(e.message);}}
}}

async function doLogic(){{
  try{{
    const d=await apiJson('/api/m1/logic',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{a:document.getElementById('sa').value,op:document.getElementById('sop').value,b:document.getElementById('sb').value}})}});
    LAST_LOGIC=d;
    document.getElementById('logic-out').textContent=d.detail;
    document.getElementById('logic-chips').innerHTML=(d.terms||[]).map(t=>`<span class="chip">${{esc(t)}}</span>`).join('');
    await load();
    toast('연산 결과가 왼쪽 결과창과 오른쪽 자연어 대화창에 모두 표시되었습니다.');
  }}catch(e){{toast(e.message);}}
}}
function openLogicModal(){{
  if(!LAST_LOGIC)return toast('먼저 논리연산을 실행하세요.');
  document.getElementById('logic-modal-body').textContent=LAST_LOGIC.detail;
  document.getElementById('logic-modal-chips').innerHTML=(LAST_LOGIC.terms||[]).map(t=>`<span class="chip">${{esc(t)}}</span>`).join('');
  document.getElementById('logic-modal').hidden=false;
}}

async function refreshWatch(){{toast('감시 웹 링크 일괄 갱신 중...');try{{const d=await apiJson('/api/m1/refresh_watch',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(`갱신 ${{d.success}}/${{d.checked}}건 (변경 ${{d.changed}}건)`);load();}}catch(e){{toast(e.message);}}}}
async function sendNl(){{const v=document.getElementById('nl-inp').value.trim();if(!v)return;document.getElementById('nl-inp').value='';await apiJson('/api/m1/nl',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{cmd:v}})}});load();}}
async function clearChat(){{await apiJson('/api/m1/chat_clear',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});load();}}
function openChatModal(){{document.getElementById('chat-modal').hidden=false;}}
let BROWSER_INFO={{name:'알 수 없음',version:'',hasOnDevice:false,advice:''}};
async function detectBrowserInfo(){{
  const ua=navigator.userAgent||'';
  let name='일반 웹 브라우저', ver='', advice='';
  let isBrave=false;
  try{{if(navigator.brave&&typeof navigator.brave.isBrave==='function')isBrave=await navigator.brave.isBrave();}}catch(e){{}}
  if(/Whale\\/([\\d.]+)/i.test(ua)){{
    name='네이버 웨일 (Naver Whale)'; ver=RegExp.$1;
    advice='화면 빈 곳을 마우스 오른쪽 클릭 후 <b>[번역하기]</b>를 누르거나, 주소창 오른쪽의 <b>파파고 번역 아이콘</b>을 클릭하면 페이지 전체가 한글로 번역됩니다.';
  }}else if(/Edg\\/([\\d.]+)/i.test(ua)){{
    name='Microsoft Edge'; ver=RegExp.$1;
    advice='주소창 오른쪽의 <b>번역 아이콘</b>을 클릭하거나, 화면 빈 곳을 우클릭해 <b>[한국어로 번역]</b>을 선택하면 외부 유료 키 없이 바로 한글로 번역됩니다.';
  }}else if(/OPR\\/([\\d.]+)/i.test(ua)){{
    name='Opera'; ver=RegExp.$1;
    advice='현재 Opera는 내장 번역이 제한적일 수 있습니다. <b>Chrome·Edge·Firefox</b>로 접속하시거나 Opera 번역 확장 기능을 함께 사용해 주세요.';
  }}else if(isBrave){{
    const m=ua.match(/Chrome\\/([\\d.]+)/i); ver=m?m[1]:'';
    name='Brave';
    advice='주소창 오른쪽의 <b>Brave 번역 아이콘</b>을 누르거나, <b>설정 → 언어 → Brave 번역 사용</b>을 켜면 외국어 검색 결과를 바로 한글로 볼 수 있습니다.';
  }}else if(/Firefox\\/([\\d.]+)/i.test(ua)){{
    name='Mozilla Firefox'; ver=RegExp.$1;
    advice='Firefox(118 이상)는 <b>완전 오프라인 기기 내 로컬 번역</b>을 지원합니다! 주소창 오른쪽의 <b>번역 아이콘</b>을 누르거나, 메뉴(≡) → 설정 → 일반 → 언어에서 한국어 번역을 실행하세요.';
  }}else if(/Chrome\\/([\\d.]+)/i.test(ua)){{
    name='Google Chrome'; ver=RegExp.$1;
    advice='① 화면 빈 곳을 우클릭 → <b>[한국어(으)로 번역]</b> 또는 주소창 오른쪽 <b>번역 아이콘</b>을 누르세요.<br>② 최신 Chrome에서는 <b>기기 내(On-Device) 번역 API</b>를 켜면 <b>[🇰🇷 한글 번역]</b> 버튼으로 개별 카드만 즉시 번역할 수도 있습니다.';
  }}else if(/Safari\\/([\\d.]+)/i.test(ua)){{
    name='Apple Safari'; ver=RegExp.$1;
    advice='Safari 주소창 옆의 <b>번역 아이콘(가/文)</b>을 눌러 <b>[한국어로 번역]</b>을 선택해 주세요.';
  }}else{{
    advice='현재 브라우저에서는 내장 기기 번역 API가 확인되지 않았습니다. 브라우저 우클릭 메뉴의 페이지 번역 기능이나 Chrome·Edge·Firefox를 이용해 주세요.';
  }}
  const hasOnDevice=Boolean(('Translator' in self)||(self.ai&&self.ai.translator));
  BROWSER_INFO={{name,version:ver,hasOnDevice,advice}};
  const badge=document.getElementById('browser-badge');
  if(badge){{
    badge.innerHTML=hasOnDevice
      ? `🌐 ${{esc(name)}} · <span style="color:#4ade80">기기내 번역 지원</span>`
      : `🌐 ${{esc(name)}} · <span style="color:#fbbf24">브라우저 메뉴 번역 권장</span>`;
  }}
}}

function openTranslateGuide(){{
  const b=BROWSER_INFO;
  const stLine=b.hasOnDevice
    ? '<span style="color:#4ade80;font-weight:700">✅ 브라우저 내장 기기(On-Device) 번역 API가 활성화되어 있습니다.</span> (외부 서버 전송 없이 0원으로 번역 가능)'
    : '<span style="color:#fbbf24;font-weight:700">ℹ️ 현재 브라우저에서는 웹페이지 JS 기기 번역 API가 비활성화 상태입니다.</span><br>대신 사용 중인 브라우저 자체의 내장 번역 기능을 바로 쓰실 수 있습니다.';
  document.getElementById('tr-guide-body').innerHTML=`
    <div class="slot-card">
      <div><b>감지된 브라우저:</b> ${{esc(b.name)}} ${{b.version?'v'+esc(b.version):''}}</div>
      <div style="margin-top:6px">${{stLine}}</div>
    </div>
    <div class="slot-card" style="margin-top:8px">
      <div><b>💡 ${{esc(b.name)}} 맞춤형 한글 번역 조언</b></div>
      <div style="margin-top:6px">${{b.advice}}</div>
    </div>
    <div class="badge" style="margin-top:8px;display:block">보안 원칙: 뉴 쿠글은 유료 외부 번역 API나 개인정보 전송 없이 브라우저 자체 번역만 활용합니다.</div>
  `;
  document.getElementById('tr-modal').hidden=false;
}}

async function _runOnDeviceTranslate(text){{
  const s=String(text||'').trim();
  if(!s)return s;
  if(typeof Translator!=='undefined'&&typeof Translator.create==='function'){{
    let src='en';
    try{{
      if(typeof LanguageDetector!=='undefined'&&typeof LanguageDetector.create==='function'){{
        const det=await LanguageDetector.create();
        const r=await det.detect(s);
        if(r&&r[0]&&r[0].detectedLanguage&&r[0].detectedLanguage!=='ko')src=r[0].detectedLanguage;
      }}
    }}catch(e){{}}
    const tr=await Translator.create({{sourceLanguage:src,targetLanguage:'ko'}});
    return await tr.translate(s);
  }}
  if(self.ai&&self.ai.translator&&typeof self.ai.translator.create==='function'){{
    const tr=await self.ai.translator.create({{sourceLanguage:'en',targetLanguage:'ko'}});
    return await tr.translate(s);
  }}
  throw new Error('NO_ON_DEVICE_API');
}}

function _isMostlyKorean(t){{
  const s=String(t||'');
  const ko=(s.match(/[가-힣]/g)||[]).length;
  const en=(s.match(/[A-Za-z]/g)||[]).length;
  return ko>en&&ko>=3;
}}

async function translateResult(gi){{
  const r=(STATE.last_results||[])[gi];
  if(!r)return;
  if(r._tr_on){{r._tr_on=false;renderResults();return;}}
  if(r._tr_title||r._tr_snippet){{r._tr_on=true;renderResults();return;}}
  if(_isMostlyKorean((r.title||'')+' '+(r.snippet||''))){{
    toast('이미 한국어 문서입니다.');return;
  }}
  if(!BROWSER_INFO.hasOnDevice){{
    toast(`${{BROWSER_INFO.name}} 번역 안내를 확인해 주세요.`);
    openTranslateGuide();
    return;
  }}
  toast('브라우저 기기 내 번역 중...');
  try{{
    r._tr_title=await _runOnDeviceTranslate(r.title||'');
    r._tr_snippet=await _runOnDeviceTranslate(r.snippet||'');
    r._tr_on=true;
    renderResults();
    toast('한글 번역 완료 (기기 내 처리)');
  }}catch(e){{
    openTranslateGuide();
  }}
}}

async function translateAllVisible(){{
  const rows=STATE.last_results||[];
  if(!rows.length){{toast('먼저 검색을 실행해 주세요.');return;}}
  if(!BROWSER_INFO.hasOnDevice){{
    toast(`${{BROWSER_INFO.name}}에서는 브라우저 자체 번역 메뉴를 이용해 주세요.`);
    openTranslateGuide();
    return;
  }}
  const start=(CUR_PAGE-1)*PAGE_SIZE;
  const end=Math.min(rows.length,start+PAGE_SIZE);
  let cnt=0;
  toast('현재 페이지 외국어 결과를 기기 내에서 번역 중...');
  for(let i=start;i<end;i++){{
    const r=rows[i];
    if(!r||_isMostlyKorean((r.title||'')+' '+(r.snippet||'')))continue;
    try{{
      if(!r._tr_title)r._tr_title=await _runOnDeviceTranslate(r.title||'');
      if(!r._tr_snippet)r._tr_snippet=await _runOnDeviceTranslate(r.snippet||'');
      r._tr_on=true; cnt++;
    }}catch(e){{break;}}
  }}
  renderResults();
  toast(cnt>0?`${{cnt}}건 한글 번역 완료`:'번역할 외국어 결과가 없습니다.');
}}

detectBrowserInfo();
load();
</script></body></html>"""


class M1Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _reply(self, code: int, body, ctype: str):
        raw = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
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
        p = urlsplit(self.path).path
        if p == "/":
            page = core.inject_help_and_tip(HTML_M1, "모듈 1 · 통합 포털", [
                "5개 검색원 병렬 검색 + 관련도·최신성 정렬과 @슬롯/@히스토리/@감시 스코프 검색을 지원합니다.",
                "공개 웹 수집 칸에 URL(한글 도메인·경로 포함)뿐 아니라 한글 키워드를 바로 입력해도 최신 문서를 다이렉트로 수집·색인합니다.",
                "대화창에 단어 하나 또는 긴 질문을 입력하면 최상위 최신 자료를 읽어 핵심 설명·분야별 정리·출처를 답변합니다.",
                "논리검색 예: (중동 또는 유럽) 그리고 유가 제외 선물. 최대 4개 검색어, AND/OR/NOT 및 괄호 지원. 웹은 제목·요약문 기준으로만 검사합니다.",
                "정확 일치 0건이면 포함어가 일부 확인된 관련 자료를 별도 표시합니다. 관련 자료는 정확 일치 건수·자동 분석에 포함하지 않습니다.",
                "대화창에서 논리 (A 또는 B) 그리고 C 제외 D로 슬롯 핵심어를 연산할 수 있습니다. 기존 A~E 저장 및 2슬롯 연산은 유지합니다.",
                "5슬롯(A~E) 불리언 논리연산과 0원 로컬 TextRank · PC 무료 Ollama · 선택형 Gemini(3.5-flash-lite) 요약 엔진, 기기 내 번역 안내를 지원합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/m1/ai_status":
            with LOCK:
                st = _load_state()
            ol = _check_ollama_status(timeout=0.8)
            return self._json(200, {
                "ok": True,
                "ai_mode": st.get("ai_mode", "local_only"),
                "ollama_model": st.get("ollama_model", "gemma3:4b"),
                "gemini_model": st.get("gemini_model", "gemini-3.5-flash-lite"),
                "has_gemini_key": bool(core.vault_decrypt(st.get("gemini_api_key_enc") or "")),
                "ollama_running": ol["running"],
                "ollama_models": ol["models"],
            })
        if p == "/api/m1/state":
            with LOCK:
                st = _load_state()
            return self._json(200, {
                "ok": True,
                "version": M1_VERSION,
                "default_site": st.get("default_site", "google"),
                "cse_url": st.get("cse_url", ""),
                "recent_queries": st.get("recent_queries", []),
                "slots": st.get("slots", {}),
                "last_results": st.get("last_results", []),
                "last_related_results": st.get("last_related_results", []),
                "last_engine_note": st.get("last_engine_note", ""),
                "last_search_scope": st.get("last_search_scope", ""),
                "watch_links": st.get("watch_links", []),
                "chat_history": st.get("chat_history", []),
                "policy": core.get_update_policy_status(),
            })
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
            if p == "/api/m1/default_site":
                with LOCK:
                    st = _load_state()
                    ds = str(body.get("default_site") or "google").lower()
                    st["default_site"] = ds if ds in ("google", "yahoo", "edge") else "google"
                    st["cse_url"] = str(body.get("cse_url") or "").strip()[:300]
                    _save_state(st)
                return self._json(200, {"ok": True})
            if p == "/api/m1/search":
                r = search_unified(str(body.get("query") or ""), str(body.get("site") or ""), bool(body.get("site_only")))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/fetch":
                r = collect_public_web_input(body.get("url", ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/slot":
                r = save_to_slot(body.get("slot", "AUTO"), body.get("title", ""), body.get("url", ""), body.get("text", ""), bool(body.get("force", False)))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/slot_clear":
                r = clear_slot(body.get("slot", "A"))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/check_m5":
                return self._json(200, check_url_with_m5(body.get("url", "")))
            if p == "/api/m1/summarize":
                r = summarize_slots_hybrid(str(body.get("question") or ""), log_to_chat=True, gemini_approved=body.get("gemini_approved") is True)
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/explain_top":
                q_ex = str(body.get("query") or "").strip()
                with LOCK:
                    rows_ex = list(_load_state().get("last_results") or [])
                if not rows_ex:
                    return self._json(400, {"ok": False, "error": "설명할 검색 결과가 없습니다."})
                docs_ex = _enrich_rows_for_qa(rows_ex, max_docs=3)
                r = _analyze_docs_hybrid(docs_ex, user_question=q_ex, log_to_chat=True)
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/ai_config":
                with LOCK:
                    st = _load_state()
                    if body.get("clear_key"):
                        st["gemini_api_key_enc"] = ""
                        _save_state(st)
                        return self._json(200, {"ok": True, "message": "저장된 Gemini API 키를 삭제했습니다."})
                    am = str(body.get("ai_mode") or "local_only").lower()
                    st["ai_mode"] = am if am in ("auto", "local_only", "ollama", "gemini") else "local_only"
                    if body.get("ollama_model"):
                        st["ollama_model"] = str(body.get("ollama_model")).strip()[:80]
                    if body.get("gemini_model"):
                        st["gemini_model"] = str(body.get("gemini_model")).strip()[:80]
                    gk = str(body.get("gemini_api_key") or "").strip()
                    if gk:
                        st["gemini_api_key_enc"] = core.vault_encrypt(gk)
                    _save_state(st)
                return self._json(200, {"ok": True, "message": "요약·설명 엔진 설정이 저장되었습니다."})
            if p == "/api/m1/logic":
                r = evaluate_slot_logic(body.get("a", "A"), body.get("op", "AND"), body.get("b", "B"), log_to_chat=True)
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/m1/refresh_watch":
                return self._json(200, refresh_watch_links())
            if p == "/api/m1/nl":
                return self._json(200, run_nl(body.get("cmd", "")))
            if p == "/api/m1/chat_clear":
                with LOCK:
                    st = _load_state()
                    st["chat_history"] = []
                    _save_state(st)
                return self._json(200, {"ok": True})
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 1")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    ap.add_argument("--open-browser", action="store_true")
    ap.add_argument("--reset-workspace", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    _init_db()
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M1Handler)
    if args.reset_workspace:
        try:
            reset_startup_workspace()
        except Exception:
            srv.server_close()
            raise
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M1 v{M1_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    if args.open_browser:
        import threading
        import webbrowser
        import urllib.request
        def open_window():
            import time
            url = f"http://127.0.0.1:{args.port}/"
            for _ in range(40):
                try:
                    with urllib.request.urlopen(url, timeout=1):
                        pass
                    break
                except Exception:
                    time.sleep(0.25)
            else:
                print("Browser readiness check failed:", url)
                return
            try:
                if not webbrowser.open(url, new=2):
                    print("Open manually:", url)
            except Exception:
                print("Open manually:", url)
        threading.Thread(target=open_window, daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
