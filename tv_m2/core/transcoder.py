"""
On-demand FFmpeg HLS Transcoder
- Converts non-browser local files (.mkv, .avi, .ts) or RTSP/SAT>IP streams
  into browser-playable HLS (.m3u8 + .ts) segments on demand.
"""

import hashlib
import os
import shutil
import subprocess
import threading
import time


class FFmpegTranscoder:
    def __init__(self, cache_dir: str) -> None:
        self.cache_dir = cache_dir
        self.ffmpeg_path = shutil.which("ffmpeg")
        self.lock = threading.Lock()
        self.active_procs: dict[str, dict] = {}
        os.makedirs(self.cache_dir, exist_ok=True)

    def is_available(self) -> bool:
        return bool(self.ffmpeg_path)

    def get_status(self) -> dict:
        return {
            "available": self.is_available(),
            "binary": self.ffmpeg_path or "not installed",
            "active_jobs": len(self.active_procs),
        }

    def start_hls_job(self, source_input: str) -> tuple[str, str]:
        if not self.ffmpeg_path:
            raise RuntimeError("FFmpeg가 설치되어 있지 않아 실시간 변환을 실행할 수 없습니다.")

        job_id = hashlib.md5(source_input.encode("utf-8")).hexdigest()[:12]
        job_dir = os.path.join(self.cache_dir, job_id)
        playlist_path = os.path.join(job_dir, "index.m3u8")

        with self.lock:
            existing = self.active_procs.get(job_id)
            if existing and existing["proc"].poll() is None and os.path.isfile(playlist_path):
                existing["last_access"] = time.time()
                return job_id, playlist_path

            # Stop other jobs to keep personal PC CPU usage light
            for old_id, info in list(self.active_procs.items()):
                if old_id != job_id:
                    try:
                        info["proc"].terminate()
                    except Exception:
                        pass
                    self.active_procs.pop(old_id, None)

            os.makedirs(job_dir, exist_ok=True)
            for fn in os.listdir(job_dir):
                try:
                    os.remove(os.path.join(job_dir, fn))
                except Exception:
                    pass

            cmd = [self.ffmpeg_path, "-nostdin", "-y", "-loglevel", "error"]
            if source_input.startswith("rtsp://"):
                cmd += ["-rtsp_transport", "tcp"]
            elif os.path.isfile(source_input):
                cmd += ["-re"]
            cmd += [
                "-i", source_input,
                "-map", "0:v:0", "-map", "0:a:0?",
                "-pix_fmt", "yuv420p", "-force_key_frames", "expr:gte(t,n_forced*2)",
                "-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
                "-c:a", "aac", "-ac", "2", "-b:a", "128k",
                "-f", "hls",
                "-hls_time", "2",
                "-hls_list_size", "6",
                "-hls_flags", "delete_segments+independent_segments+temp_file",
                os.path.join(job_dir, "index.m3u8"),
            ]
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.active_procs[job_id] = {"proc": proc, "dir": job_dir, "last_access": time.time()}

        # Wait briefly for index.m3u8 to appear
        for _ in range(100):
            if os.path.isfile(playlist_path):
                break
            if proc.poll() is not None:
                raise RuntimeError("FFmpeg 스트림 변환 시작에 실패했습니다.")
            time.sleep(0.25)

        if not os.path.isfile(playlist_path):
            proc.terminate()
            raise RuntimeError("FFmpeg HLS 준비 시간 초과")
        return job_id, playlist_path

    def get_segment_path(self, job_id: str, filename: str) -> str | None:
        safe_name = os.path.basename(filename)
        path = os.path.join(self.cache_dir, os.path.basename(job_id), safe_name)
        if os.path.isfile(path):
            with self.lock:
                if job_id in self.active_procs:
                    self.active_procs[job_id]["last_access"] = time.time()
            return path
        return None

    def stop_all(self) -> None:
        with self.lock:
            for info in self.active_procs.values():
                try:
                    info["proc"].terminate()
                except Exception:
                    pass
            self.active_procs.clear()
