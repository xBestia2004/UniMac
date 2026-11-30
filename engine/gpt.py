"""
Minimal GPT (GUID Partition Table) builder in pure Python.

Used by the USB writer on Linux and Windows so partitioning needs no
parted / diskpart: we lay the partitions out ourselves and write a
protective MBR, the primary GPT and the backup GPT straight to the disk.
"""
import struct
import uuid
import zlib

MIB = 1024 * 1024
ENTRY_COUNT = 128
ENTRY_SIZE = 128
ENTRIES_BYTES = ENTRY_COUNT * ENTRY_SIZE  # 16 KiB


class GptPartition:
    def __init__(self, name, type_guid, offset, size):
        self.name = name
        self.type_guid = type_guid
        self.offset = offset  # bytes from start of disk, MiB aligned
        self.size = size      # bytes, MiB multiple
        self.unique_guid = str(uuid.uuid4()).upper()


def layout(volumes, disk_size, lbs=512, align=MIB):
    """
    volumes: [(name, type_guid, volume_bytes)]
    Returns [GptPartition] packed from 1 MiB, each rounded up to `align`.
    Raises if the disk is too small (keeps the last MiB free for the backup GPT).
    """
    parts = []
    pos = align
    for name, guid, vol_bytes in volumes:
        size = -(-vol_bytes // align) * align
        parts.append(GptPartition(name, guid, pos, size))
        pos += size
    need = pos + align
    if need > disk_size:
        raise RuntimeError(
            f"Drive too small: needs {need / 1e9:.2f} GB, has {disk_size / 1e9:.2f} GB")
    return parts


def _entries(parts, lbs):
    buf = bytearray(ENTRIES_BYTES)
    for i, p in enumerate(parts):
        name = p.name.encode("utf-16-le")[:72].ljust(72, b"\0")
        first = p.offset // lbs
        last = (p.offset + p.size) // lbs - 1
        struct.pack_into(
            "<16s16sQQQ72s", buf, i * ENTRY_SIZE,
            uuid.UUID(p.type_guid).bytes_le,
            uuid.UUID(p.unique_guid).bytes_le,
            first, last, 0, name,
        )
    return bytes(buf)


def _header(current, backup, first_usable, last_usable, disk_guid, entries_lba, entries_crc, lbs):
    fields = [
        b"EFI PART", 0x00010000, 92, 0, 0,
        current, backup, first_usable, last_usable,
        uuid.UUID(disk_guid).bytes_le, entries_lba,
        ENTRY_COUNT, ENTRY_SIZE, entries_crc,
    ]
    fmt = "<8sIIIIQQQQ16sQIII"
    raw = struct.pack(fmt, *fields)
    crc = zlib.crc32(raw) & 0xFFFFFFFF
    fields[3] = crc
    return struct.pack(fmt, *fields).ljust(lbs, b"\0")


def _protective_mbr(total_lbas, lbs):
    mbr = bytearray(lbs)
    size = min(total_lbas - 1, 0xFFFFFFFF)
    struct.pack_into("<B3sB3sII", mbr, 446, 0, b"\x00\x02\x00", 0xEE, b"\xff\xff\xff", 1, size)
    mbr[510], mbr[511] = 0x55, 0xAA
    return bytes(mbr)


def build(parts, disk_size, lbs=512):
    """
    Returns [(offset, bytes)] to write: protective MBR + primary GPT at the
    start, backup entries + backup header at the end of the disk.
    """
    total = disk_size // lbs
    last_lba = total - 1
    entry_lbas = ENTRIES_BYTES // lbs
    first_usable = 2 + entry_lbas
    last_usable = last_lba - entry_lbas - 1
    disk_guid = str(uuid.uuid4()).upper()

    entries = _entries(parts, lbs)
    ecrc = zlib.crc32(entries) & 0xFFFFFFFF
    backup_entries_lba = last_lba - entry_lbas

    primary = _header(1, last_lba, first_usable, last_usable, disk_guid, 2, ecrc, lbs)
    backup = _header(last_lba, 1, first_usable, last_usable, disk_guid, backup_entries_lba, ecrc, lbs)

    head = _protective_mbr(total, lbs) + primary + entries
    return [
        (0, head),
        (backup_entries_lba * lbs, entries + backup),
    ]
