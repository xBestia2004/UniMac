#!/usr/bin/env bash
# UniMac launcher for Linux (Arch / Omarchy)
set -e
cd "$(dirname "$(readlink -f "$0")")"
if ! /usr/bin/python3 -c "import wx" 2>/dev/null; then
  echo "Brak wxPython. Zainstaluj: sudo pacman -S python-wxpython"
  exit 1
fi
for t in wipefs partprobe pkexec lsblk; do
  command -v "$t" >/dev/null || echo "Uwaga: brak narzędzia '$t'"
done
exec /usr/bin/python3 main.py "$@"
