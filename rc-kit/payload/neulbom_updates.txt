"""Shared, data-only, signed update channel for NEULBOM."""
import datetime
import hashlib
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, urlencode, parse_qs
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import neulbom_core as core
from neulbom_rates import LAW, today, canonical, require, download, law_document

ROOT = core.BASE_DIR / ".nk_updates"
FEED = "https://raw.githubusercontent.com/viagnobar-commits/newkoogle/main/updates/catalog.json"
SOURCES = {
    "hub":("중앙 허브 · Python","https://www.python.org/downloads/"),
    "m1":("1 검색 · Google Search","https://developers.google.com/search/updates"),
    "m2":("2 TV · Streamlink","https://pypi.org/pypi/streamlink/json"),
    "ffmpeg":("2 TV · FFmpeg","https://ffmpeg.org/download.html"),
    "m3":("3 요양 · 장기요양 고시",LAW),
    "m3_news":("3 요양 · 보건복지부 발표","https://www.mohw.go.kr/board.es?mid=a10503000000&bid=0027"),
    "m4":("4 음악 · Gemini API","https://aistudio.google.com/docs/changelog"),
    "m5":("5 보안 · Python 보안 공지","https://api.github.com/repos/psf/advisory-database/commits?per_page=1"),
    "m6":("6 업데이트 · GitHub Releases","https://docs.github.com/en/rest/releases/releases"),
    "release":("늘봄 배포 목록","https://api.github.com/repos/viagnobar-commits/newkoogle/releases"),
    "m7":("7 게임 · Godot 공식 릴리스","https://api.github.com/repos/godotengine/godot/releases/latest"),
}
SEARCH_RSS="https://developers.google.com/search/updates/search_docs_updates.rss"
NEWS_TERMS=("장기요양","요양보호사")
DEFAULTS={"hub":3,"m1":5,"m2":[],"m4":[],"m5":[],"m6":7}
LOCK=threading.Lock()
CLIENT_VERSION="40.4"
RELEASE_API="https://api.github.com/repos/viagnobar-commits/newkoogle/releases/latest"

