@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto done
py -m PyInstaller --noconfirm --clean --onefile --name FPMS --collect-all uvicorn --collect-all fastapi --collect-all starlette --collect-all jinja2 --collect-all python_multipart --collect-all itsdangerous app.py
:done
pause
