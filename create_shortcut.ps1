# Create Windows Shortcut for Expense Tracker App
# This script creates a .lnk shortcut file that launches the app

$appDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$exePath = Join-Path $appDir "dist\main.exe"
$iconPath = Join-Path $appDir "icon.ico"
$shortcutPath = Join-Path $appDir "Expense Tracker.lnk"
$desktopPath = [Environment]::GetFolderPath("Desktop")
$desktopShortcut = Join-Path $desktopPath "Expense Tracker.lnk"

# Verify exe exists
if (-not (Test-Path $exePath)) {
    Write-Host "❌ Error: main.exe not found at $exePath" -ForegroundColor Red
    Write-Host "Please build the app first or check the dist folder"
    exit 1
}

try {
    # Create shortcut
    $WshShell = New-Object -ComObject WScript.Shell
    
    # Create shortcut in app folder
    $shortcut = $WshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $exePath
    $shortcut.WorkingDirectory = $appDir
    $shortcut.Description = "Expense Tracker - Track your expenses easily"
    
    # Set icon if it exists
    if (Test-Path $iconPath) {
        $shortcut.IconLocation = $iconPath
    }
    
    $shortcut.Save()
    Write-Host "✓ Created shortcut: $shortcutPath" -ForegroundColor Green
    
    # Create shortcut on Desktop
    $desktopShortcut = $WshShell.CreateShortcut($desktopShortcut)
    $desktopShortcut.TargetPath = $exePath
    $desktopShortcut.WorkingDirectory = $appDir
    $desktopShortcut.Description = "Expense Tracker - Track your expenses easily"
    
    if (Test-Path $iconPath) {
        $desktopShortcut.IconLocation = $iconPath
    }
    
    $desktopShortcut.Save()
    Write-Host "✓ Created Desktop shortcut" -ForegroundColor Green
    
    Write-Host ""
    Write-Host "✅ Shortcuts created successfully!" -ForegroundColor Green
    Write-Host "   - Double-click 'Expense Tracker.lnk' in the app folder or Desktop to launch"
    
} catch {
    Write-Host "❌ Error creating shortcut: $_" -ForegroundColor Red
    exit 1
}
