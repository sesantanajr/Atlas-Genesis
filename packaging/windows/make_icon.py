"""Draw the Atlas Genesis icon as a Windows .ico (and a PNG), standard library only.

The shapes are those of ``atlas_lab/static/icons/icon.svg`` (the app icon),
drawn with signed distances and 4x4 supersampling, then stored as PNG images
inside the .ico (Windows Vista and later read PNG entries of any size).

    python make_icon.py OUT.ico [OUT.png]
"""
from __future__ import annotations

import math
import struct
import sys
import zlib

SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
SS = 4  # supersampling per axis


def _hex(c: str):
    return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


GOLD, PALE = _hex("#D1A65D"), _hex("#F6E0A9")
BG0, BG1 = _hex("#111925"), _hex("#242325")


def _seg(px, py, ax, ay, bx, by):
    vx, vy, wx, wy = bx - ax, by - ay, px - ax, py - ay
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def _in_round_rect(x, y, w, h, r):
    cx, cy = min(max(x, r), w - r), min(max(y, r), h - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


# A celestial ring around an angular A: readable at 16px, matching the SVG.
EDGES = ((148, 365, 256, 126), (256, 126, 364, 365), (192, 271, 320, 271))


def sample(x: float, y: float, small: bool):
    if not (0 <= x < 512 and 0 <= y < 512) or not _in_round_rect(x, y, 512, 512, 112):
        return (0.0, 0.0, 0.0, 0.0)
    t = (x + y) / 1024
    col = [BG0[i] + (BG1[i] - BG0[i]) * t for i in range(3)]

    def over(c, a):
        for i in range(3):
            col[i] = col[i] * (1 - a) + c[i] * a

    grow = 1.35 if small else 1.0
    d = math.hypot(x - 256, y - 256)
    if abs(d - 184) <= 6 * grow:
        over(GOLD, .9)
    for ax, ay, bx, by in EDGES:
        if _seg(x, y, ax, ay, bx, by) <= 14 * grow:
            over(PALE, 1.0)
    if math.hypot(x - 256, y - 72) <= 12 * grow:
        over(GOLD, 1.0)
    return (col[0], col[1], col[2], 1.0)


def render(size: int) -> bytes:
    small = size <= 32
    scale = 512 / size
    rows = []
    for py in range(size):
        row = bytearray([0])  # PNG filter: none
        for px in range(size):
            r = g = b = a = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    cr, cg, cb, ca = sample((px + (sx + 0.5) / SS) * scale,
                                            (py + (sy + 0.5) / SS) * scale, small)
                    r, g, b, a = r + cr * ca, g + cg * ca, b + cb * ca, a + ca
            n = SS * SS
            if a:
                row += bytes((round(255 * r / a), round(255 * g / a), round(255 * b / a), round(255 * a / n)))
            else:
                row += b"\0\0\0\0"
        rows.append(bytes(row))
    return png(size, b"".join(rows))


def png(size: int, raw: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def ico(images) -> bytes:
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, blobs = b"", b""
    for size, data in images:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
        blobs += data
    return header + entries + blobs


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    images = [(s, render(s)) for s in SIZES]
    with open(argv[0], "wb") as fh:
        fh.write(ico(images))
    if len(argv) > 1:
        with open(argv[1], "wb") as fh:
            fh.write(render(512))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
