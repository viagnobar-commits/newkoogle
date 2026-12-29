"""Shared, data-only, signed update channel for NEW KOOGLE."""
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import new_koogle_core as core
from new_koogle_rates import LAW, today, canonical, require, download

ROOT = core.BASE_DIR / ".nk_updates"
FEED = "https://raw.githubusercontent.com/viagnobar-commits/newkoogle/main/updates/catalog.json"
SOURCES = {
    "hub":("중앙 허브 · Python","https://www.python.org/downloads/"),
    "m1":("1 검색 · Google Search","https://developers.google.com/search/updates"),
    "m2":("2 TV · Streamlink","https://pypi.org/pypi/streamlink/json"),
    "ffmpeg":("2 TV · FFmpeg","https://ffmpeg.org/download.html"),
    "m3":("3 요양 · 장기요양 고시",LAW),
    "m4":("4 음악 · Gemini API","https://aistudio.google.com/docs/changelog"),
    "m5":("5 보안 · Python 보안 공지","https://api.github.com/repos/psf/advisory-database/commits?per_page=1"),
    "m6":("6 업데이트 · GitHub Releases","https://docs.github.com/en/rest/releases/releases"),
    "release":("뉴 쿠글 배포 목록","https://api.github.com/repos/viagnobar-commits/newkoogle/releases"),
}
DEFAULTS={"hub":3,"m1":5,"m2":[],"m4":[],"m5":[],"m6":7}
LOCK=threading.Lock()
CLIENT_VERSION="40.1"
RELEASE_API="https://api.github.com/repos/viagnobar-commits/newkoogle/releases/latest"

def windows_release():
    release=json.loads(download(RELEASE_API))
    tag=release["tag_name"]
    require(re.fullmatch(r"v[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{1,3})?",tag)
            and release["draft"] is False and release["prerelease"] is False,"배포 상태 오류")
    names={a["name"] for a in release["assets"] if a["state"]=="uploaded" and a["size"]>0}
    require({"NEW_KOOGLE_Windows_"+tag+".zip","SHA256SUMS.txt"}<=names,"배포 파일 미완성")
    def parts(v):
        return tuple(int(i) for i in (v.split(".")+["0"])[:3])
    return ("새 Windows 버전 "+tag+" · 정식 버전 다운로드에서 확인" if parts(tag[1:])>parts(CLIENT_VERSION)
            else "현재 v"+CLIENT_VERSION+" · 공개 버전 "+tag)


def validate(data):
    require(set(data)-{"release"}=={"schema","revision","settings","reviewed","note"} and data["schema"]=="newkoogle/data-1" and data["reviewed"] is True,"검토된 설정만 허용")
    require(type(data["revision"]) is int and data["revision"]>0,"버전 오류")
    require(isinstance(data["note"],str) and 0<len(data["note"])<=300,"변경 설명 필요")
    if "release" in data:
        rel=data["release"]
        require(set(rel)=={"version","commit","sha256"} and re.fullmatch(r"[0-9]{1,3}(?:[.][0-9]{1,3}){1,2}",rel["version"]) and re.fullmatch("[0-9a-f]{40}",rel["commit"]) and re.fullmatch("[0-9a-f]{64}",rel["sha256"]),"배포 정보 오류")
    cfg=data["settings"]
    require(isinstance(cfg,dict) and set(cfg)==set(DEFAULTS),"설정 항목 오류")
    for k,lo,hi in (("hub",2,15),("m1",2,10),("m6",1,7)):
        require(type(cfg[k]) is int and lo<=cfg[k]<=hi,"범위 오류 "+k)
    for k,n in (("m2",100),("m4",100),("m5",5000)):
        require(isinstance(cfg[k],list) and len(cfg[k])<=n,"목록 오류")
    for item in cfg["m2"]:
        require(set(item)=={"name","url"} and re.fullmatch(r"[가-힣A-Za-z0-9 ._()-]{1,60}",item["name"]) and re.fullmatch(r"https://www\.youtube\.com/@[A-Za-z0-9_.-]{1,64}/live",item["url"]),"채널 주소 오류")
    for v in cfg["m4"]:
        require(re.fullmatch(r"lyria-[a-zA-Z0-9.-]{1,64}",v),"모델 오류")
    for v in cfg["m5"]:
        require(len(v)<=253 and re.fullmatch(r"(?:[a-z0-9-]{1,63}\.)+[a-z]{2,63}",v),"도메인 오류")
    return data

def verified(env):
    from new_koogle_m5_security import verify_rate_signature
    key=core.publisher_key("settings",ROOT/"publisher.pub")
    if not key: raise FileNotFoundError("발행 키 미등록")
    verify_rate_signature(key,canonical(env["data"]),env["signature"])
    return validate(env["data"])

def active():
    f=ROOT/"active.json"
    return verified(json.loads(f.read_bytes())) if f.exists() else None

def setting(module):
    try:
        data=active()
        if data:
            return data["settings"][module]
    except Exception:
        # Never enable paid generation when the local restriction list is corrupt.
        if module=="m4":
            return ["*"]
    return DEFAULTS[module]

