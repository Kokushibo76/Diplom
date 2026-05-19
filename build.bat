@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================
echo  Build HR Department
echo ========================================
echo.

rem --- Python: .venv (if valid), else python from PATH ---
set "PY=python"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys" >nul 2>&1
    if not errorlevel 1 set "PY=.venv\Scripts\python.exe"
)

"%PY%" --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ and add it to PATH.
    pause
    exit /b 1
)
for /f "delims=" %%V in ('"%PY%" --version 2^>^&1') do echo Using: %%V
echo.

rem --- Dependencies ---
echo [1/5] Installing dependencies from requirements.txt ...
"%PY%" -m pip install --upgrade pip >nul 2>&1
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
echo       OK
echo.

rem --- PyInstaller ---
"%PY%" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] PyInstaller not found after pip install.
    pause
    exit /b 1
)

rem --- Clean ---
echo [2/5] Cleaning previous build ...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
echo       OK
echo.

rem --- Build exe (onedir: dist\HR Department\HR Department.exe) ---
echo [3/5] Building HR Department.exe ...
"%PY%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --onedir ^
    --name "HR Department" ^
    --paths "%CD%" ^
    --add-data "%CD%\config.example.json;." ^
    --hidden-import psycopg2 ^
    --hidden-import psycopg2.extras ^
    --hidden-import psycopg2._psycopg ^
    --hidden-import tkinterdnd2 ^
    --hidden-import tkinterdnd2.TkinterDnD ^
    --hidden-import charset_normalizer ^
    --collect-all customtkinter ^
    --collect-all tkinterdnd2 ^
    --collect-submodules reportlab ^
    --workpath "build\hr_department" ^
    --specpath "build\hr_department" ^
    --distpath dist ^
    main_auth_modern.py

if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    exit /b 1
)
echo       OK
echo.

rem --- Config next to exe ---
set "OUTDIR=dist\HR Department"
echo [4/5] Copying config files ...
if not exist "%OUTDIR%" (
    echo [ERROR] Output folder not found: %OUTDIR%
    pause
    exit /b 1
)
copy /Y "config.example.json" "%OUTDIR%\" >nul
if exist "config.json" (
    copy /Y "config.json" "%OUTDIR%\" >nul
    echo       config.json copied
) else (
    if not exist "%OUTDIR%\config.json" (
        copy /Y "config.example.json" "%OUTDIR%\config.json" >nul
        echo       config.json created from config.example.json
    )
)
echo       OK
echo.

rem --- Result ---
echo [5/5] Build result:
dir /b "%OUTDIR%"
echo.
echo  Executable: %OUTDIR%\HR Department.exe
echo  Edit config: %OUTDIR%\config.json
echo.

rem --- Optional Inno Setup (legacy script expects old exe names) ---
set "ISCC="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    for /f "delims=" %%I in ('where iscc 2^>nul') do (
        if not defined ISCC set "ISCC=%%I"
    )
)

if defined ISCC if exist "installer\HHruRedux.iss" (
    if exist "dist\Parser HH.exe" if exist "dist\Resume Distribution.exe" (
        echo [Optional] Building installer Setup.exe ...
        "%ISCC%" "installer\HHruRedux.iss"
        if errorlevel 1 (
            echo [WARN] Installer build failed.
        ) else (
            echo       Installer: dist\HHruRedux-Setup.exe
        )
    ) else (
        echo [Optional] Inno Setup skipped: installer\HHruRedux.iss expects Parser HH.exe and Resume Distribution.exe.
        echo          Use %OUTDIR%\HR Department.exe directly.
    )
)

echo.
echo  Build completed successfully!
echo ========================================
pause
