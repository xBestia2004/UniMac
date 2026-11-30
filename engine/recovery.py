"""
Linux path: download macOS Recovery images (BaseSystem.dmg) straight from
Apple's osrecovery.apple.com service, the same protocol OpenCore's
macrecovery.py uses. No macOS tools needed.

Each version is requested with a board ID of a Mac that shipped with it,
so Apple hands back that version's recovery image.
"""
import os
import random
import urllib.request
from urllib.parse import urlparse

RECOVERY_ROOT = os.path.expanduser("~/Downloads/macOSRecovery")

UA = "InternetRecovery/1.0"
MLB_ZERO = "00000000000000000"

# name -> (board_id, mlb, os_type)
RECOVERY_BOARDS = {
    "Sierra":      ("Mac-77F17D7DA9285301", "00000000000J0DX00", "default"),
    "High Sierra": ("Mac-7BA5B2D9E42DDD94", "00000000000J80300", "default"),
    "Mojave":      ("Mac-7BA5B2DFE22DDD8C", "00000000000KXPG00", "default"),
    "Catalina":    ("Mac-00BE6ED71E35EB86", MLB_ZERO, "default"),
    "Big Sur":     ("Mac-42FD25EABCABB274", MLB_ZERO, "default"),
    "Monterey":    ("Mac-E43C1C25D4880AD6", MLB_ZERO, "default"),
    "Ventura":     ("Mac-B4831CEBD52A0C4C", MLB_ZERO, "default"),
    "Sonoma":      ("Mac-827FAC58A8FDFA22", MLB_ZERO, "default"),
    "Sequoia":     ("Mac-7BA5B2D9E42DDD94", MLB_ZERO, "latest"),
    "Tahoe":       ("Mac-CFF7D910A743CAAF", MLB_ZERO, "latest"),
}

VERSIONS = {
    "Sierra": "10.12", "High Sierra": "10.13", "Mojave": "10.14",
    "Catalina": "10.15", "Big Sur": "11", "Monterey": "12",
    "Ventura": "13", "Sonoma": "14", "Sequoia": "15", "Tahoe": "26",
}


def _hex(n):
    return "".join(random.choice("0123456789ABCDEF") for _ in range(n))


def _get_session():
    req = urllib.request.Request(
        "http://osrecovery.apple.com/",
        headers={"Host": "osrecovery.apple.com", "Connection": "close", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        for header in r.headers.get_all("Set-Cookie") or []:
            for part in header.split("; "):
                if part.startswith("session="):
                    return part
    raise RuntimeError("Apple osrecovery did not return a session cookie")


def get_image_info(name, attempts=3):
    """Ask Apple for the recovery image URL of one macOS version (osrecovery is flaky, so retry)."""
    last = None
    for _ in range(attempts):
        try:
            return _get_image_info(name)
        except Exception as e:
            last = e
    raise last


def _get_image_info(name):
    if name not in RECOVERY_BOARDS:
        raise ValueError(f"Unknown macOS version: {name}")
    board, mlb, os_type = RECOVERY_BOARDS[name]
    session = _get_session()

    body = "\n".join([
        f"cid={_hex(16)}",
        f"sn={mlb}",
        f"bid={board}",
        f"k={_hex(64)}",
        f"fg={_hex(64)}",
        f"os={os_type}",
    ])
    req = urllib.request.Request(
        "http://osrecovery.apple.com/InstallationPayload/RecoveryImage",
        data=body.encode(),
        headers={
            "Host": "osrecovery.apple.com",
            "Connection": "close",
            "User-Agent": UA,
            "Cookie": session,
            "Content-Type": "text/plain",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode()

    info = {}
    for line in text.splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            info[k.strip()] = v.strip()
    if "AU" not in info or "AT" not in info:
        raise RuntimeError(f"Unexpected answer from Apple for {name}:\n{text[:500]}")
    return info


class DownloadCancelled(RuntimeError):
    pass


def _download(url, token, dest, on_progress=None, cancel=None):
    host = urlparse(url).hostname
    req = urllib.request.Request(url, headers={
        "Host": host,
        "Connection": "close",
        "User-Agent": UA,
        "Cookie": f"AssetToken={token}",
    })
    tmp = dest + ".part"
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                if cancel is not None and cancel.is_set():
                    raise DownloadCancelled("Download cancelled")
                chunk = r.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if on_progress and total:
                    on_progress(int(done * 100 / total), done, total)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    os.replace(tmp, dest)
    return dest


def recovery_dir(name):
    return os.path.join(RECOVERY_ROOT, name)


def recovery_dmg(name):
    return os.path.join(recovery_dir(name), "BaseSystem.dmg")


def download_recovery(name, on_progress=None, cancel=None):
    """Download BaseSystem.dmg (+ chunklist) for one version. Returns the dmg path."""
    from .apple_tools import verify_chunklist

    info = get_image_info(name)
    d = recovery_dir(name)
    os.makedirs(d, exist_ok=True)
    chunklist = recovery_chunklist(name)
    have_chunklist = False
    if info.get("CU") and info.get("CT"):
        try:
            _download(info["CU"], info["CT"], chunklist)
            have_chunklist = True
        except Exception:
            pass  # chunklist is optional
    dmg = _download(info["AU"], info["AT"], recovery_dmg(name), on_progress, cancel)
    if have_chunklist:
        try:
            verify_chunklist(dmg, chunklist)
        except Exception:
            os.remove(dmg)
            raise
    return dmg


def recovery_chunklist(name):
    return os.path.join(recovery_dir(name), "BaseSystem.chunklist")


def is_verified(name):
    """True if the downloaded image matches Apple's chunklist; None if no chunklist."""
    from .apple_tools import verify_chunklist
    cl = recovery_chunklist(name)
    if not os.path.isfile(cl):
        return None
    try:
        return verify_chunklist(recovery_dmg(name), cl)
    except Exception:
        return False


def downloaded_versions():
    """[(name, dmg_path)] for every version already on disk."""
    out = []
    for name in RECOVERY_BOARDS:
        p = recovery_dmg(name)
        if os.path.isfile(p):
            out.append((name, p))
    return out


if __name__ == "__main__":
    import sys
    for n in sys.argv[1:] or list(RECOVERY_BOARDS):
        try:
            i = get_image_info(n)
            print(f"{n}: OK {i['AU'][:90]}")
        except Exception as e:
            print(f"{n}: FAIL {e}")
