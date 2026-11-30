#!/usr/bin/env bash
# UniMac launcher for Linux. Uses system PySide6 if present, else a local .venv.
set -e
cd "$(dirname "$(readlink -f "$0")")"
PY=/usr/bin/python3
if ! "$PY" -c "import PySide6" 2>/dev/null; then
  if [ ! -x .venv/bin/python ]; then
    echo "Instaluję PySide6 do .venv (jednorazowo)..."
    "$PY" -m venv .venv
    .venv/bin/pip install -q -r requirements.txt
  fi
  PY=.venv/bin/python
fi
for t in wipefs pkexec lsblk; do
  command -v "$t" >/dev/null || echo "Uwaga: brak narzędzia '$t'"
done
exec "$PY" main.py "$@"
