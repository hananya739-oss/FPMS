@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt
if errorlevel 1 goto failed
start "FPMS Server" cmd /k "py app.py"
timeout /t 3 /nobreak >nul
start "" http://127.0.0.1:5000/
exit /b
:failed
echo Installation failed. Check Python and your internet connection.
pause
