#!/usr/bin/env python3
"""Self-check of iff.py on synthetic files (no game file needed)."""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import iff  # noqa: E402


def zrec(data):
    z = zlib.compress(data)
    return b"ZLIB" + struct.pack(">III", len(data), 16 + len(z), 0) + z


def meta(ptr, name_hash=0):
    """8x8 DXT5 description, 4 mips, pixels at file VRAM base + ptr."""
    m = bytearray(240)
    struct.pack_into("<I", m, 0, name_hash)
    m[8:12] = m[0x1C:0x20] = b"DXT5"
    struct.pack_into("<I", m, 0x64, 4 << 23)
    struct.pack_into("<HHxxxxxxxxI", m, 0x68, 8, 8, ptr + 1)
    return bytes(m)


def make(dram, vram, files, comment=b"", zipped=True):
    """files: [(name, type, [dram offset, vram offset])]."""
    p0 = zrec(dram) if zipped else dram
    p1 = zrec(vram) if zipped else vram
    table = 0x20 + len(comment)
    ptrs = table + 64
    entries = ptrs + 4 * len(files)
    body = b"".join(struct.pack(f"<3I{len(o)}I", n, t, len(o), *o) for n, t, o in files)
    header_size = entries + len(body)
    head = bytearray(header_size)
    head[:4] = iff.MAGIC
    struct.pack_into("<4I", head, 0x10, 2, table - 0x14 + 1, len(files), ptrs - 0x1C + 1)
    struct.pack_into("<I", head, 4, header_size)
    head[0x20:table] = comment
    struct.pack_into("<8I", head, table, iff.DRAM, iff.DRAM, 16, len(dram), 5, header_size, len(p0), 0)
    struct.pack_into("<8I", head, table + 32, iff.VRAM, iff.VRAM, 16, len(vram), 5,
                     header_size + len(p0), len(p1), 0)
    pos = entries
    for i, (n, t, o) in enumerate(files):
        struct.pack_into("<I", head, ptrs + 4 * i, pos - (ptrs + 4 * i) + 1)
        pos += 12 + 4 * len(o)
    head[entries:header_size] = body
    struct.pack_into(">I", head, 8, header_size + len(p0) + len(p1))
    return bytes(head) + p0 + p1 + b"TRAILER"


TXTR, SCNE = zlib.crc32(b"TXTR"), zlib.crc32(b"SCNE")
old, new = b"\x01" * 112, b"\x02" * 112  # 8x8 DXT5 with 4 mips = 64+16+16+16 bytes

# Logo: one texture, with a RED MC style comment before the pool table.
d = make(meta(0), old, [(zlib.crc32(b"logo"), TXTR, [0, 0])], comment=b"EDITED WITH RED MCE\0")
[t] = iff.textures(d)
assert (t["id"], t["fourcc"], t["w"], t["h"], t["mips"], t["pix"], t["size"]) == (0, b"DXT5", 8, 8, 4, 0, 112)
# A declared mip level that is not stored is dropped, not read past the end.
[t2] = iff.textures(make(meta(0), old[:96], [(1, TXTR, [0, 0])]))
assert (t2["mips"], t2["size"], t2["trimmed"]) == (3, 96, 1)
out = iff.replace_texture(d, t, new)
assert iff.pool_bytes(out, iff.parse(out)[0][iff.VRAM]) == new
assert out.endswith(b"TRAILER")

# Scene with two embedded textures, then a standalone texture with its own VRAM base.
dram = meta(0) + meta(112) + bytes(16) + meta(0)
vram = old + b"\x03" * 112 + b"\x04" * 112
files = [(1, SCNE, [0, 0]), (2, TXTR, [496, 224])]
for zipped in (True, False):
    d = make(dram, vram, files, zipped=zipped)
    texs = iff.textures(d)
    assert [(t["id"], t["pix"]) for t in texs] == [(0, 0), (240, 112), (496, 224)], texs
    out = iff.replace_texture(d, texs[1], new)
    assert iff.pool_bytes(out, iff.parse(out)[0][iff.VRAM]) == old + new + b"\x04" * 112
    assert len(iff.textures(out)) == 3

# A wrong "end of data" field (seen in a modded file) must not block a raw replacement.
d = bytearray(make(dram, vram, files, zipped=False))
struct.pack_into(">I", d, 8, 5)
out = iff.replace_texture(bytes(d), iff.textures(bytes(d))[0], new)
assert iff.pool_bytes(out, iff.parse(out)[0][iff.VRAM])[:112] == new

try:
    iff.textures(b"nope" + d[4:])
    raise AssertionError("bad magic accepted")
except ValueError:
    pass


# Logo pack: records found by CRC32 of the name, replaced in place.
def record(name, px):
    return meta(0, zlib.crc32(name)) + px


pack = record(b"logo001", old) + record(b"logo510", old)
assert iff.pack_find(pack, "logo510") == (352, b"DXT5", 8, 8, 4, 112)
try:
    iff.pack_find(pack, "logo999")
    raise AssertionError("missing logo accepted")
except ValueError:
    pass
print("OK")
