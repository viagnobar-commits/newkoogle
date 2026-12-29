# -*- coding: utf-8 -*-
"""
뉴 쿠글 (New KOOGLE) · 공통 코어 & 철통 보안 엔진 (new_koogle_core.py, v2.0.0)
================================================================================
- 로컬 호스트(127.0.0.1) 및 선택형 같은 Wi-Fi(--lan) 실행 · 외부 인터넷 노출 차단
- 로그인 없는 공개 실행판 (개인정보·이메일·인증 해시 미포함)
- ENC1(HMAC-SHA256 인증 암호화) 금고 · SSRF(사설망/리다이렉트) 차단 · HTML 이스케이프
- 주간(7일) / 월간(30일) 최신 웹 문서·링크 업데이트 철칙 추적
================================================================================
"""

import hashlib
import hmac
import html
import http.client
import ipaddress
import json
import os
import secrets
import shutil
import smtplib
import socket
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request
from email.message import EmailMessage
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()

NEW_KOOGLE_VERSION = "2.2.1-final"
VAULT_KEY_PATH = BASE_DIR / "new_koogle_vault.key"
UPDATE_LOG_PATH = BASE_DIR / "new_koogle_update_policy.json"
BACKUP_DIR = BASE_DIR / "new_koogle_backups"
STAGING_DIR = BASE_DIR / "new_koogle_staging"

PORTS = {
    "hub": 8890,
    "m1": 8891,
    "m2": 8892,
    "m3": 8893,
    "m4": 8894,
    "m5": 8895,
    "m6": 8896,
}

MODULE_REGISTRY = [
    {"id": "hub", "no": 0, "name": "뉴 쿠글 중앙 허브", "file": "new_koogle_hub.py", "port": 8890},
    {"id": "m1", "no": 1, "name": "모듈 1 · 통합검색·웹문서·논리연산", "file": "new_koogle_m1_portal.py", "port": 8891},
    {"id": "m2", "no": 2, "name": "모듈 2 · 스마트 TV (On-Demand)", "file": "new_koogle_m2_tv.py", "port": 8892, "on_demand": True},
    {"id": "m3", "no": 3, "name": "모듈 3 · 재가요양센터 2026 통합관리", "file": "new_koogle_m3_care.py", "port": 8893},
    {"id": "m4", "no": 4, "name": "모듈 4 · AI 음악 (0원 무료 + Lyria)", "file": "new_koogle_m4_music.py", "port": 8894},
    {"id": "m5", "no": 5, "name": "모듈 5 · 철통 보안·백신·무결성", "file": "new_koogle_m5_security.py", "port": 8895},
    {"id": "m6", "no": 6, "name": "모듈 6 · 주간/월간 업데이트·버전업", "file": "new_koogle_m6_updater.py", "port": 8896},
]


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def atomic_write_json(path: Path, obj) -> None:
    raw = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
    atomic_write_bytes(path, raw)


