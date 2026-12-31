"""이전 버전이 종료된 상태에서만 사용하세요."""
import sys
import shutil
import sqlite3
from pathlib import Path

def migrate(source, dest):
    jobs = []
    for suffix in ("vault.key","hub_state.json","m1_state.json","m1.sqlite3","m3_care.sqlite3","m4_state.json","m4_lyria_cache.json","update_policy.json"):
        src, dst = source/("new_koogle_"+suffix), dest/("neulbom_"+suffix)
        if src.is_file():
            if dst.exists():
                raise FileExistsError(dst)
            jobs.append((src,dst))
    for src, dst in jobs:
        if src.suffix == ".sqlite3":
            a = sqlite3.connect(src.resolve().as_uri()+"?mode=ro",uri=True)
            b = sqlite3.connect(dst)
            try:
                a.backup(b)
            finally:
                a.close()
                b.close()
        else:
            shutil.copy2(src,dst)
        dst.chmod(0o600)
    return len(jobs)

if __name__ == "__main__":
    print("복사한 파일 수",migrate(Path(sys.argv[1]),Path(__file__).resolve().parent))
