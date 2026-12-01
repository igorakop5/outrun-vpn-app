# Локальный скрипт сборки дистрибутива Outrun VPN для Windows (Portable ZIP + Setup EXE)
$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RootDir

Write-Host "=== [1/5] Установка зависимостей Flutter ===" -ForegroundColor Cyan
flutter pub get

Write-Host "=== [2/5] Сборка Release-версии для Windows (x64) ===" -ForegroundColor Cyan
flutter build windows --release

$ReleaseDir = Join-Path $RootDir "build\windows\x64\runner\Release"
$DistDir = Join-Path $RootDir "dist\windows"
New-Item -ItemType Directory -Force -Path $DistDir | Out-Null

Write-Host "=== [3/5] Загрузка и интеграция ядра Xray-core (Windows x64) ===" -ForegroundColor Cyan
$XrayExe = Join-Path $ReleaseDir "xray.exe"
if (!(Test-Path $XrayExe)) {
    try {
        $XrayZip = Join-Path $env:TEMP "Xray-windows-64.zip"
        $ReleaseInfo = Invoke-RestMethod -Uri "https://api.github.com/repos/XTLS/Xray-core/releases/latest" -Headers @{"User-Agent"="OutrunVPN-Builder"}
        $Asset = $ReleaseInfo.assets | Where-Object { $_.name -eq "Xray-windows-64.zip" } | Select-Object -First 1
        if ($Asset) {
            Invoke-WebRequest -Uri $Asset.browser_download_url -OutFile $XrayZip
            $ExtractDir = Join-Path $env:TEMP "xray_extract"
            Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $ExtractDir
            Expand-Archive -Path $XrayZip -DestinationPath $ExtractDir -Force
            Copy-Item (Join-Path $ExtractDir "xray.exe") -Destination $XrayExe -Force
            Write-Host "xray.exe успешно добавлен в дистрибутив." -ForegroundColor Green
        }
    } catch {
        Write-Warning "Не удалось скачать xray.exe автоматически: $_"
    }
}

Write-Host "=== [4/5] Упаковка Portable ZIP-архива ===" -ForegroundColor Cyan
$PortableZip = Join-Path $DistDir "OutrunVPN-Windows-Portable.zip"
Remove-Item -Force -ErrorAction SilentlyContinue $PortableZip
Compress-Archive -Path "$ReleaseDir\*" -DestinationPath $PortableZip
Write-Host "Создан портативный дистрибутив: $PortableZip" -ForegroundColor Green

Write-Host "=== [5/5] Сборка инсталлятора Setup.exe (Inno Setup 6) ===" -ForegroundColor Cyan
$Iscc = Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
if (!$Iscc) {
    $DefaultIscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    if (Test-Path $DefaultIscc) { $Iscc = $DefaultIscc }
}

if ($Iscc) {
    & $Iscc (Join-Path $RootDir "windows\installer\outrun_vpn_setup.iss")
    Write-Host "Создан инсталлятор: $DistDir\OutrunVPN-Windows-Setup.exe" -ForegroundColor Green
} else {
    Write-Warning "Inno Setup (ISCC.exe) не найден. Установите его через 'winget install JRSoftware.InnoSetup' или 'choco install innosetup' для генерации Setup.exe."
}
