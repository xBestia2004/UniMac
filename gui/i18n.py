"""Polish / English strings. Language follows the system, UNIMAC_LANG=pl|en overrides."""
import locale
import os

_S = {
    "app.tagline": ("Jeden pendrive, każdy macOS", "One USB, every macOS"),
    "nav.usb": ("Pendrive", "USB Drive"),
    "nav.download": ("Pobieranie", "Downloads"),
    "nav.vm": ("Obraz VM", "VM Image"),
    "nav.tools": ("Narzędzia", "Tools"),
    "nav.log": ("Dziennik", "Log"),

    "usb.title": ("Utwórz pendrive instalacyjny", "Create an install drive"),
    "usb.sub.recovery": ("Każda wersja dostaje własną partycję Recovery. Na Macu przytrzymaj ⌥ Option przy starcie.",
                         "Each version gets its own Recovery partition. Hold ⌥ Option while the Mac starts."),
    "usb.sub.mac": ("Pełne instalatory przez createinstallmedia, po jednej partycji na wersję.",
                    "Full installers via createinstallmedia, one partition per version."),
    "usb.step.drive": ("Dysk docelowy", "Target drive"),
    "usb.step.versions": ("Wersje macOS", "macOS versions"),
    "usb.no_drives": ("Podłącz pendrive USB (min. 16 GB)", "Plug in a USB drive (16 GB or more)"),
    "usb.refresh": ("Odśwież", "Refresh"),
    "usb.select_all": ("Zaznacz pobrane", "Select downloaded"),
    "usb.create": ("Utwórz pendrive", "Create drive"),
    "usb.capacity": ("{used} z {total}", "{used} of {total}"),
    "usb.pick_drive": ("Wybierz dysk", "Choose a drive"),
    "usb.pick_versions": ("Zaznacz wersje", "Choose versions"),
    "usb.too_small": ("Za mało miejsca", "Not enough space"),
    "usb.confirm.title": ("Wymazać dysk?", "Erase this drive?"),
    "usb.confirm.body": ("Wszystkie dane na „{drive}” ({size}) zostaną bezpowrotnie usunięte.\n\n"
                         "Zapiszę na nim: {versions}.",
                         "Everything on “{drive}” ({size}) will be permanently erased.\n\n"
                         "It will get: {versions}."),
    "usb.confirm.ok": ("Wymaż i utwórz", "Erase and create"),
    "usb.building": ("Tworzę pendrive…", "Creating drive…"),
    "usb.done": ("Gotowe! Pendrive jest gotowy.", "Done! Your drive is ready."),
    "usb.done.hint": ("Włóż go do Maca i włącz go z wciśniętym ⌥ Option.",
                      "Plug it into a Mac and start it holding ⌥ Option."),
    "usb.failed": ("Nie udało się utworzyć pendrive'a", "Could not create the drive"),
    "usb.back": ("Wróć", "Back"),
    "usb.elapsed": ("Czas: {t}", "Elapsed: {t}"),

    "ver.ready": ("Gotowe", "Ready"),
    "ver.verified": ("Zweryfikowane przez Apple", "Verified by Apple"),
    "ver.missing": ("Do pobrania", "Not downloaded"),
    "ver.unavailable": ("Niedostępne", "Unavailable"),

    "dl.title": ("Pobierz macOS", "Download macOS"),
    "dl.sub.recovery": ("Obrazy Recovery prosto z serwerów Apple (osrecovery), sprawdzane sumami z chunklist.",
                        "Recovery images straight from Apple's servers (osrecovery), checked against Apple's chunklist."),
    "dl.sub.mac": ("Pełne instalatory przez Apple softwareupdate do /Applications.",
                   "Full installers via Apple softwareupdate into /Applications."),
    "dl.get": ("Pobierz", "Download"),
    "dl.again": ("Pobierz ponownie", "Download again"),
    "dl.delete": ("Usuń", "Delete"),
    "dl.delete.q": ("Usunąć pobrany obraz macOS {name}?", "Delete the downloaded macOS {name} image?"),
    "dl.folder": ("Otwórz folder", "Open folder"),
    "dl.verifying": ("Sprawdzam…", "Verifying…"),
    "dl.error": ("Błąd pobierania", "Download failed"),
    "dl.loading": ("Pytam Apple o dostępne wersje…", "Asking Apple for available versions…"),

    "vm.title": ("Obraz dla maszyny wirtualnej", "Virtual machine image"),
    "vm.sub": ("Zrób dysk startowy macOS dla VMware, Hyper-V, Proxmox, UTM albo VirtualBox.",
               "Make a bootable macOS disk for VMware, Hyper-V, Proxmox, UTM or VirtualBox."),
    "vm.version": ("Wersja", "Version"),
    "vm.format": ("Format", "Format"),
    "vm.output": ("Zapisz w", "Save to"),
    "vm.choose": ("Wybierz…", "Choose…"),
    "vm.make": ("Utwórz obraz", "Create image"),
    "vm.need_qemu": ("wymaga qemu-img", "needs qemu-img"),
    "vm.done": ("Zapisano: {path}", "Saved: {path}"),
    "vm.none": ("Najpierw pobierz jakąś wersję macOS.", "Download a macOS version first."),

    "tools.title": ("Narzędzia", "Tools"),
    "tools.sub": ("Co UniMac znalazł na tym komputerze.", "What UniMac found on this computer."),
    "tools.required": ("wymagane", "required"),
    "tools.optional": ("opcjonalne", "optional"),
    "tools.missing": ("brak", "missing"),
    "tool.softwareupdate": ("Apple: pobieranie pełnych instalatorów macOS", "Apple: downloads full macOS installers"),
    "tool.diskutil": ("Apple: partycjonowanie pendrive'a", "Apple: partitions the drive"),
    "tool.hdiutil": ("Apple: obrazy ISO dla VM", "Apple: ISO images for VMs"),
    "tool.asr": ("Apple: kopiowanie obrazów na dysk", "Apple: restores images to disk"),
    "tool.pkexec": ("Uprawnienia administratora do zapisu na USB", "Admin rights for writing the USB drive"),
    "tool.lsblk": ("Wykrywanie dysków", "Finds drives"),
    "tool.wipefs": ("Czyszczenie starych sygnatur dysku", "Clears old disk signatures"),
    "tool.partprobe": ("Odświeżenie tablicy partycji", "Reloads the partition table"),
    "tool.powershell": ("Wykrywanie dysków", "Finds drives"),
    "tool.diskpart": ("Czyszczenie pendrive'a", "Cleans the drive"),
    "tool.qemu": ("Formaty VMDK, VHDX, QCOW2, VDI", "VMDK, VHDX, QCOW2, VDI formats"),
    "tool.lzfse": ("Nowsze obrazy Recovery skompresowane LZFSE", "Newer Recovery images compressed with LZFSE"),

    "log.title": ("Dziennik", "Log"),
    "log.copy": ("Kopiuj", "Copy"),
    "log.clear": ("Wyczyść", "Clear"),
    "common.cancel": ("Anuluj", "Cancel"),
    "common.cancelling": ("Przerywam…", "Stopping…"),
    "usb.cancel.q": ("Przerwać tworzenie pendrive'a?", "Stop creating the drive?"),
    "usb.cancel.body": ("Jeśli zapis już ruszył, pendrive będzie niekompletny, dopóki nie utworzysz go ponownie.",
                        "If writing has started, the drive will be incomplete until you create it again."),
    "usb.cancelled": ("Przerwano", "Stopped"),
    "usb.cancelled.hint": ("Tworzenie przerwane. Możesz zacząć od nowa.",
                           "Creation stopped. You can start again."),
    "common.ok": ("OK", "OK"),
}


def _detect():
    env = os.environ.get("UNIMAC_LANG", "").lower()
    if env in ("pl", "en"):
        return env
    try:
        from PySide6.QtCore import QLocale
        if QLocale.system().language() == QLocale.Language.Polish:
            return "pl"
    except Exception:
        pass
    lang = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
    return "pl" if lang.startswith("pl") else "en"


LANG = _detect()


def t(key, **kw):
    pl, en = _S.get(key, (key, key))
    s = pl if LANG == "pl" else en
    return s.format(**kw) if kw else s
