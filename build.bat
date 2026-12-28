@echo off
setlocal
cd /d "%~dp0"
python -m PyInstaller --noconsole --onefile --clean --uac-admin --icon logo.ico --add-data "logo.png;." --add-data "logo.ico;." --name OptimizerNex OptimizerNex.py
if errorlevel 1 exit /b 1
echo.
echo OptimizerNex.exe created at "%~dp0dist\OptimizerNex.exe"
