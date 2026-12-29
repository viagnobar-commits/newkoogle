# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 모듈 5 · 철통 보안·백신·무결성 감시 엔진 (new_koogle_m5_security.py, 포트 8895)
================================================================================
- 정적 YARA 스타일 탐지 (위험 실행코드·난독화·원격 다운로드)
- 샤논 엔트로피(>=7.2) · 매직 바이트 위장(MZ/PK/ELF) · 평문 API 키 유출 탐지
- URL 피싱/타이포스쿼팅/SSRF 검사 · 전 모듈 SHA-256 무결성 감시
================================================================================
"""

import argparse
import json
import os
import math
import re
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import new_koogle_core as core

M5_VERSION = "40.0-test"
DEFAULT_PORT = core.PORTS["m5"]
BASELINE_PATH = core.BASE_DIR / "new_koogle_m5_baseline.json"
QUARANTINE_DIR = core.BASE_DIR / "new_koogle_quarantine"
SERVER_REF = {"server": None}

YARA_PATTERNS = [
    ("RCE_EVAL_EXEC", re.compile(rb"(?:eval|exec)\s*\(\s*base64\.b64decode", re.I)),
    ("HIDDEN_POWERSHELL", re.compile(rb"powershell\s+.*-(?:enc|encodedcommand|w\s+hidden)", re.I)),
    ("PLAIN_API_KEY", re.compile(rb"(?:AIza[0-9A-Za-z\-_]{35}|sk-[0-9A-Za-z]{20,})")),
    ("DOUBLE_EXT_LURE", re.compile(rb"\.(?:pdf|txt|jpg)\.(?:exe|bat|cmd|ps1|vbs)", re.I)),
]


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return round(-sum((c / n) * math.log2(c / n) for c in counts.values()), 3)


def scan_file_static(path: Path) -> dict:
    if not path.exists() or not path.is_file():
        return {"ok": False, "error": "파일을 찾을 수 없습니다."}
    raw = path.read_bytes()
    ent = shannon_entropy(raw[:200_000])
    findings = []
    if ent >= 7.2:
        findings.append(f"고엔트로피({ent} >= 7.2: 암호화/패킹 의심)")
    if path.suffix.lower() in (".txt", ".py", ".json", ".md") and (raw[:2] in (b"MZ", b"PK") or raw[:4] == b"\x7fELF"):
        findings.append("텍스트/스크립트 확장자에 바이너리 실행 헤더 위장 감지")
    for name, pat in YARA_PATTERNS:
        if pat.search(raw):
            findings.append(f"YARA 규칙 탐지: {name}")
    return {"ok": True, "file": path.name, "size": len(raw), "entropy": ent, "clean": len(findings) == 0, "findings": findings}


def check_url_safety(url: str) -> dict:
    from new_koogle_updates import setting
    domain=(urlsplit(url).hostname or "").lower().rstrip(".")
    if any(domain==d or domain.endswith("."+d) for d in setting("m5")):
        return {"ok":True,"safe":False,"reason":"검증된 차단 목록"}
    ok_u, err_u = core.is_safe_public_url(url)
    if not ok_u:
        return {"ok": True, "safe": False, "reason": err_u}
    u = urlsplit(url)
    host = (u.hostname or "").lower()
    if any(x in host for x in ("g00gle", "toss1nvest", "paypa1", "xn--")):
        return {"ok": True, "safe": False, "reason": "타이포스쿼팅/피싱 의심 도메인"}
    return {"ok": True, "safe": True, "reason": "안전한 공개 URL"}


def verify_modules_integrity(reset_baseline: bool = False) -> dict:
    cur_hashes = {}
    missing = []
    for m in core.MODULE_REGISTRY + [{"id": "core", "file": "new_koogle_core.py"}]:
        p = core.BASE_DIR / m["file"]
        if p.exists():
            cur_hashes[m["file"]] = core.sha256_file(p)
        else:
            missing.append(m["file"])
    for name in ("new_koogle_help.py", "new_koogle_updates.py", "new_koogle_rates.py", "new_koogle_launcher.py", "nk_windows_quickstart.py", "nk_dependencies.py", "tv_m2/server.py", "tv_m2/web/tv_page.py"):
        p = core.BASE_DIR / name
        if p.is_file():
            cur_hashes[name] = core.sha256_file(p)
        else:
            missing.append(name)
    for folder in ("core", "web"):
        for p in (core.BASE_DIR / "tv_m2" / folder).glob("*.py"):
            cur_hashes[p.relative_to(core.BASE_DIR).as_posix()] = core.sha256_file(p)
    base = core.read_json_safe(BASELINE_PATH, {})
    missing.extend(sorted(set(base.get("hashes", {})) - set(cur_hashes) - set(missing)))
    if missing:
        return {"ok": True, "status": "changed", "count": len(cur_hashes), "mismatches": missing}

    if reset_baseline or not base:
        core.atomic_write_json(BASELINE_PATH, {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "hashes": cur_hashes})
        return {"ok": True, "status": "baseline_saved", "count": len(cur_hashes), "mismatches": []}
    old_h = base.get("hashes") or {}
    mismatches = [f for f, h in cur_hashes.items() if old_h.get(f) != h]
    return {"ok": True, "status": "verified" if not mismatches else "changed", "count": len(cur_hashes), "mismatches": mismatches}


HTML_M5 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>뉴 쿠글 · 모듈 5 철통 보안</title>
<style>{core.COMMON_CSS}</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🛡 뉴 쿠글 · 모듈 5 철통 보안 · 무결성 감시 (v{M5_VERSION})</strong></div>
<div class="row"><button type="button" onclick="verifyInt(false)" class="primary">🔍 모듈 무결성 점검</button>
<button type="button" onclick="verifyInt(true)">📌 기준선 갱신</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>
<div class="grid-2"><div class="panel"><strong>🔗 URL 피싱 · SSRF 안전 검사</strong>
<div class="row" style="margin:8px 0"><input id="u-chk" type="text" style="flex:1" placeholder="https://..."><button type="button" class="primary" onclick="chkUrl()">검사</button></div>
<div id="u-out" class="badge">대기 중</div></div>
<div class="panel"><strong>🔒 전 모듈 SHA-256 무결성 상태</strong><div id="int-out" style="margin-top:8px;font-size:12.5px"></div></div></div></div>
<script>{core.COMMON_TIP_AND_HELP_JS}
async function verifyInt(rst){{const d=await apiJson('/api/m5/integrity',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{reset:rst}})}});document.getElementById('int-out').textContent=`상태: ${{d.status}} | 감시 파일 ${{d.count}}개 | 변조 ${{d.mismatches.length}}건`;toast('무결성 점검 완료');}}
async function chkUrl(){{const d=await apiJson('/api/m5/check_url',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{url:document.getElementById('u-chk').value}})}});document.getElementById('u-out').textContent=(d.safe?'✅ 안전: ':'⚠️ 차단: ')+d.reason;}}
verifyInt(false);
</script></body></html>"""


