# Contributing to UniMac

Thanks for helping! The most valuable help right now is **testing on real hardware**: every Mac model, USB stick and operating system behaves a little differently.

## 🧪 Hardware test reports (most needed)

1. Download a build from Releases (or run from source, see README).
2. Create a USB drive with one or more macOS versions.
3. Try to boot a Mac from it (hold **⌥ Option** at startup).
4. Open an issue with the **Test report** template, even if everything worked. "It works on a MacBookPro14,1 with a SanDisk 32 GB" is gold.

Most wanted right now:

| Scenario | Why |
|---|---|
| Intel Mac, booting a drive made on **Linux** | first real boot test of the recovery pipeline |
| Intel Mac, drive made on **Windows** | Windows writer is untested |
| Mac with **T2 chip** (2018–2020) | Secure Boot may block external media |
| Drive made on **macOS** with full installers | createinstallmedia path after the rewrite |
| VM image in Proxmox / UTM / VMware / VirtualBox | VM export formats |

Note: recovery drives made on Linux/Windows boot **Intel Macs only**. Apple Silicon needs full installers made on a Mac.

## 🐛 Bugs

Use the **Bug report** template. Attach the log: in the app, open **Log** → **Copy**.

## 💻 Code

- Python 3.9+, PySide6. Run with `./unimac.sh` (Linux), `unimac.bat` (Windows) or `UniMac.command` (macOS).
- Layout: `engine/` (no GUI code), `gui/` (Qt), `logic_drive.py` (drive detection).
- Anything that erases disks must keep the safety rules: USB/SD only, never the system disk, re-check the drive right before erasing, confirm in the UI.
- One topic per pull request; describe how you tested it.

## 🌍 Translations

Strings live in `gui/i18n.py` (Polish + English). New languages are welcome.
