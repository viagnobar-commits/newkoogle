"""Synthetic, local HTTP codec check. Not a live station or TV UI playback."""
import http.server
import json
import shutil
import subprocess
import tempfile
import threading
from functools import partial
from pathlib import Path

def main():
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise SystemExit("FFmpeg and ffprobe required")
    with tempfile.TemporaryDirectory() as d:
        sample=Path(d)/"sample.ts"
        subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=320x180:rate=25","-f","lavfi","-i","sine=frequency=1000:sample_rate=48000","-t","2","-c:v","mpeg2video","-c:a","mp2","-f","mpegts",str(sample)],check=True,timeout=30)
        with http.server.ThreadingHTTPServer(("127.0.0.1",0),partial(http.server.SimpleHTTPRequestHandler,directory=d)) as srv:
            run=threading.Thread(target=srv.serve_forever,daemon=True);run.start()
            try:
                url=f"http://127.0.0.1:{srv.server_port}/sample.ts"
                info=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_streams","-of","json",url],timeout=30))
                assert {s["codec_type"] for s in info["streams"]} >= {"video","audio"}
                for kind in ("v","a"):
                    subprocess.run([ffmpeg,"-hide_banner","-v","error","-xerror","-i",url,"-map","0:"+kind,"-f","null","-"],check=True,timeout=30)
                print("LOCAL_HTTP_VIDEO_AUDIO_DECODE_PASS")
                print([(s["codec_type"],s["codec_name"]) for s in info["streams"]])
            finally:
                srv.shutdown();run.join()
if __name__=="__main__":main()
