#!/usr/bin/env python3
"""Wordless picture: proud cat beside an obvious mess. Deterministic PIL."""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter

SS = 2
W = 1024
img = Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 255))
d = ImageDraw.Draw(img, "RGBA")
rnd = random.Random(588862)

def P(p): return (p[0] * SS, p[1] * SS)
def B(b): return tuple(v * SS for v in b)
def ell(b, **k): d.ellipse(B(b), **k)
def rect(b, **k): d.rectangle(B(b), **k)
def line(pts, fill, width=3): d.line([P(p) for p in pts], fill=fill, width=int(width * SS), joint="curve")
def poly(pts, **k): d.polygon([P(p) for p in pts], **k)
def arc(b, a0, a1, fill, width=3): d.arc(B(b), a0, a1, fill=fill, width=int(width * SS))
def pieslice(b, a0, a1, **k): d.pieslice(B(b), a0, a1, **k)

def smooth(pts, closed=True, steps=10):
    pts = list(pts); out = []
    n = len(pts)
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1 = pts[i]; p2 = pts[(i + 1) % n] if closed else pts[i + 1]
        p3 = pts[(i + 2) % n] if closed else pts[min(i + 2, n - 1)]
        for j in range(steps):
            t = j / steps; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t +
                        (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2 +
                        (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    return out

def spoly(pts, **k): poly(smooth(pts), **k)
def sline(pts, fill, width=3): line(smooth(pts, closed=False, steps=12), fill, width)

def soft_ellipse(box, fill, alpha=90, blur=14):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(B(box), fill=fill + (alpha,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * SS)))

def leaf(cx, cy, ang, length, width, fill, vein=(38, 92, 52, 255)):
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
    pts = []
    for i in range(21):
        t = i / 20; w = math.sin(math.pi * t) ** 0.75 * width
        pts.append((cx + ux * length * (t - .5) + vx * w, cy + uy * length * (t - .5) + vy * w))
    for i in range(20, -1, -1):
        t = i / 20; w = math.sin(math.pi * t) ** 0.75 * width
        pts.append((cx + ux * length * (t - .5) - vx * w, cy + uy * length * (t - .5) - vy * w))
    poly(pts, fill=fill)
    line([(cx - ux * length * .46, cy - uy * length * .46),
          (cx + ux * length * .46, cy + uy * length * .46)], vein, 3)

# ---------- room ----------
for y in range(W):
    t = y / W
    if y < 700:  # warm cream wall, lighter low
        col = tuple(int(a + (b - a) * (y / 700)) for a, b in zip((246, 222, 190), (252, 238, 214)))
    else:        # wooden floor
        col = tuple(int(a + (b - a) * ((y - 700) / 324)) for a, b in zip((196, 138, 92), (158, 102, 64)))
    d.rectangle([0, y * SS, W * SS, (y + 1) * SS], fill=col + (255,))
# wall panel lines + baseboard
for x in (128, 896):
    line([(x, 0), (x, 700)], (232, 204, 168, 160), 4)
rect((0, 684, 1024, 716), fill=(255, 248, 232, 255))
line([(0, 684), (1024, 684)], (214, 182, 142, 255), 4)
line([(0, 716), (1024, 716)], (140, 92, 58, 255), 4)
# floor planks (perspective-ish)
for i, y in enumerate((758, 812, 874, 944)):
    line([(0, y), (1024, y)], (138, 90, 56, 170), 4)
for x, y0 in ((90, 716), (330, 716), (610, 716), (880, 716)):
    line([(x, y0), (x - 70, 1024)], (146, 96, 60, 120), 4)
for _ in range(90):  # wood grain flecks
    x = rnd.uniform(0, 1024); y = rnd.uniform(724, 1010); ln = rnd.uniform(18, 70)
    line([(x, y), (x + ln, y + rnd.uniform(-2, 2))], (172, 116, 72, 90), 2)

# crooked picture frame on wall (more evidence) with a little fish, no text
fx, fy, fw, fh, tilt = 770, 150, 196, 150, 0.10
def rot(px, py, cx, cy, a):
    return (cx + (px - cx) * math.cos(a) - (py - cy) * math.sin(a),
            cy + (px - cx) * math.sin(a) + (py - cy) * math.cos(a))
corners = [rot(x, y, fx, fy, tilt) for x, y in
           [(fx - fw/2, fy - fh/2), (fx + fw/2, fy - fh/2), (fx + fw/2, fy + fh/2), (fx - fw/2, fy + fh/2)]]
soft_ellipse((fx - 105, fy - 70, fx + 115, fy + 92), (120, 84, 52), 55, 12)
poly(corners, fill=(146, 96, 58, 255))
inner = [rot(x, y, fx, fy, tilt) for x, y in
         [(fx - fw/2 + 16, fy - fh/2 + 16), (fx + fw/2 - 16, fy - fh/2 + 16),
          (fx + fw/2 - 16, fy + fh/2 - 16), (fx - fw/2 + 16, fy + fh/2 - 16)]]
poly(inner, fill=(188, 224, 222, 255))
# fish inside frame
fcx, fcy = fx - 6, fy + 4
fish = [rot(fcx + dx, fcy + dy, fx, fy, tilt) for dx, dy in
        [(-58, 0), (-28, -26), (24, -24), (48, 0), (24, 24), (-28, 26)]]
spoly(fish, fill=(240, 140, 84, 255))
tail = [rot(fcx + dx, fcy + dy, fx, fy, tilt) for dx, dy in [(44, 0), (72, -24), (72, 24)]]
poly(tail, fill=(222, 112, 62, 255))
ex, ey = rot(fcx - 34, fcy - 6, fx, fy, tilt)
ell((ex - 6, ey - 6, ex + 6, ey + 6), fill=(52, 44, 40, 255))
# nail + dangling string
ell((fx - 70, fy - 118, fx - 56, fy - 104), fill=(110, 84, 60, 255))
line([(fx - 63, fy - 108), (fx - 92, fy - 72)], (150, 118, 84, 255), 3)
line([(fx - 63, fy - 108), (fx + 66, fy - 60)], (150, 118, 84, 140), 3)

# sunbeam from upper left (soft, narrow)
_beam = Image.new("RGBA", img.size, (0, 0, 0, 0)); _bd = ImageDraw.Draw(_beam)
_bd.polygon([P(p) for p in [(0, 0), (250, 0), (560, 716), (90, 716)]], fill=(255, 244, 196, 66))
img.alpha_composite(_beam.filter(ImageFilter.GaussianBlur(26 * SS)))

# rug
soft_ellipse((92, 742, 952, 990), (90, 58, 36), 80, 16)
ell((104, 736, 944, 984), fill=(94, 148, 138, 255))
ell((138, 756, 910, 964), fill=(116, 168, 154, 255))
ell((196, 782, 852, 938), fill=(128, 178, 162, 255))
arc((138, 756, 910, 964), 0, 360, (238, 214, 170, 200), 5)
for ang in range(0, 360, 24):  # rug dots
    a = math.radians(ang)
    x = 524 + math.cos(a) * 352; y = 860 + math.sin(a) * 88
    ell((x - 7, y - 5, x + 7, y + 5), fill=(238, 214, 170, 190))

# ---------- soil spill (under pot, right) ----------
soft_ellipse((560, 806, 986, 946), (80, 50, 30), 85, 14)
spoly([(596, 872), (650, 822), (724, 806), (806, 818), (884, 846), (936, 884),
       (902, 918), (796, 934), (680, 928), (610, 908)], fill=(92, 60, 38, 255))
spoly([(646, 866), (706, 832), (786, 832), (852, 858), (830, 892), (740, 904), (668, 894)],
      fill=(116, 78, 48, 255))
for _ in range(170):  # soil clumps / speckles
    x = rnd.gauss(772, 118); y = rnd.gauss(874, 34)
    if 560 < x < 970 and 800 < y < 945:
        r = rnd.uniform(3, 11)
        ell((x - r, y - r * .7, x + r, y + r * .7),
            fill=rnd.choice([(70, 44, 28, 255), (132, 92, 56, 255), (104, 68, 42, 255), (152, 112, 70, 255)]))
for _ in range(60):  # scattered crumbs trailing left
    x = rnd.uniform(470, 700); y = rnd.uniform(848, 936); r = rnd.uniform(2, 6)
    ell((x - r, y - r * .7, x + r, y + r * .7), fill=(104, 68, 42, 230))

# pawprints in soil, walking away from the mess toward the cat
def pawprint(cx, cy, ang, s, col=(66, 42, 26, 235)):
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
    def pt(dx, dy): return (cx + ux * dx * s + vx * dy * s, cy + uy * dx * s + vy * dy * s)
    pad = [pt(math.cos(t) * 16, math.sin(t) * 12) for t in [i * math.pi / 8 for i in range(16)]]
    poly(pad, fill=col)
    for dx, dy in ((19, -19), (27, -7), (27, 7), (19, 19)):
        tx, ty = pt(dx, dy); r = 7.5 * s
        ell((tx - r, ty - r, tx + r, ty + r), fill=col)
pawprint(648, 902, 168, 1.05)
pawprint(578, 872, 190, 1.0)
pawprint(520, 912, 165, 0.95)
pawprint(714, 852, 150, 0.9, (66, 42, 26, 190))

# ---------- overturned flowerpot (right) ----------
# uprooted plant first (behind pot mouth): soil ball, roots, sprawled leaves
spoly([(700, 792), (748, 762), (800, 776), (812, 816), (768, 844), (716, 836), (692, 816)],
      fill=(84, 54, 34, 255))
for i in range(14):  # roots
    a = rnd.uniform(-2.6, -0.4); x0, y0 = 752 + rnd.uniform(-34, 34), 800 + rnd.uniform(-16, 16)
    sline([(x0, y0), (x0 + math.cos(a) * 34, y0 + math.sin(a) * 30),
           (x0 + math.cos(a) * 62 + rnd.uniform(-14, 14), y0 + math.sin(a) * 52)],
          (196, 164, 116, 255), 3)
for (sx, sy, ex, ey) in [(748, 786, 676, 700), (760, 780, 742, 672), (774, 786, 828, 692), (740, 794, 648, 758)]:
    sline([(sx, sy), ((sx + ex) / 2 + 10, (sy + ey) / 2 - 16), (ex, ey)], (58, 128, 70, 255), 8)
leaf(656, 688, -138, 104, 30, (76, 158, 84, 255))
leaf(738, 652, -96, 112, 32, (92, 172, 92, 255))
leaf(842, 680, -48, 104, 30, (66, 146, 78, 255))
leaf(632, 752, 172, 92, 26, (86, 164, 88, 255))
leaf(792, 716, -72, 84, 24, (104, 184, 100, 255))
# one droopy flower
for k in range(6):
    a = math.radians(k * 60 + 18)
    ell((738 + math.cos(a) * 20 - 17, 626 + math.sin(a) * 20 - 17,
         738 + math.cos(a) * 20 + 17, 626 + math.sin(a) * 20 + 17), fill=(244, 150, 170, 255))
ell((722, 610, 754, 642), fill=(250, 204, 84, 255))

# pot body lying on its side, mouth facing left-down toward soil
spoly([(742, 700), (862, 664), (948, 700), (952, 812), (884, 866), (782, 852), (730, 788)],
      fill=(196, 96, 58, 255))
spoly([(742, 700), (862, 664), (948, 700), (940, 748), (820, 726), (744, 748)],
      fill=(220, 122, 74, 255))  # lit top
spoly([(782, 852), (884, 866), (952, 812), (946, 842), (876, 890), (800, 880)],
      fill=(158, 72, 42, 255))   # shaded underside
# rim band + mouth opening
ell((694, 682, 792, 856), fill=(228, 134, 84, 255))
ell((706, 696, 782, 842), fill=(172, 78, 46, 255))
ell((718, 712, 772, 826), fill=(74, 44, 28, 255))       # dark soil inside mouth
ell((726, 724, 766, 782), fill=(98, 62, 38, 255))
arc((694, 682, 792, 856), 100, 265, (250, 178, 128, 255), 7)  # rim highlight
# base ring at far end + crack + highlight stripe
arc((884, 682, 968, 848), -72, 78, (150, 68, 40, 255), 9)
sline([(842, 712), (868, 748), (856, 780), (884, 812)], (128, 56, 34, 255), 5)
sline([(800, 700), (884, 688), (932, 714)], (244, 168, 116, 200), 10)
# broken shard
poly([(626, 820), (678, 806), (664, 846), (622, 850)], fill=(206, 108, 66, 255))
poly([(626, 820), (678, 806), (668, 824), (630, 834)], fill=(232, 142, 92, 255))
# uprooted plant sprawled in FRONT of the pot mouth, on the soil
sline([(724, 816), (664, 792), (612, 806)], (58, 128, 70, 255), 8)
sline([(730, 836), (676, 852), (626, 846)], (58, 128, 70, 255), 8)
leaf(652, 762, -142, 102, 29, (76, 158, 84, 255))
leaf(640, 842, 178, 92, 26, (92, 172, 92, 255))
leaf(690, 726, -104, 84, 24, (104, 184, 100, 255))
# soil mound spilling in front of the pot base
spoly([(688, 902), (756, 872), (848, 876), (922, 904), (896, 936), (784, 946), (706, 934)],
      fill=(104, 68, 42, 255))
for _ in range(70):
    x = rnd.gauss(806, 74); y = rnd.gauss(912, 20); r = rnd.uniform(3, 9)
    if 680 < x < 940 and 866 < y < 950:
        ell((x - r, y - r * .7, x + r, y + r * .7),
            fill=rnd.choice([(70, 44, 28, 255), (140, 98, 60, 255), (120, 80, 50, 255)]))
for k in range(6):  # fallen flower face-up on soil
    a = math.radians(k * 60 + 10)
    ell((768 + math.cos(a) * 17 - 15, 928 + math.sin(a) * 15 - 14,
         768 + math.cos(a) * 17 + 15, 928 + math.sin(a) * 15 + 14), fill=(244, 150, 170, 255))
ell((754, 914, 782, 942), fill=(250, 204, 84, 255))

# ---------- tipped coffee cup (front left) ----------
spoly([(44, 908), (144, 880), (248, 896), (282, 930), (216, 960), (96, 960), (50, 938)],
      fill=(112, 66, 38, 255))  # coffee puddle
spoly([(92, 914), (178, 896), (244, 912), (208, 940), (120, 942)], fill=(140, 88, 50, 255))
arc((104, 900, 238, 946), 190, 320, (220, 176, 128, 220), 6)  # glossy sheen
for (x, y, r) in [(296, 922, 9), (318, 944, 6), (36, 946, 7), (272, 962, 5)]:
    ell((x - r, y - r * .7, x + r, y + r * .7), fill=(112, 66, 38, 255))
soft_ellipse((52, 842, 238, 926), (80, 50, 30), 70, 10)
# cup on its side, mouth toward puddle
spoly([(78, 814), (184, 798), (222, 842), (194, 898), (104, 906), (68, 860)],
      fill=(250, 246, 238, 255))
spoly([(78, 814), (184, 798), (204, 824), (96, 842), (74, 838)], fill=(255, 255, 250, 255))
ell((172, 796, 236, 900), fill=(64, 148, 150, 255))   # teal rim band
ell((184, 812, 226, 886), fill=(92, 66, 42, 255))     # coffee inside
arc((172, 796, 236, 900), 110, 260, (168, 224, 220, 255), 6)
arc((52, 820, 122, 896), 95, 275, (232, 224, 210, 255), 13)  # handle
arc((52, 820, 122, 896), 95, 275, (196, 186, 168, 255), 4)
sline([(104, 834), (152, 826)], (210, 200, 182, 255), 6)
leaf(128, 856, -30, 44, 15, (64, 148, 150, 255), vein=(240, 250, 248, 255))  # cup motif

# ---------- THE CAT (large, centre, proud) ----------
CX = 452
soft_ellipse((CX - 238, 820, CX + 248, 946), (70, 44, 26), 95, 16)
# tail curling round the front, tip flicked up at right
tail_pts = [(CX + 168, 838), (CX + 238, 862), (CX + 252, 906), (CX + 176, 934),
            (CX + 60, 940), (CX - 60, 936), (CX - 150, 922)]
sline(tail_pts, (232, 138, 62, 255), 54)
sline(tail_pts, (244, 158, 80, 255), 38)
for (tx, ty, a0, a1) in [(CX + 226, 884, -40, 90), (CX + 150, 922, 20, 150),
                          (CX + 30, 930, 30, 150), (CX - 96, 924, 40, 150)]:
    arc((tx - 30, ty - 30, tx + 30, ty + 30), a0, a1, (196, 100, 44, 255), 13)
ell((CX - 182, 902, CX - 128, 942), fill=(252, 222, 182, 255))  # cream tail tip

ORANGE = (240, 150, 72, 255); ORANGE_D = (214, 116, 48, 255)
CREAM = (255, 240, 218, 255); STRIPE = (198, 102, 44, 255)
# haunches
ell((CX - 212, 656, CX - 52, 916), fill=ORANGE)
ell((CX + 52, 656, CX + 212, 916), fill=ORANGE)
arc((CX - 212, 656, CX - 52, 916), 60, 190, ORANGE_D, 10)
arc((CX + 52, 656, CX + 212, 916), -10, 120, ORANGE_D, 10)
for sgn in (-1, 1):  # haunch stripes
    for i, yy in enumerate((716, 766, 816)):
        arc((CX + sgn * 128 - 58, yy - 44, CX + sgn * 128 + 58, yy + 44),
            200 if sgn < 0 else -20, 320 if sgn < 0 else 100, STRIPE, 11)
# body: upright pear, chest puffed
spoly([(CX - 128, 520), (CX - 168, 660), (CX - 158, 820), (CX - 92, 900),
       (CX + 92, 900), (CX + 158, 820), (CX + 168, 660), (CX + 128, 520),
       (CX + 60, 468), (CX - 60, 468)], fill=ORANGE)
# cream chest/belly bib
spoly([(CX - 78, 540), (CX - 96, 700), (CX - 74, 856), (CX, 892),
       (CX + 74, 856), (CX + 96, 700), (CX + 78, 540), (CX, 500)], fill=CREAM)
# side shading + fur strokes
for sgn in (-1, 1):
    sline([(CX + sgn * 150, 620), (CX + sgn * 158, 760), (CX + sgn * 128, 868)],
          (222, 126, 56, 160), 16)
for _ in range(70):
    sgn = rnd.choice((-1, 1)); x = CX + sgn * rnd.uniform(104, 156); y = rnd.uniform(560, 860)
    line([(x, y), (x + sgn * rnd.uniform(4, 12), y + rnd.uniform(12, 24))],
         rnd.choice([(250, 176, 104, 150), (214, 116, 48, 130)]), 3)
# front legs: straight proud columns
for sgn in (-1, 1):
    spoly([(CX + sgn * 88 - 34, 660), (CX + sgn * 88 + 34, 660),
           (CX + sgn * 88 + 38, 872), (CX + sgn * 88 - 38, 872)], fill=ORANGE)
    line([(CX + sgn * 88 - 34, 700), (CX + sgn * 88 - 36, 856)], ORANGE_D, 5)
    line([(CX + sgn * 88 + 34, 700), (CX + sgn * 88 + 36, 856)], ORANGE_D, 5)
    for yy in (724, 772):  # leg stripes
        arc((CX + sgn * 88 - 36, yy - 26, CX + sgn * 88 + 36, yy + 26), 15, 165, STRIPE, 9)
    # paw
    ell((CX + sgn * 88 - 52, 856, CX + sgn * 88 + 52, 920), fill=CREAM)
    arc((CX + sgn * 88 - 52, 856, CX + sgn * 88 + 52, 920), 10, 170, (226, 196, 162, 255), 5)
    for dx in (-18, 18):  # toe lines
        line([(CX + sgn * 88 + dx, 884), (CX + sgn * 88 + dx, 908)], (196, 158, 122, 255), 4)
# soil on the right paw — the smoking gun
for (dx, dy, r) in [(30, 886, 15), (52, 898, 11), (8, 902, 10), (44, 876, 8)]:
    ell((CX + 88 + dx - r, dy - r * .75, CX + 88 + dx + r, dy + r * .75), fill=(96, 62, 38, 235))

# ears (behind head), chin-up tilt: head centre high
HY = 356
for sgn in (-1, 1):
    spoly([(CX + sgn * 62, HY - 128), (CX + sgn * 148, HY - 238), (CX + sgn * 178, HY - 96),
           (CX + sgn * 128, HY - 44)], fill=ORANGE)
    spoly([(CX + sgn * 92, HY - 116), (CX + sgn * 140, HY - 196), (CX + sgn * 152, HY - 104),
           (CX + sgn * 122, HY - 66)], fill=(248, 178, 168, 255))
    sline([(CX + sgn * 70, HY - 124), (CX + sgn * 146, HY - 232)], ORANGE_D, 6)
# head: big round cheeks
ell((CX - 186, HY - 158, CX + 186, HY + 176), fill=ORANGE)
ell((CX - 186, HY - 158, CX + 186, HY + 176), outline=ORANGE_D, width=int(3 * SS))
# cheek fluff tufts
for sgn in (-1, 1):
    for i, dy in enumerate((-6, 42, 88)):
        spoly([(CX + sgn * 168, HY + dy), (CX + sgn * 214, HY + dy + 26), (CX + sgn * 162, HY + dy + 48)],
              fill=ORANGE)
# cream muzzle / chin
ell((CX - 104, HY + 44, CX + 104, HY + 176), fill=CREAM)
ell((CX - 52, HY + 118, CX + 52, HY + 184), fill=CREAM)
# forehead + cheek stripes
for dx in (-46, 0, 46):
    sline([(CX + dx, HY - 152), (CX + dx * 1.08, HY - 104)], STRIPE, 13)
for sgn in (-1, 1):
    for dy in (6, 48):
        sline([(CX + sgn * 178, HY + dy), (CX + sgn * 128, HY + dy + 12)], STRIPE, 11)
# blush
soft_ellipse((CX - 168, HY + 58, CX - 96, HY + 104), (246, 150, 130), 70, 10)
soft_ellipse((CX + 96, HY + 58, CX + 168, HY + 104), (246, 150, 130), 70, 10)

# eyes: half-lidded, pupils slid sideways (looking away from the mess)
for sgn in (-1, 1):
    ex = CX + sgn * 82; ey = HY - 6
    ell((ex - 44, ey - 30, ex + 44, ey + 30), fill=(255, 252, 244, 255))
    ell((ex - 44, ey - 30, ex + 44, ey + 30), outline=(120, 72, 40, 255), width=int(4 * SS))
    # iris pushed to outer-left (away from pot on the right)
    ell((ex - 40, ey - 24, ex + 2, ey + 26), fill=(84, 156, 96, 255))
    ell((ex - 30, ey - 20, ex - 12, ey + 22), fill=(38, 34, 32, 255))  # slit pupil
    ell((ex - 36, ey - 18, ex - 24, ey - 6), fill=(255, 255, 255, 255))
    # heavy smug eyelid covering top half
    pieslice((ex - 46, ey - 34, ex + 46, ey + 34), 180, 360, fill=ORANGE)
    arc((ex - 46, ey - 34, ex + 46, ey + 34), 180, 360, (146, 84, 42, 255), 7)
    line([(ex - 46, ey - 2), (ex + 46, ey - 8)], (146, 84, 42, 255), 6)  # lid line, tilted smug
    # raised brow arc
    arc((ex - 42, ey - 78, ex + 42, ey - 34), 195, 345, STRIPE, 8)

# nose + smug asymmetric mouth
spoly([(CX - 22, HY + 66), (CX + 22, HY + 66), (CX, HY + 92)], fill=(238, 122, 134, 255))
ell((CX - 14, HY + 68, CX + 2, HY + 78), fill=(252, 172, 180, 255))
line([(CX, HY + 92), (CX, HY + 106)], (150, 92, 72, 255), 5)
arc((CX - 52, HY + 84, CX + 2, HY + 132), 15, 130, (150, 92, 72, 255), 6)   # small left curve
arc((CX - 2, HY + 80, CX + 66, HY + 140), 25, 145, (150, 92, 72, 255), 7)   # bigger smirk right
# whiskers
for sgn in (-1, 1):
    for i, dy in enumerate((64, 88, 112)):
        sline([(CX + sgn * 66, HY + dy), (CX + sgn * 168, HY + dy - 16 + i * 18),
               (CX + sgn * 238, HY + dy - 26 + i * 26)], (255, 250, 240, 220), 4)

# the incriminating leaf on top of the head
leaf(CX + 34, HY - 176, -24, 118, 34, (82, 166, 88, 255))
line([(CX - 6, HY - 158), (CX - 26, HY - 138)], (58, 128, 70, 255), 5)  # stem
# a second tiny leaf stuck to chest fur
leaf(CX - 118, 618, 38, 56, 17, (96, 176, 96, 255))

# foreground scattered leaves + soil over rug edge
leaf(612, 942, 14, 74, 22, (86, 164, 88, 255))
leaf(884, 946, -160, 66, 20, (76, 154, 82, 255))
leaf(356, 962, 168, 58, 18, (96, 176, 96, 255))
# muddy pawprint trail in the foreground, pot -> cat (the getaway route)
pawprint(826, 968, 186, 1.2, (104, 68, 42, 235))
pawprint(712, 986, 202, 1.15, (104, 68, 42, 225))
pawprint(606, 966, 178, 1.1, (104, 68, 42, 215))

# ---------- finish: vignette + grain ----------
# gentle vignette: dark overlay whose alpha grows only near the edges
mask = Image.new("L", img.size, 0)
ImageDraw.Draw(mask).ellipse(B((-120, -120, 1144, 1144)), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(55 * SS))
dark = Image.new("RGBA", img.size, (74, 44, 26, 255))
dark.putalpha(mask.point(lambda v: int((255 - v) * 0.32)))
img.alpha_composite(dark)

out = img.convert("RGB").resize((W, W), Image.LANCZOS)
px = out.load(); grnd = random.Random(4242)
for yy in range(W):
    for xx in range(W):
        if (xx + 2 * yy) % 3:
            continue  # sparse grain keeps PNG well under 1 MiB
        n = grnd.randint(-4, 4)
        r, g, b = px[xx, yy]
        px[xx, yy] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))

dest = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
out.save(dest, "PNG", optimize=True)
print(dest, out.size, os.path.getsize(dest))
