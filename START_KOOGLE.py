# -*- coding: utf-8 -*-
"""Optional common OS dispatcher for PCs with a working Python installation."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

BASE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description="NEW KOOGLE v39.6 OS auto-detection")
    modes=p.add_mutually_exclusive_group()
    for flag in ("check","core-only","install-only"):
        modes.add_argument("--"+flag,action="store_true")
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--embedded",action="store_true")
    a=p.parse_args()
    options=[flag for flag in ("--check","--core-only","--install-only","--no-browser","--embedded")
             if getattr(a,flag[2:].replace("-","_"))]
    env=os.environ.copy()
    if sys.platform=="win32":
        root=Path(env.get("SystemRoot",r"C:\Windows"))
        cmd=[str(root/"System32"/"cmd.exe"),"/D","/C","NK_START.cmd",*options]
        print("Windows detected: WinGet for media packages.",flush=True)
    elif sys.platform.startswith("linux"):
        cmd=["/bin/bash",str(BASE/"NK_START.sh"),*options]
        print("Linux detected: APT/DNF selected by distribution.",flush=True)
    else:
        print(f"Unsupported OS: {sys.platform}; no installation performed.",flush=True)
        return 2
    if not a.embedded:
        # The Python already used to start this dispatcher becomes the first candidate.
        env["NK_PYTHON_EXE"]=sys.executable
    return subprocess.call(cmd,cwd=str(BASE),env=env)

if __name__=="__main__":
    sys.exit(main())
