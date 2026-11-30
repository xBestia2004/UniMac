# **UniMac: one USB, every macOS, from any computer**

Build a bootable multi-version macOS USB drive on **macOS, Linux or Windows**.

> Fork of [MultiMac](https://github.com/KantBStoppd/MultiMac) by KantBStoppd (macOS-only original), extended with a Linux + Windows recovery pipeline.

Make yourself a bootable macOS Install USB Drive wih as many versions of macOS as you want or Make one USB drive that contains all 10.

This tool was built for technicians, power users, and anyone who maintains multiple Macs.

---

## ✨ Features
- If you are missing any of the macOS Installers you can download them from inside the app
- (Added in Version 2.0) You can convert any macOS Inatall.app to ISO to attach to a new Virtual Machine CD/DVD drive so you can boot up a mac and install macOS.

---

## Screenshots

<p align="center">
  <img src="assets/ss1.png" width="80%" alt="Screenshot 1">
</p>

<p align="center">
  <img src="assets/ss2.png" width="80%" alt="Screenshot 2">
</p>

<p align="center">
  <img src="assets/ss3.png" width="80%" alt="Screenshot 3">
</p>

<p align="center">
  <img src="assets/ss4.png" width="80%" alt="Screenshot 4">
</p>

<p align="center">
  <img src="assets/ss5.png" width="80%" alt="Screenshot 5">
</p>

<p align="center">
  <img src="assets/ss6.png" width="80%" alt="Screenshot 6">
</p>

<p align="center">
  <img src="assets/ss7.png" width="80%" alt="Screenshot 7">
</p>

<p align="center">
  <img src="assets/ss8.png" width="80%" alt="Screenshot 8">
</p>

<p align="center">
  <img src="assets/ss9.png" width="80%" alt="Screenshot 9">
</p>

<p align="center">
  <img src="assets/ss10.png" width="80%" alt="Screenshot 10">
</p>

## 🖥️ Supported macOS Versions
MultiMac supports all macOS installers from the "macOS Era"

- macOS 10.12 Sierra  
- macOS 10.13 High Sierra  
- macOS 10.14 Mojave  
- macOS 10.15 Catalina  
- macOS 11 Big Sur  
- macOS 12 Monterey  
- macOS 13 Ventura  
- macOS 14 Sonoma  
- macOS 15 Sequoia
- macOS 26 Tahoe  

---

## 🌍 Platforms

UniMac runs on **macOS, Linux and Windows** from the same code.

| | macOS | Linux | Windows |
|---|---|---|---|
| Source of macOS | full `Install macOS *.app` | Apple Recovery (`BaseSystem.dmg`, downloaded in the app) | Apple Recovery (downloaded in the app) |
| USB build | `createinstallmedia` | pure-Python GPT + raw write | pure-Python GPT + raw write |
| Admin rights | MultiMac Launcher | polkit (`pkexec`) | UAC prompt |
| Disk image | `.iso` | `.img` | `.img` |

On Linux and Windows each USB partition holds a **recovery** system. Boot the Mac with **Option (⌥)** held, pick the version, and recovery downloads the full macOS over the internet. Only USB/SD disks are offered, and the boot/system disk is always refused.

**Linux** (Arch: `sudo pacman -S python-wxpython`, Debian/Ubuntu: `sudo apt install python3-wxgtk4.0`):
```
./unimac.sh
```

**Windows** (Python 3.9+ from python.org):
```
unimac.bat
```
The first run installs wxPython with pip. Newer recovery images may use LZFSE compression, which needs `pip install pyliblzfse` (the launcher tries this for you).

---

## 🧰 Requirements
- System running macOS
-   
- USB drive **32GB minimum** (64GB+ recommended) This depends on how many installers you want to include on your drive.
- 
- macOS installer apps located in `/Applications`

---

## 🚀 Installation
Download the latest release from the Releases page and place both apps in `/Applications`:

- **MultiMac.app**  
- **MultiMac Launcher.app**

The MultiMac Launcher is required to launch MultiMac with proper root privileges.

---

## 🔧 Usage
1. Launch **MultiMac Launcher.app**  
2. Enter your administrator password  
3. Select your target USB drive 
4. Select your macOS installers  
6. Preview build summary and click next  
7. Click **Start**  
8. Wait for your Build to Finish 

---

## 📄 License
MIT License

---

## 📬 Contact
For issues, feature requests, or questions, open a GitHub Issue.
