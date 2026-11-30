"""
UniMac USB writer for Linux and Windows. Runs with administrator rights
(pkexec on Linux, UAC on Windows; the GUI starts it, see engine/elevate.py).

Erases the target USB disk, lays out one GPT partition per macOS version with
the right Apple type GUID, writes each recovery volume (from BaseSystem.dmg)
raw into its partition, then writes the partition table itself. Partitioning
is done in pure Python (engine/gpt.py), so no parted or diskpart is needed for
it. Mac firmware boots these partitions from the Option (Alt) boot picker; the
recovery then downloads the full macOS over the network.

Usage:
  usb_writer.py --job job.json
  usb_writer.py --device /dev/sdX "Big Sur=/path/BaseSystem.dmg" ...

job.json: {"device": "/dev/sdX" | "\\\\.\\PhysicalDrive2",
           "items": [{"name": "Big Sur", "path": ".../BaseSystem.dmg"}],
           "log": "optional path; protocol lines are appended there too"}

Output protocol (one per line on stdout, and in the log file if given):
  @P <percent> <message>   progress
  @D <name>                one version finished
  @L <text>                log line
  @E <message>             fatal error
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

try:  # imported as engine.usb_writer (packaged app)
    from . import gpt
    from .udif import UDIFImage
except ImportError:  # run as a plain script by pkexec / UAC
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpt  # noqa: E402
    from udif import UDIFImage  # noqa: E402

IS_WINDOWS = sys.platform.startswith("win")
MIB = 1024 * 1024
CHUNK = 4 * MIB
LOG_FILE = None
CANCEL_FILE = None


def out(tag, text):
    line = f"{tag} {text}"
    try:
        print(line, flush=True)
    except Exception:
        pass  # no console when started elevated on Windows
    if LOG_FILE:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def run(cmd, check=True, stdin=None):
    out("@L", "$ " + " ".join(cmd))
    kw = {"creationflags": 0x08000000} if IS_WINDOWS else {}  # CREATE_NO_WINDOW
    p = subprocess.run(cmd, capture_output=True, text=True, input=stdin, **kw)
    for line in (p.stdout + p.stderr).splitlines():
        if line.strip():
            out("@L", line.strip())
    if check and p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd)}")
    return p.stdout


# ---------------------------------------------------------------------------
# Linux backend
# ---------------------------------------------------------------------------
class LinuxDisk:
    SYSTEM_MOUNTS = {"/", "/boot", "/boot/efi", "/efi", "/home", "/usr", "/var", "[SWAP]"}

    def __init__(self, dev):
        self.dev = dev
        self.info = None

    def _lsblk(self):
        p = subprocess.run(["lsblk", "-J", "-b", "-o",
                            "NAME,PATH,SIZE,TYPE,TRAN,RM,HOTPLUG,LOG-SEC,MOUNTPOINTS", self.dev],
                           capture_output=True, text=True, check=True)
        return json.loads(p.stdout)["blockdevices"][0]

    @staticmethod
    def _walk(node):
        yield node
        for c in node.get("children") or []:
            yield from LinuxDisk._walk(c)

    def inspect(self):
        info = self._lsblk()
        if info["type"] != "disk":
            raise RuntimeError(f"{self.dev} is not a whole disk")
        if not (info.get("tran") == "usb" or info.get("rm") or info.get("hotplug")):
            raise RuntimeError(f"{self.dev} is not a USB/removable disk; refusing to erase it")
        for n in self._walk(info):
            for mp in n.get("mountpoints") or []:
                if mp in self.SYSTEM_MOUNTS:
                    raise RuntimeError(f"{n['path']} is mounted at {mp}; refusing to erase a system disk")
        self.info = info
        return int(info["size"]), int(info.get("log-sec") or 512)

    def wipe(self):
        for n in self._walk(self.info):
            for mp in n.get("mountpoints") or []:
                if mp:
                    run(["umount", "-l", n["path"]], check=False)
        for n in reversed(list(self._walk(self.info))[1:]):
            run(["wipefs", "-a", n["path"]], check=False)
        run(["wipefs", "-a", self.dev])

    def path(self):
        return self.dev

    def finish(self):
        run(["sync"], check=False)
        run(["blockdev", "--rereadpt", self.dev], check=False)
        run(["partprobe", self.dev], check=False)
        run(["udevadm", "settle"], check=False)


# ---------------------------------------------------------------------------
# Windows backend
# ---------------------------------------------------------------------------
class WindowsDisk:
    OK_BUS = {"USB", "SD", "MMC"}

    def __init__(self, dev):
        m = re.search(r"PhysicalDrive(\d+)$", dev, re.I) or re.fullmatch(r"(\d+)", dev)
        if not m:
            raise RuntimeError(f"Not a Windows physical drive: {dev}")
        self.number = int(m.group(1))
        self.dev = rf"\\.\PhysicalDrive{self.number}"

    def _ps(self, script):
        return run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script])

    def _diskpart(self, lines):
        fd, script = tempfile.mkstemp(suffix=".txt", text=True)
        with os.fdopen(fd, "w") as f:
            f.write("\n".join([f"select disk {self.number}"] + lines) + "\n")
        try:
            return run(["diskpart", "/s", script])
        finally:
            os.unlink(script)

    def inspect(self):
        raw = self._ps(
            f"Get-Disk -Number {self.number} | Select-Object Number,FriendlyName,Size,"
            "BusType,IsBoot,IsSystem,LogicalSectorSize | ConvertTo-Json -Compress")
        d = json.loads(raw)
        bus = str(d.get("BusType"))
        # BusType can come back as an enum number on older PowerShell (7 = USB, 12 = SD, 13 = MMC)
        bus = {"7": "USB", "12": "SD", "13": "MMC"}.get(bus, bus).upper()
        if d.get("IsBoot") or d.get("IsSystem"):
            raise RuntimeError(f"Disk {self.number} is a boot/system disk; refusing to erase it")
        if bus not in self.OK_BUS:
            raise RuntimeError(f"Disk {self.number} ({d.get('FriendlyName')}) is on bus {bus}, "
                               "not USB/SD; refusing to erase it")
        return int(d["Size"]), int(d.get("LogicalSectorSize") or 512)

    def wipe(self):
        # clean removes every partition, so Windows holds no volume locks on the disk
        self._diskpart(["attributes disk clear readonly noerr", "online disk noerr", "clean"])
        time.sleep(2)

    def path(self):
        return self.dev

    def finish(self):
        try:
            self._diskpart(["rescan"])
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Raw device I/O
# ---------------------------------------------------------------------------
class RawDevice:
    """Raw disk handle. All offsets and lengths stay sector aligned (Windows needs it)."""

    def __init__(self, path, lbs):
        self.lbs = lbs
        self.fd = os.open(path, os.O_RDWR | getattr(os, "O_BINARY", 0))

    def pwrite(self, offset, data):
        if len(data) % self.lbs:
            data = data + bytes(self.lbs - len(data) % self.lbs)
        os.lseek(self.fd, offset, os.SEEK_SET)
        view = memoryview(data)
        while view:
            n = os.write(self.fd, view)
            if n <= 0:
                raise IOError(f"Short write at offset {offset}")
            view = view[n:]

    def close(self):
        try:
            os.fsync(self.fd)
        except OSError:
            pass
        os.close(self.fd)


class Cancelled(RuntimeError):
    pass


def check_cancel():
    if CANCEL_FILE and os.path.exists(CANCEL_FILE):
        raise Cancelled("Cancelled by user")


def stream(dev, offset, blocks, total, on_pct):
    buf = bytearray()
    pos = offset
    done = 0
    last = -1
    for b in blocks:
        buf += b
        while len(buf) >= CHUNK:
            check_cancel()
            dev.pwrite(pos, bytes(buf[:CHUNK]))
            del buf[:CHUNK]
            pos += CHUNK
            done += CHUNK
            pct = min(100, done * 100 // max(total, 1))
            if pct != last:
                last = pct
                on_pct(pct)
    if buf:
        dev.pwrite(pos, bytes(buf))
    on_pct(100)


def parse_args(argv):
    """Returns (device, items, expect_size)."""
    global LOG_FILE, CANCEL_FILE
    if len(argv) == 2 and argv[0] == "--job":
        with open(argv[1], encoding="utf-8") as f:
            job = json.load(f)
        LOG_FILE = job.get("log")
        CANCEL_FILE = job.get("cancel_file")
        return job["device"], [(i["name"], i["path"]) for i in job["items"]], job.get("expect_size")
    if len(argv) >= 3 and argv[0] == "--device":
        return argv[1], [tuple(s.split("=", 1)) for s in argv[2:]], None
    raise SystemExit("usage: usb_writer.py --job job.json | --device DEV 'Name=/path/BaseSystem.dmg' ...")


def main(argv):
    device, items, expect_size = parse_args(argv)

    if IS_WINDOWS:
        import ctypes
        if not ctypes.windll.shell32.IsUserAnAdmin():
            out("@E", "The USB writer must run as Administrator")
            return 1
    elif os.geteuid() != 0:
        out("@E", "The USB writer must run as root")
        return 1

    try:
        jobs = []
        for name, path in items:
            img = UDIFImage(path)
            jobs.append((name, img, img.volume()))
        if not jobs:
            raise RuntimeError("No installers given")

        disk = WindowsDisk(device) if IS_WINDOWS else LinuxDisk(device)
        out("@P", f"2 Checking {device}")
        size, lbs = disk.inspect()
        if expect_size and int(expect_size) != size:
            raise RuntimeError(
                f"{device} is now {size / 1e9:.1f} GB, but you picked a {int(expect_size) / 1e9:.1f} GB drive. "
                "The drive was swapped; nothing was erased.")
        parts = gpt.layout([(f"Install macOS {n}", v.gpt_type, v.size) for n, _, v in jobs], size, lbs)
        out("@L", f"Disk {size / 1e9:.1f} GB, {lbs}-byte sectors, {len(parts)} partition(s)")

        check_cancel()  # last moment to stop with the drive untouched
        out("@P", "5 Erasing disk")
        disk.wipe()

        dev = RawDevice(disk.path(), lbs)
        try:
            # Clear old signatures at both ends before anything else
            dev.pwrite(0, bytes(MIB))
            dev.pwrite(size - MIB, bytes(MIB))

            span = 85 / len(jobs)
            for i, ((name, img, vol), part) in enumerate(zip(jobs, parts)):
                base = 10 + i * span
                out("@P", f"{int(base)} Writing {name}")

                def prog(pct, base=base, name=name):
                    out("@P", f"{int(base + span * pct / 100)} Writing {name}… {pct}%")

                stream(dev, part.offset, img.iter_volume(vol), vol.size, prog)
                out("@D", name)

            # Partition table last, so the OS does not auto-mount half-written volumes
            out("@P", "96 Writing partition table")
            for off, data in gpt.build(parts, size, lbs):
                dev.pwrite(off, data)
        finally:
            dev.close()

        out("@P", "98 Finishing")
        disk.finish()
        out("@P", "100 Done")
        return 0
    except Exception as e:
        out("@E", str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
