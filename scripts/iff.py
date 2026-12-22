#!/usr/bin/env python3
"""Read and replace textures in NBA 2K14 .iff files and logo packs.

Layout found by inspection (no official doc). "rel" = self-relative pointer:
target = position of the pointer + value - 1.
  0x00 magic 94 EF 3B FF, 0x04 header size, 0x08 end of pool data (big endian),
  0x10 pool count, 0x14 rel -> pool table, 0x18 file count, 0x1C rel -> file pointers.
  Pool entry (32 bytes): hash, hash, align, size, flags, offset, stored size, 0.
  DRAM pool (crc32 "DRAM") holds descriptions, VRAM pool (crc32 "VRAM") the pixels.
  A pool is raw or a "ZLIB" record: "ZLIB", size (BE), record size incl. header (BE), 0, zlib.
  File entry: crc32(name), crc32(type: TXTR, SCNE...), n, then n offsets (DRAM, VRAM).
  Texture description (240 bytes, in DRAM, also inside SCNE scenes):
  0x08 format (DXT1/DXT5 or a D3D number), 0x1C same format, 0x64 bits 23-27 mip count,
  0x68 width, 0x6A height, 0x74 pixels = file VRAM offset + value - 1. Pixels are linear.
A texture is named by the DRAM offset of its description: "f000.iff@1120".

Logo packs (logos_large/medium/small/tiny.cdf) are a row of raw records:
  a 240-byte description (starting with CRC32 of the logo name), then the pixels.
  A logo is replaced in place: same size, so the pack index stays valid.

  iff.py info   file.iff
  iff.py export file.iff[@id] out.png      (or a folder ending in / for all textures)
  iff.py import file.iff[@id] image.png out.iff
  iff.py overlay file.iff[@id] image.png out.iff   (image laid over the current texture)
  iff.py pack-export pack.cdf logo510 out.png
  iff.py pack-import pack.cdf logo510 image.png out.cdf
"""
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

MAGIC = b"\x94\xef\x3b\xff"


DRAM, VRAM = zlib.crc32(b"DRAM"), zlib.crc32(b"VRAM")
FORMATS = {b"DXT1": 8, b"DXT5": 16, struct.pack("<I", 21): 0}  # 21 = A8R8G8B8 (listed, not editable)


def rel(d, pos):
    return pos + struct.unpack_from("<I", d, pos)[0] - 1


def parse(d):
    """Pools {hash: entry} and files [(name hash, type hash, [offsets])]."""
    if d[:4] != MAGIC:
        raise ValueError("not an NBA 2K14 .iff file")
    npools, _, nfiles = struct.unpack_from("<3I", d, 0x10)
    table = rel(d, 0x14)
    pools = {}
    for i in range(npools):
        e = table + 32 * i
        h, _, _, usize, _, off, size, _ = struct.unpack_from("<8I", d, e)
        pools[h] = {"entry": e, "usize": usize, "off": off, "size": size}
    ptrs = rel(d, 0x1C)
    files = []
    for i in range(nfiles):
        e = rel(d, ptrs + 4 * i)
        name, kind, n = struct.unpack_from("<3I", d, e)
        files.append((name, kind, list(struct.unpack_from(f"<{n}I", d, e + 12))))
    if DRAM not in pools:
        raise ValueError("no DRAM pool")
    return pools, files


def pool_bytes(d, pool):
    raw = d[pool["off"]:pool["off"] + pool["size"]]
    data = zlib.decompress(raw[16:]) if raw[:4] == b"ZLIB" else raw
    if len(data) != pool["usize"]:
        raise ValueError("pool size mismatch")
    return data


