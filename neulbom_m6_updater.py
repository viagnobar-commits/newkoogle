# -*- coding: utf-8 -*-
"""
늘봄 · 모듈 6 · 개인용 로컬 업데이트 & 주간/월간 이력 관리 (neulbom_m6_updater.py, 포트 8896)
================================================================================
- 주간(7일) / 월간(30일) 최신 웹 문서 반영 주기 추적 및 알림
- 스테이징 문법 검증(py_compile) -> 백업(_latest_good) -> 안전 교체 -> 원클릭 롤백
================================================================================
"""

import argparse
import json
import os
import py_compile
import re
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import neulbom_core as core
import neulbom_updates as updates
import neulbom_rates as rates

M6_VERSION = updates.REVIEW_VERSION
DEFAULT_PORT = core.PORTS["m6"]
SERVER_REF = {"server": None}


def export_all_to_txt() -> dict:
    """늘봄 전 모듈(.py)을 동일한 .txt 사본으로 일괄 생성/동기화합니다."""
    with SOURCE_WRITE_LOCK:
        sources=[]
        for p in sorted(core.BASE_DIR.glob("neulbom_*.py")):
            txt_p=p.with_suffix(".txt")
            if (p.is_symlink() or txt_p.is_symlink() or not p.is_file()
                    or p.stat().st_size>5_000_000 or (txt_p.exists() and not txt_p.is_file())):
                raise ValueError("소스 또는 TXT 경로 확인 필요: "+p.name)
            data=p.read_bytes()
            compile(data,p.name,"exec")
            sources.append((p,txt_p,data))
        exported=[]
        for p,txt_p,data in sources:
            if p.read_bytes()!=data:raise ValueError("동시 수정 감지: "+p.name)
            core.atomic_write_bytes(txt_p,data)
            if txt_p.read_bytes()!=data:raise OSError("TXT 저장 확인 실패: "+txt_p.name)
            exported.append(txt_p.name)
        return {"ok":True,"count":len(exported),"files":exported}


def stage_and_apply_local(filename: str, new_code: str, note: str = "로컬 수동 업데이트") -> dict:
    fname = Path(filename).name
    if not fname.startswith("neulbom_") or not fname.endswith(".py"):
        return {"ok": False, "error": "neulbom_*.py 형식의 파일만 업데이트할 수 있습니다."}
    core.STAGING_DIR.mkdir(parents=True, exist_ok=True)
    stg = core.STAGING_DIR / fname
    core.atomic_write_bytes(stg, new_code.encode("utf-8"))
    try:
        py_compile.compile(str(stg), doraise=True)
    except Exception as e:
        return {"ok": False, "error": f"문법 검증 실패(적용 중단): {e}"}
    target = core.BASE_DIR / fname
    core.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.copy2(target, core.BACKUP_DIR / f"{fname}_latest_good")
        shutil.copy2(target, core.BACKUP_DIR / f"{fname}_{time.strftime('%Y%m%d_%H%M%S')}.bak")
    previous = target.read_bytes() if target.exists() else None
    mirror = target.with_suffix(".txt")
    previous_txt = mirror.read_bytes() if mirror.exists() else None
    try:
        core.atomic_write_bytes(target, stg.read_bytes())
        core.atomic_write_bytes(mirror, target.read_bytes())
    except Exception as e:
        for path, old in ((target, previous), (mirror, previous_txt)):
            if old is None:
                path.unlink(missing_ok=True)
            else:
                core.atomic_write_bytes(path, old)
        return {"ok": False, "error": f"교체 실패, 복구: {e}"}
    pol = core.record_update_event(M6_VERSION, f"{fname} 업데이트: {note}")
    return {"ok": True, "file": fname, "sha256": core.sha256_file(target)[:16], "policy": pol}


SOURCE_WRITE_LOCK=threading.Lock()

