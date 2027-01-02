# -*- coding: utf-8 -*-
"""늘봄 · 중앙 허브 (neulbom_hub.py, 포트 8890, v2.0.0-final)"""

import argparse
import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import neulbom_core as core
import neulbom_m7_games as games
import neulbom_updates as updates
import neulbom_launcher as launcher

HUB_VERSION = "40.5"
DEFAULT_PORT = core.PORTS["hub"]
STATE_PATH = core.BASE_DIR / "neulbom_hub_state.json"
LOCK = threading.Lock()
SERVER_REF = {"server": None}


def _load_state() -> dict:
    st = {"auto_start_all": False, "win_startup": False, "version": HUB_VERSION}
    st.update(core.read_json_safe(STATE_PATH, {}))
    return st


def _save_state(st: dict) -> None:
    core.atomic_write_json(STATE_PATH, st)


def start_all_modules() -> dict:
    with LOCK:
        st = _load_state()
        st["auto_start_all"] = True
        _save_state(st)
    auto_mods = [m for m in core.MODULE_REGISTRY if m["no"] > 0 and not m.get("on_demand") and not m.get("desktop")]
    ok_n = sum(1 for m in auto_mods if launcher.launch_one(m["id"], m["file"], m["port"]))
    try:
        tip = games.start(core.BASE_DIR)
    except Exception as exc:
        tip = "게임 시작 실패 · " + str(exc)
    count = ok_n + int(games.running())
    return {"ok": count == len(auto_mods)+1, "started": count, "game": tip,
            "message": f"전체 실행 {count}/{len(auto_mods)+1}개 · {tip}"}


def stop_all_modules(clear_auto: bool = True) -> dict:
    if clear_auto:
        with LOCK:
            st = _load_state()
            st["auto_start_all"] = False
            _save_state(st)
    stopped = int(games.stop()) if clear_auto else 0
    for m in core.MODULE_REGISTRY:
        if m["no"] > 0:
            p = launcher.pop_proc(m["id"])
            if p and p.poll() is None:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()
                stopped += 1
    if clear_auto and games.running():
        return {"ok": False, "stopped": stopped,
                "message": f"모듈 {stopped}개 종료 · 게임 종료 미확인, 게임 창에서 직접 종료하세요."}
    return {"ok": True, "stopped": stopped, "message": f"실행 중인 모듈 {stopped}개를 종료했습니다."}


def start_one_module(mod_id: str) -> dict:
    import socket, time
    target = next((m for m in core.MODULE_REGISTRY if m["id"] == mod_id and m["no"] > 0), None)
    if not target or target.get("desktop"):
        return {"ok": False, "error": "알 수 없는 모듈입니다."}
    if not launcher.is_running(mod_id):
        ok = launcher.launch_one(target["id"], target["file"], target["port"])
        if not ok:
            return {"ok": False, "error": f"{target['name']} 실행에 실패했습니다."}
        deadline = time.time() + updates.setting("hub")
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", target["port"]), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            return {"ok": False, "error":"시작 확인 시간 초과 · 포트를 확인하세요."}
    return {"ok": True, "module": target}


def create_desktop_shortcut() -> dict:
    if os.name != "nt":
        return {"ok": False, "error": "바탕화면 바로가기 아이콘 생성은 Windows PC에서 동작합니다."}
    desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
    if not desktop.exists():
        desktop = Path.home()
    hub_exe = core.BASE_DIR / "neulbom_hub.exe"
    if hub_exe.exists():
        target, args = str(hub_exe), ""
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        target = str(pyw if pyw.exists() else sys.executable)
        args = f'"{Path(__file__).resolve()}"'
    lnk = desktop / "늘봄.lnk"
    ps_cmd = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(" + json.dumps(str(lnk)) + ");"
        "$s.TargetPath=" + json.dumps(target) + ";"
        "$s.Arguments=" + json.dumps(args) + ";"
        "$s.WorkingDirectory=" + json.dumps(str(core.BASE_DIR)) + ";"
        "$s.Description='늘봄 개인 전용 통합 허브';$s.Save()"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=8)
        if r.returncode == 0 and lnk.exists():
            return {"ok": True, "message": "바탕화면에 [늘봄] 아이콘을 생성했습니다."}
    except Exception:
        pass
    bat = desktop / "늘봄.bat"
    bat.write_text(f'@echo off\ncd /d "{core.BASE_DIR}"\nstart "" {json.dumps(target)} {args}\n', encoding="utf-8")
    return {"ok": True, "message": "바탕화면에 [늘봄.bat] 실행 아이콘을 생성했습니다."}


