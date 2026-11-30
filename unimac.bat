@echo off
rem UniMac launcher for Windows. Needs Python 3.9+ from python.org (with the "py" launcher).
cd /d "%~dp0"
py -3 -c "import PySide6" 2>nul
if errorlevel 1 (
  echo Installing PySide6...
  py -3 -m pip install --user -r requirements.txt || (
    echo Could not install PySide6. Install Python 3 from python.org and try again.
    pause
    exit /b 1
  )
)
rem Optional: LZFSE support for newer recovery images (ignored if it fails)
py -3 -c "import liblzfse" 2>nul || py -3 -m pip install --user pyliblzfse >nul 2>&1
start "" pyw -3 main.py %*
