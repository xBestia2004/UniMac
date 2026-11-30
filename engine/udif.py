"""
Pure-Python reader for Apple UDIF disk images (.dmg), enough to unpack
recovery BaseSystem.dmg on Linux without dmg2img.

Supports chunk types: zero, raw, ignore, ADC, zlib, bzip2, LZFSE (needs the
optional `pyliblzfse` module), LZMA.
"""
import bz2
import lzma
import os
import plistlib
import stat
import struct
import zlib

SECTOR = 512

KOLY = ">4sIIIQQQQQII16sII128sQQ120sII128sIQ12s"
MISH = ">4sIQQQII24sII128sI"
CHUNK = ">IIQQQQ"

T_ZERO, T_RAW, T_IGNORE = 0x00000000, 0x00000001, 0x00000002
T_ADC, T_ZLIB, T_BZ2, T_LZFSE, T_LZMA = 0x80000004, 0x80000005, 0x80000006, 0x80000007, 0x80000008
T_COMMENT, T_END = 0x7FFFFFFE, 0xFFFFFFFF

GUID_HFS = "48465300-0000-11AA-AA11-00306543ECAC"
GUID_APFS = "7C3457EF-0000-11AA-AA11-00306543ECAC"


def _adc_decompress(data, out_len):
    out = bytearray()
    i = 0
    n = len(data)
    while i < n and len(out) < out_len:
        b = data[i]
        if b & 0x80:  # literal run
            cnt = (b & 0x7F) + 1
            out += data[i + 1:i + 1 + cnt]
            i += 1 + cnt
        elif b & 0x40:  # 3-byte copy
            cnt = (b & 0x3F) + 4
            off = (data[i + 1] << 8) | data[i + 2]
            i += 3
            for _ in range(cnt):
                out.append(out[-off - 1])
        else:  # 2-byte copy
            cnt = ((b & 0x3F) >> 2) + 3
            off = ((b & 0x03) << 8) | data[i + 1]
            i += 2
            for _ in range(cnt):
                out.append(out[-off - 1])
    return bytes(out)


_ZERO_MB = bytes(1024 * 1024)


def _zeros(n):
    while n > 0:
        k = min(n, len(_ZERO_MB))
        yield _ZERO_MB[:k]
        n -= k


def _lzfse(data):
    try:
        import liblzfse
    except ImportError:
        raise RuntimeError(
            "This image uses LZFSE compression. Install it with: pip install --user pyliblzfse"
        )
    return liblzfse.decompress(data)


class Partition:
    def __init__(self, index, name, first_sector, sector_count, chunks):
        self.index = index
        self.name = name
        self.first_sector = first_sector
        self.sector_count = sector_count
        self.chunks = chunks  # (type, sector, count, comp_off, comp_len), sector relative to partition

    @property
    def size(self):
        return self.sector_count * SECTOR

    @property
    def kind(self):
        n = self.name
        if "Apple_HFS" in n:
            return "hfs"
        if "Apple_APFS" in n or "7C3457EF" in n.upper():
            return "apfs"
        return "other"

    @property
    def gpt_type(self):
        return GUID_APFS if self.kind == "apfs" else GUID_HFS

    def __repr__(self):
        return f"<Partition {self.index} {self.name!r} {self.size / 1e6:.0f} MB>"


