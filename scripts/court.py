#!/usr/bin/env python3
"""Draw the SKETY court (Palais des Sports de Mahamasina) as a 4096x2048 floor texture.

Geometry measured in pixels on the 76ers court (f000.iff@1120), which shows right in game:
the playing area spans x 472..3623 and y 350..1695 (about 110 px/m along, 88 px/m across).
The game draws the three-point line and the center circle line itself: not drawn here.
Colors are provisional until we have photos of the real floor.

  court.py out.jpg
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 4096, 2048
X0, X1, Y0, Y1 = 472, 3624, 350, 1696  # playing area (pixels)
SX, SY = (X1 - X0) / 28.65, (Y1 - Y0) / 15.24  # px per metre
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2

WOOD = (214, 172, 118)
KEY = (200, 49, 43)       # red
APRON = (0, 126, 58)      # green
LINE = (255, 255, 255)
FLAG = {"white": (255, 255, 255), "red": (252, 61, 50), "green": (0, 126, 58)}
FONT = "/usr/share/fonts/google-noto/NotoSans-CondensedBlack.ttf"
LW = 6  # line width in px (5 cm)
KEY_LEN, KEY_HALF = 620, 218  # key from the baseline / half width
CIRCLE = (178, 160)           # free-throw and center circle radii (x, y)
HOOP, RESTRICTED = 176, (123, 113)  # hoop from the baseline, restricted area radii


def wood(rng):
    """Maple strips along the court with per-board tone, joints and fine grain."""
    img = np.empty((H, W, 3), np.float32)
    img[:] = WOOD
    strip = 7  # ~8 cm boards
    for y in range(0, H, strip):
        x = -int(rng.integers(0, 600))
        while x < W:
            n = int(rng.integers(250, 700))
            a, b = max(x, 0), min(x + n, W)
            img[y:y + strip, a:b] *= rng.normal(1.0, 0.045)
            if a > 0:
                img[y:y + strip, a] *= 0.82  # board joint
            x += n
        img[y, :] *= 0.9  # strip edge
    grain = rng.normal(0, 1, (H, W // 16)).astype(np.float32)
    grain = np.repeat(grain, 16, axis=1)[:, :W]
    img *= (1 + 0.025 * grain)[..., None]
    return img


def paint(img, mask, color, opacity=0.88):
    """Paint over the wood but keep a little grain, like a real painted floor."""
    m = np.asarray(mask, np.float32)[..., None] / 255 * opacity
    lum = img.mean(axis=2, keepdims=True) / np.mean(WOOD)
    img[:] = img * (1 - m) + np.asarray(color, np.float32) * lum * m


def ellipse(cx, cy, r):
    return [cx - r[0], cy - r[1], cx + r[0], cy + r[1]]


def text(img_rgb, s, cx, cy, height, angle=0):
    """White text of the given height (px), widened by SX/SY so it looks right in game."""
    font = ImageFont.truetype(FONT, int(height * 1.35))
    box = font.getbbox(s)
    t = Image.new("L", (box[2] + 20, box[3] + 20), 0)
    ImageDraw.Draw(t).text((10 - box[0], 10 - box[1]), s, font=font, fill=255)
    # Texture x is denser than y: widen along whichever text axis ends up on x.
    size = (t.width, int(t.height * SX / SY)) if angle else (int(t.width * SX / SY), t.height)
    t = t.resize(size, Image.LANCZOS).rotate(angle, expand=True)
    img_rgb.paste(LINE, (int(cx - t.width / 2), int(cy - t.height / 2)), t)


def draw(out):
    rng = np.random.default_rng(14)  # fixed seed: same court every time
    img = wood(rng)

    apron = Image.new("L", (W, H), 255)
    ImageDraw.Draw(apron).rectangle([X0, Y0, X1 - 1, Y1 - 1], fill=0)
    paint(img, apron, APRON, 0.92)

    keys = Image.new("L", (W, H), 0)
    kd = ImageDraw.Draw(keys)
    for base, d in ((X0, 1), (X1, -1)):
        x2 = base + d * KEY_LEN
        kd.rectangle([min(base, x2), CY - KEY_HALF, max(base, x2), CY + KEY_HALF], fill=255)
    paint(img, keys, KEY)

    rgb = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    g = ImageDraw.Draw(rgb)
    g.rectangle([X0 - LW, Y0 - LW, X1 + LW - 1, Y1 + LW - 1], outline=LINE, width=LW)
    g.rectangle([CX - LW / 2, Y0, CX + LW / 2, Y1], fill=LINE)

    # Center circle filled with the Malagasy flag colors.
    flag = Image.new("RGB", (W, H))
    fd = ImageDraw.Draw(flag)
    e = ellipse(CX, CY, CIRCLE)
    split = e[0] + (e[2] - e[0]) / 3
    fd.rectangle([0, 0, split, H], fill=FLAG["white"])
    fd.rectangle([split, 0, W, CY], fill=FLAG["red"])
    fd.rectangle([split, CY, W, H], fill=FLAG["green"])
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse(e, fill=255)
    rgb.paste(flag, (0, 0), mask)

    for base, d in ((X0, 1), (X1, -1)):
        hoop = base + d * HOOP
        ft = base + d * KEY_LEN
        g.rectangle([min(base, ft), CY - KEY_HALF, max(base, ft), CY + KEY_HALF], outline=LINE, width=LW)
        # Free-throw circle: solid towards mid-court, dashed inside the key.
        start = -90 if d == 1 else 90
        g.arc(ellipse(ft, CY, CIRCLE), start, start + 180, fill=LINE, width=LW)
        for a in range(0, 180, 20):
            g.arc(ellipse(ft, CY, CIRCLE), start + 180 + a, start + 190 + a, fill=LINE, width=LW)
        g.arc(ellipse(hoop, CY, RESTRICTED), start, start + 180, fill=LINE, width=LW)

    text(rgb, "MAHAMASINA", CX, (Y1 + H) / 2 - 20, 190)
    text(rgb, "PALAIS DES SPORTS", CX, Y0 / 2 + 10, 150)
    text(rgb, "ANTANANARIVO", X0 / 2, CY, 150, angle=90)
    text(rgb, "ANTANANARIVO", (X1 + W) / 2, CY, 150, angle=-90)
    rgb.save(out, quality=92)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    draw(sys.argv[1])
