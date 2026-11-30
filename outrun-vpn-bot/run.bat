@echo off
cd /d "%~dp0"

if not exist .env (
    echo [!] .env not found. Creating from .env.example...
    copy .env.example .env >nul
    echo [!] Please open .env and set your BOT_TOKEN!
    notepad .env
    pause
    exit /b
)

echo [*] Starting Outrun VPN Bot...
"%LOCALAPPDATA%\Programs\Python\Python313\python.exe" -m bot.main
pause
