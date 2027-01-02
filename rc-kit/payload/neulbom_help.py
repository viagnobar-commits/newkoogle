"""Shared Korean help, keyboard navigation and signed plain-text supplements."""
import html
import json
import re
import neulbom_core as core

GUIDES={
"hub":("중앙 허브",["전체 실행은 모듈 1·3·4·5·6·7을 시작합니다. TV는 모듈 2 탭을 열 때 시작합니다.","모듈을 닫지 않고 돌아가려면 허브 목록을 누르세요. 종료 전 입력 내용을 저장한 후 전체 중지를 누르세요.","사용설명서에서 직접 편집한 내용은 이 브라우저에만 저장됩니다. 인쇄 창에서 PDF로 저장할 수 있습니다."]),
"m1":("1 · 통합검색",["검색어에 그리고, 또는, 제외를 넣어 조건을 조합하세요. 예시로 중동 그리고 유가를 입력해 보세요.","본문이 필요하면 웹 문서 수집·색인 후 다시 검색하세요. 웹 제목과 본문은 판정 범위가 다릅니다.","A~E에 보관한 문서를 비교할 수 있습니다. 외부 요약 엔진을 선택할 때 개인정보가 담긴 문서는 제외하세요."]),
"m2":("2 · 스마트 TV",["위아래 방향키로 채널을 선택하고 좌우로 음량을 조절하세요. G는 편성표, M은 음소거, P는 전원입니다.","영상이 안 나오면 시험용 방송과 연결 점검을 차례로 실행하세요. 일부 방송은 FFmpeg와 Streamlink가 필요합니다.","방송이 일시 지연돼도 채널을 삭제할 필요는 없습니다. 유튜브는 공식 플레이어로 다시 시도할 수 있습니다."]),
"remote":("2 · TV 리모컨",["TV 화면에 표시된 주소를 같은 PC에서 열고 현재 PIN을 입력해 연결하세요. PIN은 다른 사람과 공유하지 마세요.","채널 번호나 방향 버튼을 사용하세요. 편성표에서는 방향 버튼으로 이동하고 OK로 선택합니다."]),
"subscribe":("2 · 채널 구독",["채널명과 공식 재생 주소를 입력하거나 추천 팩을 선택하세요. 목록 갱신은 기존 구독 삭제와 다릅니다.","연결 점검 후 실패 채널만 재검사할 수 있습니다. 삭제 전 채널명과 주소를 확인하세요.","뉴스 자막은 출처와 속도를 선택한 후 저장합니다. 신뢰하는 공개 주소만 사용하세요."]),
"m3":("3 · 재가요양센터",["서비스 제공일, 등급, 서비스 종류, 시간, 월 횟수와 부담 유형을 확인한 뒤 계산하세요.","2026년 내장값은 예시입니다. 2027년 검증표가 없으면 계산이 중단됩니다. 모듈 6에서 적용 여부와 서명 검증 환경을 확인하세요. 미확정 연도와 미래 제공일은 계산을 차단합니다. 시행일이 다른 기간은 분리하세요.","모듈 6에서 수가표의 시행일과 고시 번호를 확인하세요. 실제 청구 전 공단 기준과 대조하세요. 로그인 없는 시험판에서는 예시 자료만 사용하세요."]),
"m4":("4 · 음악",["장르와 주제를 선택한 후 가사를 작성하거나 입력하세요. 로컬 생성과 외부 API 사용을 구분하세요.","Lyria를 사용하면 요금이 발생할 수 있습니다. 예산과 모델을 확인하고 승인하세요. 지원 종료 모델은 제한될 수 있습니다.","파일 또는 폴더를 선택하면 로컬 목록에서 재생합니다. 브라우저가 소리를 막으면 재생을 직접 누르세요."]),
"m5":("5 · 보안",["모듈 무결성 점검에서 변경되거나 누락된 파일을 확인하세요. 출처를 확인하기 전 기준선을 갱신하지 마세요.","주소 검사 결과는 참고용입니다. 검사 통과가 사이트나 내려받은 파일의 안전을 보장하지 않습니다."]),
"m6":("6 · 전체 업데이트",["전체 확인은 GitHub 정식 버전과 등록된 공식 자료, 설정·수가·도움말을 조회합니다. 지금 확인은 수가만 조회합니다.","모듈 6을 실행해 두면 매일 설정과 도움말을 확인합니다. 최신 문서 · 개선 검토에서 게시일 확인 여부, 관찰 목록의 추가·제외·제목/날짜 변경, 영향 모듈과 시험 계획을 확인합니다. 제외는 원문 삭제나 법령 폐지가 아닙니다. 검색 문서는 공식 RSS의 게시일을 우선하며, 요양 보도자료는 공식 제목 검색 결과 등록일을 별도로 표시합니다. 고시명과 현행 식별번호·본문을 대조하지만 수가를 자동 확정하지 않습니다. 보존된 검토 후보는 미확인 우선으로 표시하며 이력 손상 시 원본을 보존하고 점검을 중단합니다. 검토 확인은 적용 승인이 아닙니다. 서명이 맞지 않으면 기존 자료가 유지됩니다.","확인 후 열려 있는 모듈이나 설명서를 새로고침하세요. 프로그램은 별도 준비되며 전환에는 로컬 승인이 필요합니다. 문법·PY/TXT 검사와 실제 기능·회귀 시험은 구별합니다.","직전 백업 롤백은 선택한 파일의 백업이 있어야 가능합니다. DB와 EXE를 복원하는 기능은 아닙니다."]),
"manual":("사용설명서",["화면 편집을 켜고 본문을 수정한 뒤 편집 내용 저장을 누르세요. 최신 안내는 별도로 유지됩니다.","기본 매뉴얼 복원은 저장한 편집 내용을 삭제합니다. 먼저 인쇄에서 PDF로 저장하세요."])
}
FIELDS=dict(line.split(" ",1) for line in """tip-enabled 마우스와 키보드로 보는 풍선 도움말을 켜거나 끕니다.
win-start Windows 로그인 때 허브를 자동으로 시작할지 선택합니다.
q-inp 검색어를 입력하세요. 그리고·또는·제외로 조건을 조합합니다.
default-site-select 검색에 사용할 기본 사이트를 고릅니다.
u-inp 본문을 수집할 공개 웹 주소를 입력하세요.
auto-explain-cb 검색 결과의 설명을 대화창에 자동 표시합니다.
cse-url 사용할 검색 서비스의 공개 주소를 입력합니다.
sa 왼쪽 비교 문서가 저장된 슬롯입니다.
sop 두 문서를 비교할 논리 연산을 고릅니다.
sb 오른쪽 비교 문서가 저장된 슬롯입니다.
nl-inp 요약하거나 비교할 내용을 문장으로 입력합니다.
ai-mode-sel 로컬 또는 외부 요약 방식을 선택합니다.
ai-ol-model 설치된 Ollama 모델 이름을 입력합니다.
ai-gm-model 사용할 Gemini 모델 이름을 입력합니다.
ai-gm-key Gemini 키를 입력합니다. 화면이나 로그에 공유하지 마세요.
guide-search 편성표에서 찾을 채널 이름을 입력합니다.
pin-input TV 화면에 표시된 연결 번호를 입력합니다.
tv-text TV로 보낼 문구를 입력합니다.
ch-search 리모컨에서 찾을 채널 이름을 입력합니다.
live-only-toggle 실시간 방송만 표시할지 선택합니다.
ch-name 목록에 표시할 채널 이름입니다.
ch-url 신뢰하는 방송의 공개 재생 주소를 입력하세요.
ch-cat 채널을 분류할 이름을 입력합니다.
ch-proxy 이 채널에 로컬 중계 기능을 사용할지 선택합니다.
pl-name 구독할 재생목록 이름을 입력합니다.
pl-url 공개 M3U 또는 M3U8 목록 주소를 입력합니다.
pl-raw 주소 대신 재생목록 원문을 붙여 넣습니다.
pl-proxy 목록에 로컬 중계 기능을 사용할지 선택합니다.
pl-working-only 연결 검사에 성공한 채널만 추가합니다.
tk-enabled 화면 아래 뉴스 자막을 표시합니다.
tk-preset 뉴스 자막 출처를 고릅니다.
tk-rss 뉴스 자막에 사용할 RSS 주소입니다.
tk-speed 자막 이동 속도를 선택합니다.
tk-custom 직접 표시할 자막 문구를 입력합니다.
channel-filter 구독 목록에서 채널을 찾습니다.
c-date 실제 서비스를 제공한 날짜를 선택합니다. 적용 수가가 달라질 수 있습니다.
c-grade 수급자의 장기요양 등급을 선택합니다.
c-svc 방문요양 또는 목욕 방식을 선택합니다.
c-min 방문요양 한 회의 제공 시간입니다.
c-bw 목욕에 참여한 요양보호사 인원입니다.
c-cnt 같은 단가로 계산할 월 이용 횟수입니다.
c-rate 대상자의 본인부담 유형을 고릅니다.
c-ext 추가 가산율을 퍼센트 단위로 입력합니다.
c-sev 중증 가산 요건을 확인한 경우에만 선택합니다.
d-1 욕구사정 실시일입니다.
d-2 급여제공계획 작성일입니다.
d-3 계획 확인일입니다.
d-4 계획 통보일입니다.
d-5 급여 제공 시작일입니다.
chk-nar 서술형 총평과 기피식품 기록을 확인합니다.
chk-cist 인지검사 원본 보관 여부를 확인합니다.
chk-chg 변경계획 서명과 통보 여부를 확인합니다.
flt-zero 미충족 시 점수 영향이 큰 지표만 봅니다.
meta-staff 평가 표본 계산에 사용할 직원 수입니다.
meta-prev 직전 평가 충족 여부를 확인합니다.
b-name 실명 대신 시험용 수급자 이름을 입력합니다.
b-grade 등록할 수급자의 등급을 고릅니다.
b-date 수급자의 서비스 시작일을 선택합니다.
s-name 시험용 직원 이름을 입력합니다.
s-st 현재 근무 또는 대직 가능 상태를 고릅니다.
s-yrs 근속 기간을 연 단위로 입력합니다.
s-by 보수교육 대상 확인용 출생 연도입니다.
s-sedu 선임 교육 이수 여부를 선택합니다.
s-rur 취약지역 해당 여부를 선택합니다.
nl-q 예시로 2026년 3등급 방문요양 180분 20회 계산을 입력하세요.
m-genre 음악 장르를 고릅니다.
m-bpm 분당 박자 수로 빠르기를 정합니다.
m-bars 곡의 마디 수를 선택합니다.
m-topic 가사에 담을 주제나 분위기를 입력합니다.
m-lyrics 사용할 가사를 작성하거나 편집합니다.
p-seek 생성된 곡의 재생 위치를 이동합니다.
p-vol 생성된 곡의 음량을 조절합니다.
off-file-inp PC에서 재생할 음악 파일을 선택합니다.
off-dir-inp 음악 파일이 담긴 폴더를 선택합니다.
off-dir-path 음악 파일을 찾을 폴더 경로입니다.
off-seek 내 PC 음악의 재생 위치를 이동합니다.
off-vol 내 PC 음악의 음량을 조절합니다.
onl-add-title 온라인 목록에 표시할 곡명입니다.
onl-add-url 재생 권한이 있는 음악의 주소를 입력합니다.
onl-add-tag 목록 분류에 사용할 태그입니다.
onl-vol 온라인 재생 음량을 조절합니다.
r-vol 라디오 음량을 조절합니다.
r-add-name 등록할 방송국 이름입니다.
r-add-url 라디오 스트림 주소를 입력합니다.
yt-inp 유튜브 주소 또는 검색어를 입력합니다.
ly-key 유료 서비스에 사용할 키입니다. 다른 사람에게 공유하지 마세요.
ly-bud 유료 생성의 하루 예산을 달러로 입력합니다.
ly-p 원하는 음악의 특징을 입력합니다.
u-chk 검사할 공개 주소를 입력합니다. 인증 정보는 제외하세요.
artpick 50장씩 받거나 누락된 묶음을 모두 받습니다. 다운로드 후 그림책을 다시 여세요.
rb-file 직전 백업으로 되돌릴 모듈을 선택합니다.""".splitlines())
ACTIONS={"전체 확인":"GitHub 정식 버전과 공식 자료와 수가·설정·도움말을 조회합니다. 프로그램을 바로 실행하지 않습니다.",
"지금 확인":"장기요양 수가표와 고시 변경을 확인합니다.",
"전체 실행":"기본 모듈 5개를 시작합니다. TV는 탭에서 따로 엽니다.",
"전체 중지":"저장한 다음 누르세요. 실행 중인 모듈을 종료합니다.",
"종합 점검":"주요 파이썬 파일의 존재와 문법을 확인합니다.",
"편집 내용 저장":"설명서 수정본을 현재 브라우저에 저장합니다.",
"기본 매뉴얼 복원":"저장한 설명서 수정본을 지우고 기본 본문으로 돌아갑니다.",
"기준선 갱신":"현재 파일을 정상 기준으로 다시 기록합니다. 변경 원인을 먼저 확인하세요.",
"직전 백업 롤백":"선택한 모듈 소스와 TXT를 직전 백업본으로 되돌립니다.",
"계산":"제공일에 적용되는 수가로 예상 본인부담과 한도 초과액을 계산합니다.",
"생성":"모델과 예산을 확인하세요. 승인 후 유료 API 사용료가 발생할 수 있습니다.",
"속도 진단":"현재 방송의 연결과 재생 지연을 점검합니다.",
"도우미":"현재 화면의 사용법을 봅니다. F1로 열고 Esc로 닫습니다.",
"삭제":"선택한 항목을 제거합니다. 대상을 다시 확인하세요.",
"종결":"수급자의 서비스 종료일을 기록합니다.",
"✕":"이 항목을 목록에서 제거합니다.","★":"즐겨찾기에서 해제합니다.","☆":"즐겨찾기에 추가합니다.",
"🔇":"소리를 끄거나 다시 켭니다.","⏻":"TV 전원을 켜거나 끕니다."}