def windows_release():
    release=json.loads(download(RELEASE_API))
    tag=release["tag_name"]
    match=re.fullmatch(r"(?:neulbom-)?v([0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{1,3})?)",tag)
    require(match is not None and release["draft"] is False and release["prerelease"] is False,"배포 상태 오류")
    version=match.group(1)
    names={a["name"] for a in release["assets"] if a["state"]=="uploaded" and type(a["size"]) is int and a["size"]>0}
    # Both names are official package conventions; they remain metadata only.
    packages={"NEULBOM_Windows_v"+version+".zip","Neulbom_"+version+"_Win64.zip"}
    require(bool(packages & names) and "SHA256SUMS.txt" in names,"배포 파일 미완성")
    def parts(v):
        values=tuple(int(i) for i in v.split("."))
        return values+(0,)*(3-len(values))
    return ("새 Windows 버전 "+tag+" · 정식 버전 다운로드에서 확인" if parts(version)>parts(CLIENT_VERSION)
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
    from neulbom_m5_security import verify_rate_signature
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
    def version_tuple(v):
        parts=tuple(map(int,v.split(".")))
        return parts+(0,)*(3-len(parts))
    if version_tuple(rel["version"])<=version_tuple(CLIENT_VERSION):
        return "설치 기준과 같거나 이전 버전 · 준비하지 않음"
    name="NEULBOM_v"+rel["version"]+"_All_Source.py"
    path=ROOT/"staged"/(name+".txt")
    require(not path.is_symlink() and not path.parent.is_symlink(),"후보 경로 오류")
    if path.is_file() and path.stat().st_size<=2_000_000:
        b=path.read_bytes()
        if hashlib.sha256(b).hexdigest()==rel["sha256"]:
            compile(b,name,"exec")
            return "서명·해시·문법 확인 후보 · "+path.name+" · 실행/적용 안 함"
    url=FEED.split("/main/")[0]+"/"+rel["commit"]+"/"+name
    b=download(url)
    require(len(b)<=2_000_000 and hashlib.sha256(b).hexdigest()==rel["sha256"],"배포본 불일치")
    compile(b,name,"exec")
    core.atomic_write_bytes(path,b)
    return "서명·해시·문법 확인 후보 · "+path.name+" · 실행/적용 안 함"

# The monitored source URLs are fixed, not supplied by a webpage, prompt, or user data.
# Public documents are untrusted evidence: no execution, imports, shell commands or
# network calls from document contents. New links are metadata only.
REVIEW_VERSION="40.5-review.4"
MAX_DOCS=32
MAX_QUEUE=80
MAX_STATE_BYTES=16_000_000
REVIEW_NOTICE=("공개 자료의 관찰·변경 후보입니다. 게시일 미확인은 조회일과 구별합니다. "
               "원문 확인·개발자 검토·별도 기능/회귀 시험 전에는 소스·수가·업무 데이터가 변경되지 않습니다.")
REVIEW_RULES={
 "hub":(("neulbom_hub.py","neulbom_launcher.py","neulbom_core.py"),
        "Python 지원 버전과 시작·종료·Windows/Linux 호환성을 원문과 대조하고 변경안을 검토.",
        ("지원 Python 버전에서 실행","전체 시작·종료 및 포트 충돌","기존 허브 폼 회귀")),
 "m1":(("neulbom_m1_portal.py",),
        "검색 규격, 최신성 정렬, 원문 수집 및 연결 실패 처리 변경을 비교 검토.",
        ("한글 AND/OR/NOT","신규·과거 문서 구분","시간 제한·안전 URL 검사")),
 "m2":(("neulbom_m2_tv.py",),
        "Streamlink 변경으로 방송 연결·복구 동작에 영향이 있는지 검토.",
        ("공식 방송 재생","서버 연결 실패","Windows/Linux 호환")),
 "ffmpeg":(("neulbom_m2_tv.py",),
        "FFmpeg 버전 및 미디어 디코딩 호환 변경을 검토.",
        ("영상·음성 디코딩","재연결","미설치 오류 처리")),
 "m3":(("neulbom_m3_care.py","neulbom_rates.py"),
        "고시번호·시행일·확정 수가표 대조. 공식 원문과 서명 표 검증 전 계산값 고정.",
        ("제공일별 경계·수가 검증","기존 DB·양식 보존","검증 실패 시 계산 차단")),
 "m3_news":(("neulbom_m3_care.py","neulbom_rates.py"),
        "요양 관련 발표의 실제 고시·시행일·평가/서식을 확인. 발표만으로 수가를 변경하지 않음.",
        ("공식 고시 대조","수가·평가지표 분리","개인정보 비전송")),
 "m4":(("neulbom_m4_music.py",),
        "Gemini 모델·인증·지원 종료 변경을 검토. 유료 호출은 기존 승인 원칙 유지.",
        ("모델 지원·인증 오류","기존 사용자 설정","유료 호출 승인")),
 "m5":(("neulbom_m5_security.py","neulbom_core.py"),
        "Python 보안 공지의 적용 버전과 위험도를 확인하고 필요한 보완만 검토.",
        ("실패 시 기본 차단","파일 무결성","보안 회귀")),
 "m6":(("neulbom_updates.py","neulbom_m6_updater.py"),
        "GitHub 릴리스 규격과 서명·업데이트 검증 경로를 비교 검토.",
        ("서명/해시/버전 검증","후보 격리","실패 복구")),
 "release":(("neulbom_updates.py","neulbom_m6_updater.py"),
        "정식 릴리스와 서명된 카탈로그 대조. 검증된 묶음만 별도 준비.",
        ("릴리스 상태와 해시","PY/TXT 동기화","원본 미변경")),
 "m7":(("neulbom_m7_games.py",),
        "Godot 공식 릴리스 호환성을 검토. 게임·저장 기록·엔진 파일은 자동 교체하지 않음.",
        ("게임 시작·종료","저장기록 보존","Windows/Linux 엔진 호환")),
}

def _clean(value,limit=120):
    if not isinstance(value,str):
        return ""
    # Exclude controls/bidi and normalize whitespace; never interpret as markup or a command.
    value="".join(ch if unicodedata.category(ch)[0]!="C" else " " for ch in value)
    return " ".join(value.split())[:limit]

def _published(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T[^\s]{1,40})?",value):
        return None
    try:
        day=datetime.date.fromisoformat(value[:10])
        if day.year<1990 or day>today():
            return None
        if "T" in value:
            datetime.datetime.fromisoformat(value.replace("Z","+00:00"))
        return day.isoformat()
    except ValueError:
        return None

def _source_link(base,href):
    if not isinstance(href,str) or len(href)>512 or any(ord(c)<32 for c in href):
        return None
    try:
        b=urlsplit(base)
        u=urlsplit(urljoin(base,href))
        hosts={b.hostname}
        if b.hostname=="api.github.com":hosts.add("github.com")
        if u.scheme!="https" or u.hostname not in hosts or u.username or u.password or u.port not in (None,443):
            return None
        if not u.path or u.path=="/" or u.path.lower().endswith((".zip",".exe",".msi",".sh",".bat",".cmd",".py",".dll")):
            return None
        link=urlunsplit(("https",u.netloc,u.path,u.query,""))
        return link if len(link)<=512 else None
    except ValueError:
        return None

class _DocumentParser(HTMLParser):
    def __init__(self,base):
        super().__init__(convert_charrefs=True)
        self.base=base
        self.hide=[]
        self.docs=[]
        self.text=[]
        self.link=None
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","nav","footer","header","noscript","svg","template"):
            self.hide.append(tag)
            return
        if self.hide:return
        attrs=dict(attrs)
        if tag=="a":
            self.link=(_source_link(self.base,attrs.get("href")),[],None)
        elif tag=="time" and self.link:
            if attrs.get("itemprop")=="datePublished" or "pubdate" in attrs:
                self.link=(self.link[0],self.link[1],_published(attrs.get("datetime")))
    def handle_endtag(self,tag):
        if self.hide:
            if tag==self.hide[-1]:self.hide.pop()
            return
        if tag=="a" and self.link:
            url,parts,day=self.link
            title=_clean(" ".join(parts))
            if url and len(title)>=4 and len(self.docs)<256:
                self.docs.append({"title":title,"url":url,"published":day})
            self.link=None
    def handle_data(self,data):
        if self.hide:return
        part=_clean(data,4000)
        if part:
            self.text.append(part)
            if self.link:self.link[1].append(part)

def _doc_key(d):
    return d.get("identity") or d["url"]

def _docs_unique(docs):
    found={}
    for d in docs:
        key=_doc_key(d)
        if key not in found or ((d.get("published") or d.get("registered")) and not (found[key].get("published") or found[key].get("registered"))):
            found[key]=d
    # Explicit dates only. Ministry registration is labeled separately from publication.
    return sorted(found.values(),key=lambda d:(d.get("published") or d.get("registered") or ""),reverse=True)[:MAX_DOCS]

def _rss_snapshot(raw):
    require(isinstance(raw,bytes) and 0<len(raw)<=2_000_000,"RSS 크기 오류")
    text=raw.decode("utf-8-sig")
    require("<!DOCTYPE" not in text.upper() and "<!ENTITY" not in text.upper(),"RSS 외부 개체 금지")
    root=ET.fromstring(text)
    require(root.tag=="rss" and root.findtext("./channel/title")=="Google Search Central Documentation Updates","RSS 원본 확인 실패")
    docs=[];finger=[]
    for row in root.findall("./channel/item")[:256]:
        guid=row.findtext("guid") or ""
        title=_clean(row.findtext("title"))
        href=row.findtext("link") or ""
        link=_source_link(SOURCES["m1"][1],href)
        require(bool(guid and len(guid)<=512 and title and link),"RSS 항목 식별 오류")
        fragment=urlsplit(href).fragment
        if re.fullmatch(r"[a-z0-9_-]{1,80}",fragment):link+="#"+fragment
        try:
            date=parsedate_to_datetime(row.findtext("pubDate") or "").date().isoformat()
            day=_published(date)
        except (ValueError,TypeError,OverflowError):day=None
        identity="rss:"+hashlib.sha256(guid.encode()).hexdigest()
        doc=dict(title=title,url=link,published=day,identity=identity)
        docs.append(doc)
        desc=row.findtext("description") or ""
        finger.append((identity,title,link,day,hashlib.sha256(desc.encode()).hexdigest()))
    require(bool(docs),"RSS 항목 없음")
    digest=_fingerprint(sorted(finger))
    return dict(token=digest,digest=digest,legacy_digest=digest,fingerprint_schema=2,
                documents=_docs_unique(docs),method="rss",retrieved_bytes=len(raw),
                scope_notice="Google 공식 RSS 최신 항목 · 게시일 명시 자료 우선")

class _MinistryParser(_DocumentParser):
    """Only explicit registration-date cells on the official press release table."""
    def __init__(self,url):
        super().__init__(url)
        self.row=None;self.date_parts=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr":self.row=len(self.docs)
        if self.row is not None and tag=="td" and dict(attrs).get("data-label")=="등록일":self.date_parts=[]
        super().handle_starttag(tag,attrs)
    def handle_data(self,data):
        super().handle_data(data)
        if self.date_parts is not None:self.date_parts.append(data)
    def handle_endtag(self,tag):
        super().handle_endtag(tag)
        if tag=="td" and self.date_parts is not None:
            day=_published(_clean(" ".join(self.date_parts)))
            for doc in self.docs[self.row:]:
                if "list_no=" in urlsplit(doc["url"]).query and day:doc["registered"]=day
            self.date_parts=None
        if tag=="tr":self.row=None;self.date_parts=None

def _ministry_snapshot(fetch):
    docs=[];total=0
    base=SOURCES["m3_news"][1]
    for term in NEWS_TERMS:
        url=base+"&"+urlencode({"keyField":"TITLE","keyWord":term})
        raw=fetch(url);total+=len(raw)
        require(isinstance(raw,bytes) and 0<len(raw)<=2_000_000,"보도자료 크기 오류")
        parser=_MinistryParser(url)
        parser.feed(raw.decode("utf-8"));parser.close()
        found=[]
        for d in parser.docs:
            q=parse_qs(urlsplit(d["url"]).query)
            ids=q.get("list_no",[])
            if len(ids)!=1 or not re.fullmatch(r"[0-9]{1,12}",ids[0]) or term not in d["title"]:continue
            d=dict(d,url=base+"&act=view&list_no="+ids[0])
            d["title"]=re.sub(r"^새글\s+","",d["title"])
            found.append(d)
        # A zero result (or ignored search form) is not proven absence.
        require(bool(found),"보도자료 검색 결과 확인 필요: "+term)
        docs.extend(found)
    documents=_docs_unique(docs)
    digest=_fingerprint(sorted(documents,key=_doc_key))
    return dict(token=digest,digest=digest,legacy_digest=digest,fingerprint_schema=2,
                documents=documents,method="title_search",retrieved_bytes=total,
                scope_notice="보건복지부 제목 검색 2종 · 각 첫 페이지 후보; 등록일은 게시일과 구별합니다.")

def _fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def _source_snapshot(key,raw,url):
    require(isinstance(raw,bytes) and 0<len(raw)<=2_000_000,"공개 자료 크기 오류")
    docs=[]
    if key=="m2":
        data=json.loads(raw)
        token=_clean(data["info"]["version"],80)
        require(bool(re.fullmatch(r"[A-Za-z0-9.+-]{1,80}",token)),"버전 오류")
        releases=data.get("releases",{}).get(token,[])
        day=max((_published(d.get("upload_time_iso_8601")) or "" for d in releases if isinstance(d,dict)),default="") or None
        docs=[dict(title="Streamlink "+token,url=url,published=day)]
        digest=_fingerprint((token,day))
    elif key=="m5":
        data=json.loads(raw)[0]
        token=data["sha"]
        require(re.fullmatch(r"[0-9a-f]{40}",token),"공지 데이터 오류")
        docurl=_source_link(url,data.get("html_url")) or url
        # Commit date is not necessarily advisory publication date.
        docs=[dict(title="Python 보안 공지 저장소 갱신 "+token[:12],url=docurl,published=None)]
        digest=_fingerprint(token)
    elif key in ("release","m7"):
        data=json.loads(raw)
        rows=data if key=="release" else [data]
        require(isinstance(rows,list),"배포 목록 오류")
        observed=[]
        for r in rows[:50]:
            if not isinstance(r,dict) or r.get("draft") is not False or r.get("prerelease") is not False:
                continue
            tag=_clean(r.get("tag_name"),80)
            require(bool(re.fullmatch(r"[A-Za-z0-9._+-]{1,80}",tag)),"배포 태그 오류")
            published=_published(r.get("published_at"))
            link=_source_link(url,r.get("html_url")) or url
            observed.append((tag,published or "",link))
            docs.append(dict(title=_clean(r.get("name") or tag),url=link,published=published))
        require(bool(observed),"공개 정식 릴리스 없음")
        observed.sort(key=lambda r:(r[1],r[0]),reverse=True)
        token=observed[0][0]
        digest=_fingerprint(observed)
    else:
        html=raw.decode("utf-8")
        require(len(html)>500,"문서 인식 오류")
        if "<html" in html.lower():
            parser=_DocumentParser(url)
            parser.feed(html);parser.close()
            plain=" ".join(parser.text)
            docs=parser.docs
        elif key=="m4" and "gemini" in html.lower() and re.search(r"(?m)^#{1,3} +",html):
            # Official changelog can be returned as Markdown. Read as text only.
            plain=" ".join(html.split())
            for match in re.finditer(r"\[([^\]\n]{4,120})\]\(([^)\s]{1,512})\)",html):
                link=_source_link(url,match[2])
                if link:docs.append(dict(title=_clean(match[1]),url=link,published=None))
                if len(docs)>=256:break
        else:
            raise ValueError("문서 인식 오류")
        require(len(plain)>120,"본문 없음")
        # Store only a fingerprint and bounded link metadata, not copied full text.
        digest=hashlib.sha256(plain.encode()).hexdigest()
        if key=="m3":
            match=re.search(r"보건복지부고시\s*제\s*\d{4}\s*-\s*\d+호",plain)
            require(match is not None,"고시 식별 불가")
            token=match.group()
        elif key=="m3_news":
            docs=[d for d in docs if "list_no=" in urlsplit(d["url"]).query and any(term in d["title"] for term in ("장기요양","재가요양","요양급여","요양보호사","노인장기요양"))]
            # Unrelated general notices do not trigger a care review.
            digest=_fingerprint(_docs_unique(docs))
            token=digest
        else:
            token=digest
    documents=_docs_unique(docs)
    # Preserve review.1's content fingerprint for migration; a changed link with
    # identical visible text must also trigger a review. No downloaded code runs.
    legacy_digest=digest
    if key not in ("m2","m5","release","m7","m3_news"):
        digest=_fingerprint((legacy_digest,sorted(documents,key=lambda d:d["url"])))
    return {"token":token,"digest":digest,"legacy_digest":legacy_digest,
            "fingerprint_schema":2,"documents":documents,"method":"legacy_document","retrieved_bytes":len(raw)}

def _source_check(files,base=None):
    base=core.BASE_DIR if base is None else Path(base)
    results=[]
    for name in files:
        path=base/name;mirror=path.with_suffix(".txt")
        row={"file":name,"syntax":"미확인","mirror":"미확인"}
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size>5_000_000:
                raise ValueError("source")
            data=path.read_bytes()
            compile(data,name,"exec") # Parse only: never import or execute source here.
            row["syntax"]="통과"
            row["mirror"]="일치" if (not mirror.is_symlink() and mirror.is_file() and mirror.stat().st_size<=5_000_000 and mirror.read_bytes()==data) else "누락/불일치"
        except (OSError,ValueError,SyntaxError,TypeError):
            row["syntax"]="실패/누락"
        results.append(row)
    return results

def _proposal(key,old,row):
    targets,action,tests=REVIEW_RULES[key]
    if not old.get("token") or not row.get("observed") or row.get("result")!="변경 감지":
        return None
    before=old.get("digest") or old["token"]
    after=row["digest"]
    identity=_fingerprint((key,before,after))[:24]
    prior={_doc_key(d):d for d in old.get("documents",[])}
    current={_doc_key(d):d for d in row["documents"]}
    new=[d for url,d in current.items() if url not in prior]
    removed=[d for url,d in prior.items() if url not in current]
    modified=[{"before":prior[url],"after":d} for url,d in current.items()
              if url in prior and prior[url]!=d]
    return {"id":identity,"source":key,"label":row["label"],"url":row["url"],
            "observed_at":row["checked"],"previous":_clean(old.get("token"),80),"current":_clean(row.get("token"),80),
            "new_documents":new[:8],"new_document_count":len(new),
            "removed_documents":removed[:8],"removed_document_count":len(removed),
            "modified_documents":modified[:8],"modified_document_count":len(modified),
            "previous_digest":before,"current_digest":after,
            "evidence_notice":"제한된 관찰 목록의 차이입니다. 목록 제외는 원문 삭제·법령 폐지를 의미하지 않습니다.",
            "action":action,"targets":list(targets),"static_checks":_source_check(targets),
            "tests_required":list(tests),"regression":"미실행 · 별도 격리 시험 필요",
            "state":"검토 필요","applied":False}

def _enqueue(state,proposal):
    if proposal is None:return
    queue=state.setdefault("review_queue",[])
    if any(p.get("id")==proposal["id"] for p in queue):return
    queue.insert(0,proposal)
    if len(queue)>MAX_QUEUE:
        # Prefer retaining outstanding proposals. If necessary count dropped records explicitly.
        idx=next((i for i in range(len(queue)-1,-1,-1) if queue[i].get("state")=="검토 확인"),len(queue)-1)
        queue.pop(idx)
        state["review_overflow"]=int(state.get("review_overflow",0))+1

class ReviewStateError(ValueError):
    """A bad or inaccessible state is never treated as a new installation."""

def _read_state(path):
    def invalid():
        raise ReviewStateError("검토 이력 파일 손상/형식 오류 · 원본 보존, 수동 확인 필요")
    def valid_doc(d):
        return (isinstance(d,dict) and isinstance(d.get("url"),str)
                and isinstance(d.get("title"),str)
                and (d.get("published") is None or isinstance(d.get("published"),str))
                and (d.get("registered") is None or isinstance(d.get("registered"),str))
                and (d.get("identity") is None or isinstance(d.get("identity"),str)))
    try:
        if path.is_symlink():invalid()
        if not path.exists():return {}
        if not path.is_file() or path.stat().st_size>MAX_STATE_BYTES:invalid()
        raw=path.read_bytes()
        if len(raw)>MAX_STATE_BYTES:invalid()
        st=json.loads(raw)
        if not isinstance(st,dict):invalid()
        sources=st.get("sources",{})
        queue=st.get("review_queue",[])
        history=st.get("history",[])
        if not isinstance(sources,dict) or not isinstance(queue,list) or len(queue)>MAX_QUEUE:invalid()
        if not isinstance(history,list) or not all(isinstance(v,str) for v in history):invalid()
        if type(st.get("review_overflow",0)) is not int or st.get("review_overflow",0)<0:invalid()
        for row in sources.values():
            if not isinstance(row,dict) or type(row.get("ordinal",0)) is not int:invalid()
            for field in ("token","digest","legacy_digest","result"):
                if field in row and not isinstance(row[field],str):invalid()
            docs=row.get("documents",[])
            if not isinstance(docs,list) or len(docs)>MAX_DOCS or not all(valid_doc(d) for d in docs):invalid()
        ids=set()
        for row in queue:
            if not isinstance(row,dict):invalid()
            identifier=row.get("id")
            if not isinstance(identifier,str) or not re.fullmatch(r"[0-9a-f]{24}",identifier) or identifier in ids:invalid()
            ids.add(identifier)
            if row.get("state") not in ("검토 필요","검토 확인") or row.get("applied") is not False:invalid()
            for field in ("new_documents","removed_documents"):
                docs=row.get(field,[])
                if not isinstance(docs,list) or len(docs)>8 or not all(valid_doc(d) for d in docs):invalid()
            modified=row.get("modified_documents",[])
            if not isinstance(modified,list) or len(modified)>8 or not all(isinstance(d,dict) and valid_doc(d.get("before")) and valid_doc(d.get("after")) for d in modified):invalid()
        return st
    except (OSError,ValueError,UnicodeError,RecursionError) as exc:
        if isinstance(exc,ReviewStateError):raise
        raise ReviewStateError("검토 이력 읽기 실패 · 원본 보존, 수동 확인 필요") from exc

def review_seen(identifier):
    require(isinstance(identifier,str) and re.fullmatch(r"[0-9a-f]{24}",identifier),"검토 번호 오류")
    if not LOCK.acquire(False):
        raise RuntimeError("자동 점검 중입니다. 잠시 후 다시 시도하세요.")
    try:
        p=ROOT/"state.json"
        state=_read_state(p)
        row=next((q for q in state.get("review_queue",[]) if q.get("id")==identifier),None)
        require(row is not None,"검토 후보를 찾을 수 없습니다")
        if row["state"]!="검토 확인":
            row.update(state="검토 확인",reviewed_at=today().isoformat(),applied=False)
            core.atomic_write_json(p,state)
        return {"ok":True,"state":"검토 확인","applied":False,"notice":"내용 확인 기록만 저장했습니다. 소스·수가·프로그램 적용 승인이 아닙니다."}
    finally:
        LOCK.release()


def inspect_source(key,old):
    label,url=SOURCES[key]
    item=dict(old,label=label,url=url,checked=today().isoformat(),observed=False)
    try:
        if key=="m1":
            try:
                snap=_rss_snapshot(download(SEARCH_RSS))
            except Exception:
                snap=_source_snapshot(key,download(url),url)
                snap["scope_notice"]="공식 RSS 조회 실패 · HTML 변경 관찰 대체 (게시일 미확인 가능)"
        elif key=="m3":
            law=law_document(download)
            snap=_source_snapshot(key,law["raw"],law["url"])
            # The signed-rate engine and review engine share this verified law resolution.
            snap.update(token=law["notice"],method="law_body",law_sequence=law["sequence"],
                        evidence_url=law["url"],scope_notice="고시명에서 현행 식별번호를 찾아 본문 일치 확인; 수가 적용 아님")
        elif key=="m3_news":
            snap=_ministry_snapshot(download)
        else:
            snap=_source_snapshot(key,download(url),url)
        prev=old.get("token")
        previous_digest=old.get("digest")
        comparable=snap["digest"] if old.get("fingerprint_schema")==2 else snap["legacy_digest"]
        link_changes=(old.get("fingerprint_schema")!=2 and "documents" in old
                      and sorted(old["documents"],key=_doc_key)!=sorted(snap["documents"],key=_doc_key))
        changed=bool(prev and (prev!=snap["token"] or (previous_digest and previous_digest!=comparable) or link_changes))
        # Format/scope transitions establish a new baseline. A changed verified notice
        # number is still a meaningful event across the old and new law methods.
        transition=bool(prev and old.get("method","legacy_document")!=snap["method"])
        if transition:
            changed=(key=="m3" and prev!=snap["token"])
        elif prev and not old.get("digest") and key not in ("m2","m5","release","m7","m3"):
            changed=False
        item.update(snap,success=item["checked"],observed=True,
                    result="변경 감지" if changed else ("수집 방식 변경 · 기준 확인" if transition else ("변동 없음" if prev else "최초 확인")))
        if changed:item["changed"]=item["checked"]
    except Exception as exc:
        item["result"]="연결·본문 확인 실패 ("+type(exc).__name__+")"
    return item

def status():
    try:
        st=_read_state(ROOT/"state.json")
    except ReviewStateError as exc:
        return {"message":str(exc),"busy":LOCK.locked(),"revision":0,
                "review":{"version":REVIEW_VERSION,"notice":str(exc),
                          "state_error":True,"sources_total":len(SOURCES),"applied":False}}
    try:
        d=active() or {}
        st.update(revision=d.get("revision",0),note=d.get("note",""))
    except Exception:
        st["message"]="현재 설정 서명 확인 실패 · 검토 필요"
    st["busy"]=LOCK.locked()
    queue=st.get("review_queue",[])
    st["review"]={"version":REVIEW_VERSION,"notice":REVIEW_NOTICE,"sources_total":len(SOURCES),
                  "pending":sum(q.get("state")=="검토 필요" for q in queue),
                  "reviewed":sum(q.get("state")=="검토 확인" for q in queue),
                  "overflow":st.get("review_overflow",0),"applied":False}
    return st

def refresh(force=False):
    if not LOCK.acquire(False):
        return
    try:
        path=ROOT/"state.json"
        state=_read_state(path)
        day=today()
        stamp=day.isoformat()
        if force or state.get("day")!=stamp or state.get("scanner_version")!=REVIEW_VERSION:
            try:
                env=json.loads(download(FEED))
                state["message"]=apply(env)
                state["lookup"]=stamp
                if env!={"status":"pending"}:
                    state["success"]=stamp
                else:
                    state.pop("success",None)
                try:
                    state["stage"]=stage_release()
                except Exception as exc:
                    state["stage"]="통합본 준비 실패 · "+type(exc).__name__
            except FileNotFoundError:
                state["message"]="발행 공개 키 등록 필요 · 기존 설정 유지"
            except Exception as exc:
                state["message"]="갱신 실패 · 기존 설정 유지 ("+type(exc).__name__+")"
            try:
                import neulbom_help as guide
                state["help"]=guide.check()
            except Exception as exc:
                state["help"]="도움말 확인 실패 · "+type(exc).__name__
            try:
                state["windows"]=windows_release()
            except Exception:
                state["windows"]="정식 버전 확인 불가 · 기존 설치 유지"
            state["day"]=stamp
            state["scanner_version"]=REVIEW_VERSION
            state["history"]=([stamp+" "+state["message"]+" · "+state["help"]]+state.get("history",[]))[:30]
            core.atomic_write_json(path,state)
        old=state.get("sources",{})
        due=[]
        interval=setting("m6")
        for k in SOURCES:
            last=old.get(k,{})
            wait_days=1 if k in ("release","m3","m3_news","m5","m7") or "실패" in last.get("result","") else interval
            if (force or (k in ("m1","m3","m3_news") and last.get("scanner_version")!=REVIEW_VERSION)
                    or day.toordinal()-int(last.get("ordinal",0))>=wait_days):
                due.append(k)
        if due:
            with ThreadPoolExecutor(max_workers=3) as ex:
                tasks={k:ex.submit(inspect_source,k,old.get(k,{})) for k in due}
                for k,f in tasks.items():
                    try:
                        row=f.result()
                    except Exception as exc:
                        row=dict(old.get(k,{}),label=SOURCES[k][0],url=SOURCES[k][1],
                                 observed=False,checked=stamp,
                                 result="연결·본문 확인 실패 ("+type(exc).__name__+")")
                    row["ordinal"]=day.toordinal()
                    row["scanner_version"]=REVIEW_VERSION
                    _enqueue(state,_proposal(k,old.get(k,{}),row))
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
