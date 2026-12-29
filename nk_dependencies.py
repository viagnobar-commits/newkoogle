# -*- coding: utf-8 -*-
"""Windows dependency preflight for New KOOGLE v39.5. Does not modify original app source/data."""
from __future__ import annotations

import argparse
import concurrent.futures
import os
from pathlib import Path
import socket
import subprocess
import sys

BASE = Path(__file__).resolve().parent
PACKAGES = {"streamlink": "Streamlink.Streamlink", "ffmpeg": "Gyan.FFmpeg", "vlc": "VideoLAN.VLC"}
VLC_DOWNLOAD_URL = "https://www.videolan.org/vlc/download-windows.html"
VERSIONS = {"ffmpeg": ["-version"], "streamlink": ["--version"]}
PROBE_TIMEOUT = 4
INSTALL_TIMEOUT = 900
PORTS = range(8890, 8897)
APP_FILES = (
    "new_koogle_core.py", "new_koogle_launcher.py", "new_koogle_hub.py",
    "new_koogle_m1_portal.py", "new_koogle_m2_tv.py", "new_koogle_m3_care.py",
    "new_koogle_m4_music.py", "new_koogle_m5_security.py", "new_koogle_m6_updater.py",
)


def refresh_path():
    """Update process-only PATH; never write system/user PATH settings."""
    if os.name != "nt":
        return
    import winreg
    entries = [os.environ.get("PATH", "")]
    for root, key in (
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        (winreg.HKEY_CURRENT_USER, r"Environment"),
    ):
        try:
            with winreg.OpenKey(root, key) as k:
                value, _ = winreg.QueryValueEx(k, "Path")
                entries.append(os.path.expandvars(value))
        except OSError:
            pass
    local = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    program = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    entries.extend(str(p) for p in (
        local / "Microsoft" / "WinGet" / "Links",
        local / "Microsoft" / "WindowsApps",
        program / "WinGet" / "Links",
        program / "Streamlink" / "bin",
        local / "Programs" / "Streamlink" / "bin",
        BASE / "tools" / "ffmpeg" / "bin",
        BASE / "tools" / "streamlink" / "bin",
        Path(sys.executable).parent / "Scripts",
    ) if p.is_dir())
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(x for chunk in entries for x in chunk.split(os.pathsep) if x))


def candidates(name):
    """Search PATH directories explicitly; no execution from arbitrary current directory."""
    seen = set()
    ext = ".exe" if os.name == "nt" else ""
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        folder = folder.strip().strip('"')
        if not folder or not Path(folder).is_absolute():
            continue
        p = Path(folder) / (name + ext)
        key = os.path.normcase(str(p))
        if key not in seen and p.is_file():
            seen.add(key)
            yield p



def registry_vlc_locations():
    """Read known VLC registry keys in both registry views; never mutate the registry."""
    if os.name != "nt":
        return
    import winreg
    keys = (
        (r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\vlc.exe", ("",)),
        (r"SOFTWARE\VideoLAN\VLC", ("InstallDir", "")),
    )
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY, 0):
            for key, names in keys:
                try:
                    with winreg.OpenKey(root, key, 0, winreg.KEY_READ | view) as handle:
                        for name in names:
                            try:
                                val, _ = winreg.QueryValueEx(handle, name)
                                if isinstance(val, str) and val.strip():
                                    yield Path(os.path.expandvars(val.strip().strip('"')))
                            except OSError:
                                continue
                except OSError:
                    continue


def vlc_candidates():
    """Known installed/portable paths, then PATH. No full disk scan or GUI startup."""
    locations = list(registry_vlc_locations())
    for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
        raw = os.environ.get(name)
        if raw:
            locations.append(Path(raw) / "VideoLAN" / "VLC")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        locations.extend((Path(local) / "Programs" / "VideoLAN" / "VLC",
                          Path(local) / "Programs" / "VLC",
                          Path(local) / "VideoLAN" / "VLC"))
    locations.extend((BASE / "tools" / "vlc", BASE / "tools" / "vlc" / "bin",
                      BASE / "vlc", BASE / "VLC"))
    locations.extend(candidates("vlc"))
    seen = set()
    for loc in locations:
        try:
            p = loc if loc.name.lower() == "vlc.exe" else loc / "vlc.exe"
            key = os.path.normcase(os.path.normpath(str(p)))
            if p.is_absolute() and key not in seen and p.is_file():
                seen.add(key)
                yield p
        except OSError:
            continue