class UDIFImage:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            f.seek(-512, os.SEEK_END)
            koly = struct.unpack(KOLY, f.read(512))
            if koly[0] != b"koly":
                raise ValueError(f"{path} is not a UDIF .dmg image")
            self.data_fork_offset = koly[5]
            xml_off, xml_len = koly[15], koly[16]
            self.sector_count = koly[22]
            f.seek(xml_off)
            plist = plistlib.loads(f.read(xml_len))

        self.partitions = []
        for i, entry in enumerate(plist["resource-fork"]["blkx"]):
            raw = entry["Data"]
            m = struct.unpack(MISH, raw[:204])
            if m[0] != b"mish":
                continue
            first, count, data_off, nchunks = m[2], m[3], m[4], m[11]
            chunks = []
            for c in range(nchunks):
                t, _, sec, cnt, coff, clen = struct.unpack(CHUNK, raw[204 + c * 40:244 + c * 40])
                if t in (T_COMMENT, T_END):
                    continue
                chunks.append((t, sec, cnt, data_off + coff, clen))
            self.partitions.append(Partition(i, entry.get("Name", ""), first, count, chunks))

    def volume(self):
        """The partition holding the bootable macOS volume."""
        for kind in ("hfs", "apfs"):
            cands = [p for p in self.partitions if p.kind == kind]
            if cands:
                return max(cands, key=lambda p: p.size)
        big = [p for p in self.partitions if p.size > 100 * 1024 * 1024]
        if len(big) == 1:
            return big[0]
        raise RuntimeError(f"No macOS volume found in {self.path}: {self.partitions}")

    def _chunk_bytes(self, f, t, cnt, coff, clen):
        out_len = cnt * SECTOR
        if t in (T_ZERO, T_IGNORE):
            return None
        f.seek(self.data_fork_offset + coff)
        data = f.read(clen)
        if t == T_RAW:
            return data
        if t == T_ZLIB:
            return zlib.decompress(data)
        if t == T_BZ2:
            return bz2.decompress(data)
        if t == T_LZMA:
            return lzma.decompress(data)
        if t == T_ADC:
            return _adc_decompress(data, out_len)
        if t == T_LZFSE:
            return _lzfse(data)
        raise RuntimeError(f"Unsupported DMG chunk type 0x{t:08X}")

    def _write_parts(self, parts, out, base_sector, on_progress, sparse):
        total = sum(p.sector_count for p in parts) or 1
        done = 0
        zero_mb = bytes(1024 * 1024)
        with open(self.path, "rb") as f:
            for p in parts:
                for t, sec, cnt, coff, clen in p.chunks:
                    pos = (p.first_sector - base_sector + sec) * SECTOR
                    data = self._chunk_bytes(f, t, cnt, coff, clen)
                    out.seek(pos)
                    if data is None:
                        if not sparse:
                            left = cnt * SECTOR
                            while left:
                                n = min(left, len(zero_mb))
                                out.write(zero_mb[:n])
                                left -= n
                    else:
                        out.write(data[:cnt * SECTOR])
                    done += cnt
                    if on_progress:
                        on_progress(int(done * 100 / total))

    def iter_volume(self, p=None):
        """
        Yield the macOS volume as consecutive byte blocks from its first
        sector (zero chunks come out as zero bytes, gaps are zero-filled).
        Used by the cross-platform USB writer for raw devices.
        """
        p = p or self.volume()
        cursor = 0  # sectors into the partition
        with open(self.path, "rb") as f:
            for t, sec, cnt, coff, clen in sorted(p.chunks, key=lambda c: c[1]):
                if sec < cursor:
                    continue  # overlapping chunk; already written
                if sec > cursor:
                    yield from _zeros((sec - cursor) * SECTOR)
                data = self._chunk_bytes(f, t, cnt, coff, clen)
                if data is None:
                    yield from _zeros(cnt * SECTOR)
                else:
                    data = data[:cnt * SECTOR]
                    yield data.ljust(cnt * SECTOR, b"\0")
                cursor = sec + cnt
        if cursor < p.sector_count:
            yield from _zeros((p.sector_count - cursor) * SECTOR)

    def extract_volume(self, dest, on_progress=None):
        """Write only the macOS volume to dest (a block device or a file)."""
        p = self.volume()
        is_dev = os.path.exists(dest) and stat.S_ISBLK(os.stat(dest).st_mode)
        with open(dest, "r+b" if is_dev else "wb") as out:
            if is_dev:
                out.seek(0, os.SEEK_END)
                if out.tell() < p.size:
                    raise RuntimeError(f"{dest} is smaller than the volume ({p.size} bytes)")
            self._write_parts([p], out, p.first_sector, on_progress, sparse=not is_dev)
            if not is_dev:
                out.truncate(p.size)
            out.flush()
            os.fsync(out.fileno())
        return p

    def extract_disk(self, dest, on_progress=None):
        """Write the full raw disk image (all partitions) to a file, like dmg2img."""
        with open(dest, "wb") as out:
            self._write_parts(self.partitions, out, 0, on_progress, sparse=True)
            out.truncate(self.sector_count * SECTOR)
        return dest


if __name__ == "__main__":
    import sys
    img = UDIFImage(sys.argv[1])
    for p in img.partitions:
        print(p, p.kind)
    print("volume:", img.volume())
    if len(sys.argv) > 2:
        img.extract_volume(sys.argv[2], lambda pct: print(f"\r{pct}%", end=""))
        print()
