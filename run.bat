@echo off
cd /d "%~dp0"

set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if not defined PY_CMD (
    where py >nul 2>nul && set "PY_CMD=py -3"
)

if not defined PY_CMD (
    echo [LOI] Khong tim thay Python tren may. Hay cai dat Python 3.10 hoac 3.11 va tich "Add python.exe to PATH".
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo Dang tao moi truong ao venv...
    %PY_CMD% -m venv venv
)

if exist "venv\Scripts\python.exe" (
    call "venv\Scripts\activate.bat"
    "venv\Scripts\python.exe" -m pip install -r requirements.txt
    "venv\Scripts\streamlit.exe" run app.py
) else (
    %PY_CMD% -m pip install -r requirements.txt
    %PY_CMD% -m streamlit run app.py
)

pause