def rollback_module(filename: str) -> dict:
    if not isinstance(filename,str) or not re.fullmatch(r"neulbom_[a-z0-9_]+[.]py",filename):
        return {"ok":False,"error":"허용된 모듈 소스 파일만 롤백할 수 있습니다."}
    fname=filename
    with SOURCE_WRITE_LOCK:
        bak=core.BACKUP_DIR/f"{fname}_latest_good"
        target=core.BASE_DIR/fname
        mirror=target.with_suffix(".txt")
        if any(p.is_symlink() for p in (bak,target,mirror,core.BACKUP_DIR)) or not bak.is_file() or not target.is_file():
            return {"ok":False,"error":"백업 또는 원본 경로를 확인하세요."}
        try:
            if any(p.is_file() and p.stat().st_size>5_000_000 for p in (bak,target,mirror)):
                raise ValueError("파일 크기")
            data=bak.read_bytes()
            compile(data,fname,"exec")
            previous=target.read_bytes()
            previous_txt=mirror.read_bytes() if mirror.is_file() else None
        except (OSError,ValueError,SyntaxError):
            return {"ok":False,"error":"백업 원본 또는 문법 검증 실패"}
        try:
            core.atomic_write_bytes(target,data)
            core.atomic_write_bytes(mirror,data)
            if target.read_bytes()!=data or mirror.read_bytes()!=data:
                raise OSError("저장 검증 실패")
        except OSError:
            recovered=True
            for path,old in ((target,previous),(mirror,previous_txt)):
                try:
                    if old is None:path.unlink(missing_ok=True)
                    else:core.atomic_write_bytes(path,old)
                except OSError:recovered=False
            return {"ok":False,"error":"롤백 실패 · "+("직전 파일 복구 완료" if recovered else "복구 확인 필요, 백업 보존")}
        return {"ok":True,"message":f"{fname} 및 .txt 사본을 직전 백업으로 롤백했습니다."}


import hashlib
ART_HASHES=["7825aca0588caad65521c19188e4207e9d5f68327d83bf9ab08a445b9f616bf4", "93856f7fba4ae6a35d4110e3da357ae078b29216e9adc40b635bd6201cf423a1", "a1e9857a7777932a9127acab1cb71ed5a1d94fab81dcc796458ce45ecf11febd", "7d61368178bb1827f3f27b24ddc16ed5f7912a5e1bc9467e9af5e1a2a552fc50", "2706603a535452fe487ef210c9a444ef108b9860f38e08b98ed5a99d3cdd23db", "49e55b2b8700649408baa66fbb6d7af3a3a91a64e8468972a3f4375a3c9da44f", "ff0fa3fce0b6f3043e69e584b15b693a9c7937ac770dc3ad7502b777f1fcbfc2", "cc555d931c1a61301edda44f1c5a2430b6978af8faf7bd869d1c358b5ac919c4", "493b18f4334a425b7b03262da2552d71ead0e64de400761aa6715f70efdda543", "3e292ae261db86ee73b7155b8bc6e1aa4746dd83f48f0fdc6f82f6fa51553ae7", "7c5f98e10ded972cd65299f36152136af18fe75058b9a32060f2d226942f5a0b", "fec09fce58fa10116b0d29e5165ce35ac936298d92b4c5b7f734788920d54bcd", "f05940d7c28a22bec0c809d368ce92d6e8cfd0fd7e599f64466b7fff29876d83", "34b9c355e5b984609a82e1313be4e485734d8a40b71628ee340bb06863245e43", "8a0d8938913ba0ff558d6554b6c753ef9f75765e0229910a8493ca071ccbb9ea", "b4dccc807349fcc85e66188eafa6185d185c41bc9d9aa4038312b7043ab15912", "076f6cc8d18789d4b153e2fd3a95ebd29618f0a345743302cc4f70f6c1bf220a", "7e9969ba54fcfc1c28068f8a255eaed40141981f415466c7bcea8e1bdca089ce"]
def pictures(n=None):
    target=core.BASE_DIR/'games7'/'art'
    if n is not None:
        if type(n)!=int or not 1<=n<=18:
            raise ValueError('그림 번호 오류')
        raw=rates.download(f'https://raw.githubusercontent.com/viagnobar-commits/newkoogle/neulbom-art-1/p{n:02d}.txt')
        if hashlib.sha256(raw).hexdigest()!=ART_HASHES[n-1]:
            raise ValueError('그림 검사 실패')
        core.atomic_write_bytes(target/f'p{n:02d}.txt',raw)
    packs=[]
    for i,digest in enumerate(ART_HASHES,1):
        path=target/f'p{i:02d}.txt'
        if path.is_file() and path.stat().st_size<=2000000 and hashlib.sha256(path.read_bytes()).hexdigest()==digest:
            packs.append(i)
    return dict(ok=True,packs=packs)

