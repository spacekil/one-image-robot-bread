#!/usr/bin/env python3
"""A Friendly Robot Trying to Bake Bread.

A single self-contained Python program (standard library only) that
procedurally draws a 1024x1024 illustration -- every shape, gradient,
shadow and texture is computed in code -- and writes it as a PNG.
No external assets, no embedded image data, no image-generation API.
"""

import math
import os
import random
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersampling factor for smooth edges
CW, CH = W * SS, H * SS
random.seed(20261217)

# ---------------------------------------------------------------- canvas
buf = bytearray(CW * CH * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def S(v):
    return int(round(v * SS))


def rect(x, y, w, h, color):
    for yy in range(S(y), S(y + h)):
        _span(yy, S(x), S(x + w) - 1, color)


def vgrad(x, y, w, h, top, bottom):
    for yy in range(S(y), S(y + h)):
        t = (yy - S(y)) / max(1, S(h) - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        _span(yy, S(x), S(x + w) - 1, c)


def ellipse(cx, cy, rx, ry, color):
    for yy in range(S(cy - ry), S(cy + ry) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, S(cx - dx), S(cx + dx), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)


def poly(points, color):
    ys = [p[1] for p in points]
    for yy in range(S(min(ys)), S(max(ys)) + 1):
        y = yy / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, S(nodes[i]), S(nodes[i + 1]), color)


def line(x1, y1, x2, y2, width, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def bezier(p0, p1, p2, p3, width, color):
    steps = 90
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        x = (mt**3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t**3 * p3[0])
        y = (mt**3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t**3 * p3[1])
        line(prev[0], prev[1], x, y, width, color)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * r))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def blend(color, other, t):
    return tuple(int(color[i] + (other[i] - color[i]) * t) for i in range(3))


# ---------------------------------------------------------------- palette
WALL_TOP = (252, 231, 196)
WALL_BOT = (243, 205, 155)
WOOD = (176, 116, 72)
WOOD_D = (143, 88, 52)
WOOD_L = (203, 145, 95)
TEAL = (64, 145, 138)
TEAL_D = (38, 92, 94)
MINT = (168, 216, 199)
CORAL = (240, 120, 95)
CORAL_D = (214, 92, 70)
GOLD = (238, 178, 92)
BREAD = (222, 152, 74)
BREAD_D = (183, 110, 48)
BREAD_L = (246, 196, 116)
WHITE = (255, 252, 246)
INK = (52, 48, 58)
SKY_T = (168, 216, 234)
SKY_B = (226, 243, 240)


