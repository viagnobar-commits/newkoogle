"""Signed fee data only. No executable updates or client uploads."""
import datetime as dt
import hashlib
from html.parser import HTMLParser
import json
import re
import sqlite3
import threading
import urllib.request
from urllib.parse import quote, urlsplit
import neulbom_core as core
from neulbom_m5_security import verify_rate_signature

ROOT = core.BASE_DIR / ".nk_rates"
FEED = "https://raw.githubusercontent.com/viagnobar-commits/newkoogle/main/rates/catalog.json"
TITLE = "장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시"
LAW = "https://www.law.go.kr/" + quote("행정규칙") + "/" + quote(TITLE.replace(" ",""))
KST = dt.timezone(dt.timedelta(hours=9))
LOCK = threading.Lock()
GRADES = [f"{i}등급" for i in range(1,6)] + ["인지지원등급"]
BATH = ["방문목욕(차량내)", "방문목욕(가정내)", "방문목욕(차량미이용)"]
GROUPS = ["일반", "감경40%", "감경60%", "기초수급"]
def today():
    return dt.datetime.now(KST).date()

def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False).encode()

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def validate(data):
    require(data["schema"] == 1 and type(data["revision"]) is int and data["revision"] > 0, "버전 오류")
    rows = data["tables"]
    require(isinstance(rows,list) and 0 < len(rows) <= 500, "수가표 누락")
    seen = set()
    for row in rows:
        day = dt.date.fromisoformat(row["start"])
        require(day.isoformat()==row["start"] and day.year>=2026 and day not in seen, "시행일 오류")
        seen.add(day)
        u = urlsplit(row["source"])
        require(u.scheme=="https" and u.hostname in ("www.law.go.kr","law.go.kr","www.mohw.go.kr","www.nhis.or.kr","www.longtermcare.or.kr") and not u.username and len(u.path)>1,"공식 출처 확인 필요")
        require(row["reviewed"] is True and isinstance(row["notice"],str) and row["notice"].strip(), "검토·고시 번호 누락")
        for key,names,low,high in [
            ("limits",GRADES,1,100000000),("care",list(map(str,range(30,241,30))),1,10000000),
            ("bath",BATH,1,10000000),("copay_bp",GROUPS,0,10000),
            ("extra",["60","120","180","bath_worker"],0,1000000)]:
            vals=row[key]
            require(isinstance(vals,dict) and set(vals)==set(names) and all(type(v) is int and low<=v<=high for v in vals.values()),key+" 항목 또는 금액 오류")
        require(type(row["insurance_bp100"]) is int and 0<row["insurance_bp100"]<=1000000, "보험료율 오류")
        if "staff_pay" in row:
            pay=row["staff_pay"]
            require(isinstance(pay,dict) and set(pay)=={"1","3","5","7","senior","rural"} and all(type(v) is int and 0<=v<=10000000 for v in pay.values()),"수당 오류")
        require(isinstance(row.get("references",{}),dict),"참고자료 오류")
        for name,link in row.get("references",{}).items():
            ref=urlsplit(link)
            require(name in ("수당","평가지표","법정서식") and ref.scheme=="https" and ref.hostname in ("www.law.go.kr","law.go.kr","www.mohw.go.kr","www.nhis.or.kr","www.longtermcare.or.kr"),"자료 출처 오류")
    return data

def verify(env):
    pin=ROOT/"publisher.pub"
    key=env["key"]
    trusted=core.publisher_key("rates",pin)
    require(not trusted or trusted==key,"내장 발행 키 불일치")
    if pin.exists():
        require(pin.read_text().strip()==key,"발행 키 변경 차단")
    verify_rate_signature(key,canonical(env["data"]),env["signature"])
    return validate(env["data"])

def current():
    p=ROOT/"active.json"
    if not p.exists():
        require(not (ROOT/"publisher.pub").exists(),"수가 파일 누락")
        return None
    require((ROOT/"publisher.pub").is_file(),"발행 키 누락")
    return verify(json.loads(p.read_bytes()))

