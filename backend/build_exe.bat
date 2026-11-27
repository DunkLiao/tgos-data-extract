@echo off
cd /d "%~dp0"

echo Building TGOS_Result_Extractor.exe ...
pyinstaller --noconfirm --clean --onefile --windowed ^
    --name "TGOS_Result_Extractor" ^
    --icon "assets\app_icon.ico" ^
    --add-data "assets\app_icon.ico;assets" ^
    --add-data ".env.example;." ^
    --collect-data certifi ^
    --hidden-import pyodbc ^
    --hidden-import win32com.client ^
    --hidden-import pythoncom ^
    --hidden-import pywintypes ^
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
    --exclude-module playwright ^
    --exclude-module dash ^
    --exclude-module plotly ^
    --exclude-module bokeh ^
    --exclude-module dask ^
    --exclude-module distributed ^
    --exclude-module sklearn ^
    --exclude-module torch ^
    --exclude-module tensorflow ^
    app.py

if %errorlevel% neq 0 (
    echo.
    echo Build failed.
    pause
    exit /b %errorlevel%
)

echo.
echo Build succeeded: dist\TGOS_Result_Extractor.exe
pause
