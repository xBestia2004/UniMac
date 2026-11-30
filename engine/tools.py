"""
Which helper tools this computer has, for the Tools page and for features
that light up only when a tool exists (e.g. qemu-img for VM formats).
"""
import os
import shutil
from dataclasses import dataclass

from .platform_info import IS_MAC, IS_LINUX, IS_WINDOWS


@dataclass
class Tool:
    key: str
    name: str
    purpose: str
    path: str = ""
    required: bool = False
    hint: str = ""

    @property
    def ok(self):
        return bool(self.path)


def _which(*names):
    for n in names:
        if os.path.isabs(n):
            if os.path.exists(n):
                return n
            continue
        p = shutil.which(n)
        if p:
            return p
    return ""


def _qemu_hint():
    if IS_MAC:
        return "brew install qemu"
    if IS_WINDOWS:
        return "winget install SoftwareFreedomConservancy.QEMU"
    return "sudo pacman -S qemu-img  ·  sudo apt install qemu-utils"


def qemu_img():
    extra = [r"C:\Program Files\qemu\qemu-img.exe"] if IS_WINDOWS else []
    return _which("qemu-img", *extra)


def detect_tools():
    tools = []
    if IS_MAC:
        tools += [
            Tool("softwareupdate", "softwareupdate", "tool.softwareupdate",
                 _which("/usr/sbin/softwareupdate"), True),
            Tool("diskutil", "diskutil", "tool.diskutil", _which("/usr/sbin/diskutil"), True),
            Tool("hdiutil", "hdiutil", "tool.hdiutil", _which("/usr/bin/hdiutil"), True),
            Tool("asr", "asr", "tool.asr", _which("/usr/sbin/asr")),
        ]
    if IS_LINUX:
        tools += [
            Tool("pkexec", "pkexec (polkit)", "tool.pkexec", _which("pkexec"), True,
                 "sudo pacman -S polkit"),
            Tool("lsblk", "lsblk", "tool.lsblk", _which("lsblk"), True, "util-linux"),
            Tool("wipefs", "wipefs", "tool.wipefs", _which("wipefs"), True, "util-linux"),
            Tool("partprobe", "partprobe", "tool.partprobe", _which("partprobe"), False, "parted"),
        ]
    if IS_WINDOWS:
        tools += [
            Tool("powershell", "PowerShell", "tool.powershell", _which("powershell"), True),
            Tool("diskpart", "diskpart", "tool.diskpart", _which("diskpart"), True),
        ]
    tools.append(Tool("qemu-img", "qemu-img", "tool.qemu", qemu_img(), False, _qemu_hint()))
    try:
        import liblzfse  # noqa: F401
        lz = "python: liblzfse"
    except ImportError:
        lz = ""
    tools.append(Tool("lzfse", "LZFSE", "tool.lzfse", lz, False, "pip install pyliblzfse"))
    return tools