def windows_vlc_version(path):
    """Read PE version resources using Windows Version API. Does not run VLC."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes as w
    try:
        dll = ctypes.WinDLL("version.dll", use_last_error=True)
        size_fn = dll.GetFileVersionInfoSizeW
        size_fn.argtypes = [w.LPCWSTR, ctypes.POINTER(w.DWORD)]
        size_fn.restype = w.DWORD
        get_fn = dll.GetFileVersionInfoW
        get_fn.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p]
        get_fn.restype = w.BOOL
        query = dll.VerQueryValueW
        query.argtypes = [ctypes.c_void_p, w.LPCWSTR,
                          ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(w.UINT)]
        query.restype = w.BOOL
        dummy = w.DWORD()
        size = size_fn(str(path), ctypes.byref(dummy))
        if not size or size > 16 * 1024 * 1024:
            return None
        data = ctypes.create_string_buffer(size)
        if not get_fn(str(path), 0, size, data):
            return None

        def read_value(key):
            ptr, length = ctypes.c_void_p(), w.UINT()
            if query(data, key, ctypes.byref(ptr), ctypes.byref(length)) and ptr.value:
                return ptr.value, length.value
            return None, 0

        root, length = read_value("\\")
        if not root or length < 52:
            return None
        fixed = (ctypes.c_uint32 * 13).from_address(root)
        if fixed[0] != 0xFEEF04BD:
            return None
        ms, ls = fixed[2], fixed[3]
        version = f"{ms >> 16}.{ms & 0xffff}.{ls >> 16}.{ls & 0xffff}"
        translations = ["040904b0", "040904e4", "04090000"]
        ptr, count = read_value(r"\VarFileInfo\Translation")
        if ptr and 4 <= count <= 4096:
            pairs = (ctypes.c_uint16 * (count // 2)).from_address(ptr)
            translations = [f"{pairs[i]:04x}{pairs[i+1]:04x}"
                            for i in range(0, len(pairs)-1, 2)] + translations
        identity = []
        for lang in dict.fromkeys(translations):
            for field in ("ProductName", "FileDescription", "CompanyName"):
                ptr, chars = read_value(f"\\StringFileInfo\\{lang}\\{field}")
                if ptr and 0 < chars <= 4096:
                    identity.append(ctypes.wstring_at(ptr, chars).rstrip("\x00").casefold())
        if not any("vlc" in line or "videolan" in line for line in identity):
            return None
        if version == "0.0.0.0":
            return None
        return version
    except (OSError, ValueError, AttributeError, OverflowError):
        return None


def verify_vlc():
    # VLC is a Windows GUI executable; --version may open a window or emit no stdout.
    # Use the executable's version resource plus required installation files instead.
    for path in vlc_candidates():
        try:
            if not (path.parent / "libvlc.dll").is_file():
                continue
            if not (path.parent / "libvlccore.dll").is_file():
                continue
            if not (path.parent / "plugins").is_dir():
                continue
            version = windows_vlc_version(path)
            if version:
                return str(path), f"VLC {version} (file metadata + core files; playback untested)"
        except OSError:
            continue
    return None


def verify(name):
    """CLI version execution; VLC uses passive file and registry inspection."""
    if name == "vlc":
        return verify_vlc()
    for p in candidates(name):
        try:
            cp = subprocess.run([str(p), *VERSIONS[name]], capture_output=True,
                                timeout=PROBE_TIMEOUT, text=True, errors="replace")
        except (OSError, subprocess.TimeoutExpired):
            continue
        text = (cp.stdout + "\n" + cp.stderr).strip()
        if cp.returncode == 0 and name.lower() in text.lower():
            return str(p), text.splitlines()[0]
    return None


def check_tools():
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(PACKAGES)) as pool:
        values = pool.map(verify, PACKAGES)
        return dict(zip(PACKAGES, values))


def show(results):
    for name, value in results.items():
        print(f"[OK] {name}: {value[1]}\n     {value[0]}" if value else f"[MISSING/FAILED] {name}", flush=True)


def missing(results):
    return [name for name in PACKAGES if not results.get(name)]


def install(name, winget):
    """One attempt per missing package; never upgrade, uninstall, or loop."""
    print(f"[INSTALL] {PACKAGES[name]} (WinGet)", flush=True)
    try:
        result = subprocess.run([winget, "install", "--id", PACKAGES[name], "--exact",
             "--source", "winget", "--silent", "--no-upgrade", "--accept-source-agreements",
             "--accept-package-agreements", "--disable-interactivity"], timeout=INSTALL_TIMEOUT)
        print(f"[WinGet exit] {result.returncode}", flush=True)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[INSTALL FAILED] {exc}", flush=True)
    refresh_path()


def prioritize(results):
    # Child processes receive absolute discovered locations and process-local PATH.
    # The original TV backend is not present; these variables are provided for integration.
    for name, value in results.items():
        if value:
            os.environ["NK_" + name.upper() + "_EXE"] = value[0]
    paths = [str(Path(v[0]).parent) for v in results.values() if v]
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys(paths + os.environ.get("PATH", "").split(os.pathsep)))


def preflight_sources():
    for name in APP_FILES:
        p = BASE / name
        if not p.is_file():
            print(f"[MISSING] {name}")
            return False
        try:
            compile(p.read_bytes(), str(p), "exec")
        except (SyntaxError, OSError) as exc:
            print(f"[ERROR] {name}: {exc}")
            return False
    return True


def busy_ports():
    ports=[]
    for port in PORTS:
        try:
            with socket.create_connection(("127.0.0.1",port),timeout=.2):
                ports.append(port)
        except OSError:
            pass
    return ports


def launch_hub(no_browser=False):
    ports=busy_ports()
    if ports:
        print(f"[STOP] Ports already in use: {ports}. Close the existing session; nothing was terminated.", flush=True)
        return 1
    print("[START] Local New KOOGLE hub http://127.0.0.1:8890/ (no LAN switch).", flush=True)
    os.environ.pop("NK_LAN_MODE",None)
    flags=["--no-browser"] if no_browser else []
    return subprocess.call([sys.executable, str(BASE / "new_koogle_hub.py"), *flags],cwd=str(BASE))


def continue_core(args):
    if args.install_only:
        return 1
    if input("Start other KOOGLE modules without Smart TV? [y/N] ").strip().lower() not in ("y","yes"):
        return 1
    print("[CORE ONLY] TV prerequisites not guaranteed.",flush=True)
    return launch_hub(args.no_browser)


def main():
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Read-only dependency and source inspection")
    modes.add_argument("--core-only", action="store_true", help="Launch core without installing media tools")
    modes.add_argument("--install-only", action="store_true", help="Install missing media tools; no hub")
    parser.add_argument("--approved",action="store_true",help="Installation consent collected in launcher")
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    print(f"[OK] Python {sys.version.split()[0]}: {sys.executable}", flush=True)
    print(f"[PYTHON MODE] {os.environ.get('NK_PYTHON_MODE','direct')}",flush=True)
    sources_ok=preflight_sources()
    tv_ok=(BASE / "tv_m2" / "server.py").is_file()
    if not tv_ok:
        print("[WARNING] tv_m2/server.py is missing. Smart TV cannot start; copy the original v39.5 tv_m2 folder.",flush=True)
    if not sources_ok:
        return 1
    if args.core_only:
        print("[CORE ONLY] No media installation. Do not start M2 until verified.",flush=True)
        return launch_hub(args.no_browser)
    refresh_path()
    results=check_tools()
    show(results)
    if args.check:
        print("[CHECK] CLI versions and VLC file metadata only; no actual TV stream has been tested.",flush=True)
        return 0 if tv_ok and not missing(results) else 2
    pending=missing(results)
    if pending:
        if not args.approved:
            print("Allow installation of missing dependencies via WinGet and acceptance of their package agreements?",flush=True)
            if input("Type Y to proceed: ").strip().lower() not in ("y","yes"):
                print("[CANCELLED] No installation performed.")
                return continue_core(args)
        winget=next(candidates("winget"),None)
        if not winget:
            print("[ERROR] WinGet is missing; automatic media installation unavailable.")
            if "vlc" in pending:
                print(f"[VLC official download] {VLC_DOWNLOAD_URL}")
            return continue_core(args)
        for name in pending:
            if not verify(name):
                install(name,str(winget))
            else:
                print(f"[SKIP] {name} is already working.")
        results=check_tools()
        show(results)
    prioritize(results)
    if missing(results):
        print("[ERROR] Not all media tools passed the preflight. No automatic reinstall loop.")
        if "vlc" in missing(results):
            print(f"[VLC official download] {VLC_DOWNLOAD_URL}")
        return continue_core(args)
    if args.install_only:
        print("[DONE] Media tools verified; hub was not started.",flush=True)
        return 0
    if not tv_ok:
        return continue_core(args)
    return launch_hub(args.no_browser)


if __name__=="__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt,EOFError):
        print("[CANCELLED]")
        sys.exit(1)
