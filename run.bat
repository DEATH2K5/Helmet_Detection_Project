@echo off
chcp 65001 >nul
echo ========================================================
echo    KHOI DONG TRUNG TAM DIEU HANH GIAO THONG - DAU
echo ========================================================

set "PYTHON_PATH="

if exist "C:\Python312\python.exe" set "PYTHON_PATH=C:\Python312\python.exe"
if exist "C:\Python311\python.exe" set "PYTHON_PATH=C:\Python311\python.exe"
if exist "C:\Python310\python.exe" set "PYTHON_PATH=C:\Python310\python.exe"
if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PYTHON_PATH=%LocalAppData%\Programs\Python\Python313\python.exe"
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYTHON_PATH=%LocalAppData%\Programs\Python\Python312\python.exe"
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PYTHON_PATH=%LocalAppData%\Programs\Python\Python311\python.exe"
if exist "%LocalAppData%\Programs\Python\Python310\python.exe" set "PYTHON_PATH=%LocalAppData%\Programs\Python\Python310\python.exe"

if "%PYTHON_PATH%"=="" (
    python --version >nul 2>&1
    if %errorlevel% == 0 set "PYTHON_PATH=python"
)

if "%PYTHON_PATH%"=="" (
    py --version >nul 2>&1
    if %errorlevel% == 0 set "PYTHON_PATH=py"
)

if "%PYTHON_PATH%"=="" (
    echo [LOI] Khong tim thay Python tren he thong!
    pause
    exit /b
)

echo [OK] Su dung Python tai: %PYTHON_PATH%
echo.
echo [1/2] Dang kiem tra va cai dat thu vien...
"%PYTHON_PATH%" -m pip install --upgrade ultralytics streamlit opencv-python pandas numpy pillow

echo.
echo [2/2] Dang khoi dong giao diện web do an...
"%PYTHON_PATH%" -m streamlit run app.py
pause