"""New KOOGLE developer console. Only public data goes to GitHub."""
import base64, datetime, json, os, re, subprocess, uuid
from pathlib import Path
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as settings
import new_koogle_rates as rates
import new_koogle_help as helpdata
from new_koogle_rates import canonical, require, verify_rate_signature

HOME=Path(os.getenv("LOCALAPPDATA") or Path.home())/"NewKoogleKeys"
REPO="viagnobar-commits/newkoogle"
CHANNEL={"설정":("settings","updates/catalog.json",settings),
         "도움말":("settings","updates/help.json",helpdata),
         "수가":("rates","rates/catalog.json",rates)}
PUB={"settings":"updates/publisher.pub","rates":"rates/publisher.pub"}
BUNDLE="publisher_keys.json"

def save(path,raw):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
        f.write(raw)

def create(kind,password):
    require(len(password)>=12,"암호는 12자 이상 입력하세요.")
    key=Ed25519PrivateKey.generate()
    save(HOME/(kind+".pem"),key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,
                                              ser.BestAvailableEncryption(password.encode())))
    return key

def unlock(path,password):
    key=ser.load_pem_private_key(path.read_bytes(),password.encode())
    require(isinstance(key,Ed25519PrivateKey),"Ed25519 키가 필요합니다.")
    return key

def public(key):
    return base64.b64encode(key.public_key().public_bytes_raw()).decode()

def backup(kind,folder,password,restore=False):
    local=HOME/(kind+".pem")
    external=folder/local.name
    src,dst=(external,local) if restore else (local,external)
    require(not any((p/".git").exists() for p in [folder,*folder.parents]),"저장소 밖의 폴더를 선택하세요.")
    raw=src.read_bytes()
    require(raw.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----") and raw.strip().endswith(b"-----END ENCRYPTED PRIVATE KEY-----"),"암호화 파일만 허용합니다.")
    key=ser.load_pem_private_key(raw,password.encode())
    require(isinstance(key,Ed25519PrivateKey),"키 형식 오류")
    save(dst,key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(password.encode())))

def sign(label,data,key,old=None):
    kind,path,module=CHANNEL[label]
    module.validate(data)
    raw=canonical(data)
    require(len(raw)<400000 and not re.search(rb'PRIVATE KEY|github_pat_|gh[pousr]_|AIza|sk-[A-Za-z0-9_-]{15}',raw),"크기 또는 비밀정보 검사 실패")
    if module is rates:
        require(set(data)=={"schema","revision","tables"},"수가 항목 오류")
        fields=set("start source reviewed notice limits care bath copay_bp extra insurance_bp100 staff_pay references".split())
        require(all(set(row)<=fields for row in data["tables"]),"알 수 없는 수가 항목")
    pub=public(key)
    if old is not None and old!={"status":"pending"}:
        verify_rate_signature(pub,canonical(old["data"]),old["signature"])
        prev=module.validate(old["data"])
        require(data["revision"]>prev["revision"],"더 큰 revision이 필요합니다.")
        if module is rates:
            require(old["key"]==pub and all(r in data["tables"] for r in prev["tables"]),"수가 이력 변경 차단")
    env={"data":data,"signature":base64.b64encode(key.sign(raw)).decode()}
    if module is rates:
        env["key"]=pub
    verify_rate_signature(pub,raw,env["signature"])
    return env

def api(route,payload=None):
    args=["gh","api","--hostname","github.com",route]
    if payload is not None:
        args+=["--input","-"]
    proc=subprocess.run(args,input=canonical(payload) if payload else None,capture_output=True,timeout=45,
                        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),cwd=HOME)
    require(proc.returncode==0,"GitHub 연결·로그인·쓰기 권한 또는 main 변경을 확인하세요.")
    out=json.loads(proc.stdout)
    require("errors" not in out,"GitHub 처리 실패. main을 다시 확인하세요.")
    return out

def read(sha,path):
    obj=api(f"repos/{REPO}/contents/{path}?ref={sha}")
    return base64.b64decode(obj["content"]).decode()

def plan(label,key,data=None):
    kind,path,_=CHANNEL[label]
    head=api("repos/"+REPO+"/commits/main")["sha"]
    pins=json.loads(read(head,BUNDLE))
    pub=public(key)
    require(pins.get(kind,pub)==pub,"공개 키 불일치")
    if data is None:
        directory=PUB[kind].split("/")[0]
        entries=api(f"repos/{REPO}/contents/{directory}?ref={head}")
        if any(item["path"]==PUB[kind] for item in entries):
            require(read(head,PUB[kind]).strip()==pub,"기존 공개 키와 다릅니다.")
        for owner,target,_ in CHANNEL.values():
            if owner==kind:
                prev=json.loads(read(head,target))
                if prev!={"status":"pending"}:
                    verify_rate_signature(pub,canonical(prev["data"]),prev["signature"])
        pins[kind]=pub
        return head,{BUNDLE:canonical(pins).decode(),PUB[kind]:pub+"\n"}
    require(pins.get(kind)==pub and read(head,PUB[kind]).strip()==pub,"먼저 공개 키를 등록하세요.")
    old=json.loads(read(head,path))
    env=sign(label,data,key,old)
    if old!={"status":"pending"}:
        save(HOME/"history"/(label+"-"+uuid.uuid4().hex+".json"),canonical(old))
    return head,{path:canonical(env).decode()}

