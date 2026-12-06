@echo off

REM Navigate to the project folder
cd /d "%~dp0" || exit /b 1

echo ====================================
echo  Swiss Hiking Matcher - Starting
echo ====================================

REM Check whether the virtual environment exists
if not exist ".venv\Scripts\python.exe" (
    echo The application has not been installed yet.
    echo Please run install_windows.bat first.
    pause
    exit /b 1
)

REM Start the Streamlit application
.venv\Scripts\python.exe -m streamlit run app.py

pause