def draw():
    # ---- wall ------------------------------------------------------
    vgrad(0, 0, W, H, WALL_TOP, WALL_BOT)
    for gy in range(40, 760, 92):
        for gx in range(40 + (gy // 92 % 2) * 46, W, 92):
            circle(gx, gy, 5, blend(WALL_BOT, WHITE, 0.35))

    # ---- window (left) ---------------------------------------------
    wx, wy, ww, wh = 78, 118, 300, 400
    rrect(wx - 14, wy - 14, ww + 28, wh + 28, 46, WOOD_D)
    for yy in range(wy, wy + wh):
        t = (yy - wy) / wh
        c = blend(SKY_T, SKY_B, t)
        inset = 0
        if yy < wy + 36:
            inset = 36 - int(math.sqrt(max(0, 36**2 - (36 - (yy - wy))**2)))
        if yy > wy + wh - 36:
            d = yy - (wy + wh - 36)
            inset = 36 - int(math.sqrt(max(0, 36**2 - d * d)))
        rect(wx + inset, yy, ww - 2 * inset, 1.2, c)
    circle(wx + 222, wy + 88, 40, (255, 214, 110))
    circle(wx + 222, wy + 88, 30, (255, 228, 150))
    for cx, cy, s in ((wx + 80, wy + 96, 1.0), (wx + 150, wy + 66, 0.7)):
        ellipse(cx, cy, 46 * s, 20 * s, WHITE)
        ellipse(cx + 30 * s, cy + 6 * s, 36 * s, 16 * s, WHITE)
        ellipse(cx - 32 * s, cy + 8 * s, 32 * s, 14 * s, WHITE)
    for (hcx, hcy, hrx, hry, hc) in ((wx + 60, wy + wh + 30, 190, 110, (150, 196, 140)),
                                      (wx + 270, wy + wh + 46, 180, 120, (120, 178, 122))):
        for yy in range(wy, wy + wh):
            t = (yy - hcy) / hry
            if abs(t) > 1:
                continue
            dx = hrx * math.sqrt(1 - t * t)
            rect(max(wx, hcx - dx), yy, min(wx + ww, hcx + dx) - max(wx, hcx - dx), 1.2, hc)
    rect(wx + ww / 2 - 7, wy, 14, wh, WOOD_D)
    rect(wx, wy + wh / 2 - 7, ww, 14, WOOD_D)
    rrect(wx - 26, wy + wh + 12, ww + 52, 26, 10, WOOD)
    for side in (0, 1):
        cx0 = wx - 6 if side == 0 else wx + ww + 6
        sgn = 1 if side == 0 else -1
        for i in range(5):
            x = cx0 + sgn * i * 13
            poly([(x, wy - 20), (x + sgn * 15, wy - 20),
                  (x + sgn * 26, wy + 240), (x + sgn * 4, wy + 240)],
                 CORAL if i % 2 == 0 else CORAL_D)
    rect(wx - 30, wy - 34, ww + 60, 12, WOOD_D)
    circle(wx - 34, wy - 28, 11, GOLD)
    circle(wx + ww + 34, wy - 28, 11, GOLD)
    poly([(wx + 196, wy + wh - 44), (wx + 252, wy + wh - 44),
          (wx + 242, wy + wh + 14), (wx + 206, wy + wh + 14)], CORAL)
    for a in (-0.9, -0.45, 0, 0.45, 0.9):
        ex = wx + 224 + 44 * math.sin(a)
        ey = wy + wh - 44 - 52 * math.cos(a)
        line(wx + 224, wy + wh - 44, ex, ey, 7, (86, 150, 96))
        ellipse(ex, ey, 15, 9, (106, 176, 112))

    # ---- shelf (right) ----------------------------------------------
    sx, sy = 716, 210
    rect(sx, sy + 118, 238, 18, WOOD)
    rect(sx, sy + 118, 238, 6, WOOD_L)
    for bx in (sx + 22, sx + 196):
        poly([(bx, sy + 136), (bx + 20, sy + 136), (bx, sy + 172)], WOOD_D)
    jars = [(sx + 18, 64, 92, (244, 190, 120)), (sx + 96, 52, 76, (196, 222, 200)),
            (sx + 160, 58, 86, (240, 170, 150))]
    for jx, jw, jh, jc in jars:
        rrect(jx, sy + 118 - jh, jw, jh, 14, blend(jc, WHITE, 0.45))
        rrect(jx + 6, sy + 118 - jh + 22, jw - 12, jh - 28, 10, jc)
        rrect(jx + 4, sy + 118 - jh - 14, jw - 8, 18, 7, WOOD_D)
        ellipse(jx + jw / 2, sy + 118 - jh + 52, jw * 0.26, 15, WHITE)
    for i, ux in enumerate((sx + 40, sx + 110, sx + 180)):
        line(ux, sy + 150, ux, sy + 196, 6, WOOD_D)
        if i == 1:
            ellipse(ux, sy + 222, 20, 28, (210, 214, 218))
            ellipse(ux, sy + 222, 13, 20, (186, 192, 198))
        else:
            circle(ux, sy + 214, 19, (210, 214, 218))
            circle(ux, sy + 214, 12, (186, 192, 198))

    # ---- bunting -----------------------------------------------------
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((30 + t * 964, 36 + 74 * math.sin(t * math.pi) ** 1.2))
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 4, WOOD_D)
    flag_colors = [CORAL, GOLD, TEAL, (244, 160, 180), MINT]
    for i in range(9):
        t = 0.06 + i * 0.11
        x = 30 + t * 964
        y = 36 + 74 * math.sin(t * math.pi) ** 1.2
        poly([(x - 30, y), (x + 30, y), (x, y + 58)], flag_colors[i % 5])

    # ---- hanging lamp -------------------------------------------------
    lx = 830
    line(lx, 0, lx, 74, 6, INK)
    for r, c in ((104, blend(WALL_TOP, GOLD, 0.14)),
                 (80, blend(WALL_TOP, GOLD, 0.24)),
                 (56, blend(WALL_TOP, GOLD, 0.38))):
        ellipse(lx, 142, r, r * 0.82, c)
    poly([(lx - 62, 128), (lx + 62, 128), (lx + 30, 66), (lx - 30, 66)], TEAL)
    poly([(lx - 62, 128), (lx - 20, 128), (lx - 8, 66), (lx - 30, 66)],
         blend(TEAL, WHITE, 0.25))
    ellipse(lx, 128, 62, 13, TEAL_D)
    circle(lx, 140, 21, (255, 226, 140))
    circle(lx, 140, 13, (255, 240, 190))

    # ---- counter -------------------------------------------------------
    cy0 = 776
    rect(0, cy0, W, H - cy0, WOOD)
    vgrad(0, cy0, W, 34, WOOD_L, WOOD)
    rect(0, cy0 + 34, W, 8, WOOD_D)
    for px in range(64, W, 170):
        rrect(px, cy0 + 72, 128, 132, 14, blend(WOOD, WOOD_D, 0.35))
        rrect(px + 10, cy0 + 82, 108, 112, 10, blend(WOOD, WHITE, 0.10))
        circle(px + 64, cy0 + 96, 8, GOLD)
    for i in range(26):
        gy = cy0 + 6 + random.random() * 24
        gx = random.random() * W
        line(gx, gy, gx + 60 + random.random() * 130, gy, 2.4,
             blend(WOOD_L, WOOD_D, 0.45))

    # ---- robot shadow ---------------------------------------------------
    ellipse(512, 806, 238, 34, blend(WOOD, INK, 0.28))
    ellipse(512, 800, 196, 27, blend(WOOD, INK, 0.20))

    # ---- robot legs / feet ---------------------------------------------
    for fx in (448, 576):
        rrect(fx - 34, 736, 68, 52, 18, TEAL_D)
        ellipse(fx, 792, 58, 20, CORAL)
        ellipse(fx, 784, 58, 18, CORAL_D)
        ellipse(fx - 14, 778, 26, 8, blend(CORAL, WHITE, 0.35))
        ellipse(fx, 800, 58, 9, CORAL_D)

    # ---- robot body ------------------------------------------------------
    for i in range(46):
        t = i / 45
        wdt = 252 + 56 * t
        y = 512 + t * 246
        c = blend(blend(MINT, WHITE, 0.35), MINT, t)
        rrect(512 - wdt / 2, y, wdt, 14, 7, c)
    poly([(428, 560), (596, 560), (632, 756), (392, 756)], WHITE)
    poly([(428, 560), (596, 560), (604, 612), (420, 612)],
         blend(WHITE, CORAL, 0.16))
    rrect(462, 664, 100, 72, 14, blend(WHITE, CORAL, 0.22))
    line(462, 664, 562, 664, 5, CORAL)
    circle(494, 694, 15, CORAL)
    circle(530, 694, 15, CORAL)
    poly([(480, 700), (544, 700), (512, 736)], CORAL)
    poly([(452, 516), (572, 516), (512, 584)], CORAL)
    poly([(452, 516), (512, 516), (512, 584)], CORAL_D)
    circle(512, 528, 15, GOLD)

    # ---- arms holding tray ------------------------------------------------
    for sgn in (-1, 1):
        shx, shy = 512 + sgn * 138, 548
        elx, ely = 512 + sgn * 216, 646
        hnx, hny = 512 + sgn * 168, 706
        line(shx, shy, elx, ely, 52, TEAL)
        line(elx, ely, hnx, hny, 44, blend(TEAL, WHITE, 0.18))
        circle(shx, shy, 34, TEAL_D)
        circle(shx, shy, 20, GOLD)
        circle(hnx, hny, 34, CORAL)
        circle(hnx - sgn * 20, hny - 22, 17, CORAL)
        arc(hnx, hny, 34, 0.2, 2.6, 5, CORAL_D)

    # ---- tray + bread --------------------------------------------------------
    ellipse(512, 716, 218, 30, (150, 156, 164))
    ellipse(512, 708, 218, 30, (205, 211, 217))
    ellipse(512, 704, 192, 24, (226, 231, 236))
    ellipse(512, 664, 160, 62, BREAD_D)
    ellipse(512, 640, 160, 74, BREAD)
    ellipse(512, 622, 140, 60, BREAD_L)
    ellipse(466, 600, 84, 32, blend(BREAD_L, WHITE, 0.35))
    for ox in (-84, 0, 84):
        bezier((512 + ox - 34, 630 + abs(ox) * 0.10),
               (512 + ox - 12, 608 + abs(ox) * 0.10),
               (512 + ox + 18, 608 + abs(ox) * 0.10),
               (512 + ox + 36, 632 + abs(ox) * 0.10), 15, BREAD_D)
        bezier((512 + ox - 34, 628 + abs(ox) * 0.10),
               (512 + ox - 12, 606 + abs(ox) * 0.10),
               (512 + ox + 18, 606 + abs(ox) * 0.10),
               (512 + ox + 36, 630 + abs(ox) * 0.10), 9, (252, 232, 190))
    for rx, ry in ((338, 688), (686, 688)):
        ellipse(rx, ry, 44, 27, BREAD_D)
        ellipse(rx, ry - 7, 44, 27, BREAD)
        ellipse(rx - 8, ry - 16, 26, 13, BREAD_L)
        bezier((rx - 18, ry - 14), (rx - 4, ry - 22), (rx + 10, ry - 22),
               (rx + 20, ry - 12), 6, (250, 226, 178))
    for sx0, sgn in ((356, -1), (668, 1)):
        bezier((sx0, 600), (sx0 + sgn * 30, 556), (sx0 - sgn * 26, 522),
               (sx0 + sgn * 8, 474), 9, (214, 224, 222))
        bezier((sx0, 600), (sx0 + sgn * 30, 556), (sx0 - sgn * 26, 522),
               (sx0 + sgn * 8, 474), 4, WHITE)
    # ---- robot head ------------------------------------------------------------
    for sgn in (-1, 1):
        rrect(512 + sgn * 168 - 22, 372, 44, 84, 18, TEAL)
        circle(512 + sgn * 168, 414, 15, GOLD)
    rrect(512 - 168, 252, 336, 268, 96, blend(MINT, WHITE, 0.45))
    ellipse(512, 300, 150, 52, blend(WHITE, MINT, 0.25))
    rrect(512 - 132, 300, 264, 188, 72, TEAL_D)
    ellipse(462, 336, 74, 30, blend(TEAL_D, WHITE, 0.20))
    for ex in (452, 572):
        ellipse(ex, 392, 27, 34, WHITE)
        ellipse(ex, 398, 15, 20, INK)
        circle(ex - 6, 388, 6, WHITE)
        arc(ex, 366, 30, math.pi * 1.12, math.pi * 1.88, 8, (140, 230, 210))
    for bx in (424, 600):
        ellipse(bx, 440, 26, 14, (248, 150, 140))
        ellipse(bx, 440, 17, 9, (250, 172, 158))
    arc(512, 424, 34, math.pi * 0.18, math.pi * 0.82, 9, (140, 230, 210))
    circle(512, 424, 5, (140, 230, 210))

    # ---- chef hat ----------------------------------------------------------------
    poly([(404, 268), (620, 238), (628, 292), (412, 322)], WHITE)
    poly([(404, 268), (620, 238), (624, 266), (408, 296)],
         blend(WHITE, INK, 0.08))
    for cx, cy, r in ((448, 214, 62), (520, 182, 74), (592, 206, 60),
                      (484, 232, 58), (556, 230, 56)):
        circle(cx, cy, r, WHITE)
    for cx, cy, r in ((448, 214, 62), (520, 182, 74), (592, 206, 60)):
        arc(cx, cy, r - 6, math.pi * 0.95, math.pi * 1.55, 6,
            blend(WHITE, INK, 0.13))
    ellipse(492, 168, 44, 20, blend(WHITE, GOLD, 0.18))

    # heart badge on apron below tray
    circle(500, 738, 11, CORAL)
    circle(524, 738, 11, CORAL)
    poly([(490, 742), (534, 742), (512, 768)], CORAL)
    # antenna poking out beside chef hat
    line(648, 300, 696, 238, 9, TEAL_D)
    circle(700, 232, 17, GOLD)
    circle(694, 226, 6, blend(GOLD, WHITE, 0.55))
    # wall clock (right)
    circle(838, 486, 56, WOOD_D)
    circle(838, 486, 47, WHITE)
    for a in range(12):
        ang = a * math.pi / 6
        circle(838 + 38 * math.cos(ang), 486 + 38 * math.sin(ang), 3.4, INK)
    line(838, 486, 838, 456, 7, INK)
    line(838, 486, 862, 498, 7, CORAL_D)
    circle(838, 486, 6, CORAL)
    # checkered towel on counter front
    rrect(120, 824, 92, 128, 8, CORAL)
    rect(120, 906, 92, 10, WHITE)
    rect(120, 928, 92, 10, WHITE)
    rect(196, 824, 16, 128, CORAL_D)
    rect(112, 814, 108, 14, WOOD_D)

    # ---- counter props ------------------------------------------------------------
    poly([(118, 700), (222, 700), (238, 800), (102, 800)], (232, 214, 188))
    poly([(118, 700), (222, 700), (228, 736), (112, 736)], (214, 192, 162))
    ellipse(170, 700, 52, 16, WHITE)
    ellipse(170, 762, 34, 26, CORAL)
    line(170, 782, 170, 744, 4, WHITE)
    for k in range(3):
        ellipse(160, 752 + k * 10, 10, 5, WHITE)
        ellipse(180, 748 + k * 10, 10, 5, WHITE)
    line(742, 782, 918, 752, 34, (222, 178, 128))
    line(742, 782, 918, 752, 12, blend((222, 178, 128), WHITE, 0.4))
    line(716, 788, 748, 780, 16, WOOD_D)
    line(912, 754, 946, 746, 16, WOOD_D)
    poly([(788, 700), (924, 700), (896, 764), (816, 764)], TEAL)
    ellipse(856, 700, 68, 17, TEAL_D)
    ellipse(856, 696, 56, 13, (250, 240, 220))
    line(884, 696, 934, 640, 13, WOOD_D)
    ellipse(940, 632, 17, 23, WOOD_L)
    rrect(36, 724, 52, 76, 12, blend(TEAL, WHITE, 0.35))
    for a in (-0.5, -0.22, 0.05, 0.32):
        ex = 62 + 90 * math.sin(a)
        ey = 724 - 118 * math.cos(a)
        line(62, 730, ex, ey, 5, (206, 164, 92))
        for k in range(4):
            t = 0.55 + k * 0.14
            gx = 62 + (ex - 62) * t
            gy = 730 + (ey - 730) * t
            ellipse(gx - 9, gy, 12, 6, GOLD)
            ellipse(gx + 9, gy - 4, 12, 6, blend(GOLD, BREAD_D, 0.3))

    # ---- flour dust + sparkles ------------------------------------------------------
    for _ in range(90):
        x = 90 + random.random() * 844
        y = 700 + random.random() * 96
        if 300 < x < 724 and y < 760:
            continue
        circle(x, y, 2 + random.random() * 4, blend(WHITE, WOOD_L, 0.25))
    for _ in range(16):
        x = 400 + random.random() * 224
        y = 720 + random.random() * 40
        circle(x, y, 1.6 + random.random() * 2.6, WHITE)
    for sx0, sy0, s in ((300, 560, 13), (724, 540, 15), (664, 420, 11),
                        (352, 420, 10), (770, 640, 12), (258, 650, 11)):
        poly([(sx0, sy0 - s), (sx0 + s * 0.28, sy0 - s * 0.28),
              (sx0 + s, sy0), (sx0 + s * 0.28, sy0 + s * 0.28),
              (sx0, sy0 + s), (sx0 - s * 0.28, sy0 + s * 0.28),
              (sx0 - s, sy0), (sx0 - s * 0.28, sy0 - s * 0.28)], GOLD)


# ---------------------------------------------------------------- PNG out
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = r0 + CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    pixels = downsample()
    out = os.environ.get("ENTRY_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not out:
        out = "/output/entry.png"
        try:
            os.makedirs("/output", exist_ok=True)
            with open(out, "ab"):
                pass
        except OSError:
            out = "entry.png"
    size = write_png(out, pixels)
    print(f"wrote {out} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
