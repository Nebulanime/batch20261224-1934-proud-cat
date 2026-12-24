#!/usr/bin/env python3
"""Wordless storybook illustration drawn with a small stdlib rasterizer.

A proud orange tabby sits centre-frame pretending nothing happened, while an
overturned flowerpot, spilled soil, an uprooted plant, a tipped coffee cup
and a muddy pawprint trail tell the real story.  No text is drawn anywhere.

Rendering is done at 2x and box-downsampled to 1024x1024 for smooth edges.
Only the Python standard library is used.
"""

import math
import os
import struct
import sys
import zlib

OUT = 1024
SS = 2
W = OUT * SS
H = OUT * SS


# --------------------------------------------------------------------------
# Raster canvas: RGB bytearray, scanline-span fills, alpha blending.
# All public coordinates are in final-image (1024) units.
# --------------------------------------------------------------------------
class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= W:
            x1 = W - 1
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            r, g, b = color
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i] = (r * alpha + buf[i] * inv) // 255
                buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
                buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255

    @staticmethod
    def _s(v):
        return int(round(v * SS))

    def rect(self, x, y, w, h, color, alpha=255):
        x0, x1 = self._s(x), self._s(x + w) - 1
        for yy in range(self._s(y), self._s(y + h)):
            self._span(yy, x0, x1, color, alpha)

    def vgrad(self, x, y, w, h, top, bottom):
        rows = self._s(h)
        x0, x1 = self._s(x), self._s(x + w) - 1
        y0 = self._s(y)
        for i in range(rows):
            t = i / max(1, rows - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self._span(y0 + i, x0, x1, c)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = self._s(cx), self._s(cy), self._s(rx), self._s(ry)
        if rx <= 0 or ry <= 0:
            return
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
            self._span(yy, cx - dx, cx + dx, color, alpha)

    def polygon(self, pts, color, alpha=255):
        sp = [(self._s(x), self._s(y)) for x, y in pts]
        ys = [p[1] for p in sp]
        for yy in range(min(ys), max(ys) + 1):
            nodes = []
            for i in range(len(sp)):
                x1, y1 = sp[i]
                x2, y2 = sp[(i + 1) % len(sp)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(math.ceil(nodes[i])),
                           int(math.floor(nodes[i + 1])), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.5, width * 0.35)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                          r, r, color, alpha)

    def polyline(self, pts, width, color, alpha=255, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for i in range(len(seq) - 1):
            self.line(seq[i][0], seq[i][1], seq[i + 1][0], seq[i + 1][1],
                      width, color, alpha)

    def curve(self, p0, p1, p2, width, color, alpha=255):
        pts = []
        for i in range(25):
            t = i / 24
            u = 1 - t
            pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        self.polyline(pts, width, color, alpha)

    def ellipse_outline(self, cx, cy, rx, ry, width, color, alpha=255,
                        start=0.0, end=360.0):
        pts = []
        n = max(8, int(abs(end - start) / 4))
        for i in range(n + 1):
            a = math.radians(start + (end - start) * i / n)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color, alpha)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=255):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color, alpha)

    def leaf(self, cx, cy, length, width, deg, color, vein):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(21):
            t = i / 20
            ex = (t - 0.5) * length
            ey = -math.sin(math.pi * t) * width / 2
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        for i in range(20, -1, -1):
            t = i / 20
            ex = (t - 0.5) * length
            ey = math.sin(math.pi * t) * width / 2
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color)
        tip = (cx + length / 2 * ca, cy + length / 2 * sa)
        base = (cx - length / 2 * ca, cy - length / 2 * sa)
        self.line(base[0], base[1], tip[0], tip[1], 3, vein)


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
WALL_T = (250, 238, 214)
WALL_B = (238, 216, 178)
PANEL = (222, 198, 158)
SUN = (252, 244, 205)
FLOOR_T = (176, 116, 72)
FLOOR_B = (138, 84, 48)
PLANK = (112, 66, 38)
RUG = (62, 138, 140)
RUG_IN = (84, 160, 158)
INK = (92, 52, 30)
CAT = (232, 138, 56)
CAT_D = (198, 102, 34)
CAT_L = (246, 168, 88)
CREAM = (253, 243, 226)
PINK = (244, 166, 170)
NOSE = (232, 110, 128)
GREEN_EYE = (62, 150, 84)
LEAF = (66, 168, 84)
LEAF_D = (38, 120, 58)
TERRA = (196, 102, 62)
TERRA_D = (158, 74, 42)
TERRA_L = (222, 138, 92)
SOIL = (84, 56, 36)
SOIL_D = (58, 38, 24)
COFFEE = (96, 58, 34)
WHITE = (252, 250, 246)
TEAL = (44, 140, 150)
FLOWER = (246, 140, 172)
FLOWER_C = (250, 205, 80)
FRAME = (128, 84, 50)
SKY = (178, 226, 232)
FISH = (240, 140, 80)
SHADOW = (70, 44, 28)


