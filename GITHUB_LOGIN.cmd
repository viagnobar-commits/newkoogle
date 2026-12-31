@echo off
where gh >nul 2>&1 || (echo Install GitHub CLI from https://cli.github.com/ & pause & exit /b 1)
gh auth login --hostname github.com --web
pause
