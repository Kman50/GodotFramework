@echo off
setlocal
cd /d "%~dp0"
if exist "C:/Godot2D/bin/godot-tools.exe" (
  "C:/Godot2D/bin/godot-tools.exe" --headless --path "%CD%" --editor --import
  if errorlevel 1 exit /b 1
) else (
  echo Development tools not found. Skipping resource import.
)
if /i "%~1"=="--import-only" exit /b 0
if not exist "C:/Godot2D/bin/godot2d-debug.exe" (
  echo Missing debug runtime: C:/Godot2D/bin/godot2d-debug.exe
  exit /b 1
)
"C:/Godot2D/bin/godot2d-debug.exe" --path "%CD%" %*
exit /b %ERRORLEVEL%
