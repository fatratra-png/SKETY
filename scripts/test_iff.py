#!/usr/bin/env python3
"""Self-check of iff.py on a synthetic .iff (no game file needed)."""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import iff  # noqa: E402


def zrec(data):
    z = zlib.compress(data)
    return b"ZLIB" + struct.pack(">III", len(data), 16 + len(z), 0) + z


def make(pixels, comment=b"EDITED WITH RED MCE\0\0\0"):
    meta = bytearray(240)
    meta[8:12] = b"DXT5"
    struct.pack_into("<HH", meta, 0x68, 8, 8)
    p0, p1 = zrec(bytes(meta)), zrec(pixels)
    table_at = 0x20 + len(comment)
    header_size = table_at + 64 + 19
    head = bytearray(header_size)
    head[:4] = iff.MAGIC
    struct.pack_into("<IIIII", head, 0x10, 2, 0x23, 1, len(comment), 0)
    head[0x04:0x08] = struct.pack("<I", header_size)
    head[0x20:table_at] = comment
    struct.pack_into("<8I", head, table_at, 7, 7, 16, 240, 5, header_size, len(p0), 0)
    struct.pack_into("<8I", head, table_at + 32, 9, 9, 16, len(pixels), 5,
                     header_size + len(p0), len(p1), 0)
    end = header_size + len(p0) + len(p1)
    struct.pack_into(">I", head, 8, end)
    return bytes(head) + p0 + p1 + b"TRAILER"


# 8x8 DXT5: 64 + 16 + 16 + 16 bytes (4 mips)
old, new = b"\x01" * 112, b"\x02" * 112
d = make(old)
pools, fourcc, w, h, mips, pixels = iff.texture(d)
assert (fourcc, w, h, mips, pixels) == ("DXT5", 8, 8, 4, old)
out = iff.replace_pixels(d, pools, new)
assert iff.texture(out)[5] == new
assert out.endswith(b"TRAILER")
assert iff.pool_bytes(out, iff.parse(out)[0]) == iff.pool_bytes(d, pools[0])
assert iff.texture(make(old, comment=b""))[5] == old  # native files: no comment
try:
    iff.texture(b"nope" + d[4:])
    raise AssertionError("bad magic accepted")
except ValueError:
    pass
# Logo pack: records found by CRC32 of the name, replaced in place.
def record(name, px):
    meta = bytearray(240)
    struct.pack_into("<I", meta, 0, zlib.crc32(name))
    meta[8:12] = meta[0x1C:0x20] = b"DXT5"
    struct.pack_into("<HH", meta, 0x68, 8, 8)
    return bytes(meta) + px


pack = record(b"logo001", old) + record(b"logo510", old)
off, fourcc, w, h, mips, size = iff.pack_find(pack, "logo510")
assert (off, fourcc, w, h, mips, size) == (352, b"DXT5", 8, 8, 4, 112)
try:
    iff.pack_find(pack, "logo999")
    raise AssertionError("missing logo accepted")
except ValueError:
    pass
print("OK")
