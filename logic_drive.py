import json
import subprocess
import sys
import plistlib


def detect_drives():
    if sys.platform.startswith("linux"):
        return _detect_drives_linux()
    if sys.platform.startswith("win"):
        return _detect_drives_windows()
    return _detect_drives_macos()


def _detect_drives_windows():
    """USB / SD disks from Get-Disk, never the boot or system disk."""
    script = (
        "$ErrorActionPreference='SilentlyContinue';"
        "@(Get-Disk | Where-Object { -not $_.IsBoot -and -not $_.IsSystem } | ForEach-Object {"
        " $l = (Get-Partition -DiskNumber $_.Number | Where-Object DriveLetter |"
        "  Select-Object -First 1 -ExpandProperty DriveLetter);"
        " [pscustomobject]@{Number=$_.Number; Name=$_.FriendlyName; Size=$_.Size;"
        "  Bus=[string]$_.BusType; Letter=[string]$l} }) | ConvertTo-Json -Compress"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, check=True, creationflags=0x08000000,
        )
        data = json.loads(result.stdout or "[]")
    except Exception as e:
        print("detect_drives() failed:", e)
        return []
    if isinstance(data, dict):
        data = [data]

    drives = []
    for d in data:
        bus = {"7": "USB", "12": "SD", "13": "MMC"}.get(str(d.get("Bus")), str(d.get("Bus"))).upper()
        if bus not in ("USB", "SD", "MMC"):
            continue
        size = int(d.get("Size") or 0)
        if size <= 0:
            continue
        letter = d.get("Letter") or ""
        drives.append({
            "device": rf"\\.\PhysicalDrive{d['Number']}",
            "name": (d.get("Name") or f"Disk {d['Number']}").strip(),
            "size_bytes": size,
            "type": bus,
            "mount_point": f"{letter}:\\" if letter else None,
        })
    return drives


def _detect_drives_linux():
    """USB / removable whole disks from lsblk."""
    try:
        result = subprocess.run(
            ["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,TYPE,TRAN,RM,HOTPLUG,MODEL,MOUNTPOINTS"],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(result.stdout)
    except Exception as e:
        print("detect_drives() failed:", e)
        return []

    drives = []
    for d in data.get("blockdevices", []):
        if d.get("type") != "disk":
            continue
        if not (d.get("tran") == "usb" or d.get("rm") or d.get("hotplug")):
            continue
        size = int(d.get("size") or 0)
        if size <= 0:
            continue
        mount_point = None
        for c in d.get("children") or []:
            for mp in c.get("mountpoints") or []:
                if mp:
                    mount_point = mp
                    break
        drives.append({
            "device": d["path"],
            "name": (d.get("model") or d["name"]).strip(),
            "size_bytes": size,
            "type": (d.get("tran") or "removable").upper(),
            "mount_point": mount_point,
        })
    return drives


def _detect_drives_macos():
    try:
        result = subprocess.run(
            ["diskutil", "list", "-plist"],
            capture_output=True,
            text=False,
            check=True
        )
        plist = plistlib.loads(result.stdout)
    except Exception as e:
        print("detect_drives() failed:", e)
        return []

    drives = []

    for item in plist.get("AllDisksAndPartitions", []):
        device_id = item.get("DeviceIdentifier")
        if not device_id:
            continue

        device = f"/dev/{device_id}"

        # We will store the FIRST mounted partition under /Volumes
        mount_point = None

        for part in item.get("Partitions", []):
            mount = part.get("MountPoint", "")
            if mount.startswith("/Volumes/"):
                mount_point = mount
                break

        if not mount_point:
            continue

        size = item.get("Size", 0)
        name = item.get("VolumeName") or device_id

        if size > 0:
            drives.append({
                "device": device,
                "name": name,
                "size_bytes": size,
                "type": "USB",
                "mount_point": mount_point,   # ← THIS IS THE CORRECT ONE
            })

    return drives