def validate(data):
    if set(data)!={"schema","revision","reviewed","pages"} or data["schema"]!="newkoogle/help-1" or data["reviewed"] is not True or type(data["revision"]) is not int or data["revision"]<1:
        raise ValueError("도움말 형식 오류")
    if set(data["pages"])!=set(GUIDES):
        raise ValueError("화면 누락")
    for page in data["pages"].values():
        if set(page)!={"lines","tips"} or not isinstance(page["lines"],list) or not isinstance(page["tips"],dict) or len(page["lines"])>15 or len(page["tips"])>200:
            raise ValueError("본문 형식 오류")
        for value in [*page["lines"], *page["tips"].values()]:
            if not isinstance(value,str) or not value.strip() or len(value)>400 or any(ord(c)<32 for c in value):
                raise ValueError("문구 오류")
        for key in page["tips"]:
            if not re.fullmatch(r"[가-힣A-Za-z0-9_ .()·-]{1,80}",key):
                raise ValueError("도움말 키 오류")
    return data

def verified(env):
    import neulbom_updates as u
    from neulbom_m5_security import verify_rate_signature
    pub=core.publisher_key("settings",u.ROOT/"publisher.pub")
    if not pub: raise FileNotFoundError("발행 키 미등록")
    verify_rate_signature(pub,u.canonical(env["data"]),env["signature"])
    return validate(env["data"])

