@echo off
REM Expense Tracker App Launcher
REM This script runs the Expense Tracker Flet application

echo.
echo ========================================
echo   Expense Tracker Application
echo ========================================
echo.

REM Check if virtual environment exists
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Install/update dependencies
echo Installing dependencies...
pip install -q flet matplotlib reportlab

REM Run the app
echo.
echo Starting Expense Tracker...
echo.
python main.py

REM Deactivate virtual environment on exit
deactivate
pause
