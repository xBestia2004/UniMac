"""
Apple's own tools and formats, used where they exist.

- softwareupdate (macOS 10.15+): lists and downloads full "Install macOS"
  apps straight from Apple, the official way.
- .chunklist (every platform): Apple's integrity manifest that ships next to
  recovery images; every chunk of BaseSystem.dmg is checked against its
  SHA-256 before we trust the file.
"""
import hashlib
import os
import re
import struct
import subprocess

from .platform_info import IS_MAC

# ---------------------------------------------------------------------------
# softwareupdate
# ---------------------------------------------------------------------------
_FULL_RE = re.compile(r"Title:\s*(?P<title>[^,]+),\s*Version:\s*(?P<version>[^,]+),"
                      r"\s*Size:\s*(?P<size>\d+)\s*KiB?,\s*Build:\s*(?P<build>[^,\s]+)")


def softwareupdate_available() -> bool:
    return IS_MAC and os.path.exists("/usr/sbin/softwareupdate")


def list_full_installers():
    """[{title, version, size_bytes, build}] that Apple offers for this Mac (newest first)."""
    if not softwareupdate_available():
        return []
    p = subprocess.run(["/usr/sbin/softwareupdate", "--list-full-installers"],
                       capture_output=True, text=True, timeout=120)
    out = []
    for m in _FULL_RE.finditer(p.stdout):
        out.append({
            "title": m["title"].strip(),
            "version": m["version"].strip(),
            "size_bytes": int(m["size"]) * 1024,
            "build": m["build"].strip(),
        })
    return out


def fetch_full_installer(version, on_progress=None, on_log=None, cancel=None):
    """
    Download "Install macOS X.app" into /Applications with softwareupdate.
    on_progress(pct) gets the percentage softwareupdate prints.
    cancel: threading.Event; setting it terminates softwareupdate.
    """
    import threading

    if not softwareupdate_available():
        raise RuntimeError("softwareupdate is only available on macOS")
    cmd = ["/usr/sbin/softwareupdate", "--fetch-full-installer", "--full-installer-version", version]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    if cancel is not None:
        def watch():
            while proc.poll() is None:
                if cancel.wait(0.3):
                    proc.terminate()
                    return
        threading.Thread(target=watch, daemon=True).start()
    buf = ""
    while True:
        ch = proc.stdout.read(1)
        if not ch:
            break
        if ch in "\r\n":
            line = buf.strip()
            buf = ""
            if not line:
                continue
            m = re.search(r"(\d+(?:\.\d+)?)%", line)
            if m and on_progress:
                on_progress(int(float(m.group(1))))
            elif on_log:
                on_log(line)
        else:
            buf += ch
    proc.wait()
    if cancel is not None and cancel.is_set():
        raise RuntimeError("Download cancelled")
    if proc.returncode != 0:
        raise RuntimeError(f"softwareupdate failed (code {proc.returncode})")


# ---------------------------------------------------------------------------
# Chunklist verification
# ---------------------------------------------------------------------------
CNKL_HEADER = "<4sIBBBxQQQ"  # magic, header size, version, chunk method, sig method, pad, count, offset, sig offset


def read_chunklist(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, hsize, _ver, method, _sig, count, offset, _sigoff = struct.unpack_from(CNKL_HEADER, data, 0)
    if magic != b"CNKL" or method != 1:
        raise ValueError(f"{path} is not an Apple chunklist")
    chunks = []
    for i in range(count):
        size, digest = struct.unpack_from("<I32s", data, offset + i * 36)
        chunks.append((size, digest))
    return chunks


def verify_chunklist(dmg_path, chunklist_path, on_progress=None):
    """True when every chunk of the dmg matches Apple's SHA-256. Raises on mismatch."""
    chunks = read_chunklist(chunklist_path)
    total = sum(s for s, _ in chunks) or 1
    done = 0
    with open(dmg_path, "rb") as f:
        for i, (size, digest) in enumerate(chunks):
            data = f.read(size)
            if len(data) != size or hashlib.sha256(data).digest() != digest:
                raise RuntimeError(f"{os.path.basename(dmg_path)}: chunk {i} does not match Apple's checksum")
            done += size
            if on_progress:
                on_progress(int(done * 100 / total))
        if f.read(1):
            raise RuntimeError(f"{os.path.basename(dmg_path)} is longer than its chunklist")
    return True