def flower(cv, cx, cy, r):
    for i in range(6):
        a = math.radians(i * 60 + 15)
        cv.ellipse(cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a),
                   r * 0.58, r * 0.58, FLOWER)
    cv.ellipse(cx, cy, r * 0.5, r * 0.5, FLOWER_C)


def pawprint(cv, cx, cy, s, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry):
        cv.rot_ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                       rx, ry, deg, SOIL_D, alpha=215)

    place(0, 6 * s, 15 * s, 12 * s)
    place(-16 * s, -10 * s, 6.5 * s, 8.5 * s)
    place(0, -15 * s, 6.5 * s, 8.5 * s)
    place(16 * s, -10 * s, 6.5 * s, 8.5 * s)


def draw():
    cv = Canvas()

    # --- room -------------------------------------------------------------
    cv.vgrad(0, 0, 1024, 700, WALL_T, WALL_B)
    cv.polygon([(90, 0), (430, 0), (640, 700), (250, 700)], SUN, alpha=90)
    for x in (128, 896):
        cv.line(x, 0, x, 686, 3, PANEL)
    cv.rect(0, 684, 1024, 22, (250, 244, 230))
    cv.line(0, 706, 1024, 706, 4, PANEL)
    cv.vgrad(0, 706, 1024, 318, FLOOR_T, FLOOR_B)
    for y in (752, 812, 884, 962):
        cv.line(0, y, 1024, y, 4, PLANK)
    for x, y0, y1 in ((150, 706, 812), (420, 752, 884), (700, 706, 812),
                      (930, 812, 962), (90, 884, 1024), (560, 884, 1024),
                      (830, 962, 1024)):
        cv.line(x, y0, x - 14, y1, 4, PLANK)

    # crooked fish picture, top right
    cv.line(716, 42, 676, 92, 3, INK)
    cv.line(716, 42, 842, 82, 3, INK)
    cv.ellipse(716, 42, 7, 7, INK)
    cv.polygon([(668, 88), (866, 66), (880, 224), (682, 248)], FRAME)
    cv.polygon([(688, 106), (846, 88), (856, 206), (700, 228)], SKY)
    cv.rot_ellipse(762, 156, 58, 30, -6, FISH)
    cv.polygon([(812, 156), (844, 128), (842, 184)], FISH)
    cv.ellipse(728, 148, 6, 6, INK)

    # rug + soft shadows
    cv.ellipse(452, 918, 392, 58, RUG)
    cv.ellipse(452, 914, 348, 46, RUG_IN)
    cv.ellipse(452, 922, 262, 40, SHADOW, alpha=70)
    cv.ellipse(828, 884, 168, 34, SHADOW, alpha=70)
    cv.ellipse(150, 912, 132, 34, SHADOW, alpha=80)

    # --- tipped coffee cup, left ------------------------------------------
    cv.ellipse(148, 908, 124, 30, COFFEE)
    cv.ellipse(96, 900, 44, 16, COFFEE)
    cv.ellipse_outline(48, 848, 25, 34, 11, WHITE)
    cv.ellipse_outline(48, 848, 25, 34, 4, (205, 198, 188))
    cv.polygon([(56, 806), (178, 792), (190, 884), (68, 896)], WHITE)
    cv.polygon([(56, 806), (178, 792), (182, 824), (62, 838)],
               (238, 232, 222))
    cv.ellipse(184, 838, 29, 48, TEAL)
    cv.ellipse(186, 838, 20, 38, COFFEE)
    cv.leaf(112, 850, 42, 24, -25, TEAL, WHITE)
    cv.curve((76, 812), (124, 802), (170, 800), 4, (205, 198, 188))

    # --- uprooted plant behind / beside the pot ---------------------------
    cv.curve((730, 780), (668, 720), (646, 650), 9, LEAF_D)
    cv.curve((736, 796), (690, 812), (640, 842), 8, LEAF_D)
    cv.leaf(640, 640, 118, 58, -58, LEAF, LEAF_D)
    cv.leaf(664, 718, 104, 52, -16, LEAF, LEAF_D)
    cv.leaf(852, 638, 100, 50, -30, LEAF, LEAF_D)
    cv.leaf(716, 664, 72, 40, 58, LEAF, LEAF_D)
    cv.line(736, 700, 738, 640, 8, LEAF_D)
    flower(cv, 740, 612, 34)

    # --- overturned terracotta pot, right ---------------------------------
    cv.ellipse(806, 888, 196, 40, SOIL)
    cv.ellipse(712, 874, 92, 30, SOIL)
    # tapered pot body lying on its side: wide mouth left, flat base right
    cv.polygon([(726, 686), (918, 672), (958, 716), (958, 836),
                (914, 876), (726, 866)], TERRA)
    cv.ellipse(938, 774, 34, 102, TERRA)
    cv.ellipse_outline(938, 774, 34, 102, 5, TERRA_D)
    cv.polyline([(726, 686), (918, 672)], 5, TERRA_D)
    cv.polyline([(726, 866), (914, 876)], 5, TERRA_D)
    cv.rot_ellipse(848, 720, 92, 34, 2, TERRA_L)
    cv.ellipse(722, 776, 46, 96, TERRA_L)
    cv.ellipse_outline(722, 776, 46, 96, 6, TERRA_D)
    cv.ellipse(722, 776, 32, 76, (74, 44, 30))
    cv.ellipse(722, 776, 20, 55, (48, 30, 20))
    # crack zig-zag on the pot body
    cv.polyline([(858, 706), (838, 748), (872, 782), (846, 826)],
                5, TERRA_D)
    # broken shard in front of the pot
    cv.polygon([(918, 900), (982, 872), (1002, 918), (946, 940)], TERRA)
    cv.polyline([(918, 900), (982, 872), (1002, 918), (946, 940)],
                4, TERRA_D, close=True)
    cv.line(946, 906, 978, 894, 4, TERRA_D)

    # spilled soil clumps (fixed scatter, deterministic)
    clumps = [(660, 896, 15), (706, 916, 19), (762, 900, 13), (820, 922, 21),
              (884, 904, 14), (936, 928, 17), (986, 900, 12), (640, 928, 11),
              (730, 946, 14), (856, 950, 15), (954, 958, 12), (690, 862, 10),
              (790, 868, 12), (902, 862, 10)]
    for x, y, r in clumps:
        cv.ellipse(x, y, r, r * 0.72, SOIL_D)
        cv.ellipse(x - r * 0.3, y - r * 0.3, r * 0.35, r * 0.25, SOIL)

    # sprawled stem + fallen flower in front of the pot
    cv.curve((724, 820), (700, 884), (742, 918), 8, LEAF_D)
    cv.leaf(884, 936, 72, 38, 18, LEAF, LEAF_D)
    flower(cv, 776, 928, 30)

    # --- the cat ------------------------------------------------------------
    # tail wrapping around the base, tip in front
    cv.curve((640, 828), (700, 918), (560, 946), 58, INK)
    cv.curve((640, 828), (700, 918), (560, 946), 48, CAT)
    cv.curve((300, 850), (330, 936), (560, 946), 58, INK)
    cv.curve((300, 850), (330, 936), (560, 946), 48, CAT)
    for x in (392, 470, 548):
        cv.curve((x, 918), (x + 8, 936), (x, 952), 9, CAT_D)

    # haunches and puffed chest
    cv.ellipse(452, 738, 218, 208, CAT)
    cv.ellipse_outline(452, 738, 218, 208, 5, CAT_D)
    cv.ellipse(272, 800, 66, 108, CAT)
    cv.ellipse(632, 800, 66, 108, CAT)
    cv.ellipse(452, 706, 112, 192, CREAM)

    # front legs, planted primly
    for lx in (352, 512):
        cv.polygon([(lx, 646), (lx + 76, 646), (lx + 82, 872),
                    (lx - 4, 872)], CAT)
        cv.polyline([(lx, 646), (lx - 4, 872)], 5, CAT_D)
        cv.polyline([(lx + 76, 646), (lx + 82, 872)], 5, CAT_D)
        for sy in (716, 772):
            cv.curve((lx + 12, sy), (lx + 40, sy + 20), (lx + 68, sy),
                     8, CAT_D)
    # paws
    cv.ellipse(368, 888, 58, 30, CREAM)
    cv.ellipse_outline(368, 888, 58, 30, 4, CAT_D)
    cv.ellipse(540, 888, 58, 30, CREAM)
    cv.ellipse_outline(540, 888, 58, 30, 4, CAT_D)
    for tx in (348, 384):
        cv.line(tx, 876, tx, 896, 4, CAT_D)
    # muddy right paw (viewer's right): the smoking gun
    for x, y, r in ((556, 878, 13), (578, 892, 11), (540, 898, 10),
                    (566, 906, 8)):
        cv.ellipse(x, y, r, r * 0.75, SOIL_D)
    # leaf stuck to the chest fur
    cv.leaf(344, 622, 72, 44, -38, LEAF, LEAF_D)

    # ears
    cv.polygon([(292, 286), (318, 118), (420, 222)], CAT)
    cv.polygon([(612, 286), (586, 118), (484, 222)], CAT)
    cv.polyline([(292, 286), (318, 118), (420, 222)], 5, CAT_D)
    cv.polyline([(612, 286), (586, 118), (484, 222)], 5, CAT_D)
    cv.polygon([(318, 262), (334, 162), (392, 226)], PINK)
    cv.polygon([(586, 262), (570, 162), (512, 226)], PINK)

    # cheek tufts
    cv.polygon([(262, 356), (196, 396), (268, 416)], CAT)
    cv.polygon([(270, 424), (204, 462), (282, 474)], CAT)
    cv.polygon([(642, 356), (708, 396), (636, 416)], CAT)
    cv.polygon([(634, 424), (700, 462), (622, 474)], CAT)

    # head
    cv.ellipse(452, 362, 206, 168, CAT)
    cv.ellipse_outline(452, 362, 206, 168, 5, CAT_D)
    # forehead + cheek stripes
    for x in (398, 452, 506):
        cv.line(x, 206, x, 246, 11, CAT_D)
    cv.line(272, 372, 318, 384, 10, CAT_D)
    cv.line(632, 372, 586, 384, 10, CAT_D)
    # serene raised brows
    cv.curve((318, 300), (356, 282), (398, 298), 7, CAT_D)
    cv.curve((506, 298), (548, 282), (586, 300), 7, CAT_D)

    # muzzle
    cv.ellipse(452, 452, 108, 74, CREAM)

    # half-lidded eyes, pupils slid left, away from the wreckage
    for ex in (366, 538):
        cv.ellipse(ex, 356, 47, 34, WHITE)
        cv.ellipse(ex - 18, 362, 20, 24, GREEN_EYE)
        cv.ellipse(ex - 20, 362, 8, 17, INK)
        cv.ellipse(ex - 26, 350, 5, 5, WHITE)
        # heavy lid covering the top half
        cv.polygon([(ex - 50, 356), (ex - 34, 322), (ex + 34, 322),
                    (ex + 50, 356), (ex + 30, 348), (ex - 30, 348)], CAT)
        cv.curve((ex - 48, 352), (ex, 334), (ex + 48, 352), 7, INK)
        cv.curve((ex - 40, 378), (ex, 392), (ex + 40, 378), 4, CAT_D)

    # nose and smug little mouth, hitched up on one side
    cv.polygon([(430, 424), (474, 424), (452, 448)], NOSE)
    cv.line(452, 448, 452, 464, 5, INK)
    cv.curve((452, 464), (430, 486), (404, 476), 6, INK)
    cv.curve((452, 464), (478, 490), (508, 470), 6, INK)

    # whiskers
    for y0, y1 in ((428, 410), (452, 452), (476, 494)):
        cv.line(356, y0, 208, y1, 4, WHITE)
        cv.line(548, y0, 696, y1, 4, WHITE)

    # leaf perched on the head, worn like a hat
    cv.leaf(492, 176, 118, 62, -24, LEAF, LEAF_D)
    cv.line(442, 198, 424, 216, 5, LEAF_D)

    # --- muddy pawprint trail: pot -> cat ----------------------------------
    pawprint(cv, 700, 954, 1.2, -18)
    pawprint(cv, 618, 978, 1.15, 14)
    pawprint(cv, 548, 954, 1.05, -12)
    cv.leaf(368, 956, 62, 34, 12, LEAF, LEAF_D)
    cv.leaf(606, 930, 58, 32, -14, LEAF, LEAF_D)

    return cv


def downsample(cv):
    src = cv.buf
    out = bytearray(OUT * OUT * 3)
    stride = W * 3
    for y in range(OUT):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * OUT * 3
        for x in range(OUT):
            i = x * 6
            j = o + x * 3
            out[j] = (src[r0 + i] + src[r0 + i + 3] +
                      src[r1 + i] + src[r1 + i + 3] + 2) // 4
            out[j + 1] = (src[r0 + i + 1] + src[r0 + i + 4] +
                          src[r1 + i + 1] + src[r1 + i + 4] + 2) // 4
            out[j + 2] = (src[r0 + i + 2] + src[r0 + i + 5] +
                          src[r1 + i + 2] + src[r1 + i + 5] + 2) // 4
    return out


def write_png(path, rgb):
    raw = bytearray()
    row = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += rgb[y * row:(y + 1) * row]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def output_path(argv):
    if len(argv) > 1 and argv[1]:
        return argv[1]
    env = os.environ.get("OUTPUT_PATH")
    if env:
        return env
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if folder:
        return os.path.join(folder, "entry.png")
    return "/output/entry.png"


def main(argv):
    write_png(output_path(argv), downsample(draw()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