def select(year=None, service_date=None):
    now=today()
    if service_date:
        day=dt.date.fromisoformat(service_date)
        require(not year or str(day.year)==str(year),"연도와 제공일 불일치")
    else:
        y=int(year or now.year)
        day=now if y==now.year else dt.date(y,1,1)
    require(day<=now,"미래 제공일은 시행 전이라 계산할 수 없습니다.")
    data=current()
    rows=[r for r in (data or {}).get("tables",[]) if r["start"][:4]==str(day.year)]
    require(service_date or not year or len(rows)<2,"연중 변경이 있어 서비스 제공일이 필요합니다.")
    usable=[r for r in rows if r["start"]<=day.isoformat()]
    if usable:
        return day,max(usable,key=lambda r:r["start"])
    require(day.year==2026 and not rows, f"{day.year}년 해당 제공일의 검증 수가표가 없습니다. 계산을 중단합니다.")
    return day,None

def install(env):
    if env=={"status":"pending"}:
        require(not (ROOT/"publisher.pub").exists(),"배포 목록이 비었습니다")
        return "신규 서명 수가표 발행 대기"
    data=verify(env)
    prev=current()
    active=ROOT/"active.json"
    if prev:
        if data==prev:
            return "최신 서명본 유지"
        require(data["revision"]>prev["revision"],"이전 버전 또는 동일 번호 변경 차단")
        require(all(r in data["tables"] for r in prev["tables"]),"기존 시행 이력 변경 차단")
    old=active.read_bytes() if prev else None
    backup=core.backup_all_data("rates")
    require(backup["ok"] and all(p.name in backup["files"] for p in core.BASE_DIR.glob("*.sqlite3")), "DB 백업 실패")
    if old:
        core.atomic_write_bytes(ROOT/("backup-%d.json"%prev["revision"]),old)
    pin=ROOT/"publisher.pub"
    try:
        if not prev:
            core.atomic_write_bytes(pin,env["key"].encode())
        core.atomic_write_bytes(active,canonical(env))
        require(current()==data,"저장 후 검증 실패")
    except Exception:
        if old:
            core.atomic_write_bytes(active,old)
        else:
            active.unlink(missing_ok=True)
            pin.unlink(missing_ok=True)
        raise
    return "서명 확인 및 저장 완료 · 제공일별 시행"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def download(url):
    with urllib.request.build_opener(NoRedirect()).open(url,timeout=8) as resp:
        block=resp.read(2000001)
        require(len(block)<=2000000,"크기 초과")
        return block

