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

shortcut: only files with one texture and two pools (logos); extend for multi-texture files (courts, menus) when needed.

  iff.py info   file.iff
  iff.py export file.iff out.png
  iff.py import file.iff image.png out.iff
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


def texture(d):
    pools = parse(d)
    if len(pools) != 2:
        raise ValueError(f"{len(pools)} pools: only single-texture files are supported")
    meta = pool_bytes(d, pools[0])
    fourcc = meta[8:12]
    if fourcc not in (b"DXT1", b"DXT5"):
        raise ValueError(f"unsupported texture format {fourcc!r}")
    w, h = struct.unpack_from("<HH", meta, 0x68)
    pixels = pool_bytes(d, pools[1])
    block = 16 if fourcc == b"DXT5" else 8
    mips, total, mw, mh = 0, 0, w, h
    while total < len(pixels):
        total += max(1, (mw + 3) // 4) * max(1, (mh + 3) // 4) * block
        mips, mw, mh = mips + 1, max(1, mw // 2), max(1, mh // 2)
    if total != len(pixels):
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
    if len(argv) < 2 or argv[0] not in ("info", "export", "import"):
        sys.exit(__doc__)
    d = Path(argv[1]).read_bytes()
    pools, fourcc, w, h, mips, pixels = texture(d)
    if argv[0] == "info":
        print(f"{fourcc} {w}x{h}, {mips} mips, pools: {pools}")
    elif argv[0] == "export":
        with tempfile.TemporaryDirectory() as t:
            src = Path(t, "tex.dds")
            src.write_bytes(dds(fourcc, w, h, mips, pixels))
            subprocess.run(["magick", f"{src}[0]", argv[2]], check=True)
    else:
        with tempfile.TemporaryDirectory() as t:
            dst = Path(t, "tex.dds")
            subprocess.run(["magick", argv[2], "-background", "none", "-gravity", "center",
                            "-resize", f"{w}x{h}", "-extent", f"{w}x{h}",
                            "-define", f"dds:compression={fourcc.lower()}",
                            "-define", f"dds:mipmaps={mips - 1}", str(dst)], check=True)
            new = dst.read_bytes()[128:]
        if len(new) != len(pixels):
            sys.exit(f"converted texture is {len(new)} bytes, expected {len(pixels)}")
        out = replace_pixels(d, pools, new)
        if texture(out)[5] != new:  # re-read our own output before writing it
            sys.exit("self-check failed: output does not read back")
        Path(argv[3]).write_bytes(out)
        print(f"wrote {argv[3]} ({fourcc} {w}x{h})")


if __name__ == "__main__":
    main(sys.argv[1:])
