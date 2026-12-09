# The following code was developed with the assistance of OpenAI's ChatGPT.

@echo off

REM Navigate to the project folder
cd /d "%~dp0" || exit /b 1

echo ====================================
echo  Swiss Hiking Matcher - Installation
echo ====================================

REM Check whether Python 3.14 is installed
py -3.14 --version >nul 2>&1

if errorlevel 1 (
    echo Python 3.14 is required.
    echo Please install it from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Create a virtual environment
echo Creating virtual environment...

py -3.14 -m venv .venv

if errorlevel 1 (
    echo Could not create virtual environment.
    pause
    exit /b 1
)

REM Install required packages
echo Installing required packages...

.venv\Scripts\python.exe -m pip install -r requirements.txt

if errorlevel 1 (
    echo Installation failed.
    pause
    exit /b 1
)

echo.
echo Installation completed successfully!
echo You can now start Swiss Hiking Matcher.

pause