@echo off
setlocal
cd /d "%~dp0" || exit /b 1
python -m pip install pyinstaller -r requirements.txt || goto fail
python -m unittest discover || goto fail
for %%M in (hub launcher m1_portal m2_tv m3_care m4_music m5_security m6_updater) do (
 python -m PyInstaller --add-data "publisher_keys.json:." --paths tv_m2 --noconfirm --onefile --name neulbom_%%M neulbom_%%M.py || goto fail
)
python package_release.py || goto fail
echo Built NEULBOM v40.2 in release
pause
exit /b 0
:fail
echo Build failed
pause
exit /b 1
