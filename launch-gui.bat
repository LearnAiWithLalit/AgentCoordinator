@echo off
setlocal
set "APP_DIR=%~dp0"
set "PYTHONPATH=%APP_DIR%.python-packages;%APP_DIR%;%PYTHONPATH%"

where pyw >nul 2>&1
if not errorlevel 1 (
    start "" pyw -3 "%APP_DIR%run_gui.pyw"
    exit /b
)

start "" pythonw "%APP_DIR%run_gui.pyw"
