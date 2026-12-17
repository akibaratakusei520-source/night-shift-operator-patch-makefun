"""Night Shift Operator mission patch: draws /output/entry.png (1024x1024).

Pure standard library: a small scanline rasteriser plus a PNG encoder.
"""

import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        base = y * W * 3
        for x in range(max(0, x0), min(W, x1)):
            i = base + x * 3
            buf[i], buf[i + 1], buf[i + 2] = c


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(int(cx - dx), y, int(cx + dx) + 1, y + 1, c)


def ring(cx, cy, r_out, r_in, c):
    for y in range(int(cy - r_out), int(cy + r_out) + 1):
        dy = y - cy
        if abs(dy) > r_out:
            continue
        dxo = math.sqrt(r_out * r_out - dy * dy)
        if abs(dy) < r_in:
            dxi = math.sqrt(r_in * r_in - dy * dy)
            rect(int(cx - dxo), y, int(cx - dxi) + 1, y + 1, c)
            rect(int(cx + dxi), y, int(cx + dxo) + 1, y + 1, c)
        else:
            rect(int(cx - dxo), y, int(cx + dxo) + 1, y + 1, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, c)


def line(x1, y1, x2, y2, w, c):
    r = w / 2
    for y in range(int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 2)):
        for x in range(int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 2)):
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) <= r:
                px(x, y, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(s, cx, y, scale, c):
    width = len(s) * 6 * scale - scale
    x = int(cx - width / 2)
    for ch in s:
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    rect(x + rx * scale, y + ry * scale,
                         x + (rx + 1) * scale, y + (ry + 1) * scale, c)
        x += 6 * scale


NAVY = (13, 20, 48)
DEEP = (7, 10, 30)
CREAM = (245, 233, 200)
ORANGE = (255, 122, 26)
TEAL = (45, 212, 191)
GOLD = (255, 197, 66)
STEEL = (148, 178, 220)


def scene():
    rect(0, 0, W, H, DEEP)
    # patch disc with stitched cream border
    ellipse(512, 512, 470, 470, CREAM)
    ellipse(512, 512, 438, 438, NAVY)
    for a in range(0, 360, 6):  # stitch dashes
        t = math.radians(a)
        ellipse(512 + 454 * math.cos(t), 512 + 454 * math.sin(t), 7, 7, ORANGE)
    # stars
    for x, y, r in [(250, 300, 7), (330, 210, 5), (760, 250, 7), (810, 380, 5),
                    (210, 520, 5), (820, 600, 6), (690, 170, 5), (300, 660, 5)]:
        poly([(x, y - r * 2), (x + r, y - r), (x + r * 2, y), (x + r, y + r),
              (x, y + r * 2), (x - r, y + r), (x - r * 2, y), (x - r, y - r)], GOLD)
    # crescent moon top right
    ellipse(745, 300, 78, 78, GOLD)
    ellipse(782, 278, 70, 70, NAVY)
    # orbit ring behind the robot
    for a in range(0, 360, 2):
        t = math.radians(a)
        x, y = 512 + 300 * math.cos(t), 500 + 118 * math.sin(t)
        ellipse(x, y, 6, 6, TEAL)
    ellipse(812, 500, 20, 20, ORANGE)  # satellite dot on the ring
    # robot head
    line(512, 268, 512, 330, 16, STEEL)
    ellipse(512, 252, 26, 26, ORANGE)
    rrect(352, 330, 672, 620, 70, STEEL)
    rrect(382, 362, 642, 560, 52, DEEP)
    ellipse(462, 452, 34, 44, TEAL)   # glowing eyes, wide awake
    ellipse(562, 452, 34, 44, TEAL)
    ellipse(462, 452, 13, 20, DEEP)
    ellipse(562, 452, 13, 20, DEEP)
    rect(452, 522, 572, 536, TEAL)    # calm mouth line
    rect(318, 430, 352, 520, ORANGE)  # ear pods
    rect(672, 430, 706, 520, ORANGE)
    # shoulders / collar
    poly([(392, 700), (632, 700), (700, 790), (324, 790)], ORANGE)
    poly([(462, 700), (562, 700), (512, 772)], CREAM)
    # banner lettering
    text("NIGHT SHIFT", 512, 172, 7, CREAM)
    text("OPERATOR", 512, 802, 9, GOLD)
    text("03:00", 512, 880, 5, TEAL)


def save_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    scene()
    os.makedirs("/output", exist_ok=True)
    save_png("/output/entry.png")


if __name__ == "__main__":
    main()
