"""
One list of macOS versions with their local state, for every platform.
The GUI only talks to this module, the BuildEngine and vm_export.
"""
import os
from dataclasses import dataclass
from typing import Optional

from .platform_info import IS_MAC, USE_RECOVERY
from .recovery import RECOVERY_BOARDS, VERSIONS
from .utils import resource_path

GB = 1024 ** 3
MIB = 1024 ** 2

# GB per partition for createinstallmedia on macOS (same table as the engine)
MAC_PARTITION_GB = {
    "Sierra": 16, "High Sierra": 16, "Mojave": 20, "Catalina": 20, "Big Sur": 25,
    "Monterey": 25, "Ventura": 30, "Sonoma": 30, "Sequoia": 30, "Tahoe": 30,
}

YEARS = {
    "Sierra": 2016, "High Sierra": 2017, "Mojave": 2018, "Catalina": 2019, "Big Sur": 2020,
    "Monterey": 2021, "Ventura": 2022, "Sonoma": 2023, "Sequoia": 2024, "Tahoe": 2025,
}


@dataclass
class MacVersion:
    name: str                 # "Big Sur"
    number: str               # "11"
    year: int
    icon: str
    path: Optional[str] = None        # local installer / BaseSystem.dmg
    size_bytes: int = 0               # local size (recovery: unpacked volume)
    verified: Optional[bool] = None   # chunklist result (recovery only)
    apple_version: Optional[str] = None  # softwareupdate version string (macOS)

    @property
    def local(self):
        return bool(self.path)

    @property
    def usb_bytes(self):
        """Space this version takes on the USB drive."""
        if USE_RECOVERY:
            return -(-max(self.size_bytes, 1) // MIB) * MIB
        return MAC_PARTITION_GB.get(self.name, 16) * GB

    @property
    def downloadable(self):
        return USE_RECOVERY or bool(self.apple_version)

    # Shape the BuildEngine expects
    def as_installer(self):
        from logic_installer import InstallerSpec
        return InstallerSpec(self.name, self.number, self.path, self.size_bytes,
                             f"{self.size_bytes / GB:.1f} GB")


def _icon(name):
    return resource_path(f"assets/icons/{name.replace(' ', '').lower()}.png")


def load_versions(with_apple_list=False, verify=False):
    """Newest first. with_apple_list asks softwareupdate (slow, macOS only)."""
    from logic_installer import detect_installers

    versions = {n: MacVersion(n, VERSIONS[n], YEARS[n], _icon(n)) for n in RECOVERY_BOARDS}
    for inst in detect_installers():
        v = versions.get(inst.name)
        if v:
            v.path, v.size_bytes = inst.path, inst.size_bytes

    if USE_RECOVERY and verify:
        from .recovery import is_verified
        for v in versions.values():
            if v.local:
                v.verified = is_verified(v.name)

    if IS_MAC and with_apple_list:
        from .apple_tools import list_full_installers
        for item in list_full_installers():
            for v in versions.values():
                if item["title"].endswith(v.name) and not v.apple_version:
                    v.apple_version = item["version"]
                    if not v.local:
                        v.size_bytes = item["size_bytes"]

    return sorted(versions.values(), key=lambda v: -v.year)


def download(version: MacVersion, on_progress, on_log, cancel=None):
    if USE_RECOVERY:
        from .recovery import download_recovery
        on_log(f"Apple osrecovery → {version.name}")
        return download_recovery(version.name, lambda pct, done, total: on_progress(pct), cancel)
    from .apple_tools import fetch_full_installer
    if not version.apple_version:
        raise RuntimeError(f"Apple does not offer macOS {version.name} for this Mac via softwareupdate")
    on_log(f"softwareupdate --fetch-full-installer {version.apple_version}")
    fetch_full_installer(version.apple_version, on_progress, on_log, cancel)
    return None


def delete_local(version: MacVersion):
    """Recovery only: remove a downloaded image."""
    if USE_RECOVERY and version.path:
        import shutil
        shutil.rmtree(os.path.dirname(version.path), ignore_errors=True)
