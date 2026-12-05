@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if not defined PY_CMD (
    where py >nul 2>nul && set "PY_CMD=py -3"
)

if not defined PY_CMD (
    echo [LOI] Khong tim thay Python tren may. Hay cai dat Python 3.11 va tich "Add python.exe to PATH".
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo Dang tao moi truong ao venv...
    %PY_CMD% -m venv venv
    if errorlevel 1 (
        echo [LOI] Khong tao duoc moi truong ao venv.
        pause
        exit /b 1
    )
)

if exist "venv\Scripts\python.exe" (
    if not exist "venv\.installed" (
        echo Dang cai dat thu vien tu requirements.txt...
        "venv\Scripts\python.exe" -m pip install --upgrade pip
        "venv\Scripts\python.exe" -m pip install -r requirements.txt
        if errorlevel 1 (
            echo [LOI] Cai dat thu vien that bai. Kiem tra lai ket noi mang hoac requirements.txt.
            pause
            exit /b 1
        )
        type nul > "venv\.installed"
    )
    echo Dang khoi chay DAU ULTRA-ITS...
    "venv\Scripts\python.exe" -m streamlit run app.py
) else (
    echo Dang cai dat thu vien tu requirements.txt...
    %PY_CMD% -m pip install -r requirements.txt
    echo Dang khoi chay DAU ULTRA-ITS...
    %PY_CMD% -m streamlit run app.py
)

pause