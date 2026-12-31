@echo off
cd /d "%~dp0"
python neulbom_launcher.py --check || goto end
python neulbom_hub.py
:end
pause
