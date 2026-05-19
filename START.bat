@echo off
title YT Downloader - Avijit Roy
echo.
echo  ==========================================
echo   YT Downloader  ^|  by Avijit Roy
echo   https://github.com/royavi21
echo  ==========================================
echo.

REM Check if yt-dlp.exe exists
if not exist "yt-dlp.exe" (
    echo  [!] yt-dlp.exe NOT FOUND in this folder.
    echo  [!] Please download it from: https://github.com/yt-dlp/yt-dlp/releases
    echo  [!] Place yt-dlp.exe in the same folder as this file.
    echo.
    pause
    exit /b
)

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [!] Python is not installed or not in PATH.
    echo  [!] Install Python from https://python.org
    echo.
    pause
    exit /b
)

echo  [*] Starting server...
echo  [*] Browser will open automatically.
echo  [*] Downloads saved to: downloads\video\
echo.
echo  Press Ctrl+C to stop the app.
echo.

python app.py
pause
