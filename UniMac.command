#!/bin/bash
# UniMac launcher for macOS: double-click in Finder.
# Sets up a local Python environment once, then asks for the administrator
# password with the standard macOS dialog (needed by diskutil + createinstallmedia).
cd "$(dirname "$0")" || exit 1
DIR="$(pwd)"
if [ ! -x .venv/bin/python ]; then
  echo "First run: installing PySide6 into .venv ..."
  /usr/bin/python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || {
    osascript -e 'display alert "UniMac" message "Could not install PySide6. Install Python 3 (xcode-select --install) and try again."'
    exit 1
  }
fi
osascript -e "do shell script \"cd '${DIR}' && '${DIR}/.venv/bin/python' main.py > /tmp/unimac.log 2>&1 &\" with prompt \"UniMac needs administrator rights to write USB drives.\" with administrator privileges"