class _LawParser(HTMLParser):
    """Extract only the current sequence and visible text; never execute page scripts."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.seq=[]
        self.parts=[]
        self.hidden=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","noscript","template"):
            self.hidden.append(tag)
            return
        if self.hidden:return
        a=dict(attrs)
        if tag=="input" and a.get("id")=="admRulSeq" and a.get("type")=="hidden":
            self.seq.append(a.get("value",""))
    def handle_endtag(self,tag):
        if self.hidden and tag==self.hidden[-1]:self.hidden.pop()
    def handle_data(self,data):
        if not self.hidden:
            self.parts.append(data)
    def visible(self):
        return " ".join(" ".join(self.parts).split())

def _law_page(raw):
    require(isinstance(raw,bytes) and 0<len(raw)<=2_000_000,"고시 문서 크기 오류")
    p=_LawParser()
    p.feed(raw.decode("utf-8-sig"));p.close()
    plain=p.visible()
    pattern=r"보건복지부고시\s*제\s*(\d{4})\s*-\s*(\d+)호"
    markers=set("보건복지부고시 제"+a+"-"+b+"호" for a,b in re.findall(pattern,plain))
    # Exact name and a unique notice marker must both be visible.
    require(TITLE.replace(" ","") in plain.replace(" ","") and len(markers)==1,"고시 식별 불가")
    return p,plain,markers.pop()

def law_document(fetch=None):
    """Resolve the latest named rule to its current text using a numeric, same-host URL only.
    Returns public text bytes and evidence metadata, not an approved rate table.
    """
    fetch=download if fetch is None else fetch
    p,_,notice=_law_page(fetch(LAW))
    seqs=set(p.seq)
    require(len(seqs)==1,"고시 번호 식별 불가")
    seq=next(iter(seqs))
    require(re.fullmatch(r"[0-9]{10,16}",seq) is not None,"고시 번호 오류")
    body_url="https://www.law.go.kr/LSW/admRulInfoR.do?admRulSeq="+seq
    raw=fetch(body_url)
    _,plain,body_notice=_law_page(raw)
    require(body_notice==notice and len(plain)>=1000 and re.search(r"제\s*1\s*조",plain) is not None,"고시 본문 불일치")
    return {"raw":raw,"url":body_url,"notice":notice,"sequence":seq}


def coverage(service_date=None):
    try:
        date,row=select(service_date=service_date)
        if row is None:
            return dict(verified=False, message="2026년 내장 예시 · 실제 청구에 사용할 수 없습니다.")
        return dict(verified=True,message=f"{date.year}년 검증 수가표 적용 · {row['notice']} · 시행 {row['start']}",source=row["source"])
    except ImportError:
        msg="서명 검증에 필요한 cryptography가 없습니다. 계산 중단"
    except ValueError as err:
        msg=str(err)
    except Exception:
        msg="수가표 검증 실패 · 계산 중단"
    return dict(verified=False,message=msg)

def status():
    st=core.read_json_safe(ROOT/"status.json",{})
    st["coverage"]=coverage()
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        st["verifier"]="서명 검증 라이브러리 사용 가능"
    except (ImportError,OSError):
        st["verifier"]="cryptography 미설치 또는 로드 실패 · 신규 서명 수가표 적용 불가"
    try:
        data=current() or {}
        st.update(revision=data.get("revision",0),tables=[{k:r.get(k) for k in ("start","notice","source","references")} for r in data.get("tables",[])])
    except Exception:
        st["message"]="서명본 손상 또는 검증 환경 오류 · 계산 중단"
    return st

def refresh(force=False):
    if not LOCK.acquire(False):
        return status()
    try:
        p=ROOT/"status.json"
        st=core.read_json_safe(p,{})
        d=today().isoformat()
        if force or st.get("checked")!=d:
            try:
                incoming=json.loads(download(FEED))
                if incoming!={"status":"pending"} and not (ROOT/"publisher.pub").exists():
                    # Bootstrap via the separate maintainer-published public key.
                    trusted=core.publisher_key("rates",ROOT/"publisher.pub") or download(FEED.rsplit("/",1)[0]+"/publisher.pub").decode("ascii").strip()
                    require(incoming["key"]==trusted,"등록 발행 키 불일치")
                st["message"]=install(incoming)
                st["lookup"]=d
                if incoming=={"status":"pending"}:
                    st.pop("success",None)
                else:
                    st["success"]=d
            except Exception as e:
                st["message"]="업데이트 실패 · 기존 자료 유지 · "+("cryptography 설치 필요" if isinstance(e, ImportError) else type(e).__name__)
            st["checked"]=d
            core.atomic_write_json(p,st)
        if force or (st.get("law_checked")!=d and
                    (not st.get("law_ok") or not st.get("law_source") or st.get("weekly","") <= (today()-dt.timedelta(days=7)).isoformat())):
            st["law_checked"]=d
            try:
                doc=law_document()
                st["law"]=doc["notice"]
                st["law_source"]=doc["url"]
                if st.get("previous")!=doc["notice"]:
                    st["notice"]="공식 고시 확인 필요 · "+doc["notice"]
                st["previous"]=doc["notice"]
                st["law_ok"]=True
                st["weekly"]=d  # Success only. Failed retrieval is retried on the next day.
            except Exception:
                st["law_ok"]=False
                st["law"]="공식 고시 조회 실패 · 직접 확인 필요"
        if st.get("monthly","")!=d[:7]:
            try:
                current()
                for db in core.BASE_DIR.glob("*.sqlite3"):
                    con=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=3)
                    try:
                        require(con.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"DB 손상")
                    finally:
                        con.close()
                from neulbom_m5_security import verify_modules_integrity
                res=verify_modules_integrity()
                st["audit"]="파일 변경·누락 점검 필요" if res["mismatches"] else "DB·수가 검사 완료 / "+res["status"]
            except Exception:
                st["audit"]="무결성 재점검 필요"
            st["monthly"]=d[:7]
        core.atomic_write_json(p,st)
        return status()
    finally:
        LOCK.release()

def scheduler():
    import time
    while True:
        try:
            refresh()
        except Exception as e:
            print("Rate check:",type(e).__name__)
        time.sleep(1800)
