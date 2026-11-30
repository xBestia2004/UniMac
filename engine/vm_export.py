"""
Disk images for virtual machines.

Recovery (Linux / Windows): BaseSystem.dmg -> raw .img (pure Python), then
qemu-img turns it into VMDK (VMware), VHDX (Hyper-V), QCOW2 (Proxmox, UTM,
QEMU) or VDI (VirtualBox) when qemu-img is installed.
macOS with a full installer: the engine's hdiutil ISO pipeline.
"""
import os
import re
import subprocess

from .tools import qemu_img
from .udif import UDIFImage

FORMATS = {
    "img": ("Raw (.img)", None),
    "vmdk": ("VMware (.vmdk)", "vmdk"),
    "vhdx": ("Hyper-V (.vhdx)", "vhdx"),
    "qcow2": ("Proxmox / QEMU / UTM (.qcow2)", "qcow2"),
    "vdi": ("VirtualBox (.vdi)", "vdi"),
}


def export_recovery(dmg_path, name, fmt, output_dir, on_progress=None, on_log=None):
    """Returns the path of the created image."""
    on_progress = on_progress or (lambda pct: None)
    on_log = on_log or (lambda s: None)
    base = f"macOS_{name.replace(' ', '_')}_Recovery"
    raw = os.path.join(output_dir, base + ".img")

    on_log(f"Unpacking {os.path.basename(dmg_path)} → {raw}")
    split = 100 if fmt == "img" else 50
    UDIFImage(dmg_path).extract_disk(raw, lambda p: on_progress(p * split // 100))
    if fmt == "img":
        on_progress(100)
        return raw

    qemu = qemu_img()
    if not qemu:
        raise RuntimeError("qemu-img is not installed; only .img is available")
    target_fmt = FORMATS[fmt][1]
    dest = os.path.join(output_dir, f"{base}.{fmt}")
    cmd = [qemu, "convert", "-p", "-f", "raw", "-O", target_fmt, raw, dest]
    on_log("$ " + " ".join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    buf = ""
    while True:
        ch = proc.stdout.read(1)
        if not ch:
            break
        if ch in "\r\n":
            m = re.search(r"\((\d+(?:\.\d+)?)/100%\)", buf)
            if m:
                on_progress(50 + int(float(m.group(1))) // 2)
            elif buf.strip():
                on_log(buf.strip())
            buf = ""
        else:
            buf += ch
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"qemu-img failed (code {proc.returncode})")
    os.remove(raw)
    on_progress(100)
    return dest
