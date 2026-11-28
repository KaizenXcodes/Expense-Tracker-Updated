# Expense Tracker - Hidden Launcher
# This script runs the app without showing console window

$appDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExe = Join-Path $appDir ".venv\Scripts\python.exe"
$mainScript = Join-Path $appDir "main.py"

# Verify files exist
if (-not (Test-Path $pythonExe)) {
    [System.Windows.Forms.MessageBox]::Show("Virtual environment not found. Please run setup first.", "Error")
    exit 1
}

if (-not (Test-Path $mainScript)) {
    [System.Windows.Forms.MessageBox]::Show("main.py not found.", "Error")
    exit 1
}

# Hide console window and run app
$processInfo = New-Object System.Diagnostics.ProcessStartInfo
$processInfo.FileName = $pythonExe
$processInfo.Arguments = $mainScript
$processInfo.UseShellExecute = $false
$processInfo.RedirectStandardOutput = $true
$processInfo.RedirectStandardError = $true
$processInfo.CreateNoWindow = $true
$processInfo.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden

$process = [System.Diagnostics.Process]::Start($processInfo)
$process.WaitForExit()

exit 0