def read_json_safe(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def ensure_vault_key() -> bytes:
    if VAULT_KEY_PATH.exists():
        raw = VAULT_KEY_PATH.read_bytes()
        if len(raw) >= 32:
            return raw[:32]
    key = secrets.token_bytes(32)
    atomic_write_bytes(VAULT_KEY_PATH, key)
    return key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    cnt = 0
    while len(out) < length:
        out.extend(hashlib.sha256(enc_key + nonce + cnt.to_bytes(4, "big")).digest())
        cnt += 1
    return bytes(out[:length])


def vault_encrypt(plain: str) -> str:
    """ENC1: 인증 암호화 (암호화 키 + MAC 키 분리 + HMAC-SHA256 무결성 검증)."""
    if not plain:
        return ""
    if plain.startswith("ENC1:"):
        return plain
    master = ensure_vault_key()
    enc_k = hashlib.sha256(master + b":enc").digest()
    mac_k = hashlib.sha256(master + b":mac").digest()
    nonce = secrets.token_bytes(16)
    pt = plain.encode("utf-8")
    ks = _keystream(enc_k, nonce, len(pt))
    ct = bytes(a ^ b for a, b in zip(pt, ks))
    tag = hmac.new(mac_k, nonce + ct, hashlib.sha256).digest()[:16]
    return "ENC1:" + (nonce + tag + ct).hex()


def vault_decrypt(token: str) -> str:
    if not token:
        return ""
    if not token.startswith("ENC1:"):
        return token
    try:
        raw = bytes.fromhex(token[5:])
        if len(raw) < 32:
            return ""
        nonce, tag, ct = raw[:16], raw[16:32], raw[32:]
        master = ensure_vault_key()
        enc_k = hashlib.sha256(master + b":enc").digest()
        mac_k = hashlib.sha256(master + b":mac").digest()
        expected = hmac.new(mac_k, nonce + ct, hashlib.sha256).digest()[:16]
        if not hmac.compare_digest(tag, expected):
            return ""
        ks = _keystream(enc_k, nonce, len(ct))
        pt = bytes(a ^ b for a, b in zip(ct, ks))
        return pt.decode("utf-8")
    except Exception:
        return ""


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """리다이렉트 대상 URL도 SSRF 사설망 차단을 통과해야만 허용."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        abs_url = urllib.parse.urljoin(req.full_url, newurl)
        ok, err = is_safe_public_url(abs_url)
        if not ok:
            raise urllib.error.URLError(f"차단된 리다이렉트 대상: {err}")
        return super().redirect_request(req, fp, code, msg, headers, abs_url)


def safe_fetch_url_bytes(url: str, timeout: int = 12, max_bytes: int = 1_500_000) -> bytes:
    ok, err = is_safe_public_url(url)
    if not ok:
        raise ValueError(err)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": "NewKOOGLE-Personal/2.0"})
    with opener.open(req, timeout=timeout) as r:
        return r.read(max_bytes)


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """SSRF 방어: http/https 스킴 및 사설/루프백/링크로컬 IP 차단."""
    try:
        u = urllib.parse.urlsplit((url or "").strip())
        if u.scheme not in ("http", "https"):
            return False, "http 또는 https URL만 허용됩니다."
        if u.username is not None or u.password is not None:
            return False, "URL 인증정보 차단"
        host = (u.hostname or "").strip().lower()
        if not host or host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return False, "로컬 호스트 주소는 수집할 수 없습니다."
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_global or ip.is_multicast:
                return False, "사설망 또는 예약된 IP 주소는 차단됩니다."
        except ValueError:
            try:
                resolved = socket.getaddrinfo(host, None)
                if not resolved:
                    return False, "DNS 결과 없음"
                for item in resolved:
                    ip = ipaddress.ip_address(item[4][0].split("%")[0])
                    if not ip.is_global or ip.is_multicast:
                        return False, "사설망으로 해석되는 도메인은 차단됩니다."
            except Exception:
                return False, "DNS 확인 실패: 차단"
        return True, ""
    except Exception as e:
        return False, f"잘못된 URL 형식: {e}"


def get_update_policy_status() -> dict:
    """주간(7일) / 월간(30일) 최신 웹 문서 업데이트 철칙 상태 반환."""
    now = time.time()
    pol = read_json_safe(UPDATE_LOG_PATH, {
        "last_update_ts": now,
        "last_update_str": time.strftime("%Y-%m-%d %H:%M:%S"),
        "weekly_days": 7,
        "monthly_days": 30,
        "history": [{"ver": NEW_KOOGLE_VERSION, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "뉴 쿠글 v2.0.0 전체 감사·보완"}],
    })
    if not UPDATE_LOG_PATH.exists():
        atomic_write_json(UPDATE_LOG_PATH, pol)
    elapsed_days = max(0.0, (now - float(pol.get("last_update_ts") or now)) / 86400.0)
    w_rem = round(7.0 - elapsed_days, 1)
    m_rem = round(30.0 - elapsed_days, 1)
    level = "ok"
    if m_rem <= 0:
        level = "overdue_month"
    elif w_rem <= 0:
        level = "due_week"
    return {
        "last_update_str": pol.get("last_update_str", "-"),
        "weekly_remaining_days": w_rem,
        "monthly_remaining_days": m_rem,
        "level": level,
        "history": (pol.get("history") or [])[:12],
    }


def record_update_event(ver: str, note: str, source_urls: list[str] | None = None) -> dict:
    now = time.time()
    pol = read_json_safe(UPDATE_LOG_PATH, {"history": []})
    hist = pol.get("history") or []
    hist.insert(0, {
        "ver": ver,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "note": note,
        "sources": source_urls or [],
    })
    pol.update({
        "last_update_ts": now,
        "last_update_str": time.strftime("%Y-%m-%d %H:%M:%S"),
        "weekly_days": 7,
        "monthly_days": 30,
        "history": hist[:30],
    })
    atomic_write_json(UPDATE_LOG_PATH, pol)
    return get_update_policy_status()


def sha256_file(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stop_local_port(port: int) -> bool:
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2.0)
        hdrs = {"Content-Type": "application/json", "Host": f"127.0.0.1:{port}"}
        conn.request("POST", "/api/shutdown", body=b"{}", headers=hdrs)
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status == 200
    except Exception:
        return False


def probe_new_koogle_hub(port: int) -> bool:
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1.5)
        conn.request("GET", "/api/hub/state", headers={"Host": f"127.0.0.1:{port}"})
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status in (200, 401)
    except Exception:
        return False


def backup_all_data(reason: str = "auto", keep: int = 10) -> dict:
    """SQLite DB 온라인 백업 + JSON 상태 파일 안전 스냅샷 + 오래된 임시파일 정리."""
    snap_root = BACKUP_DIR / "data_snapshots"
    snap_root.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_reason = "".join(c for c in (reason or "auto") if c.isalnum() or c in ("_", "-"))[:20] or "auto"
    dest = snap_root / f"{stamp}_{safe_reason}"
    dest.mkdir(parents=True, exist_ok=True)

    backed_files = []
    # 1) SQLite DB 온라인 백업 (실행 중에도 손상 없이 일관된 스냅샷 생성)
    for db_p in sorted(BASE_DIR.glob("*.sqlite3")):
        try:
            src_conn = sqlite3.connect(str(db_p), timeout=5.0)
            dst_conn = sqlite3.connect(str(dest / db_p.name))
            with dst_conn:
                src_conn.backup(dst_conn)
            dst_conn.close()
            src_conn.close()
            backed_files.append(db_p.name)
        except Exception:
            try:
                (dest / db_p.name).write_bytes(db_p.read_bytes())
                backed_files.append(db_p.name)
            except Exception:
                pass

    # 2) JSON 상태·정책·무결성 파일, tv_m2 설정/구독 및 볼트 키 백업
    tv_dir = BASE_DIR / "tv_m2"
    if tv_dir.is_dir():
        for tv_name in ("config.json", "subscriptions.json", "player_state.json"):
            tp = tv_dir / tv_name
            if tp.is_file():
                try:
                    (dest / f"tv_m2_{tv_name}").write_bytes(tp.read_bytes())
                    backed_files.append(f"tv_m2/{tv_name}")
                except Exception:
                    pass
    for jf in sorted(BASE_DIR.glob("new_koogle_*.json")):
        try:
            (dest / jf.name).write_bytes(jf.read_bytes())
            backed_files.append(jf.name)
        except Exception:
            pass
    if VAULT_KEY_PATH.exists():
        try:
            (dest / VAULT_KEY_PATH.name).write_bytes(VAULT_KEY_PATH.read_bytes())
            backed_files.append(VAULT_KEY_PATH.name)
        except Exception:
            pass

    # 3) 빈 스냅샷이면 정리, 아니면 최근 keep개만 유지
    if not backed_files:
        try:
            dest.rmdir()
        except Exception:
            pass
    else:
        snaps = sorted([d for d in snap_root.iterdir() if d.is_dir()], key=lambda d: d.name)
        for old_d in snaps[:-max(1, int(keep))]:
            shutil.rmtree(old_d, ignore_errors=True)

    # 4) 1시간 이상 지난 잔여 .tmp 임시파일 정리
    cleaned_tmp = 0
    now = time.time()
    for tmp_p in BASE_DIR.glob("*.tmp"):
        try:
            if (now - tmp_p.stat().st_mtime) > 3600:
                tmp_p.unlink()
                cleaned_tmp += 1
        except Exception:
            pass

    return {
        "ok": True,
        "count": len(backed_files),
        "files": backed_files,
        "dir": str(dest) if backed_files else "",
        "cleaned_tmp": cleaned_tmp,
        "message": f"데이터 {len(backed_files)}개 안전 백업 완료 (임시파일 {cleaned_tmp}개 정리)",
    }


def is_lan_mode() -> bool:
    return (os.environ.get("NK_LAN_MODE") == "1") or ("--lan" in sys.argv)


def get_bind_host() -> str:
    return "" if is_lan_mode() else "127.0.0.1"


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.3)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return "127.0.0.1"


def _is_private_or_loopback_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address((ip_str or "").split("%")[0].strip())
        return bool(ip.is_private or ip.is_loopback)
    except Exception:
        return False


def check_localhost_request(handler) -> bool:
    host_only = (handler.headers.get("Host") or "").split(":")[0].strip().lower()
    client_ip = (handler.client_address[0] if handler.client_address else "").strip()
    if not is_lan_mode():
        return host_only in ("localhost", "127.0.0.1", "") and client_ip in ("127.0.0.1", "::1")
    if not _is_private_or_loopback_ip(client_ip):
        return False
    if host_only in ("localhost", "127.0.0.1", ""):
        return True
    return _is_private_or_loopback_ip(host_only) or host_only.endswith(".local")


def read_json_body(handler, max_bytes: int = 8_000_000) -> dict:
    ln = int(handler.headers.get("Content-Length") or 0)
    if ln < 0 or ln > max_bytes:
        raise ValueError(f"요청 본문 크기 초과 ({ln} bytes)")
    if ln == 0:
        return {}
    return json.loads(handler.rfile.read(ln).decode("utf-8"))


def make_sqlite_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


COMMON_CSS = """
:root{--bg:#070d1a;--panel:#0e172c;--panel2:#13203d;--line:#22345e;--txt:#e6eefc;--muted:#93a7cc;--blue:#4f8cff;--green:#22c55e;--amber:#f59e0b;--red:#ef4444}
*{box-sizing:border-box}
body{margin:0;font-family:'Malgun Gothic','Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--txt);font-size:13.5px}
.wrap{max-width:1360px;margin:0 auto;padding:14px}
.topbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin-bottom:12px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:12px}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.grid-2{display:grid;grid-template-columns:1.15fr .85fr;gap:12px}
@media(max-width:980px){.grid-2{grid-template-columns:1fr}}
button,input,select,textarea{background:#091124;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font:inherit}
button{cursor:pointer;background:var(--panel2)}
button:hover{border-color:var(--blue)}
button.primary{background:#1f5eff;border-color:#3b76ff;font-weight:700}
button.green{background:#15803d;border-color:#22c55e;font-weight:700}
button.danger{background:#991b1b;border-color:#ef4444;font-weight:700}
.badge{font-size:11.5px;padding:3px 9px;border-radius:999px;background:#162442;border:1px solid var(--line);display:inline-flex;align-items:center;gap:4px}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left}
.chat-feed{height:220px;overflow:auto;background:#060c18;border:1px solid var(--line);border-radius:8px;padding:8px;display:flex;flex-direction:column;gap:6px}
.msg{padding:7px 10px;border-radius:8px;white-space:pre-wrap;font-size:12.5px;line-height:1.45}
.msg.user{align-self:flex-end;background:#1d3b72}
.msg.bot{align-self:flex-start;background:#13203b;border:1px solid var(--line)}
.modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.68);display:flex;align-items:center;justify-content:center;z-index:100}
.modal-bg[hidden]{display:none}
.modal-win{width:min(680px,95vw);max-height:88vh;overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}
#koogle-tip{position:fixed;z-index:9999;max-width:340px;background:#050a14;border:1px solid #4f8cff;border-radius:8px;padding:8px 11px;font-size:12px;line-height:1.45;pointer-events:none;opacity:0;transition:opacity .1s}
#koogle-tip.show{opacity:1}
.toast{position:fixed;right:14px;bottom:14px;background:#142342;border:1px solid var(--blue);padding:9px 13px;border-radius:9px;z-index:9999}
"""

COMMON_TIP_AND_HELP_JS = """
function esc(s){return String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function toast(m){const d=document.createElement('div');d.className='toast';d.textContent=m;document.body.append(d);setTimeout(()=>d.remove(),2800);}
async function apiJson(u,o){
  const opts=Object.assign({},o||{});
  const hdr=Object.assign({},opts.headers||{});
  opts.headers=hdr;
  const r=await fetch(u,opts),d=await r.json();
  if(!r.ok||d.ok===false)throw Error(d.error||d.message||'요청 실패');
  return d;
}
document.addEventListener('mouseover',e=>{
  const t=e.target.closest('[title]');const tip=document.getElementById('koogle-tip');const cb=document.getElementById('tip-enabled');
  if(!tip)return;
  if(!t||(cb&&!cb.checked)){tip.classList.remove('show');return;}
  tip.textContent=t.getAttribute('title');
  tip.style.left=Math.min(innerWidth-350,e.clientX+12)+'px';
  tip.style.top=Math.min(innerHeight-90,e.clientY+12)+'px';
  tip.classList.add('show');
});
document.addEventListener('keydown',e=>{if(e.key==='F1'){e.preventDefault();const hm=document.getElementById('help-modal');if(hm)hm.hidden=!hm.hidden;}});
"""

def inject_help_and_tip(html_text: str, module_title: str, help_lines: list[str]) -> str:
    if 'name="viewport"' not in html_text:
        html_text = html_text.replace("<head>", '<head><meta name="viewport" content="width=device-width, initial-scale=1">', 1)
    items = "".join(f"<li style='margin-bottom:5px'>{html.escape(line)}</li>" for line in help_lines)
    modal = (
        f'<div id="help-modal" class="modal-bg" hidden onclick="if(event.target===this)this.hidden=true">'
        f'<div class="modal-win"><div class="row" style="justify-content:space-between;margin-bottom:8px">'
        f'<strong>📘 {html.escape(module_title)} 도우미 (F1)</strong>'
        f'<button type="button" onclick="document.getElementById(\'help-modal\').hidden=true">닫기</button></div>'
        f'<ul style="padding-left:18px;line-height:1.55;margin:0">{items}</ul>'
        f'<div class="badge" style="margin-top:10px;display:block">로컬 실행 권장(127.0.0.1 / 선택형 --lan) · 로그인 없음 · 주간(7일)/월간(30일) 업데이트 철칙 적용</div>'
        f'</div></div><div id="koogle-tip"></div>'
    )
    return html_text.replace("</body>", modal + "</body>") if "</body>" in html_text else (html_text + modal)