def mip_size(fourcc, w, h, mips):
    block = FORMATS[fourcc]
    total = 0
    for _ in range(mips):
        if block:
            total += max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * block
        else:
            total += w * h * 4
        w, h = max(1, w // 2), max(1, h // 2)
    return total


def describe(meta):
    fourcc = meta[8:12]
    if fourcc not in (b"DXT1", b"DXT5"):
        raise ValueError(f"unsupported texture format {fourcc!r}")
    w, h = struct.unpack_from("<HH", meta, 0x68)
    return fourcc, w, h


def pack_find(d, name):
    """Offset, fourcc, width, height, mips and pixel size of a logo in a .cdf pack."""
    key = struct.pack("<I", zlib.crc32(name.encode()))
    hits, i = [], d.find(key)
    while i >= 0:
        if d[i + 8:i + 12] in (b"DXT1", b"DXT5") and d[i + 0x1C:i + 0x20] == d[i + 8:i + 12]:
            hits.append(i)
        i = d.find(key, i + 1)
    if len(hits) != 1:
        raise ValueError(f"{name}: {len(hits)} records found in pack, expected 1")
    fourcc, w, h = describe(d[hits[0]:hits[0] + 240])
    # shortcut: assumes a full mip chain down to 1x1 (true for the logo packs checked).
    mips = max(w, h).bit_length()
    return hits[0], fourcc, w, h, mips, mip_size(fourcc, w, h, mips)


def to_dxt(image, fourcc, w, h, mips, base=None):
    """DXT pixels from image; with base (current pixels), image is laid over them."""
    with tempfile.TemporaryDirectory() as t:
        dst = Path(t, "tex.dds")
        src = [image, "-background", "none", "-gravity", "center",
               "-resize", f"{w}x{h}", "-extent", f"{w}x{h}"]
        if base is not None:
            to_png(fourcc, w, h, mips, base, str(Path(t, "base.png")))
            src = [str(Path(t, "base.png")), "(", *src, ")", "-composite"]
        subprocess.run(["magick", *src,
                        "-define", f"dds:compression={fourcc.lower()}",
                        "-define", f"dds:mipmaps={mips - 1}",
                        "-define", "dds:fast-mipmaps=true", str(dst)], check=True)
        new = dst.read_bytes()[128:]
    if len(new) != mip_size(fourcc.encode(), w, h, mips):
        sys.exit(f"converted texture has the wrong size ({len(new)} bytes)")
    return new


def to_png(fourcc, w, h, mips, pixels, out):
    with tempfile.TemporaryDirectory() as t:
        src = Path(t, "tex.dds")
        src.write_bytes(dds(fourcc, w, h, mips, pixels))
        subprocess.run(["magick", f"{src}[0]", out], check=True)


def textures(d):
    """All textures: dicts with id, fourcc, w, h, mips, pix (offset in VRAM), size."""
    pools, files = parse(d)
    dram = pool_bytes(d, pools[DRAM])
    vram_size = pools[VRAM]["usize"] if VRAM in pools else 0
    bases = sorted(offs[:2] for _, _, offs in files if len(offs) >= 2)
    found = []
    for i in range(0, len(dram) - 239, 4):
        fourcc = dram[i + 8:i + 12]
        if fourcc not in FORMATS or dram[i + 0x1C:i + 0x20] != fourcc:
            continue
        mips = struct.unpack_from("<I", dram, i + 0x64)[0] >> 23 & 0x1F
        w, h = struct.unpack_from("<HH", dram, i + 0x68)
        ptr = struct.unpack_from("<I", dram, i + 0x74)[0]
        owner = [b for b in bases if b[0] <= i]
        if not (owner and ptr & 1 and w and h and 1 <= mips <= max(w, h).bit_length()):
            continue
        pix = owner[-1][1] + ptr - 1
        declared = mips
        # Some modded files declare tiny mip levels that are not stored: keep what is there.
        while mips > 1 and pix + mip_size(fourcc, w, h, mips) > vram_size:
            mips -= 1
        size = mip_size(fourcc, w, h, mips)
        if pix + size > vram_size:
            raise ValueError(f"texture @{i} runs past the end of VRAM")
        found.append({"id": i, "fourcc": fourcc, "w": w, "h": h, "mips": mips,
                      "pix": pix, "size": size, "trimmed": declared - mips})
    return found


def pick(d, tid):
    texs = textures(d)
    if tid:
        texs = [t for t in texs if str(t["id"]) == tid]
    if len(texs) != 1:
        raise ValueError(f"choose one texture with @id: {[t['id'] for t in textures(d)]}")
    return texs[0]


def dds(fourcc, w, h, mips, pixels):
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000
    head = struct.pack("<4s7I44s", b"DDS ", 124, flags, h, w, 0, 0, mips, b"\0" * 44)
    pixfmt = struct.pack("<2I4s5I", 32, 0x4, fourcc.encode(), 0, 0, 0, 0, 0)
    caps = struct.pack("<5I", 0x1000 | 0x8 | 0x400000, 0, 0, 0, 0)
    return head + pixfmt + caps + pixels


def replace_texture(d, tex, new):
    pools, _ = parse(d)
    pool = pools[VRAM]
    end = pool["off"] + pool["size"]
    vram = bytearray(pool_bytes(d, pool))
    if len(new) != tex["size"]:
        raise ValueError("new texture has the wrong size")
    vram[tex["pix"]:tex["pix"] + tex["size"]] = new
    if d[pool["off"]:pool["off"] + 4] == b"ZLIB":  # keep the original storage mode
        z = zlib.compress(bytes(vram), 9)
        stored = b"ZLIB" + struct.pack(">III", len(vram), 16 + len(z), 0) + z
    else:
        stored = bytes(vram)
    delta = len(stored) - pool["size"]
    out = bytearray(d[:pool["off"]] + stored + d[end:])
    struct.pack_into("<I", out, pool["entry"] + 24, len(stored))
    for other in pools.values():  # pools stored after this one move by delta
        if other["off"] > pool["off"]:
            struct.pack_into("<I", out, other["entry"] + 20, other["off"] + delta)
    # 0x08 is wrong in some modded files: only follow it when it was right.
    if delta and struct.unpack_from(">I", d, 8)[0] >= end:
        struct.pack_into(">I", out, 8, struct.unpack_from(">I", d, 8)[0] + delta)
    return bytes(out)


def main(argv):
    cmds = {"info": 2, "export": 3, "import": 4, "overlay": 4, "pack-export": 4, "pack-import": 5}
    if not argv or cmds.get(argv[0]) != len(argv):
        sys.exit(__doc__)
    cmd = argv[0]
    path, _, tid = argv[1].partition("@")
    d = Path(path).read_bytes()
    if cmd.startswith("pack-"):
        off, fourcc, w, h, mips, size = pack_find(d, argv[2])
        fourcc = fourcc.decode()
        start = off + 240
        if cmd == "pack-export":
            to_png(fourcc, w, h, mips, d[start:start + size], argv[3])
            return
        new = to_dxt(argv[3], fourcc, w, h, mips)
        out = d[:start] + new + d[start + size:]
        assert len(out) == len(d) and pack_find(out, argv[2])[0] == off
        Path(argv[4]).write_bytes(out)
        print(f"wrote {argv[4]} ({argv[2]}, {fourcc} {w}x{h})")
        return
    if cmd == "info":
        for t in textures(d):
            fmt = t["fourcc"].decode() if t["fourcc"].isalnum() else "ARGB"
            trim = f" ({t['trimmed']} missing)" if t["trimmed"] else ""
            print(f"@{t['id']}: {fmt} {t['w']}x{t['h']}, {t['mips']} mips{trim}")
        return
    if cmd == "export" and argv[2].endswith("/"):
        Path(argv[2]).mkdir(parents=True, exist_ok=True)
        texs = [t for t in textures(d) if t["fourcc"] in (b"DXT1", b"DXT5")]
    else:
        texs = [pick(d, tid)]
    vram = pool_bytes(d, parse(d)[0][VRAM])
    for t in texs:
        if t["fourcc"] not in (b"DXT1", b"DXT5"):
            sys.exit(f"@{t['id']}: only DXT1/DXT5 textures can be exported or replaced")
        fourcc, w, h, mips = t["fourcc"].decode(), t["w"], t["h"], t["mips"]
        if cmd == "export":
            out = Path(argv[2], f"{Path(path).stem}@{t['id']}.png") if argv[2].endswith("/") else argv[2]
            to_png(fourcc, w, h, mips, vram[t["pix"]:t["pix"] + t["size"]], str(out))
            continue
        cur = vram[t["pix"]:t["pix"] + t["size"]]
        new = to_dxt(argv[2], fourcc, w, h, mips, cur if cmd == "overlay" else None)
        out = replace_texture(d, t, new)
        back = pool_bytes(out, parse(out)[0][VRAM])
        if back[t["pix"]:t["pix"] + t["size"]] != new or len(textures(out)) != len(textures(d)):
            sys.exit("self-check failed: output does not read back")
        Path(argv[3]).write_bytes(out)
        print(f"wrote {argv[3]} (@{t['id']}, {fourcc} {w}x{h})")


if __name__ == "__main__":
    main(sys.argv[1:])