def toggle_win_startup(enable: bool) -> dict:
    with LOCK:
        st = _load_state()
        st["win_startup"] = bool(enable)
        _save_state(st)
    if os.name != "nt":
        return {"ok": True, "win_startup": bool(enable), "message": f"시작 프로그램 옵션 저장됨 (현재 OS는 Windows가 아니므로 수동 실행: {'ON' if enable else 'OFF'})"}
    startup_dir = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    bat = startup_dir / "Neulbom_AutoStart.bat"
    if enable:
        startup_dir.mkdir(parents=True, exist_ok=True)
        hub_exe = core.BASE_DIR / "neulbom_hub.exe"
        cmd = f'"{hub_exe}"' if hub_exe.exists() else f'"{sys.executable}" "{Path(__file__).resolve()}"'
        bat.write_text(f'@echo off\ncd /d "{core.BASE_DIR}"\nstart "" {cmd}\n', encoding="utf-8")
        return {"ok": True, "win_startup": True, "message": "Windows 시작 프로그램에 등록되었습니다."}
    if bat.exists():
        bat.unlink()
    return {"ok": True, "win_startup": False, "message": "Windows 시작 프로그램 등록을 해제했습니다."}


HTML_HUB = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>늘봄 중앙 허브</title>
<style>{core.COMMON_CSS}
.tabbar{{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0;align-items:center}}
.tabbtn{{background:#162238;color:#cbd5e1;border:1px solid #2c3e5e;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px}}
.tabbtn.active{{background:#2563eb;color:#fff;border-color:#3b82f6;font-weight:700}}
</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🏠 늘봄 중앙 허브 (v{HUB_VERSION})</strong>
<span id="pol-badge" class="badge">주간/월간: -</span>
<span id="lan-badge" class="badge" title="PC 단독(127.0.0.1) 또는 같은 Wi-Fi 모바일 브라우저 접속 주소">--lan 상태</span></div>
<div class="row">
<button type="button" class="primary" onclick="startAll()" title="한 번 켜두면 다음 실행 시에도 자동 전체 실행됩니다.">▶ 전체 실행</button>
<button type="button" class="danger" onclick="stopAll()">⏹ 전체 중지</button>
<button type="button" onclick="chkAll()">🧪 종합 점검</button>
<button type="button" onclick="exportTxt()">📄 .TXT 동기화</button>
<button type="button" onclick="backupData()" title="SQLite DB와 상태 JSON을 손상 없이 스냅샷 백업하고 임시파일을 정리합니다.">💾 데이터 백업·정리</button>
<button type="button" onclick="mkShortcut()" title="Windows 바탕화면에 원클릭 실행 아이콘 생성">📌 바탕화면 아이콘</button>
<label class="badge" title="PC 켤 때 자동 실행 여부 (선택)"><input id="win-start" type="checkbox" onchange="setStartup(this.checked)"> 부팅 자동실행</label>
<button type="button" class="green" onclick="openManual()" title="전 모듈 사용설명서 보기 · 화면 편집 · A4 인쇄/PDF 저장">📖 사용설명서</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false" title="중앙 허브 빠른 도움말 (F1)">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>
<div id="ws-tabs" class="tabbar"><button type="button" id="tab-home" class="tabbtn active" onclick="showHome()">🏠 허브 목록</button></div>
<div id="hub-home" class="panel"><table><tr><th>모듈</th><th>포트</th><th>상태</th><th>열기</th></tr><tbody id="mod-rows"></tbody><tbody><tr><td><b>모듈 7 · 레트로 합팩 10종</b></td><td>PC</td><td><span id="m7-state">대기</span> · F2 셈</td><td><button class="primary" onclick="playGames(this)">게임 시작</button></td></tr></tbody></table><p id="game-info" role="status"></p></div>
<div id="ws-view" class="panel" hidden style="padding:8px">
<div class="row" style="justify-content:space-between;margin-bottom:8px">
<div class="row"><strong id="ws-title">모듈</strong><span id="ws-port" class="badge"></span></div>
<div class="row"><button type="button" onclick="reloadMod()">🔄 새로고침</button><button type="button" class="primary" onclick="showHome()">🏠 허브 목록으로</button></div>
</div>
<iframe id="mod-frame" allow="autoplay; fullscreen" title="늘봄 모듈 창" style="width:100%;height:calc(100vh - 205px);min-height:560px;border:1px solid #2c3e5e;border-radius:10px;background:#0b1220"></iframe>
</div>
</div>
<script>{core.COMMON_TIP_AND_HELP_JS}
let ACTIVE_MOD_ID='';
let LAST_MODS=[];
function renderTabs(){{
  const bar=document.getElementById('ws-tabs');
  const homeBtn=`<button type="button" id="tab-home" class="tabbtn ${{ACTIVE_MOD_ID===''?'active':''}}" onclick="showHome()">🏠 허브 목록</button>`;
  const modBtns=(LAST_MODS||[]).map(m=>`<button type="button" class="tabbtn ${{ACTIVE_MOD_ID===m.id?'active':''}}" onclick="openMod('${{m.id}}',${{m.port}},'${{esc(m.name)}}')">${{m.running?'🟢':'⚪'}} ${{esc(m.name)}}</button>`).join('');
  bar.innerHTML=homeBtn+modBtns+'<button type="button" class="tabbtn" onclick="showHome();playGames(this)">모듈 7 · 게임</button>';
}}
function showHome(){{
  ACTIVE_MOD_ID='';
  document.getElementById('hub-home').hidden=false;
  document.getElementById('ws-view').hidden=true;
  renderTabs();
loadState();
}}
async function openMod(id,port,name){{
  try{{
    const r=await apiJson('/api/hub/open_module',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{id}})}});
    ACTIVE_MOD_ID=id;
    document.getElementById('hub-home').hidden=true;
    document.getElementById('ws-view').hidden=false;
    document.getElementById('ws-title').textContent=name||r.module.name;
    document.getElementById('ws-port').textContent=location.hostname+':'+port;
    const fr=document.getElementById('mod-frame');
    const targetUrl=location.protocol+'//'+location.hostname+':'+port+'/';
    if(id==='m2'||fr.getAttribute('data-mod')!==id||!fr.src){{fr.src=targetUrl;fr.setAttribute('data-mod',id);}}
    renderTabs();
    loadState();
  }}catch(e){{toast(e.message);}}
}}
function reloadMod(){{const fr=document.getElementById('mod-frame');if(fr.src)fr.src=fr.src;}}
function openManual(){{window.open('/manual','_blank','noopener');}}
async function loadState(){{const d=await apiJson('/api/hub/state');const modules=d.modules||[];LAST_MODS=modules.filter(m=>!m.desktop);document.getElementById('m7-state').textContent=modules.find(m=>m.id==='m7')?.running?'🟢 실행 중':'⚪ 대기';document.getElementById('pol-badge').textContent=`주간 D-${{d.policy.weekly_remaining_days}} · 월간 D-${{d.policy.monthly_remaining_days}}`;const lb=document.getElementById('lan-badge');if(lb){{if(d.lan_mode){{lb.textContent=`📱 모바일 Wi-Fi: ${{d.lan_url}}`;lb.style.color='#4ade80';}}else{{lb.textContent='🔒 PC 단독(127.0.0.1)';lb.style.color='#93c5fd';}}}}document.getElementById('win-start').checked=Boolean(d.win_startup);document.getElementById('mod-rows').innerHTML=LAST_MODS.map(m=>`<tr><td><b>${{esc(m.name)}}</b></td><td>${{m.port}}</td><td>${{m.running?'🟢 실행 중':'⚪ 대기'}}</td><td><button type="button" class="primary" onclick="openMod('${{m.id}}',${{m.port}},'${{esc(m.name)}}')">열기</button></td></tr>`
).join('');renderTabs();}}
async function playGames(btn){{
  const info=document.getElementById('game-info');
  btn.disabled=true;
  info.textContent='게임 준비 중…';
  try{{
    const r=await apiJson('/api/hub/games',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'games'}},body:'{{}}'}});
    info.textContent=r.message;
    if(r.message.startsWith("Godot 준비 필요") && confirm("공식 GitHub에서 Godot 4.8을 받아 games7에 보관할까요? 처음 한 번 인터넷을 사용합니다.")){{
      info.textContent="Godot 다운로드 및 확인 중…";
      const ready=await apiJson('/api/hub/games',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'games'}},body:JSON.stringify({{download:true}})}});
      info.textContent=ready.message;
    }}
  }}catch(e){{info.textContent=e.message;}}finally{{btn.disabled=false;loadState();}}
}}
window.addEventListener('message',e=>{{
 if(e.origin===location.protocol+'//'+location.hostname+':8893' && e.source===document.getElementById('mod-frame').contentWindow && e.data==='neulbom-puzzle'){{
 showHome();playGames(document.querySelector('#hub-home button[onclick="playGames(this)"]'));
 }}
}});
async function startAll(){{
 try{{
  const r=await fetch('/api/hub/start_all',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'games'}},body:'{{}}'}});
  const d=await r.json();toast(d.message||d.error);showHome();
  document.getElementById('game-info').textContent=d.game||d.error||'';
  if(d.game?.startsWith('Godot 준비 필요'))await playGames(document.querySelector('#hub-home button[onclick="playGames(this)"]'));
 }}catch(e){{toast(e.message);}}finally{{loadState();}}
}}
async function stopAll(){{if(!confirm('게임도 종료됩니다. 진행 상황을 저장하셨나요?'))return;const d=await apiJson('/api/hub/stop_all',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'games'}},body:'{{}}'}});toast(d.message);showHome();}}
async function chkAll(){{const d=await apiJson('/api/hub/check',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.ok?'전 모듈 문법·무결성 통과!':'일부 모듈 점검 필요');}}
async function exportTxt(){{const d=await apiJson('/api/hub/export_txt',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(`.TXT 사본 ${{d.count}}개 동기화 완료`);}}
async function backupData(){{const d=await apiJson('/api/hub/backup_data',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.message||`데이터 ${{d.count}}개 백업 완료`);}}
async function mkShortcut(){{try{{const d=await apiJson('/api/hub/shortcut',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});toast(d.message);}}catch(e){{toast(e.message);}}}}
async function setStartup(en){{try{{const d=await apiJson('/api/hub/startup',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{enable:en}})}});toast(d.message);}}catch(e){{toast(e.message);}}}}
loadState().catch(e=>toast('목록 조회 실패 '+e.message));
</script></body></html>"""


MANUAL_HTML = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>늘봄 통합 사용설명서 · 편집/인쇄 매뉴얼</title>
<style>
  :root{--bg:#f8fafc;--card:#ffffff;--ink:#0f172a;--muted:#475569;--line:#cbd5e1;--blue:#1d4ed8;--green:#15803d;--amber:#b45309}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:'Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif;line-height:1.65;font-size:14px}
  .toolbar{position:sticky;top:0;z-index:50;background:#0f172a;color:#f8fafc;padding:10px 18px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;box-shadow:0 4px 12px rgba(0,0,0,.18)}
  .toolbar .grp{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
  .btn{border:1px solid #475569;background:#1e293b;color:#f8fafc;border-radius:8px;padding:7px 13px;font-size:13px;font-weight:600;cursor:pointer}
  .btn:hover{background:#334155}
  .btn.pri{background:#2563eb;border-color:#60a5fa}
  .btn.pri:hover{background:#1d4ed8}
  .btn.grn{background:#16a34a;border-color:#4ade80}
  .btn.grn:hover{background:#15803d}
  .btn.on{background:#d97706;border-color:#fbbf24}
  .badge{font-size:12px;padding:3px 9px;border-radius:999px;background:#1e293b;border:1px solid #475569;color:#cbd5e1}
  .sheet{max-width:960px;margin:22px auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:34px 38px;box-shadow:0 6px 24px rgba(15,23,42,.06)}
  .sheet.editing{outline:2px dashed #f59e0b;background:#fffbeb}
  h1{margin:0 0 6px 0;font-size:24px;color:#0f172a;border-bottom:3px solid var(--blue);padding-bottom:10px}
  h2{margin:24px 0 8px 0;font-size:17px;color:var(--blue);border-left:4px solid var(--blue);padding-left:10px;page-break-after:avoid}
  h3{margin:14px 0 6px 0;font-size:14.5px;color:#1e293b}
  p,li{margin:4px 0}
  ul,ol{padding-left:20px;margin:6px 0}
  table{width:100%;border-collapse:collapse;margin:10px 0;font-size:13px}
  th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
  th{background:#f1f5f9;font-weight:700}
  code,pre{font-family:ui-monospace,Consolas,monospace;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:6px;padding:1px 5px;font-size:12.5px}
  pre{padding:10px 12px;overflow-x:auto}
  .note-box{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:10px 14px;margin:10px 0;font-size:13px}
  @media print{
    body{background:#fff;font-size:11.5pt}
    .toolbar{display:none !important}
    .sheet{margin:0;border:none;box-shadow:none;padding:0;max-width:100%}
    h2{page-break-after:avoid}
    table,pre,.note-box{page-break-inside:avoid}
  }
</style>
</head>
<body>
<div class="toolbar">
  <div class="grp">
    <strong>📖 늘봄 통합 사용설명서</strong>
    <span id="edit-stat" class="badge">읽기 모드</span>
  </div>
  <div class="grp">
    <button type="button" id="btn-edit" class="btn" onclick="toggleEdit()">✏️ 화면 편집 켜기</button>
    <button type="button" class="btn grn" onclick="saveManual()">💾 편집 내용 저장</button>
    <button type="button" class="btn" onclick="resetManual()">↩ 기본 매뉴얼 복원</button>
    <button type="button" class="btn pri" onclick="window.print()">🖨️ 인쇄 / PDF 저장</button>
  </div>
</div>

<main id="manual-body" class="sheet">
  <h1>늘봄 통합 사용설명서</h1>
  <p style="color:#475569"><b>개인 전용 로컬 통합 시스템</b> · 0원 무료 기본 동작 · 로그인 없음 · PC 단독(127.0.0.1) 및 같은 Wi-Fi 모바일(--lan) 지원</p>

  <div class="note-box">
    <b>💡 이 매뉴얼 사용법:</b> 상단 <b>[✏️ 화면 편집 켜기]</b>를 누르면 본문을 메모장처럼 직접 수정할 수 있고, <b>[💾 편집 내용 저장]</b>으로 브라우저에 보관할 수 있습니다. <b>[🖨️ 인쇄 / PDF 저장]</b>을 누르면 상단 도구줄 없이 깔끔한 A4 문서로 인쇄됩니다.
  </div>

  <h2>1. 전체 구성 및 포트 안내</h2>
  <table>
    <tr><th>모듈명</th><th>포트</th><th>핵심 역할</th></tr>
    <tr><td><b>중앙 허브</b> (<code>neulbom_hub.py</code>)</td><td>8890</td><td>단일 통합 창에서 전 모듈 실행·전환·점검·.TXT 동기화·사용설명서 열기</td></tr>
    <tr><td><b>모듈 1 · 통합 포털</b> (<code>neulbom_m1_portal.py</code>)</td><td>8891</td><td>병렬 웹 검색, 한글 키워드 다이렉트 수집, 5슬롯(A~E) 논리연산, 대화창 자동 설명</td></tr>
    <tr><td><b>모듈 2 · 스마트 TV</b> (<code>neulbom_m2_tv.py</code>)</td><td>8892</td><td>실시간 HLS·유튜브 뉴스 TV 시청, 채널 구독 관리 (탭 클릭 시 On-Demand 로컬 실행)</td></tr>
    <tr><td><b>모듈 3 · 재가요양센터</b> (<code>neulbom_m3_care.py</code>)</td><td>8893</td><td>제공일별 수가·한도 계산, 26개 평가지표, 서식 날짜 사슬 검증</td></tr>
    <tr><td><b>모듈 4 · AI 음악 스튜디오</b> (<code>neulbom_m4_music.py</code>)</td><td>8894</td><td>한국 가요 12장르 작사·작곡(0원 WAV/MIDI), 오프라인·온라인 플레이어, 차와 음악</td></tr>
    <tr><td><b>모듈 5 · 철통 보안</b> (<code>neulbom_m5_security.py</code>)</td><td>8895</td><td>YARA 패턴·샤논 엔트로피·헤더 위장 검사, URL 피싱/SSRF 차단, SHA-256 무결성 감시</td></tr>
    <tr><td><b>모듈 6 · 업데이트 &amp; 롤백</b> (<code>neulbom_m6_updater.py</code>)</td><td>8896</td><td>공식 자료·수가·도움말 확인 및 업데이트 추적, .TXT 일괄 동기화, 원클릭 직전 백업 롤백</td></tr>
  </table>
  <p>모듈 7 · 내장판은 게임 시작을 누르면 자동 점검 후 별도 창에서 열립니다. F2 셈 호출, F3 시범. 소스판 설정은 games7/README.md 참고.</p>
  <p><small>※ 모듈 2는 스마트 TV(On-Demand, 로컬 127.0.0.1:8892 전용)로 동작하며, 허브 전체 실행 시에는 트래픽 절약을 위해 자동 시작하지 않고 탭을 누를 때 실행됩니다.</small></p>

  <h2>2. 실행 방법 (PC 단독 &amp; 안드로이드 모바일 Wi-Fi)</h2>
  <ul>
    <li><b>리눅스 민트 (PC 단독 127.0.0.1)</b>: 터미널에서 <code>./neulbom_start.sh</code> 실행</li>
    <li>TV와 수동 업데이트는 PC에서 사용하세요. 로그인 없는 시험판에 개인정보를 입력하지 마세요.</li>
    <li>Windows 소스판은 Python과 requirements.txt의 패키지를 설치하고 00_START_WINDOWS.cmd를 실행합니다. EXE 묶음은 압축을 모두 푼 뒤 neulbom_hub.exe를 실행합니다.</li>
    <li>로컬 실행 권장: 로그인 없이 바로 실행됩니다. 외부 인터넷에 직접 노출하지 마세요.</li>
  </ul>

  <h2>3. 모듈별 상세 사용법</h2>

  <h3>🔍 모듈 1 · 통합 포털 (8891)</h3>
  <ul>
    <li><b>통합 검색</b>: 검색창에 키워드 입력 시 위키백과(한/영)·Google/Bing/Yahoo·Google뉴스·DuckDuckGo를 병렬 검색하고 관련도+최신성 순으로 정렬합니다. <code>@슬롯</code>, <code>@히스토리</code>, <code>@감시</code> 스코프 검색도 지원합니다.</li>
    <li><b>URL &amp; 한글 다이렉트 수집·색인</b>: <code>🌐 웹 문서 수집·색인</code> 칸에 웹 주소(<code>https://...</code>, 한글 도메인/경로 포함)뿐만 아니라 <b>한글 키워드</b>를 바로 입력해도 최신 문서 최대 3건을 찾아 즉시 본문 수집·색인합니다.</li>
    <li><b>5슬롯(A~E) 논리연산 &amp; 대화창 자동 설명</b>: 검색 결과 체크박스(☑)로 슬롯에 고정한 뒤 <code>AND / OR / NOT / EOR / EAND / NAND / NOR</code> 연산을 실행합니다. 대화창에 단어 하나 또는 긴 질문을 입력하면 최상위 최신 자료를 읽어 핵심 설명·분야별 정리·출처를 답변합니다.</li>
    <li><b>요약 엔진 &amp; 번역</b>: 기본 <b>0원 로컬 TextRank</b>로 동작하며, 필요 시 PC 내 무료 <b>Ollama</b> 또는 선택형 <b>Gemini API(gemini-3.5-flash-lite)</b>를 고를 수 있습니다. 상단 <b>[🌐 번역 안내]</b>로 기기 내 무료 한글 번역 방법을 확인합니다.</li>
  </ul>

  <h3>📺 모듈 2 · 스마트 TV (8892)</h3>
  <p>모듈 2를 직접 열고 편성표에서 채널을 선택합니다. TV 화면과 리모컨, 채널 구독 페이지마다 F1 안내가 있습니다. 개인 구독은 채널 목록 갱신과 분리됩니다.</p>
  <h3>🏥 모듈 3 · 재가요양센터 통합 관리 (8893)</h3>
  <ul>
    <li>수가 계산은 제공일 기준입니다. 2026년 내장 예시 외에는 서명된 해당 연도 표가 필요합니다. 모듈 6에서 갱신 상태를 확인하세요.</li>
    <li><b>평가·서식·의무일정</b>: 고시 제2025-209호 26개 평가지표(0점 위험 필터), 반기·분기·연간 의무일정 체크, 5단계 법정서식 날짜 사슬 오류 검증을 제공합니다.</li>
    <li><b>수급자·직원 관리</b>: 요양보호사 처우개선(선임수당·장기근속·취약지역), 격년제 보수교육, 종결 1년 후 폐기예정일, 10년 감사 이력, 긴급 대직 추천 및 자연어 명령창을 지원합니다.</li>
  </ul>

  <h3>🎵 모듈 4 · AI 음악 스튜디오 &amp; 차와 음악 (8894)</h3>
  <ul>
    <li><b>한국 가요 12장르 작사·작곡</b>: 발라드·K-Pop댄스·트로트·세미트로트·한국록·K-힙합·K-R&amp;B·인디포크·시티팝·7080·국악크로스오버·로파이카페 중 선택하면 장르에 맞는 가사를 작사하고, 음계·리듬·포먼트 보컬이 반영된 <b>0원 WAV/MIDI</b>를 즉시 생성합니다. (선택형 구글 <code>lyria-4</code>/<code>lyria-3.5</code> 캐시·예산 가드 지원)</li>
    <li><b>💿 오프라인 플레이어</b>: 내 PC 음악 파일/폴더(MP3·WAV·FLAC·OGG 등)를 바로 열거나 폴더 경로를 스캔·저장해 연속·셔플·반복·구간 이동으로 감상합니다.</li>
    <li><b>🌐 온라인 플레이어 &amp; 🍵 차와 음악</b>: 실시간 라디오 스트림·국내 지상파 라디오(KBS·MBC·SBS·EBS) 바로가기·유튜브 테마 감상실과 <b>티타임 자동 정지 타이머(15/30/60분)</b>를 제공합니다.</li>
  </ul>

  <h3>🛡 모듈 5 · 철통 보안 (8895) &amp; 🔄 모듈 6 · 업데이트/롤백 (8896)</h3>
  <ul>
    <li><b>모듈 5</b>: URL 피싱/SSRF 안전 검사, 정적 YARA·엔트로피·실행 헤더 위장 탐지, 전 모듈 SHA-256 무결성 기준선 비교를 수행합니다.</li>
    <li>모듈 6의 전체 확인은 공식 자료, 수가, 설정 및 도움말을 조회합니다. 서명된 안내가 적용되면 열린 페이지를 새로고침하세요. 개인 편집 내용은 그대로 유지됩니다.</li>
  </ul>
</main>

<script>
const KEY='nk_manual_html_v1';
const bodyEl=document.getElementById('manual-body');
const statEl=document.getElementById('edit-stat');
const btnEdit=document.getElementById('btn-edit');
const DEFAULT_HTML=bodyEl.innerHTML;
let EDITING=false;

(function init(){
  try{
    const saved=localStorage.getItem(KEY);
    if(saved && saved.trim().length>50){
      bodyEl.innerHTML=saved;
      statEl.textContent='사용자 편집본 불러옴';
    }
  }catch(e){}
})();

function toggleEdit(){
  EDITING=!EDITING;
  bodyEl.contentEditable=EDITING?'true':'false';
  bodyEl.classList.toggle('editing',EDITING);
  btnEdit.classList.toggle('on',EDITING);
  btnEdit.textContent=EDITING?'✅ 편집 완료':'✏️ 화면 편집 켜기';
  statEl.textContent=EDITING?'편집 중 (자유롭게 수정하세요)':'읽기 모드';
}
function saveManual(){
  try{
    localStorage.setItem(KEY,bodyEl.innerHTML);
    statEl.textContent='💾 저장 완료 ('+new Date().toLocaleTimeString()+')';
  }catch(e){alert('저장 실패: '+e.message);}
}
function resetManual(){
  if(!confirm('편집한 내용을 지우고 기본 매뉴얼로 되돌릴까요?'))return;
  localStorage.removeItem(KEY);
  bodyEl.innerHTML=DEFAULT_HTML;
  if(EDITING)toggleEdit();
  statEl.textContent='기본 매뉴얼 복원됨';
}
</script>
</body>
</html>
"""


