# **UniMac: one USB, every macOS, from any computer**

Build a bootable multi-version macOS USB drive on **macOS, Linux or Windows**, or a macOS disk image for your virtual machines.

> Fork of [MultiMac](https://github.com/KantBStoppd/MultiMac) by KantBStoppd (macOS-only original), extended with a Linux + Windows recovery pipeline and a new Qt interface.

<p align="center"><img src="assets/screenshots/usb.png" width="85%" alt="Create a USB drive"></p>

## ✨ Features
- **One drive, many versions:** Sierra through Tahoe, one partition each. Pick them in the boot picker with ⌥ Option.
- **Runs everywhere:** the same app on macOS, Linux and Windows.
- **Apple tools first:** `softwareupdate` downloads full installers on macOS, and `createinstallmedia`, `diskutil` and `hdiutil` do the work there. On Linux/Windows, recovery images come straight from Apple's servers and are checked against Apple's `.chunklist` SHA-256 manifest.
- **VM images:** raw `.img`, and with `qemu-img` also VMDK (VMware), VHDX (Hyper-V), QCOW2 (Proxmox / UTM / QEMU) and VDI (VirtualBox). ISO on macOS.
- **Safe by default:** only USB/SD disks are offered, the system disk is always refused, and you confirm before anything is erased.

<p align="center">
  <img src="assets/screenshots/download.png" width="48%" alt="Downloads">
  <img src="assets/screenshots/build.png" width="48%" alt="Build progress">
</p>

## 🌍 How it works per platform

| | macOS | Linux | Windows |
|---|---|---|---|
| Source of macOS | full `Install macOS *.app` (via `softwareupdate`) | Apple Recovery (`BaseSystem.dmg`) | Apple Recovery |
| USB build | `createinstallmedia` | pure-Python GPT + raw write | pure-Python GPT + raw write |
| Admin rights | run with sudo | polkit (`pkexec`) | UAC prompt |
| VM image | `.iso` | `.img` / VMDK / VHDX / QCOW2 / VDI | same as Linux |

On Linux and Windows each partition holds a **recovery** system: boot the Mac with ⌥ Option held, pick the version, and it downloads the full macOS over the internet.

## 🚀 Run

**Linux:** `./unimac.sh` (uses system PySide6, e.g. `sudo pacman -S pyside6`, otherwise installs it into `.venv` once)

**Windows:** `unimac.bat` (needs Python 3.9+ from python.org; installs PySide6 with pip on first run)

**macOS:** double-click `UniMac.command` (sets up PySide6 once, then asks for your password in the standard macOS dialog)

Optional helpers (the **Tools** page shows what is missing): `qemu-img` for VM formats, `pyliblzfse` for LZFSE-compressed recovery images.

## 🖥️ Supported macOS versions
10.12 Sierra · 10.13 High Sierra · 10.14 Mojave · 10.15 Catalina · 11 Big Sur · 12 Monterey · 13 Ventura · 14 Sonoma · 15 Sequoia · 26 Tahoe

USB: 16 GB minimum, 64 GB+ for many versions on macOS (full installers). Recovery partitions on Linux/Windows take only ~1–2 GB each.

The interface follows the system language (Polish or English); set `UNIMAC_LANG=en` or `pl` to override.
