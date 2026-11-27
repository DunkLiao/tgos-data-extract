@echo off
cd /d "%~dp0"

echo Building TGOS_Address_Uploader.exe ...
pyinstaller --noconfirm --clean --onefile --windowed ^
    --name "TGOS_Address_Uploader" ^
    --icon "assets\app_icon.ico" ^
    --add-data "assets\app_icon.ico;assets" ^
    --collect-all playwright ^
    --exclude-module IPython ^
    --exclude-module matplotlib ^
    --exclude-module numpy ^
    --exclude-module pandas ^
    --exclude-module scipy ^
    --exclude-module PyQt5 ^
    --exclude-module PyQt6 ^
    --exclude-module PySide2 ^
    --exclude-module PySide6 ^
    --exclude-module jupyter ^
    --exclude-module notebook ^
    --exclude-module nbformat ^
    --exclude-module zmq ^
    --exclude-module PIL ^
    --exclude-module black ^
    --exclude-module pytest ^
    --exclude-module sphinx ^
    app.py

if %errorlevel% neq 0 (
    echo.
    echo Build failed.
    pause
    exit /b %errorlevel%
)

echo.
echo Build succeeded: dist\TGOS_Address_Uploader.exe
pause
