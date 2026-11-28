@echo off
REM Build and deploy Expense Tracker app
setlocal enabledelayedexpansion

cd /d "C:\Users\shehzan\Desktop\expense_tracker_app"

echo ======================================
echo Stopping any running instances...
echo ======================================
taskkill /F /IM main.exe 2>nul
taskkill /F /IM python.exe 2>nul
timeout /t 2 /nobreak

echo.
echo ======================================
echo Removing old dist folder...
echo ======================================
if exist dist rmdir /s /q dist

echo.
echo ======================================
echo Building new executable with PyInstaller...
echo ======================================
.\.venv\Scripts\pyinstaller main.py -y --onefile --noconsole --icon icon.ico --distpath dist

echo.
echo ======================================
echo Verifying executable...
echo ======================================
if exist dist\main.exe (
    for /F "tokens=5" %%A in ('dir dist\main.exe ^| findstr main.exe') do set "size=%%A"
    echo ✓ main.exe created successfully (!size! bytes)
) else (
    echo ✗ Build failed - main.exe not found
    pause
    exit /b 1
)

echo.
echo ======================================
echo Creating shortcuts...
echo ======================================

REM Delete old shortcuts
del "%USERPROFILE%\Desktop\Expense Tracker.lnk" 2>nul
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Expense Tracker.lnk" 2>nul

REM Create new shortcuts with PowerShell
powershell -NoProfile -Command ^
"$dist = 'C:\Users\shehzan\Desktop\expense_tracker_app\dist\main.exe'; $icon = 'C:\Users\shehzan\Desktop\expense_tracker_app\icon.ico'; $shell = New-Object -ComObject WScript.Shell; $desktop = [Environment]::GetFolderPath('Desktop'); $startDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'; New-Item -ItemType Directory -Path $startDir -Force | Out-Null; $sc = $shell.CreateShortcut(Join-Path $desktop 'Expense Tracker.lnk'); $sc.TargetPath = $dist; $sc.IconLocation = $icon; $sc.WorkingDirectory = Split-Path $dist; $sc.Save(); $sc2 = $shell.CreateShortcut(Join-Path $startDir 'Expense Tracker.lnk'); $sc2.TargetPath = $dist; $sc2.IconLocation = $icon; $sc2.WorkingDirectory = Split-Path $dist; $sc2.Save(); Write-Output 'Shortcuts created';"

echo ✓ Desktop shortcut: %USERPROFILE%\Desktop\Expense Tracker.lnk
echo ✓ Start Menu shortcut: %APPDATA%\Microsoft\Windows\Start Menu\Programs\Expense Tracker.lnk

echo.
echo ======================================
echo Refreshing Windows Explorer icon cache...
echo ======================================
REM Clear icon cache by toggling file explorer view
taskkill /F /IM explorer.exe 2>nul
timeout /t 1 /nobreak
explorer.exe

echo.
echo ======================================
echo ✓ Build and deployment complete!
echo ======================================
echo.
echo Launching app...
start "" "C:\Users\shehzan\Desktop\expense_tracker_app\dist\main.exe"

pause
