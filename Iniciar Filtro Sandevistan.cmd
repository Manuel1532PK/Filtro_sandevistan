@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Falta el entorno .venv. Consulta la instalacion en README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -c "import tkinter, gesture_filters.gui" >nul 2>&1
if errorlevel 1 (
    echo No se pudo cargar la interfaz. Comprueba la instalacion de Python y Tcl/Tk en README.md.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m gesture_filters.gui