class HubHandler(BaseHTTPRequestHandler):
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
        if p == "/manual":
            from neulbom_help import render
            return self._reply(200, render(MANUAL_HTML,"manual"), "text/html")
        if p == "/":
            page = core.inject_help_and_tip(HTML_HUB, "늘봄 중앙 허브", [
                "로컬 PC(127.0.0.1) 및 같은 Wi-Fi(--lan)에서 바로 실행하는 늘봄 통합 허브입니다.",
                "모듈 7은 PC에서 게임 시작을 누르세요. 내장판은 최초 실행 시 자동으로 준비됩니다. F2 셈 호출, F3 시범.",
                "▶ 전체 실행을 한 번 누르면 이후 허브를 켤 때 등록된 모듈(1·3·4·5·6·7)을 자동으로 함께 실행합니다.",
                "각 모듈의 [열기] 버튼이나 상단 탭을 누르면 새 창을 띄우지 않고 현재 허브 창 안에서 바로 전환됩니다.",
                "📖 사용설명서 버튼을 누르면 전 모듈 매뉴얼을 새 탭에서 열고 화면 편집·저장·A4 인쇄할 수 있습니다.",
                "📱 --lan 모드(neulbom_start_mobile.sh)로 실행하면 같은 Wi-Fi 안드로이드 스마트폰에서도 접속할 수 있습니다.",
                "📌 바탕화면 아이콘으로 원클릭 실행하며, 재실행 시 기존 서버를 안전 종료하고 데이터를 자동 백업합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/hub/state":
            st = _load_state()
            mods = [{**m, "running": games.running() if m.get("desktop") else launcher.is_running(m["id"])} for m in core.MODULE_REGISTRY if m["no"] > 0]
            return self._json(200, {"ok": True, **st, "modules": mods, "policy": core.get_update_policy_status()})
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            body = core.read_json_body(self)
            if p == "/api/hub/games":
                if not games.allowed(self):
                    return self._json(403, {"ok": False, "error": "허브 PC에서 127.0.0.1로 접속하세요."})
                return self._json(200, {"ok": True, "message": games.start(core.BASE_DIR, body.get("download") is True)})
            if p in ("/api/hub/start_all", "/api/hub/stop_all") and not games.allowed(self):
                return self._json(403, {"ok": False, "error": "전체 실행과 중지는 허브 PC에서 이용하세요."})
            if p == "/api/hub/start_all":
                return self._json(200, start_all_modules())
            if p == "/api/hub/open_module":
                r = start_one_module(str(body.get("id") or ""))
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/hub/stop_all":
                return self._json(200, stop_all_modules(clear_auto=True))
            if p == "/api/hub/check":
                return self._json(200, {"ok": launcher.check_all()})
            if p == "/api/hub/export_txt":
                return self._json(200, {"ok": True, "count": launcher.export_txt()})
            if p == "/api/hub/backup_data":
                return self._json(200, core.backup_all_data("manual"))
            if p == "/api/hub/shortcut":
                r = create_desktop_shortcut()
                return self._json(200 if r.get("ok") else 400, r)
            if p == "/api/hub/startup":
                return self._json(200, toggle_win_startup(bool(body.get("enable"))))
            if p == "/api/shutdown":
                stop_all_modules(clear_auto=False)
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def open_hub_page(port: int) -> None:
    try:
        webbrowser.open("http://" + "127.0.0.1:" + str(port) + "/", new=2)
    except Exception:
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description="늘봄 중앙 허브")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--no-browser", action="store_true", help="브라우저 자동 열기 생략")
    ap.add_argument("--lan", action="store_true", help="같은 Wi-Fi 내 스마트폰 브라우저 원격 접속 허용")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    import socket, time
    # 시작 전 기존 DB·상태 데이터 안전 백업 및 임시파일 정리
    bk = core.backup_all_data("startup")
    if bk.get("count"):
        print(f"[DATA SAFE] {bk['message']}")

    watch_ports = [args.port] + [m["port"] for m in core.MODULE_REGISTRY if m["no"] > 0 and m.get("port")]
    busy_ports = []
    for port in watch_ports:
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1', port)) == 0:
                busy_ports.append(port)

    if busy_ports:
        print(f"[RESTART] 기존 늘봄 포트({busy_ports}) 안전 종료 중...")
        for port in busy_ports:
            core.stop_local_port(port)
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            still_busy = []
            for port in busy_ports:
                with socket.socket() as probe:
                    if probe.connect_ex(('127.0.0.1', port)) == 0:
                        still_busy.append(port)
            if not still_busy:
                busy_ports = []
                break
            time.sleep(0.2)
            busy_ports = still_busy

    if busy_ports:
        if args.port in busy_ports and core.probe_neulbom_hub(args.port):
            print(f"늘봄 Hub already running on port {args.port}. Opening browser...")
            if not args.no_browser:
                open_hub_page(args.port)
            return
        print(f"Port {busy_ports[0]} already in use by another program. Close it and retry.")
        sys.exit(1)
    core.ensure_vault_key()
    st = _load_state()
    try:
        bind_h = core.get_bind_host()
        srv = ThreadingHTTPServer((bind_h, args.port), HubHandler)
    except OSError:
        print(f"늘봄 Hub already running on port {args.port}")
        if not args.no_browser:
            open_hub_page(args.port)
        return
    if not args.no_browser:
        threading.Timer(0.8, open_hub_page, args=(args.port,)).start()
    SERVER_REF["server"] = srv
    print(f"늘봄 Hub v{HUB_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    if core.is_lan_mode():
        print(f"Mobile Wi-Fi URL: http://{core.get_lan_ip()}:{args.port}/")
    try:
        if args.all or st.get("auto_start_all"):
            start_all_modules()
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_all_modules(clear_auto=False)
        srv.server_close()


if __name__ == "__main__":
    main()
