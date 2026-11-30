# Outrun VPN Bot - PowerShell Launcher
$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

if (-not (Test-Path ".env")) {
    Write-Host "[!] .env not found. Creating from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "[!] Please open .env and set your BOT_TOKEN!" -ForegroundColor Yellow
    Start-Process notepad ".env"
    exit
}

$pythonPath = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
Write-Host "[*] Starting Outrun VPN Bot..." -ForegroundColor Green
& $pythonPath -m bot.main