def commit(head,files):
    additions=[dict(path=p,contents=base64.b64encode(v.encode()).decode()) for p,v in files.items()]
    query="mutation($i:CreateCommitOnBranchInput!){createCommitOnBranch(input:$i){commit{oid}}}"
    inp=dict(branch=dict(repositoryNameWithOwner=REPO,branchName="main"),expectedHeadOid=head,
             message=dict(headline="NEW KOOGLE: "+", ".join(files)),fileChanges=dict(additions=additions))
    sha=api("graphql",dict(query=query,variables={"i":inp}))["data"]["createCommitOnBranch"]["commit"]["oid"]
    require(all(read(sha,p)==v for p,v in files.items()),"커밋 후 검증 실패")
    return sha

def main():
    import tkinter as tk
    from tkinter import ttk, filedialog as fd, simpledialog as sd, messagebox as mb
    root=tk.Tk()
    root.title("뉴 쿠글 40.1  |  개발자 발행 관리")
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    log=HOME/"publisher.log"
    label=tk.StringVar(value="설정")
    ttk.Label(root,text="NEW KOOGLE    /    개발자 전용",font=("",16,"bold")).pack(pady=14)
    ttk.Label(root,text=REPO+"  ·  main  ·  공개 저장소").pack()
    ttk.Combobox(root,values=list(CHANNEL),textvariable=label,state="readonly").pack(pady=10)
    ttk.Label(root,text="설정과 도움말은 키를 공유합니다. 수가는 별도 키입니다.").pack()
    def view(title,text,approve=False):
        win=tk.Toplevel(root)
        win.title(title)
        box=tk.Text(win,width=82,height=24,wrap="word")
        box.pack(fill="both",expand=True)
        box.insert("1.0",text)
        box.config(state="disabled")
        ok=[]
        def accept():
            ok.append(True)
            win.destroy()
        ttk.Button(win,text="검토 완료 · 계속" if approve else "닫기",command=accept).pack(pady=8)
        win.grab_set()
        root.wait_window(win)
        return bool(ok)
    def action(op):
        name=label.get()
        kind,path,module=CHANNEL[name]
        local=HOME/(kind+".pem")
        result="완료"
        try:
            if op=="이력 및 오류":
                return view(str(log),log.read_text(encoding="utf8") if log.exists() else "기록 없음")
            data=None
            if op in ["검사 및 서명","GitHub 발행","이전 자료 복구 발행"]:
                restore=op.startswith("이전")
                file=fd.askopenfilename(initialdir=str(HOME/"history") if restore else None,filetypes=[("JSON","*.json")])
                if not file:return
                doc=json.loads(Path(file).read_text(encoding="utf-8-sig"))
                data=doc.get("data",doc)
                if restore:
                    require(module is not rates,"수가 이력은 보존해야 합니다.")
                    rev=sd.askinteger("복구","현재 발행 번호보다 큰 새 revision")
                    if not rev:return
                    data=dict(data,revision=rev)
                module.validate(data)
                if not view("개인정보·비밀정보·내용 확인 후 서명",json.dumps(data,ensure_ascii=False,indent=2),True):return
            pw=sd.askstring(kind+".pem","발행 키 암호 (새 암호는 12자 이상)",show="*")
            if not pw:return
            if op=="키 생성":
                if pw!=sd.askstring("확인","암호 다시 입력",show="*"):return
                result="공개 키\n"+public(create(kind,pw))
            elif op in ["암호화 키 백업","키 복원"]:
                folder=fd.askdirectory(title="안전한 외장 저장장치 폴더 선택")
                if not folder:return
                backup(kind,Path(folder),pw,op=="키 복원")
            else:
                key=unlock(local,pw)
                if op=="이전 자료 복구 발행":
                    verify_rate_signature(public(key),canonical(doc["data"]),doc["signature"])
                if op=="검사 및 서명":
                    env=sign(name,data,key)
                    dst=fd.asksaveasfilename(defaultextension=".json",initialfile="signed.json")
                    if not dst:return
                    save(Path(dst),canonical(env))
                else:
                    head,files=plan(name,key,data)
                    if not mb.askyesno("공개 발행 확인",REPO+" / main\n"+"\n".join(files)+"\n공개 키 "+public(key)+"\n공개 저장소에 반영할까요?",default="no"):return
                    result="검증한 커밋 "+commit(head,files)
        except Exception as exc:
            result="실패 "+type(exc).__name__
            if isinstance(exc,FileExistsError):result+=" · 기존 파일은 덮어쓰지 않습니다."
            elif isinstance(exc,FileNotFoundError):result+=" · 키 파일 또는 GitHub CLI 설치를 확인하세요."
            elif isinstance(exc,ValueError) and str(exc).isascii()==False:result+=" · "+str(exc)[:100]
            else:result+=" · 암호, 입력 파일, GitHub 상태를 확인하세요."
        with log.open("a",encoding="utf8") as f:
            print(datetime.datetime.now().isoformat(timespec="seconds"),name,op,result,file=f)
        (mb.showerror if result.startswith("실패") else mb.showinfo)(op,result)
    panel=ttk.Frame(root)
    panel.pack(padx=20,pady=16)
    for i,op in enumerate(["키 생성","암호화 키 백업","키 복원","공개 키 등록","검사 및 서명","GitHub 발행","이전 자료 복구 발행","이력 및 오류"]):
        ttk.Button(panel,text=op,width=24,command=lambda x=op:action(x)).grid(row=i//2,column=i%2,padx=4,pady=5,ipady=6)
    root.mainloop()

if __name__=="__main__":
    main()
