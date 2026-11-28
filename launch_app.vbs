' Expense Tracker App Launcher
' This VBScript runs the app without showing command prompt

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Get the directory where this script is located
scriptPath = objShell.CurrentDirectory
appDir = objFSO.GetParentFolderName(WScript.ScriptFullName)

' Change to app directory
objShell.CurrentDirectory = appDir

' Path to Python executable in venv
pythonExe = appDir & "\.venv\Scripts\python.exe"
mainScript = appDir & "\main.py"

' Check if files exist
If Not objFSO.FileExists(pythonExe) Then
    WScript.Echo "Error: Virtual environment not found." & vbCrLf & "Please run setup first."
    WScript.Quit 1
End If

If Not objFSO.FileExists(mainScript) Then
    WScript.Echo "Error: main.py not found."
    WScript.Quit 1
End If

' Run the app without showing command prompt
' 0 = Hidden window, vbHide also works
objShell.Run Chr(34) & pythonExe & Chr(34) & " " & Chr(34) & mainScript & Chr(34), 0, False

' Exit silently
WScript.Quit 0