HTML_M6 = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>늘봄 · 모듈 6 업데이트</title>
<style>{core.COMMON_CSS}</style></head><body><div class="wrap">
<div class="topbar"><div class="row"><strong>🔄 늘봄 · 모듈 6 전체 모듈 업데이트 (v{M6_VERSION})</strong></div>
<div class="row"><button type="button" class="primary" onclick="exportTxt()">📄 전 모듈 .TXT 일괄 생성</button>
<button type="button" onclick="document.getElementById('help-modal').hidden=false">📘 도우미(F1)</button>
<label class="badge"><input id="tip-enabled" type="checkbox" checked> 풍선도움말</label></div></div>
<div class="panel"><strong>모듈 7 · 그림책</strong> 기본 100장과 추가 18묶음(각 50장)
<select id="artpick" aria-label="그림 묶음"><option value="0">누락된 묶음 모두</option></select>
<button id="artbtn" type="button" onclick="artLoad(true)" title="선택한 묶음을 내려받고 검사한 후 저장합니다.">받기</button>
<p id="artmsg" role="status"></p></div><div class="panel"><strong>공식 자료 · 서명 설정 · 도움말</strong>
<button class="primary" id="check-news" onclick="checkNews(true)">전체 확인</button>
<a href="https://github.com/viagnobar-commits/newkoogle/releases/download/neulbom-v40.5/Neulbom_40.5_Win64.zip" target="_blank" rel="noopener noreferrer" title="Windows ZIP과 검증용 SHA256SUMS.txt를 확인합니다">40.5 ZIP 다운로드</a> · <a href="https://github.com/viagnobar-commits/newkoogle/releases" target="_blank" rel="noopener noreferrer">이전 버전</a>
<p>2027년 수가 적용 여부는 아래 수가표 상태를 확인하세요. 자료 조회만으로 금액이 적용되지는 않습니다. <a href="https://github.com/viagnobar-commits/newkoogle/tree/neulbom-win64-40.5" target="_blank" rel="noopener">늘봄 40.5</a></p>
<p>모듈 7 · 합팩 4.4 / Godot 4.8 · 시작 시 게임 파일 자동 점검 및 복구 · <a href="https://github.com/viagnobar-commits/newkoogle/actions/workflows/windows404.yml" target="_blank" rel="noopener">Windows 검사 확인</a></p>
<p id="news-summary"></p>
<div style="overflow:auto"><table><thead><tr><th>공식 자료</th><th>최근 성공</th><th>상태</th><th>최근 변경 감지</th></tr></thead><tbody id="news-rows"></tbody></table></div>
<details><summary>최신 문서 · 개선 검토</summary>
<p id="review-summary" role="status"></p>
<div id="review-docs"></div><div id="review-list"></div></details>
<details><summary>설정 갱신 이력</summary><pre id="news-history"></pre></details>
<small>문서 변경은 검토 알림입니다. 서명이 확인된 설정만 적용하며 프로그램과 개인 구독은 덮어쓰지 않습니다.</small></div>
<div class="panel"><strong>장기요양 수가 · 제공일 자동 적용</strong>
<button onclick="rateCheck()">지금 확인</button>
<div id="rstate" style="white-space:pre-wrap;overflow-wrap:anywhere">확인 중</div></div>
<div class="panel"><div id="pol-info" class="badge" style="display:block;margin-bottom:10px">로딩 중...</div>
<div class="row" style="margin-bottom:10px;gap:8px;flex-wrap:wrap">
  <select id="rb-file" style="padding:6px 10px">
    <option value="neulbom_m1_portal.py">모듈 1 · 통합 포털 (neulbom_m1_portal.py)</option>
    <option value="neulbom_m2_tv.py">모듈 2 · 스마트 TV</option>
    <option value="neulbom_m6_updater.py">모듈 6 · 업데이트</option>
    <option value="neulbom_m3_care.py">모듈 3 · 재가요양센터 (neulbom_m3_care.py)</option>
    <option value="neulbom_m4_music.py">모듈 4 · AI 음악 (neulbom_m4_music.py)</option>
    <option value="neulbom_m5_security.py">모듈 5 · 철통 보안 (neulbom_m5_security.py)</option>
    <option value="neulbom_hub.py">중앙 허브 (neulbom_hub.py)</option>
    <option value="neulbom_core.py">공통 코어 (neulbom_core.py)</option>
  </select>
  <button type="button" onclick="doRollback()" title="직전 정상 백업본(_latest_good)으로 복원하고 .txt 사본도 함께 되돌립니다.">↩ 직전 백업 롤백</button>