def read():
    import neulbom_updates as u
    f=u.ROOT/"help.json"
    return verified(json.loads(f.read_bytes())) if f.exists() else {}

def install(env):
    import neulbom_updates as u
    old=read()
    if env=={"status":"pending"}:
        return "도움말 새 발행 대기"
    data=verified(env)
    if old==data:
        return "최신 도움말 유지"
    if data["revision"]<=old.get("revision",0):
        raise ValueError("이전 도움말 차단")
    path=u.ROOT/"help.json"
    previous=path.read_bytes() if old else None
    if previous:
        core.atomic_write_bytes(u.ROOT/"help.previous.json",previous)
    try:
        core.atomic_write_bytes(path,u.canonical(env))
        if read()!=data:
            raise ValueError("저장 확인 실패")
    except Exception:
        if previous:
            core.atomic_write_bytes(path,previous)
        else:
            path.unlink(missing_ok=True)
        raise
    return "도움말 갱신 완료 · 열린 화면을 새로고침하세요"

def check():
    import neulbom_updates as u
    try:
        return install(json.loads(u.download(u.FEED.rsplit("/",1)[0]+"/help.json")))
    except Exception as e:
        return "도움말 갱신 실패 · 기존 안내 유지 ("+type(e).__name__+")"

def content():
    try:
        d=read()
        return "v40.4 · 안내 "+str(d.get("revision","기본")),d.get("pages",{})
    except Exception:
        return "도움말 검증 실패 · 기본 안내",{}

