#!/usr/bin/env python3
"""One wordless picture: a reindeer napping, harness half on, Santa waiting.

Pure standard library. Draws with a small scanline rasterizer and writes
entry.png (1024x1024) into MAKEFUN_OUTPUT_DIR, or /output by default.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
PIX = bytearray(W * H * 3)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PIX[i:i + 3] = bytes(color)


def span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    row = bytes(color) * (x1 - x0 + 1)
    i = (y * W + x0) * 3
    PIX[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cr = math.cos(rot)
    sr = math.sin(rot)
    reach = int(math.hypot(rx, ry)) + 2
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        dy = y - cy
        # Solve the rotated-ellipse quadratic for this scanline.
        a = (cr / rx) ** 2 + (sr / ry) ** 2
        b = 2.0 * dy * cr * sr * (1.0 / rx ** 2 - 1.0 / ry ** 2)
        c = (sr * dy / rx) ** 2 + (cr * dy / ry) ** 2 - 1.0
        disc = b * b - 4.0 * a * c
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span(y, cx + (-b - root) / (2.0 * a), cx + (-b + root) / (2.0 * a), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, r, thick, color):
    for step in range(max(24, int(r * 6))):
        ang = step / max(24, int(r * 6)) * math.tau
        circle(cx + r * math.cos(ang), cy + r * math.sin(ang), thick, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def line(x0, y0, x1, y1, thick, color):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 1.6))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick, color)


def curve(points, thick, color):
    # Quadratic-ish chain through control points, sampled smoothly.
    for i in range(len(points) - 2):
        p0, p1, p2 = points[i], points[i + 1], points[i + 2]
        for s in range(41):
            t = s / 40.0
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
            circle(x, y, thick, color)


def arc(cx, cy, r, start, end, thick, color):
    steps = max(8, int(abs(end - start) * r))
    for i in range(steps + 1):
        ang = start + (end - start) * i / steps
        circle(cx + r * math.cos(ang), cy + r * math.sin(ang), thick, color)


def outlined_ellipse(cx, cy, rx, ry, fill, edge, rot=0.0, grow=7):
    ellipse(cx, cy, rx + grow, ry + grow, edge, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


# Palette
NAVY = (18, 28, 74)
SKY_LOW = (64, 74, 138)
MOON = (250, 238, 196)
SNOW = (238, 244, 252)
SNOW_SHADE = (186, 205, 235)
PINE = (24, 78, 66)
PINE_DARK = (15, 54, 50)
TRUNK = (92, 58, 38)
BROWN = (158, 102, 62)
BROWN_DARK = (104, 64, 38)
TAN = (205, 156, 104)
CREAM = (246, 226, 190)
RED = (196, 38, 44)
RED_DARK = (128, 24, 34)
GOLD = (244, 184, 64)
GREEN = (38, 138, 86)
PINK = (244, 138, 158)
INK = (44, 34, 40)
HAY = (226, 182, 92)
HAY_DARK = (188, 142, 62)


def sky():
    for y in range(H):
        t = y / H
        color = tuple(int(NAVY[i] + (SKY_LOW[i] - NAVY[i]) * min(1.0, t * 1.5))
                      for i in range(3))
        span(y, 0, W - 1, color)
    seed = 1234567
    for _ in range(170):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 620
        r = 1 + seed % 3
        circle(x, y, r, (255, 250, 220) if seed % 4 else (190, 210, 255))
    # Moon with a soft halo, top right.
    circle(862, 148, 118, (52, 64, 122))
    circle(862, 148, 100, (74, 84, 142))
    circle(862, 148, 84, MOON)
    circle(828, 118, 15, (232, 214, 168))
    circle(892, 176, 11, (232, 214, 168))
    circle(884, 104, 8, (232, 214, 168))


def pine(x, base, size):
    polygon([(x - 10, base), (x + 10, base), (x + 7, base - size * 0.22),
             (x - 7, base - size * 0.22)], TRUNK)
    for i, frac in enumerate((1.0, 0.78, 0.54)):
        w = size * 0.42 * frac
        top = base - size * (0.30 + 0.27 * i)
        bot = base - size * (0.10 + 0.24 * i)
        polygon([(x - w, bot), (x + w, bot), (x, top - size * 0.22)],
                PINE if i % 2 == 0 else PINE_DARK)
        polygon([(x - w * 0.45, bot - size * 0.13), (x + w * 0.1, bot - size * 0.13),
                 (x, top - size * 0.20)], SNOW)


def ground():
    ellipse(180, 790, 560, 190, (206, 220, 244))
    ellipse(900, 800, 520, 200, (216, 228, 248))
    ellipse(512, 1010, 760, 330, SNOW)
    ellipse(512, 930, 700, 210, SNOW)
    # Pacing footprints where Santa has been waiting.
    for i in range(7):
        x = 600 + i * 34
        y = 918 + (14 if i % 2 else -6)
        ellipse(x, y, 17, 7, SNOW_SHADE, 0.25 if i % 2 else -0.25)


def sleigh():
    # Gifts and sack first, body over their bases.
    polygon([(838, 612), (922, 596), (940, 500), (872, 452), (806, 512)], GREEN)
    ellipse(874, 486, 52, 42, (52, 158, 100), -0.3)
    polygon([(790, 610), (858, 610), (858, 536), (790, 536)], (66, 110, 196))
    line(824, 536, 824, 610, 7, GOLD)
    line(790, 572, 858, 572, 7, GOLD)
    polygon([(892, 616), (962, 606), (956, 532), (888, 542)], (150, 76, 170))
    line(924, 538, 928, 612, 7, (250, 214, 96))
    # Body: deep red tub with a curled front at the left.
    polygon([(742, 618), (982, 596), (1002, 668), (952, 736), (790, 742),
             (730, 690)], RED_DARK)
    polygon([(750, 612), (976, 590), (994, 660), (946, 724), (796, 730),
             (740, 682)], RED)
    curve([(742, 618), (850, 596), (984, 596)], 10, GOLD)
    curve([(748, 682), (850, 716), (950, 700)], 6, (238, 120, 92))
    circle(758, 646, 24, GOLD)
    circle(758, 646, 13, RED_DARK)
    # Runner and struts.
    line(800, 730, 812, 786, 8, GOLD)
    line(930, 722, 918, 786, 8, GOLD)
    curve([(716, 762), (760, 800), (850, 792)], 9, GOLD)
    line(830, 792, 986, 792, 9, GOLD)
    arc(716, 748, 26, math.pi * 0.5, math.pi * 1.65, 9, GOLD)
    # Warm bulbs along the sleigh rim.
    for i, x in enumerate(range(782, 976, 32)):
        bulb = [(255, 96, 96), (255, 205, 84), (110, 220, 150), (110, 180, 255)][i % 4]
        circle(x, 626 + (i % 2) * 8, 9, bulb)
        circle(x - 3, 622 + (i % 2) * 8, 3, (255, 255, 240))


def santa():
    x = 676
    # Tapping boot, lifted at the toe, with motion arcs.
    line(x + 28, 826, x + 34, 884, 17, RED_DARK)
    ellipse(x + 52, 896, 34, 15, INK, -0.35)
    ellipse(x - 30, 902, 36, 15, INK)
    arc(x + 86, 884, 30, -0.9, 0.7, 5, SNOW_SHADE)
    arc(x + 86, 884, 48, -0.8, 0.6, 5, SNOW_SHADE)
    # Coat, belt, trim.
    polygon([(x - 62, 884), (x + 62, 884), (x + 48, 668), (x - 48, 668)], RED_DARK)
    polygon([(x - 54, 878), (x + 54, 878), (x + 41, 674), (x - 41, 674)], RED)
    line(x, 674, x, 878, 11, SNOW)
    polygon([(x - 52, 772), (x + 52, 772), (x + 54, 808), (x - 54, 808)], INK)
    polygon([(x - 18, 776), (x + 18, 776), (x + 18, 804), (x - 18, 804)], GOLD)
    polygon([(x - 9, 783), (x + 9, 783), (x + 9, 797), (x - 9, 797)], INK)
    # Arm on hip (left), arm raised with the pocket watch (right).
    line(x - 44, 700, x - 92, 764, 20, RED)
    line(x - 92, 764, x - 52, 800, 18, RED)
    circle(x - 50, 802, 17, (246, 196, 158))
    line(x + 44, 700, x + 96, 646, 20, RED)
    circle(x + 100, 642, 17, (246, 196, 158))
    # Pocket watch dangling from the raised hand, chain to the belt.
    curve([(x + 100, 642), (x + 118, 700), (x + 96, 742)], 4, GOLD)
    circle(x + 94, 762, 30, GOLD)
    circle(x + 94, 762, 23, (255, 250, 232))
    line(x + 94, 762, x + 94, 744, 4, INK)
    line(x + 94, 762, x + 108, 770, 4, INK)
    # Beard, face, hat.
    outlined_ellipse(x, 612, 62, 78, SNOW, SNOW_SHADE, 0.0, 5)
    ellipse(x, 566, 44, 40, (246, 196, 158))
    ellipse(x - 20, 626, 30, 44, SNOW, 0.25)
    ellipse(x + 20, 626, 30, 44, SNOW, -0.25)
    ellipse(x, 600, 30, 15, SNOW)
    circle(x, 584, 11, (232, 140, 120))
    # One raised eyebrow, eyes glancing down at the sleeper.
    arc(x - 20, 562, 11, math.pi * 1.05, math.pi * 1.95, 5, INK)
    arc(x + 20, 556, 11, math.pi * 1.05, math.pi * 1.95, 5, SNOW)
    circle(x - 22, 570, 5, INK)
    circle(x + 18, 570, 5, INK)
    polygon([(x - 52, 540), (x + 52, 540), (x + 88, 452), (x + 30, 470),
             (x - 6, 500)], RED)
    ellipse(x, 542, 58, 17, SNOW)
    circle(x + 92, 450, 21, SNOW)


def reindeer():
    # Hay bed.
    ellipse(372, 858, 330, 104, HAY_DARK)
    ellipse(372, 842, 322, 96, HAY)
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = 90 + seed % 570
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 792 + seed % 110
        line(x, y, x + 34 - seed % 30, y - 8 + seed % 16, 3, HAY_DARK)
    # Sprawled legs behind the body.
    line(560, 736, 686, 706, 27, BROWN_DARK)
    ellipse(700, 704, 30, 19, INK, -0.35)
    line(540, 800, 690, 856, 29, BROWN)
    ellipse(708, 862, 32, 20, INK, 0.25)
    # Body on its side, belly up toward the viewer.
    outlined_ellipse(398, 728, 262, 140, BROWN, BROWN_DARK, -0.10, 8)
    ellipse(420, 772, 196, 88, CREAM, -0.10)
    ellipse(300, 680, 90, 62, TAN, -0.25)
    # Front legs flopped over the belly, hooves in the air.
    line(300, 742, 196, 830, 26, BROWN)
    ellipse(184, 844, 30, 19, INK, 0.6)
    line(360, 776, 300, 884, 26, BROWN_DARK)
    ellipse(294, 898, 30, 19, INK, 0.15)
    # Tail flicked over the hay.
    ellipse(648, 748, 42, 24, CREAM, -0.7)
    # Harness half on: one strap buckled across the chest...
    polygon([(268, 606), (322, 592), (420, 806), (362, 824)], RED_DARK)
    polygon([(278, 610), (316, 600), (408, 800), (368, 812)], RED)
    polygon([(330, 690), (376, 678), (388, 722), (342, 734)], GOLD)
    polygon([(343, 694), (364, 688), (371, 714), (350, 720)], RED_DARK)
    for i, (bx, by) in enumerate(((300, 640), (330, 706), (356, 766))):
        circle(bx, by, 15, GOLD)
        circle(bx - 4, by - 5, 5, (255, 236, 170))
        arc(bx, by + 4, 9, 0.2, math.pi - 0.2, 3, (150, 104, 30))
    # ...the other strap unbuckled, trailing in the snow toward Santa.
    curve([(420, 800), (520, 872), (620, 856)], 11, RED_DARK)
    curve([(620, 856), (668, 846), (688, 812)], 11, RED_DARK)
    polygon([(676, 786), (714, 796), (706, 832), (668, 822)], GOLD)
    polygon([(684, 797), (702, 801), (698, 820), (680, 816)], SNOW)
    # Loose rein sagging from the collar to Santa's side of the snow.
    curve([(300, 640), (470, 760), (628, 806)], 7, (90, 52, 36))
    # Antlers, tangled in a string of lights.
    for base, tip, flip in (((252, 540), (338, 372), 1), ((196, 536), (132, 384), -1)):
        line(base[0], base[1], tip[0], tip[1], 13, (122, 84, 50))
        for t, length in ((0.35, 74), (0.58, 62), (0.8, 48)):
            bx = base[0] + (tip[0] - base[0]) * t
            by = base[1] + (tip[1] - base[1]) * t
            line(bx, by, bx + flip * length, by - length * 0.72, 9, (122, 84, 50))
            line(bx, by, bx - flip * length * 0.45, by - length * 0.8, 8, (122, 84, 50))
    curve([(132, 400), (238, 470), (338, 388)], 5, (52, 84, 62))
    for i, (bx, by) in enumerate(((158, 424), (206, 448), (256, 446),
                                   (302, 420), (330, 394))):
        bulb = [(255, 96, 96), (255, 205, 84), (110, 220, 150),
                (110, 180, 255), (255, 150, 200)][i]
        circle(bx, by + 13, 12, bulb)
        circle(bx - 4, by + 8, 4, (255, 255, 240))
    # Ears, one flopped over an eye.
    ellipse(300, 566, 52, 24, BROWN_DARK, -0.55)
    ellipse(296, 566, 36, 14, PINK, -0.55)
    # Head resting sideways on a gift sack used as a pillow.
    ellipse(186, 756, 112, 62, (38, 122, 80), -0.06)
    ellipse(186, 748, 104, 54, GREEN, -0.06)
    polygon([(258, 716), (300, 682), (306, 724), (272, 742)], GREEN)
    circle(272, 722, 14, GOLD)
    line(150, 706, 142, 792, 7, (52, 158, 100))
    outlined_ellipse(214, 618, 122, 92, BROWN, BROWN_DARK, 0.32, 8)
    ellipse(150, 664, 74, 52, CREAM, 0.32)
    ellipse(112, 682, 44, 30, TAN, 0.32)
    # Shiny red nose, tongue out, drool.
    circle(78, 656, 29, RED_DARK)
    circle(78, 656, 24, (232, 52, 58))
    circle(69, 646, 8, (255, 190, 190))
    ellipse(128, 716, 30, 15, PINK, 0.5)
    line(112, 706, 142, 724, 4, (214, 96, 120))
    circle(96, 736, 8, (170, 216, 248))
    circle(92, 758, 6, (170, 216, 248))
    # Closed, contented eye and a rosy cheek.
    arc(222, 600, 26, math.pi * 0.12, math.pi * 0.88, 7, INK)
    circle(258, 648, 20, (238, 150, 128))
    arc(160, 626, 16, math.pi * 0.1, math.pi * 0.8, 5, BROWN_DARK)


def alarm_clock():
    # Tipped over in the snow, snoozed one time too many.
    cx, cy = 566, 918
    circle(cx - 38, cy - 44, 20, GOLD)
    circle(cx + 40, cy - 40, 20, GOLD)
    line(cx - 30, cy - 30, cx - 8, cy - 8, 8, GOLD)
    line(cx + 32, cy - 28, cx + 10, cy - 8, 8, GOLD)
    circle(cx, cy, 52, RED_DARK)
    circle(cx, cy, 45, RED)
    circle(cx, cy, 37, (255, 250, 232))
    for i in range(12):
        ang = i * math.tau / 12
        circle(cx + 29 * math.cos(ang), cy + 29 * math.sin(ang), 3, INK)
    line(cx, cy, cx + 4, cy - 27, 5, INK)
    line(cx, cy, cx + 22, cy + 12, 5, INK)
    circle(cx, cy, 6, RED)
    line(cx - 30, cy + 42, cx - 46, cy + 62, 8, INK)
    line(cx + 30, cy + 42, cx + 48, cy + 60, 8, INK)


def dream():
    # Sleep bubbles rising to a beach-holiday dream.
    for cx, cy, r in ((150, 560, 13), (176, 512, 19), (216, 452, 27)):
        circle(cx, cy, r, (214, 232, 252))
        circle(cx - r // 3, cy - r // 3, max(3, r // 4), (255, 255, 255))
    cx, cy, r = 330, 300, 118
    circle(cx, cy, r + 7, (214, 232, 252))
    circle(cx, cy, r, (190, 228, 250))
    # Inside: sun, sea, sand, a striped umbrella.
    for y in range(cy - r, cy + r + 1):
        half = math.sqrt(max(0, r * r - (y - cy) ** 2))
        if y > cy + 38:
            span(y, cx - half, cx + half, (250, 222, 150))
        elif y > cy + 6:
            span(y, cx - half, cx + half, (84, 190, 220))
    circle(cx + 66, cy - 62, 27, (255, 205, 84))
    line(cx - 18, cy + 66, cx - 30, cy - 34, 7, TRUNK)
    polygon([(cx - 96, cy - 26), (cx + 38, cy - 26), (cx - 30, cy - 88)], RED)
    polygon([(cx - 62, cy - 26), (cx - 30, cy - 88), (cx + 2, cy - 26)], SNOW)
    # A tiny deckchair shadow under the umbrella.
    polygon([(cx - 66, cy + 72), (cx - 6, cy + 72), (cx - 22, cy + 44),
             (cx - 52, cy + 44)], (66, 110, 196))


def snowfall():
    seed = 24681357
    for _ in range(130):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % H
        circle(x, y, 2 + seed % 4, (255, 255, 255))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += PIX[y * W * 3:(y + 1) * W * 3]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    sky()
    pine(64, 760, 330)
    pine(150, 720, 240)
    pine(962, 730, 300)
    ground()
    dream()
    sleigh()
    reindeer()
    santa()
    alarm_clock()
    snowfall()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
