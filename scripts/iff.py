#!/usr/bin/env python3
"""Read and replace the texture of an NBA 2K14 .iff file.

Layout found by inspection (no official doc):
  0x00 magic 94 EF 3B FF, 0x04 header size (LE), 0x08 end of pool data (BE),
  0x10 pool count; a pool table of 32-byte entries
  (hash, hash, align, size, flags, offset, stored size, 0), then the pool data,
  then a trailer. Each pool is raw or a "ZLIB" record:
  "ZLIB", size (BE), record size incl. this 16-byte header (BE), 0, zlib stream.
  Pool 0 holds the texture description (fourcc at 0x08, width/height at 0x68),
  the last pool holds the pixels: DXT data, full mip chain, linear.

Logo packs (logos_large/medium/small/tiny.cdf) are a row of raw records:
  a 240-byte description (starting with CRC32 of the logo name), then the pixels.
  A logo is replaced in place: same size, so the pack index stays valid.

shortcut: only files with one texture and two pools (logos); extend for multi-texture files (courts, menus) when needed.

  iff.py info   file.iff
  iff.py export file.iff out.png
  iff.py import file.iff image.png out.iff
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


def parse(d):
    if d[:4] != MAGIC:
        raise ValueError("not an NBA 2K14 .iff file")
    header_size = struct.unpack_from("<I", d, 4)[0]
    count = struct.unpack_from("<I", d, 0x10)[0]
    # The table does not start at a fixed place (RED MC inserts a comment), so find
    # its first entry: two equal hashes and an offset pointing right after the header.
    for p in range(0x20, header_size - 31):
        h1, h2, _, _, _, off, size, zero = struct.unpack_from("<8I", d, p)
        if h1 == h2 and off == header_size and zero == 0 and size:
            break
    else:
        raise ValueError("pool table not found")
    pools = []
    for i in range(count):
        e = p + 32 * i
        _, _, _, usize, _, off, size, _ = struct.unpack_from("<8I", d, e)
        pools.append({"entry": e, "usize": usize, "off": off, "size": size})
    return pools


def pool_bytes(d, pool):
    raw = d[pool["off"]:pool["off"] + pool["size"]]
    data = zlib.decompress(raw[16:]) if raw[:4] == b"ZLIB" else raw
    if len(data) != pool["usize"]:
        raise ValueError("pool size mismatch")
    return data


def mip_size(fourcc, w, h, mips):
    block = 16 if fourcc == b"DXT5" else 8
    total = 0
    for _ in range(mips):
        total += max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * block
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


def to_dxt(image, fourcc, w, h, mips):
    with tempfile.TemporaryDirectory() as t:
        dst = Path(t, "tex.dds")
        subprocess.run(["magick", image, "-background", "none", "-gravity", "center",
                        "-resize", f"{w}x{h}", "-extent", f"{w}x{h}",
                        "-define", f"dds:compression={fourcc.lower()}",
                        "-define", f"dds:mipmaps={mips - 1}", str(dst)], check=True)
        new = dst.read_bytes()[128:]
    if len(new) != mip_size(fourcc.encode(), w, h, mips):
        sys.exit(f"converted texture has the wrong size ({len(new)} bytes)")
    return new


def to_png(fourcc, w, h, mips, pixels, out):
    with tempfile.TemporaryDirectory() as t:
        src = Path(t, "tex.dds")
        src.write_bytes(dds(fourcc, w, h, mips, pixels))
        subprocess.run(["magick", f"{src}[0]", out], check=True)


def texture(d):
    pools = parse(d)
    if len(pools) != 2:
        raise ValueError(f"{len(pools)} pools: only single-texture files are supported")
    fourcc, w, h = describe(pool_bytes(d, pools[0]))
    pixels = pool_bytes(d, pools[1])
    mips = 1
    while mip_size(fourcc, w, h, mips) < len(pixels) and mips < 16:
        mips += 1
    if mip_size(fourcc, w, h, mips) != len(pixels):
        raise ValueError("pixel data does not match width/height/format")
    return pools, fourcc.decode(), w, h, mips, pixels


def dds(fourcc, w, h, mips, pixels):
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000
    head = struct.pack("<4s7I44s", b"DDS ", 124, flags, h, w, 0, 0, mips, b"\0" * 44)
    pixfmt = struct.pack("<2I4s5I", 32, 0x4, fourcc.encode(), 0, 0, 0, 0, 0)
    caps = struct.pack("<5I", 0x1000 | 0x8 | 0x400000, 0, 0, 0, 0)
    return head + pixfmt + caps + pixels


def replace_pixels(d, pools, new):
    last = pools[-1]
    end = struct.unpack_from(">I", d, 8)[0]
    if last["off"] + last["size"] != end:
        raise ValueError("pixel pool is not the last data block")
    if d[last["off"]:last["off"] + 4] == b"ZLIB":  # keep the original storage mode
        z = zlib.compress(new, 9)
        stored = b"ZLIB" + struct.pack(">III", len(new), 16 + len(z), 0) + z
    else:
        stored = new
    out = bytearray(d[:last["off"]] + stored + d[end:])
    struct.pack_into("<I", out, last["entry"] + 12, len(new))
    struct.pack_into("<I", out, last["entry"] + 24, len(stored))
    struct.pack_into(">I", out, 8, last["off"] + len(stored))
    return bytes(out)


def main(argv):
    cmds = {"info": 2, "export": 3, "import": 4, "pack-export": 4, "pack-import": 5}
    if not argv or cmds.get(argv[0]) != len(argv):
        sys.exit(__doc__)
    cmd, d = argv[0], Path(argv[1]).read_bytes()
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
    pools, fourcc, w, h, mips, pixels = texture(d)
    if cmd == "info":
        print(f"{fourcc} {w}x{h}, {mips} mips, pools: {pools}")
    elif cmd == "export":
        to_png(fourcc, w, h, mips, pixels, argv[2])
    else:
        new = to_dxt(argv[2], fourcc, w, h, mips)
        out = replace_pixels(d, pools, new)
        if texture(out)[5] != new:  # re-read our own output before writing it
            sys.exit("self-check failed: output does not read back")
        Path(argv[3]).write_bytes(out)
        print(f"wrote {argv[3]} ({fourcc} {w}x{h})")


if __name__ == "__main__":
    main(sys.argv[1:])
