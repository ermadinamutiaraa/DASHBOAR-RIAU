@echo off
setlocal
chcp 65001 >nul
title Dashboard Provinsi Riau
cd /d "%~dp0"

echo ==================================================
echo    Dashboard Provinsi Riau - Bumi Lancang Kuning
echo ==================================================
echo.

set "PY="
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 --version >nul 2>nul
    if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python --version >nul 2>nul
        if not errorlevel 1 set "PY=python"
    )
)

if not defined PY (
    echo [!] Python belum ter-install di komputer ini.
    echo.
    echo     1. Unduh Python 3.11 atau lebih baru dari https://www.python.org/downloads/
    echo     2. Saat meng-install, centang "Add python.exe to PATH".
    echo     3. Setelah selesai, klik dua kali jalankan.bat ini lagi.
    echo.
    pause
    exit /b 1
)

echo Memakai: %PY%
%PY% --version
echo.
echo [1/2] Memasang library yang dibutuhkan (perlu internet, hanya lama di awal)...
%PY% -m pip install --upgrade pip >nul 2>nul
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [!] Gagal memasang library. Periksa koneksi internet lalu coba lagi.
    pause
    exit /b 1
)

echo.
echo [2/2] Menjalankan dashboard... Browser akan terbuka otomatis.
echo       Tutup jendela ini untuk menghentikan dashboard.
echo.
%PY% -m streamlit run dashboard_riau.py --server.headless=false
pause
