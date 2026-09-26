@echo off
setlocal
title Hukam AI Upscaler — Desktop Setup

echo ========================================================
echo   Hukam AI Upscaler Pro — Desktop Setup
echo ========================================================
echo.

set "INSTALL_DIR=%LocalAppData%\Programs\Hukam AI Upscaler"
set "EXE_SOURCE=%~dp0HukamUpscaler.exe"
set "DESKTOP_DIR=%USERPROFILE%\Desktop"

if not exist "%EXE_SOURCE%" (
    echo [ERROR] Could not find HukamUpscaler.exe in the current directory!
    echo Please make sure HukamUpscaler.exe is placed alongside this script.
    echo.
    pause
    exit /b 1
)

echo [*] Creating application directory: "%INSTALL_DIR%"...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

echo [*] Copying HukamUpscaler.exe...
copy /y "%EXE_SOURCE%" "%INSTALL_DIR%\HukamUpscaler.exe" >nul

echo [*] Creating Desktop Shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP_DIR%\Hukam AI Upscaler.lnk'); $s.TargetPath = '%INSTALL_DIR%\HukamUpscaler.exe'; $s.WorkingDirectory = '%INSTALL_DIR%'; $s.Description = 'Hukam AI Upscaler Pro'; $s.Save()"

echo.
echo ========================================================
echo   [SUCCESS] Hukam AI Upscaler has been installed!
echo   A shortcut "Hukam AI Upscaler" was created on your Desktop.
echo ========================================================
echo.
set /p LAUNCH="Do you want to launch Hukam AI Upscaler now? (Y/N): "
if /i "%LAUNCH%"=="Y" (
    start "" "%INSTALL_DIR%\HukamUpscaler.exe"
)
exit /b 0
