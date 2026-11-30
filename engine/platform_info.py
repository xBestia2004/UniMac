"""
One place that knows which OS UniMac runs on.

macOS keeps the original pipeline (full installers + createinstallmedia).
Linux and Windows use the recovery pipeline: BaseSystem.dmg downloaded from
Apple, unpacked in pure Python and written raw to the USB drive.
"""
import os
import subprocess
import sys

IS_MAC = sys.platform == "darwin"
IS_WINDOWS = sys.platform.startswith("win")
IS_LINUX = sys.platform.startswith("linux")

# Linux + Windows: no createinstallmedia, so use Apple recovery images.
USE_RECOVERY = not IS_MAC

PLATFORM_NAME = "macOS" if IS_MAC else "Windows" if IS_WINDOWS else "Linux"


def is_admin() -> bool:
    if IS_WINDOWS:
        try:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return os.geteuid() == 0


def open_folder(path: str):
    if IS_WINDOWS:
        os.startfile(path)  # noqa: S606 - opens Explorer
    elif IS_MAC:
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def real_home() -> str:
    """Home of the logged-in user, even when running as root via sudo on macOS."""
    if IS_WINDOWS:
        return os.path.expanduser("~")
    import pwd
    return pwd.getpwuid(os.getuid()).pw_dir