</div>
<strong>📜 최근 업데이트 이력 (7일/30일 철칙 기록)</strong>
<div id="hist-box" style="margin-top:8px;font-size:12.5px"></div></div></div>
<script>{core.COMMON_TIP_AND_HELP_JS}
const pick=document.getElementById('artpick');
for(let n=1;n<=18;n++)pick.add(new Option('묶음 '+n,n));
async function artLoad(run){{
 const msg=document.getElementById('artmsg'),btn=document.getElementById('artbtn');
 btn.disabled=true;
 try{{
 let data=await apiJson('/api/m6/pictures');
 const wanted=Number(pick.value);
 if(run)for(let n=1;n<=18;n++){{
 if(wanted? n!==wanted:data.packs.includes(n))continue;
 msg.textContent='묶음 '+n+' 받는 중…';
 data=await apiJson('/api/m6/pictures',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'art'}},body:JSON.stringify({{n}})}});
 }}
 msg.textContent='저장된 그림 '+(100+data.packs.length*50)+' / 1,000장 · 게임에서 그림책을 다시 여세요.';
 }}catch(e){{msg.textContent='받기 실패 · 연결과 저장 공간을 확인하고 다시 받기를 누르세요.';}}
 finally{{btn.disabled=false;}}
}}
artLoad(false);