def section(key,pages):
    title,lines=GUIDES[key]
    more=pages.get(key,{}).get("lines",[])
    return "<h3>"+html.escape(title)+"</h3><ul>"+"".join("<li>"+html.escape(line)+"</li>" for line in lines+more)+"</ul>"

STYLE="""<style>
#help-modal{box-sizing:border-box;position:fixed;inset:0;margin:auto;padding:20px;width:min(94vw,630px);max-height:85vh;overflow:auto;border:1px solid #477d79;border-radius:14px;background:#112334;color:#f3f8fa;font:15px/1.65 sans-serif;text-align:left;user-select:text;z-index:2147483647}
#help-modal:not([open]){display:none}#help-modal::backdrop{background:#02080eb0}
#help-modal button,.nk-assist{cursor:pointer;border:1px solid #85bea9;border-radius:7px;color:#fff;background:#18573f;padding:5px 9px;font:13px sans-serif}
#help-modal button{float:right}#help-modal h3{margin:10px 0;color:#9fe7cb;font-size:18px}
#help-modal ul{padding-left:20px;list-style:disc}#help-modal li{margin:7px 0}
#nk-tip{position:fixed;pointer-events:none;box-sizing:border-box;max-width:min(330px,92vw);padding:9px 12px;background:#0c2435;color:#f6fffe;border:1px solid #79caab;border-radius:9px;box-shadow:0 4px 18px #0005;font:14px/1.5 sans-serif;text-align:left;overflow-wrap:anywhere;z-index:2147483646}
#nk-tip[hidden]{display:none}
@media print{#help-modal,#nk-tip,.nk-assist{display:none!important}}
</style>"""
JS=r"""
(()=>{
const cfg=JSON.parse(document.getElementById('nk-guide-data').textContent);
const modal=document.getElementById('help-modal'),tip=document.getElementById('nk-tip'),cb=document.getElementById('tip-enabled');
const pick='button,input:not([type=hidden]),textarea,select,[role=button],[title],[data-nktitle]';
const read=(o,k)=>Object.prototype.hasOwnProperty.call(o,k)?o[k]:'';
const remote={VOL_UP:'음량을 높입니다.',VOL_DOWN:'음량을 낮춥니다.',CH_UP:'다음 채널로 이동합니다.',CH_DOWN:'이전 채널로 이동합니다.',DPAD_UP:'위로 이동합니다.',DPAD_DOWN:'아래로 이동합니다.',DPAD_LEFT:'왼쪽으로 이동합니다.',DPAD_RIGHT:'오른쪽으로 이동합니다.',OK:'선택한 채널을 엽니다.',MUTE:'음소거를 켜거나 끕니다.'};
function describe(t){
 const label=(t.innerText||t.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,80);
 const plain=label.replace(/^[^ㄱ-힣A-Za-z0-9]+/u,'').trim();
 const cmd=(t.getAttribute('onclick')||'').match(/['"](VOL_UP|VOL_DOWN|CH_UP|CH_DOWN|DPAD_UP|DPAD_DOWN|DPAD_LEFT|DPAD_RIGHT|MUTE|OK)['"]/);
 const custom=read(cfg.tips,t.id)||read(cfg.tips,plain)||read(cfg.fields,t.id);
 if(custom)return custom;
 if(cmd)return remote[cmd[1]];
 if(t.tagName==='BUTTON'){
   if(/^\d$/.test(label))return '채널 번호 '+label+'을 입력합니다.';
   if(/^\d+분$/.test(plain))return plain+' 후 재생을 멈추도록 예약합니다.';
   if(plain==='5초')return label.includes('⏮')?'5초 뒤로 이동합니다.':'5초 앞으로 이동합니다.';
   if(plain==='게임 시작'||plain==='모듈 7 · 게임')return '합팩 10종을 별도 창으로 엽니다. F1 조작법, F2 셈, F3 시범.';
   if(plain.startsWith('모듈 '))return plain+' 화면으로 전환합니다.';
   if(/^P\d+$/.test(label))return label.slice(1)+'쪽의 검색 결과를 표시합니다.';
   if(plain==='열기')return (t.closest('tr')?.cells[0]?.innerText||'선택한 모듈')+' 화면을 엽니다.';
   const special=read(cfg.actions,plain)||read(cfg.actions,label);
   if(special)return special;
   if(plain.includes('도우미'))return cfg.actions['도우미'];
   if(plain==='저장된 키 삭제')return '저장된 외부 서비스 키를 삭제합니다. 다음 연결 때 다시 입력해야 합니다.';
   if(plain.includes('삭제'))return cfg.actions['삭제'];
 }
 const title=t.dataset.nktitle||t.getAttribute('title');
 if(title)return title;
 if(t.tagName==='SELECT')return '목록에서 적용할 항목을 선택합니다.';
 if(t.type==='checkbox')return '이 항목을 선택하거나 해제합니다.';
 if(['INPUT','TEXTAREA'].includes(t.tagName))return t.placeholder||'이 항목에 필요한 값을 입력합니다.';
 return label?'「'+label+'」 기능을 사용합니다.':'선택한 항목의 기능을 실행합니다.';
}
function prepare(node){
 if(node.nodeType!==1||node.closest('#manual-body'))return;
 for(const t of [node,...node.querySelectorAll('[title]')]){
  if(!t.closest('#manual-body')&&t.hasAttribute('title')&&t.tagName!=='IFRAME'){
   t.dataset.nktitle=t.getAttribute('title');t.removeAttribute('title');
  }
 }
}
prepare(document.body);
new MutationObserver(ms=>{for(const m of ms){if(m.type==='attributes')prepare(m.target);else for(const n of m.addedNodes)prepare(n)}}).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['title']});
let last=null;
function hide(){
 tip.hidden=true;
 if(last){const ids=(last.getAttribute('aria-describedby')||'').split(' ').filter(x=>x&&x!==tip.id);
 if(ids.length)last.setAttribute('aria-describedby',ids.join(' '));else last.removeAttribute('aria-describedby');last=null;}
}
function show(e){
 hide();
 const t=e.target.closest?.(pick);
 if(!t||t.tagName==='IFRAME'||modal.open||!cb.checked||t.closest('[contenteditable=true]'))return;
 tip.textContent=describe(t);tip.hidden=false;last=t;
 t.setAttribute('aria-describedby',((t.getAttribute('aria-describedby')||'')+' '+tip.id).trim());
 const r=t.getBoundingClientRect(),focus=e.type==='focusin';
 const x=focus?r.left:e.clientX,y=focus?r.bottom:e.clientY;
 tip.style.left=Math.max(4,Math.min(x+10,innerWidth-tip.offsetWidth-6))+'px';
 tip.style.top=Math.max(4,y+tip.offsetHeight+18>innerHeight?(focus?r.top:y)-tip.offsetHeight-10:y+14)+'px';
}
document.addEventListener('mouseover',show);
document.addEventListener('focusin',show);
for(const event of ['mouseout','focusout','scroll','pointerdown'])document.addEventListener(event,hide,true);
window.addEventListener('blur',hide);
try{cb.checked=localStorage.getItem('nk_tips')!=='off'}catch{}
cb.addEventListener('change',()=>{hide();try{localStorage.setItem('nk_tips',cb.checked?'on':'off')}catch{}});
function toggle(){hide();if(modal.open)modal.close();else modal.showModal()}
document.querySelectorAll('[data-nkhelp]').forEach(b=>b.addEventListener('click',toggle));
modal.querySelector('button').addEventListener('click',toggle);
window.addEventListener('message',e=>{
 if(e.source===window.parent&&window.parent!==window&&e.origin===location.protocol+'//'+location.hostname+':8890'&&e.data==='nk-guide-open')toggle();
});
window.addEventListener('keydown',e=>{
 const frame=document.getElementById('mod-frame');
 if(e.key==='F1'&&!modal.open&&frame&&frame.src&&!document.getElementById('ws-view').hidden){
   const dest=new URL(frame.src);
   if(dest.hostname===location.hostname&&/^889[1-6]$/.test(dest.port)){
    e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)frame.contentWindow.postMessage('nk-guide-open',dest.origin);return;
   }
 }
 if(e.key==='F1'||(modal.open&&e.key==='Escape')){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)toggle()}
 else if(modal.open)e.stopImmediatePropagation();else if(e.key==='Escape')hide();
},true);
})();
"""
def render(page,key,details=()):
    version,pages=content()
    is_tv=key in ("m2","subscribe","remote")
    if key=="manual":
        summary='<section class="sheet" id="nk-latest"><h2>최신 사용 안내 · '+html.escape(version)+'</h2><p>아래 개인 편집본과 별도로 갱신됩니다.</p>'
        summary+="".join(section(k,pages) for k in GUIDES if k!="manual")+"</section>"
        page=page.replace('<main id="manual-body"',summary+'<main id="manual-body"',1)
    button='<button type="button" class="nk-assist" data-nkhelp>도우미 F1</button>'
    if key=="m2":
        page=page.replace('<button class="mini-btn"',button+'<button class="mini-btn"',1)
    elif is_tv:
        page=page.replace('</h1>','</h1>'+button,1)
    elif key=="manual":
        page=page.replace('<button type="button" id="btn-edit"',button+'<button type="button" id="btn-edit"',1)
    page=page.replace("""onclick="document.getElementById('help-modal').hidden=false" """.strip(),'data-nkhelp')
    cb='' if 'id="tip-enabled"' in page else '<label><input type="checkbox" id="tip-enabled" checked> 풍선 도움말 사용</label>'
    data=json.dumps(dict(fields=FIELDS,actions=ACTIONS,tips=pages.get(key,{}).get("tips",{})),ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    more='<details><summary>기능별 상세 안내</summary><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in details)+'</ul></details>' if details else ''
    if key=="hub":
        more='<section><h3>모듈 7 · 레트로 합팩</h3><p>게임 시작 또는 전체 실행을 누르세요. 첫 실행 때 Godot 다운로드를 요청할 수 있습니다.</p><p>게임 창에서 F1은 조작법, F2는 셈 호출, F3은 시범입니다. 셈을 켜고 이용하세요. 전체 중지 전에 저장하세요.</p></section>'+more
    extra=STYLE+'<dialog id="help-modal" aria-label="화면별 도우미"><button type="button">닫기</button><strong>도우미 · F1</strong>'+section(key,pages)+more+cb+'<p>Esc로 닫기 · '+html.escape(version)+'</p></dialog><div id="nk-tip" role="tooltip" hidden></div><div hidden id="nk-guide-data">'+html.escape(data)+'</div><script>'+JS+'</script>'
    before,sep,after=page.rpartition("</body>")
    return before+extra+sep+after if sep else page+extra

ACTIONS.update(dict(l.split("|",1) for l in """TXT 동기화|현재 모듈의 파이썬 소스로 TXT 사본을 갱신합니다.
전 모듈 .TXT 일괄 생성|현재 모듈의 TXT 사본을 만듭니다. 같은 이름의 파일은 교체됩니다.
데이터 백업·정리|로컬 DB와 설정을 백업하고 오래된 임시 파일을 정리합니다.
바탕화면 아이콘|Windows 바탕화면에 허브 바로가기를 만듭니다.
사용설명서|별도 탭에서 안내를 읽거나 편집·인쇄합니다.
허브 목록|실행 중인 모듈을 유지하고 목록으로 돌아갑니다.
허브 목록으로|현재 모듈을 종료하지 않고 허브로 돌아갑니다.
새로고침|현재 화면을 다시 불러옵니다. 입력 중인 내용은 먼저 저장하세요.
화면 편집 켜기|개인 설명서 본문을 수정합니다. 최신 안내는 별도로 유지됩니다.
편집 완료|편집을 마칩니다. 변경 사항은 편집 내용 저장을 눌러 보관하세요.
인쇄 / PDF 저장|인쇄 창에서 프린터 또는 PDF 저장을 선택합니다.
요약 엔진|로컬 요약과 선택형 외부 서비스 설정을 확인합니다.
번역 안내|외국어 검색 결과를 읽는 방법을 확인합니다.
감시 링크 일괄 갱신|감시 목록의 주소를 다시 방문해 최신 내용을 수집합니다.
늘봄 결과 보기|검색 결과와 수집한 문서를 함께 확인합니다.
선택 사이트 검색|선택한 검색 사이트의 결과를 요청합니다.
웹 문서 수집·색인|공개 문서의 본문을 가져와 로컬 검색에 등록합니다.
슬롯|A~E에 저장한 자료에서 찾습니다.
히스토리|최근 검색 기록을 조회합니다.
감시|감시 중인 문서를 조회합니다.
기본 사이트 검색|저장한 기본 사이트에서 검색합니다.
검색 결과 (12건 · P1~)|검색 결과를 12건씩 나눠 봅니다.
기본 사이트 저장|다음 검색에 사용할 사이트를 기억합니다.
선택한 기본 사이트 결과 늘봄에 뿌리기|선택한 사이트의 결과를 늘봄 안에 표시합니다.
늘봄 통합검색(탭 2) 실행|입력한 검색어로 통합검색을 실행합니다.
현재 목록 한글 번역|현재 결과 목록을 한국어로 번역합니다.
A·B 논리연산|두 슬롯을 고른 뒤 공통점이나 차이를 비교합니다.
종합 요약·설명|선택한 자료를 요약해 설명을 표시합니다.
연산 실행|선택한 문서와 논리 조건으로 비교를 시작합니다.
상세 결과 창|비교 결과의 상세 내용을 봅니다.
큰 창으로 보기|현재 결과를 넓은 창에서 읽습니다.
비우기|선택한 목록이나 입력 내용을 지웁니다.
실행|입력한 질문을 처리하고 답변을 표시합니다.
닫기|현재 열린 안내 또는 창을 닫습니다.
설정 저장|선택한 요약 방식과 모델을 저장합니다.
링크 열기|원문 사이트로 이동합니다. 주소를 먼저 확인하세요.
슬롯 담기|비교에 사용할 자료를 슬롯에 보관합니다.
본문 수집|해당 주소에서 본문을 읽어 색인합니다.
모듈 5 검사|보안 모듈에 주소 점검을 요청합니다.
수집|문서를 가져와 다시 검색할 수 있게 저장합니다.
리모컨 주소복사|현재 TV와 연결할 리모컨 주소를 복사합니다.
유튜브 뉴스|뉴스 채널 목록을 확인합니다.
유튜브 자연|자연 영상 채널을 확인합니다.
시험용 방송|TV 재생 화면이 정상인지 확인합니다.
시험용 방송 보기|시험 화면으로 재생 문제를 구분합니다.
한국방송 불러오기|국내 방송 추천 목록을 불러옵니다.
재생 / 다시 시도|현재 방송의 연결을 다시 시도합니다.
유튜브 공식 플레이어로 보기|유튜브 제공 플레이어에서 현재 채널을 엽니다.
다음 채널|다음 등록 채널로 이동합니다.
연결 점검|현재 방송 주소와 연결 상태를 확인합니다.
편성표|채널 목록을 열어 검색하거나 방송을 선택합니다.
비율|영상이 화면에 맞게 표시되는 방식을 바꿉니다.
자막|하단 뉴스 자막을 켜거나 끕니다.
전체|현재 화면을 전체 크기로 보거나 전체 목록을 표시합니다.
즐겨찾기|즐겨찾기에 등록한 채널을 봅니다.
LIVE|실시간 방송 채널만 표시합니다.
로컬|PC에 저장된 자료를 봅니다.
TV 전원 켜기|TV 시청 화면으로 돌아갑니다.
TV 연결하기|현재 TV에 표시된 PIN으로 연결합니다.
전원|TV 시청 화면을 켜거나 끕니다.
음소거|방송 소리를 끄거나 복구합니다.
즐겨|현재 채널의 즐겨찾기 상태를 바꿉니다.
뒤로|현재 선택을 취소하거나 이전 화면으로 돌아갑니다.
끔|예약 종료를 취소합니다.
전송|입력한 문구를 연결한 TV로 보냅니다.
만|즐겨찾기 채널만 표시합니다.
구독|채널 구독 관리 화면을 엽니다.
채널 구독 추가|입력한 주소를 내 채널 목록에 등록합니다.
M3U 플레이리스트 불러오기|재생목록 주소 또는 원문에서 채널을 추가합니다.
뉴스 티커 저장 및 즉시 반영|뉴스 출처와 속도를 저장한 후 표시합니다.
뉴스 지금 새로고침|설정된 출처에서 최신 자막을 불러옵니다.
연결 상태 점검|구독 채널의 연결 여부를 확인합니다.
실패 채널 재점검|지난 검사에서 연결되지 않은 채널만 확인합니다.
1클릭 불러오기|선택한 추천 팩을 구독 목록에 추가합니다.
수가·중증가산·날짜|급여비용을 계산하거나 법정서식 날짜를 비교합니다.
2026 평가지표 26종|예시 평가지표의 충족 여부를 기록합니다.
반기·분기·교육 일정|의무 일정과 완료 기록을 봅니다.
수급자·직원처우·대직|등록 목록과 대직 후보를 확인합니다.
연동 사슬 검증|사정부터 급여 시작까지 날짜 순서와 서류를 점검합니다.
표본 계산|직원 수와 직전 평가를 기준으로 표본 수를 확인합니다.
등록|입력한 수급자 정보를 현재 PC에 저장합니다.
직원 등록|입력한 직원 정보를 현재 PC에 저장합니다.
긴급 대직 매칭|가능한 대체 근무자를 찾습니다. 실제 일정을 대조하세요.
완료체크|이 일정의 완료 여부를 변경합니다.
구글 Lyria(선택)|외부 음악 서비스의 모델과 예산을 확인합니다.
한국 가요 작사·작곡|가사 및 음악 생성 화면을 엽니다.
오프라인 음악 플레이어|내 PC에 있는 음악을 선택해 재생합니다.
온라인 음악 플레이어|온라인 재생목록을 관리합니다.
차와 음악 (유튜브 · 라디오)|라디오 또는 유튜브 재생 화면을 엽니다.
장르 맞춤 작사|입력한 주제와 장르로 가사 초안을 만듭니다.
0원 무료 작곡|로컬 엔진으로 음악을 만듭니다.
WAV|생성한 오디오 파일을 저장합니다.
MIDI|생성한 곡의 연주 데이터를 저장합니다.
재생|선택한 곡을 재생합니다.
정지|현재 재생을 멈춥니다.
반복 OFF|현재 곡의 반복 재생을 켭니다.
내가 작곡한 곡 불러오기|이 PC에서 만든 곡 목록을 표시합니다.
목록 비우기|현재 재생목록을 지웁니다.
폴더 스캔·저장|지정한 경로에서 음악을 찾아 목록으로 저장합니다.
이전곡|이전 곡을 재생합니다.
다음곡|다음 곡을 재생합니다.
셔플 OFF|재생 순서를 무작위로 바꿉니다.
전체반복|전체 재생목록의 반복 방식을 바꿉니다.
플레이리스트 추가|입력한 곡을 온라인 재생목록에 추가합니다.
이전|직전 항목으로 이동합니다.
다음|다음 항목으로 이동합니다.
해제|설정한 타이머를 해제합니다.
라디오 켜기|선택한 라디오 방송을 재생합니다.
끄기|라디오 재생을 종료합니다.
추가|입력한 방송 주소를 등록합니다.
재생/검색|입력한 주소로 재생하거나 검색어로 찾습니다.
현재 장르 추천|선택한 장르에 맞는 검색어를 제안합니다.
유튜브 다시 열기|유튜브 재생 창을 다시 엽니다.
키/예산 저장|키와 하루 사용 한도를 저장합니다. 사용료를 확인하세요.
듣기|생성된 결과를 재생합니다.
모듈 무결성 점검|저장한 기준과 현재 프로그램 파일을 비교합니다.
검사|입력한 주소의 위험 신호를 점검합니다.""".splitlines()))
