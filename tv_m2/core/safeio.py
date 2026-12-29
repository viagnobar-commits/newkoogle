import json, os, tempfile, shutil, threading
lock = threading.RLock()
def atomic_json(path, data):
    with lock:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)))
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush(); os.fsync(f.fileno())
            if os.path.isfile(path):
                try:
                    with open(path, encoding='utf-8') as f: json.load(f)
                    shutil.copy2(path, path+'.bak')
                except (ValueError, OSError): pass
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
