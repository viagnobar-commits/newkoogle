@echo off
cd /d "%~dp0"
python new_koogle_launcher.py --check || goto end
python new_koogle_hub.py
:end
pause
