@echo off
cd /d "%~dp0"

where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "%~dp0app.py"
    exit /b 0
)

where python >nul 2>&1
if %errorlevel%==0 (
    python "%~dp0app.py"
    if %errorlevel% neq 0 (
        echo.
        echo Program exited with an error. Check the message above.
        pause
    )
    exit /b %errorlevel%
)

echo Python not found. Please install Python and add it to PATH.
pause
exit /b 1