async function checkNews(run=false){{
 const btn=document.getElementById('check-news'), summary=document.getElementById('news-summary');
 if(run)btn.disabled=true;
 try{{
 const d=await apiJson('/api/m6/news',run?{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}}:{{}});
 const s=d.state;
 btn.disabled=s.busy||d.started;
 summary.textContent=[btn.disabled?'조회 중':'',s.message||'확인 대기','설정 v'+s.revision,s.note,s.windows,s.stage,s.help].filter(Boolean).join(' · ');
 const root=document.getElementById('news-rows');root.replaceChildren();
 for(const item of d.items){{
 const tr=root.insertRow(),a=document.createElement('a');
 a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=item.label;a.style.color='#82b9ff';tr.insertCell().append(a);
 const row=(s.sources||{{}})[item.id]||{{}};
 for(const v of [row.success||'-',(row.result||'대기')+(row.token&&row.token.length<50?' · '+row.token:'')+(row.scope_notice?' · '+row.scope_notice:''),row.changed||'-'])tr.insertCell().textContent=v;
 }}
 document.getElementById('news-history').textContent=(s.history||[]).join('\\n');
 renderReview(s);
 if(d.started){{setTimeout(()=>checkNews(),1000);for(const ms of [1000,5000,15000])setTimeout(()=>rateCheck(false),ms);}}
 }}catch(e){{summary.textContent=e.message;btn.disabled=false;}}
}}
function renderReview(s){{
 const r=s.review||{{}};
 document.getElementById('review-summary').textContent=r.state_error?(r.version||'')+' · '+r.notice:(r.version||'')+' · 검토 필요 '+(r.pending||0)+'건 / 확인 '+(r.reviewed||0)+'건'+(r.overflow?' · 보관 한도 초과 '+r.overflow+'건':'')+' · '+(r.notice||'');
 const docs=document.getElementById('review-docs');docs.replaceChildren();
 for(const row of Object.values(s.sources||{{}})){{
  if(!row.documents?.length)continue;
  const line=document.createElement('p');line.textContent=row.label+(row.evidence_url?' · '+row.evidence_url:'')+' (최근 성공 '+(row.success||'미확인')+') · '+row.documents.slice(0,3).map(d=>d.title+' ['+(d.published?'게시 '+d.published:d.registered?'등록 '+d.registered:'게시일 미확인')+']').join(' / ');
  docs.append(line);
 }}
 const list=document.getElementById('review-list');
 const openIds=new Set([...list.querySelectorAll('details[open]')].map(d=>d.dataset.reviewId));
 list.replaceChildren();
 if(r.state_error)return;
 const queue=(s.review_queue||[]).slice().sort((a,b)=>Number(b.state==='검토 필요')-Number(a.state==='검토 필요'));
 for(const p of queue){{

  const item=document.createElement('div');item.style.borderTop='1px solid var(--line)';item.style.padding='8px 0';
  const title=document.createElement('strong');title.textContent=p.label+' · '+p.observed_at+' · '+p.state;
  const action=document.createElement('p');action.textContent=p.action;
  const evidence=document.createElement('details'),caption=document.createElement('summary');
  caption.textContent='관찰 목록: 추가 '+(p.new_document_count||0)+'건 / 제외 '+(p.removed_document_count??'기록 없음')+'건 / 제목·게시/등록일 변경 '+(p.modified_document_count??'기록 없음')+'건';
  evidence.dataset.reviewId=p.id;evidence.open=openIds.has(p.id);evidence.append(caption);
  const detail=(label,d)=>{{
   const line=document.createElement('p');line.style.overflowWrap='anywhere';
   line.textContent=label+' '+d.title+' ['+(d.published?'게시 '+d.published:d.registered?'등록 '+d.registered:'게시일 미확인')+'] · '+d.url;
   evidence.append(line);
  }};
  for(const d of p.new_documents||[])detail('추가',d);
  for(const d of p.removed_documents||[])detail('제외',d);
  for(const d of p.modified_documents||[]){{detail('변경 전',d.before);detail('변경 후',d.after);}}
  const explanation=document.createElement('p');explanation.textContent=(p.evidence_notice||'이전 검토 기록에는 추가 링크만 보관되어 있습니다.')+' 각 유형 최대 8건 표시.';
  evidence.append(explanation);
  if(p.previous_digest&&p.current_digest){{
   const hashes=document.createElement('p');hashes.style.overflowWrap='anywhere';hashes.textContent='내용 지문: '+p.previous_digest+' → '+p.current_digest;evidence.append(hashes);
  }}
  const checks=document.createElement('p');checks.textContent='소스 점검: '+(p.static_checks||[]).map(c=>c.file+' ['+c.syntax+' / '+c.mirror+']').join(' · ');
  const tests=document.createElement('p');tests.textContent='기능·회귀 시험: '+p.regression+' · '+(p.tests_required||[]).join(' / ');
  item.append(title,action,evidence,checks,tests);
  if(p.state==='검토 필요'){{
   const b=document.createElement('button');b.type='button';b.textContent='검토 확인 기록';
   b.addEventListener('click',async()=>{{
    if(!confirm('검토했다는 기록만 저장합니다. 프로그램이나 수가는 적용하지 않습니다. 계속할까요?'))return;
    b.disabled=true;
    try{{const d=await apiJson('/api/m6/review_seen',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'review'}},body:JSON.stringify({{id:p.id,confirmed:true}})}});toast(d.notice);await checkNews();}}
    catch(e){{toast(e.message);b.disabled=false;}}
   }});item.append(b);
  }}
  list.append(item);
 }}
 if(!queue.length){{const note=document.createElement('p');note.textContent='변경 후보 없음 또는 최초 관찰 대기. 자료 조회 실패 여부를 위 표에서 확인하세요.';list.append(note);}}
}}
checkNews();setInterval(()=>checkNews(),10000);
async function rateCheck(manual=true){{const out=document.getElementById('rstate');try{{
const s=(await apiJson('/api/m6/rates',manual?{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}}:{{}})).rates;
out.textContent=[s.coverage?.message,s.verifier,s.message||'첫 조회 대기','마지막 조회 '+(s.checked||'없음')+' · 마지막 서명본 확인 '+(s.revision&&s.success?s.success:'없음')+' · 버전 '+(s.revision||0),s.law,s.law_source?'최근 확인된 고시 본문 '+s.law_source:'',s.notice,s.audit,...(s.tables||[]).map(t=>t.start+' '+t.notice+' '+t.source+' '+JSON.stringify(t.references||{{}}))].filter(Boolean).join('\\n');
}}catch(e){{out.textContent=e.message;}}}}
rateCheck(false);setInterval(()=>rateCheck(false),60000);
async function load(){{const d=await apiJson('/api/m6/state');const p=d.policy;document.getElementById('pol-info').textContent=`마지막 업데이트: ${{p.last_update_str}} | 주간(7일) 잔여: ${{p.weekly_remaining_days}}일 | 월간(30일) 잔여: ${{p.monthly_remaining_days}}일`;const history=document.getElementById('hist-box');history.replaceChildren();for(const h of p.history||[]){{const line=document.createElement('div');line.style.padding='4px 0';line.style.borderBottom='1px solid var(--line)';line.textContent='['+h.ts+'] '+h.ver+' — '+h.note;history.append(line);}}}}
async function exportTxt(){{const d=await apiJson('/api/m6/export_txt',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'source-write'}},body:'{{}}'}});toast(`.TXT 사본 ${{d.count}}개 동기화 완료`);}}
async function doRollback(){{const fn=document.getElementById('rb-file').value;if(!confirm(fn+' 파일을 직전 정상 백업본으로 롤백할까요?'))return;try{{const d=await apiJson('/api/m6/rollback',{{method:'POST',headers:{{'Content-Type':'application/json','X-Neulbom':'source-write'}},body:JSON.stringify({{file:fn}})}});toast(d.message||'롤백 완료');load();}}catch(e){{toast(e.message);}}}}
load();
</script></body></html>"""


def news_state(started=False):
    return {"ok":True,"state":updates.status(),"started":started,
            "items":[{"id":k,"label":v[0],"url":v[1]} for k,v in updates.SOURCES.items()]}

class M6Handler(BaseHTTPRequestHandler):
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
            page = core.inject_help_and_tip(HTML_M6, "모듈 6 · 전체 모듈 업데이트", [
                "전체 확인에서 최신 도움말, 설정, 수가와 문서 변경을 확인합니다.",
                "최신 문서 · 개선 검토에서 추가·제외·제목/날짜 변경, 영향 모듈, 문법/PY·TXT와 별도 시험을 확인하세요. 검토 확인은 적용 승인이 아닙니다.",
                "모든 수정 적용 전 py_compile 문법 검증과 _latest_good 자동 백업을 수행합니다.",
                "상단에서 모듈을 고른 뒤 [↩ 직전 백업 롤백] 버튼을 누르면 직전 정상 백업본과 .txt 사본을 함께 복원합니다.",
            ])
            return self._reply(200, page, "text/html")
        if p == "/api/m6/news":
            return self._json(200, news_state())
        if p == "/api/m6/pictures":
            return self._json(200,pictures())
        if p == "/api/m6/rates":
            return self._json(200, {"ok":True,"rates":rates.status()})
        if p == "/api/m6/state":
            return self._json(200, {"ok": True, "policy": core.get_update_policy_status()})
        return self._json(404, {"ok": False, "error": "경로 없음"})

    def do_POST(self):
        if not core.check_localhost_request(self):
            return self._json(403, {"ok": False, "error": "127.0.0.1 전용"})
        p = urlsplit(self.path).path
        try:
            if p == "/api/m6/review_seen":
                host=self.headers.get("Host","")
                origin=self.headers.get("Origin")
                if (self.client_address[0]!="127.0.0.1" or host.split(":")[0] not in ("127.0.0.1","localhost")
                        or (origin and origin!="http://"+host) or self.headers.get("Sec-Fetch-Site") in ("cross-site","same-site")
                        or self.headers.get("X-Neulbom")!="review" or self.headers.get_content_type()!="application/json"):
                    return self._json(403,{"ok":False,"error":"로컬 검토 확인만 허용합니다."})
                try:
                    body=core.read_json_body(self,max_bytes=1024)
                    if not isinstance(body,dict) or body.get("confirmed") is not True:
                        return self._json(400,{"ok":False,"error":"검토 확인이 필요합니다."})
                    return self._json(200,updates.review_seen(body.get("id")))
                except (ValueError,RuntimeError,TypeError):
                    return self._json(409,{"ok":False,"error":"후보 번호 또는 자동 점검 상태를 확인하세요."})
            if p in ("/api/m6/export_txt","/api/m6/rollback"):
                host=self.headers.get("Host","")
                origin=self.headers.get("Origin")
                if (self.client_address[0]!="127.0.0.1" or host.split(":")[0] not in ("127.0.0.1","localhost")
                        or (origin and origin!="http://"+host) or self.headers.get("Sec-Fetch-Site") in ("cross-site","same-site")
                        or self.headers.get("X-Neulbom")!="source-write" or self.headers.get_content_type()!="application/json"):
                    return self._json(403,{"ok":False,"error":"로컬 소스 유지관리 요청만 허용합니다."})
            body = core.read_json_body(self)
            if p == "/api/m6/news":
                if self.client_address[0]!="127.0.0.1":
                    return self._json(403, {"ok":False,"error":"로컬 전용"})
                if not updates.LOCK.locked():
                    threading.Thread(target=updates.refresh,args=(True,),daemon=True).start()
                if not rates.LOCK.locked():
                    threading.Thread(target=rates.refresh,args=(True,),daemon=True).start()
                return self._json(200, news_state(True))
            if p == "/api/m6/pictures":
                if self.client_address[0]!="127.0.0.1" or self.headers.get("X-Neulbom")!="art":
                    return self._json(403,dict(ok=False,error="로컬 전용"))
                try:
                    return self._json(200,pictures(body.get("n",0)))
                except (ValueError,OSError):
                    return self._json(400,dict(ok=False,error="그림 받기 또는 검사 실패"))
            if p == "/api/m6/rates":
                if self.client_address[0]!="127.0.0.1":
                    return self._json(403, {"ok":False,"error":"로컬 전용"})
                return self._json(200, {"ok":True,"rates":rates.refresh(True)})
            if p == "/api/shutdown":
                self._json(200, {"ok": True})
                if SERVER_REF["server"]:
                    threading.Thread(target=SERVER_REF["server"].shutdown, daemon=True).start()
                return
            if p == "/api/m6/export_txt":
                return self._json(200, export_all_to_txt())
            if p == "/api/m6/apply":
                return self._json(403, {"ok":False,"error":"웹에서 미서명 소스 적용은 중지되었습니다. 검증된 통합본을 사용하세요."})
            if p == "/api/m6/rollback":
                if self.client_address[0]!="127.0.0.1" or not self.headers.get("Content-Type","").startswith("application/json"):
                    return self._json(403, {"ok":False,"error":"로컬 전용"})
                r = rollback_module(body.get("file", ""))
                return self._json(200 if r.get("ok") else 400, r)
            return self._json(404, {"ok": False, "error": "지원하지 않는 API"})
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})


def main() -> None:
    ap = argparse.ArgumentParser(description="늘봄 모듈 6")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true")
    args, _ = ap.parse_known_args()
    if args.lan:
        os.environ["NK_LAN_MODE"] = "1"
    bind_h = core.get_bind_host()
    srv = ThreadingHTTPServer((bind_h, args.port), M6Handler)
    SERVER_REF["server"] = srv
    print(f"늘봄 M6 v{M6_VERSION} listening on {bind_h or 'ALL'}:{args.port}")
    threading.Thread(target=updates.scheduler,daemon=True).start()
    threading.Thread(target=rates.scheduler,daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
