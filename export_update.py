"""Export an approved, verified Python bundle without executing it."""
import argparse
import hashlib
from pathlib import Path
import new_koogle_updates as updates
from new_koogle_updates import active, require

def export(version,directory):
    rel=active()["release"]
    require(version==rel["version"],"승인 버전과 불일치")
    name="NEW_KOOGLE_v"+version+"_All_Source.py"
    raw=(updates.ROOT/"staged"/(name+".txt")).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==rel["sha256"],"파일 손상")
    compile(raw,name,"exec")
    dest=Path(directory)/name
    with dest.open("xb") as f:
        f.write(raw)
    return dest

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--approve",required=True)
    ap.add_argument("--directory",required=True)
    args=ap.parse_args()
    print(export(args.approve,args.directory))