class M5Handler(BaseHTTPRequestHandler):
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
        if urlsplit(self.path).path == "/":
            page = core.inject_help_and_tip(HTML_M5, "모듈 5 · 철통 보안", [
                "YARA 패턴, 샤논 엔트로피(>=7.2), 텍스트 확장자 위장 실행 헤더(MZ/PK/ELF)를 정적 검사합니다.",
                "URL 피싱·타이포스쿼팅·사설망(SSRF) 차단 검사를 즉시 실행할 수 있습니다.",
                "전 모듈 SHA-256 무결성 해시를 비교하고 [기준선 갱신]으로 정상 업데이트 상태를 고정할 수 있습니다.",
            ])
            return self._reply(200, page, "text/html")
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
            if p == "/api/m5/integrity":
                return self._json(200, verify_modules_integrity(bool(body.get("reset"))))
            if p == "/api/m5/check_url":
                return self._json(200, check_url_safety(body.get("url", "")))
            if p == "/api/m5/scan":
                return self._json(200, scan_file_static(core.BASE_DIR / Path(body.get("file", "")).name))
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="뉴 쿠글 모듈 5")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M5Handler)
    SERVER_REF["server"] = srv
    print(f"New KOOGLE M5 v{M5_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()

def verify_rate_signature(key, message, signature):
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(key,validate=True))
    pub.verify(base64.b64decode(signature,validate=True),message)
