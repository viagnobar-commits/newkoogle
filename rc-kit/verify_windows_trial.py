"""Windows portable trial preflight (read-only). Does not run the EXE or start servers."""
import hashlib, json, os, socket, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def main():
    if sys.platform!="win32":
        raise SystemExit("Windows x64 trial validation must run on Windows.")
    manifest=json.loads((ROOT/"TRIAL_MANIFEST.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        p=ROOT/name
        if not p.is_file() or sha(p)!=expected:
            raise SystemExit("FAIL integrity: "+name)
    for p in ROOT.glob("neulbom_*.py"):
        b=p.read_bytes()
        compile(b,str(p),"exec")
        if b!=p.with_suffix(".txt").read_bytes():
            raise SystemExit("FAIL PY/TXT: "+p.name)
    print("PASS: package checksums and source syntax, PY/TXT symmetry")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key=Ed25519PrivateKey.generate()
        msg=b"NEULBOM synthetic test only"
        key.public_key().verify(key.sign(msg),msg)
        print("PASS: ephemeral Ed25519 sign/verify")
    except Exception as e:
        print("WARN: cryptography unavailable; signed update/rate data stays unverified:",type(e).__name__)
    busy=[]
    for port in range(8890,8897):
        with socket.socket() as s:
            s.settimeout(.2)
            if s.connect_ex(("127.0.0.1",port))==0:busy.append(port)
    if busy:
        print("STOP: occupied ports:",busy,"Close previous apps normally. No process stopped.")
        return 2
    print("PASS: 8890-8896 available at check time")
    print("NEXT: manually open Neulbom.exe, verify local hub, modules, Godot and TV.")
    print("No EXE or live TV was launched by this check.")
    return 0

if __name__=="__main__":raise SystemExit(main())