def apply(env):
    if env=={"status":"pending"}:
        require(not (ROOT/"active.json").exists(),"발행 자료 누락")
        return "서명 설정 발행 대기 · 기본 설정 유지"
    data=verified(env)
    old=active()
    if old==data:
        return "최신 설정 유지"
    require(not old or data["revision"]>old["revision"],"구버전 또는 재사용 버전 거부")
    path=ROOT/"active.json"
    prior=path.read_bytes() if old else None
    if prior:
        core.atomic_write_bytes(ROOT/("backup-%d.json"%old["revision"]),prior)
    else:
        core.atomic_write_json(ROOT/"defaults.json",DEFAULTS)
    try:
        core.atomic_write_bytes(path,canonical(env))
        require(active()==data,"저장 검증 실패")
    except Exception:
        if prior:
            core.atomic_write_bytes(path,prior)
        else:
            path.unlink(missing_ok=True)
        raise
    return "서명 검증·적용 완료"

def stage_release():
    data=active() or {}
    rel=data.get("release")
    if not rel:
        return "새 프로그램 발행 대기"
    name="NEW_KOOGLE_v"+rel["version"]+"_All_Source.py"
    path=ROOT/"staged"/(name+".txt")
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=rel["sha256"]:
        url=FEED.split("/main/")[0]+"/"+rel["commit"]+"/"+name
        b=download(url)
        require(hashlib.sha256(b).hexdigest()==rel["sha256"],"배포본 불일치")
        compile(b,name,"exec")
        core.atomic_write_bytes(path,b)
    return "검증된 통합본 준비 · "+path.name+" · 로컬 승인 필요"

def inspect_source(key,old):
    label,url=SOURCES[key]
    item=dict(old,label=label,url=url,checked=today().isoformat())
    try:
        raw=download(url)
        if key=="m2":
            token=json.loads(raw)["info"]["version"]
        elif key=="m5":
            token=json.loads(raw)[0]["sha"]
            require(re.fullmatch("[0-9a-f]{40}",token),"공지 데이터 오류")
        elif key=="release":
            releases=json.loads(raw)
            require(isinstance(releases,list),"배포 목록 오류")
            token=next((r["tag_name"] for r in releases if not r.get("draft")),"등록된 릴리스 없음")
        else:
            html=raw.decode("utf-8")
            require(len(html)>500 and ("<html" in html.lower() or (key=="m4" and "gemini" in html.lower() and "#" in html)),"문서 인식 오류")
            html=re.sub(r"(?is)<(script|style)\b.*?</\1>"," ",html)
            plain=" ".join(re.sub("<[^>]*>"," ",html).split())
            require(len(plain)>120,"본문 없음")
            if key=="m3":
                token=re.search(r"보건복지부고시\s*제\s*\d{4}\s*-\s*\d+호",plain).group()
            else:
                token=hashlib.sha256(plain.encode()).hexdigest()
        prev=old.get("token")
        changed=bool(prev and prev!=token)
        item.update(token=token,success=item["checked"],result="변경 감지" if changed else ("변동 없음" if prev else "최초 확인"))
        if changed:
            item["changed"]=item["checked"]
    except Exception as exc:
        item["result"]="연결·본문 확인 실패 ("+type(exc).__name__+")"
    return item

def status():
    st=core.read_json_safe(ROOT/"state.json",{})
    try:
        d=active() or {}
        st.update(revision=d.get("revision",0),note=d.get("note",""))
    except Exception:
        st["message"]="현재 설정 서명 확인 실패 · 검토 필요"
    st["busy"]=LOCK.locked()
    return st

def refresh(force=False):
    if not LOCK.acquire(False):
        return
    try:
        path=ROOT/"state.json"
        state=core.read_json_safe(path,{})
        day=today()
        stamp=day.isoformat()
        if force or state.get("day")!=stamp:
            try:
                env=json.loads(download(FEED))
                state["message"]=apply(env)
                state["success"]=stamp
                try:
                    state["stage"]=stage_release()
                except Exception as exc:
                    state["stage"]="통합본 준비 실패 · "+type(exc).__name__
            except FileNotFoundError:
                state["message"]="발행 공개 키 등록 필요 · 기존 설정 유지"
            except Exception as exc:
                state["message"]="갱신 실패 · 기존 설정 유지 ("+type(exc).__name__+")"
            import new_koogle_help as guide
            state["help"]=guide.check()
            try:
                state["windows"]=windows_release()
            except Exception:
                state["windows"]="정식 버전 확인 불가 · 기존 설치 유지"
            state["day"]=stamp
            state["history"]=([stamp+" "+state["message"]+" · "+state["help"]]+state.get("history",[]))[:30]
            core.atomic_write_json(path,state)
        old=state.get("sources",{})
        due=[]
        interval=setting("m6")
        for k in SOURCES:
            last=old.get(k,{})
            wait_days=1 if k=="release" or "실패" in last.get("result","") else interval
            if force or day.toordinal()-int(last.get("ordinal",0))>=wait_days:
                due.append(k)
        if due:
            with ThreadPoolExecutor(max_workers=3) as ex:
                tasks={k:ex.submit(inspect_source,k,old.get(k,{})) for k in due}
                for k,f in tasks.items():
                    row=f.result()
                    row["ordinal"]=day.toordinal()
                    old[k]=row
                    state["sources"]=old
                    core.atomic_write_json(path,state)
    finally:
        LOCK.release()

def scheduler():
    while True:
        try:
            refresh()
        except Exception as exc:
            print("Catalog check:",type(exc).__name__)
        time.sleep(1800)
