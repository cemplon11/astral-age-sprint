#!/usr/bin/env python3
"""ASTRAL AGE — pilot for an original 80s New Age space-magic fantasy series.

Renders a 48-second vertical (1080x1920) animated video frame by frame with
Pillow, synthesises an original New Age pad/arpeggio soundtrack with numpy,
and encodes video.mp4 (H.264 + AAC) through ffmpeg.  Eight six-second scenes;
the sampled still at the centre of each scene is a composed key visual.
Everything — characters, worlds, music — is original to this entry.
"""
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1920, 20, 48
SCENE = 6.0
HERE = os.path.dirname(os.path.abspath(__file__))

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

TITLE_F = font("DejaVuSerif-Bold.ttf", 112)
SUB_F = font("DejaVuSans-Bold.ttf", 52)
CAP_F = font("DejaVuSans-Bold.ttf", 54)
SMALL_F = font("DejaVuSans.ttf", 40)

# (sky top, sky bottom, accent, accent2) per scene — 80s airbrush palette
PALETTES = [
    ((16, 6, 54), (88, 16, 110), (255, 190, 80), (64, 224, 255)),
    ((10, 10, 64), (52, 20, 120), (255, 120, 220), (120, 255, 230)),
    ((4, 26, 66), (16, 90, 120), (140, 255, 220), (255, 210, 110)),
    ((8, 4, 58), (70, 14, 96), (110, 220, 255), (255, 160, 90)),
    ((18, 2, 30), (92, 8, 44), (255, 84, 70), (255, 190, 80)),
    ((6, 8, 72), (96, 20, 130), (255, 220, 120), (90, 240, 255)),
    ((10, 34, 84), (24, 120, 110), (170, 255, 190), (255, 170, 230)),
    ((26, 10, 74), (150, 52, 96), (255, 205, 110), (130, 240, 255)),
]

CAPTIONS = [
    None,
    "\u201cThe stars stopped singing at dawn.\u201d",
    "\u201cThen we follow the silence.\u201d",
    "THE SKYWHALE REMEMBERS THE WAY",
    "THE ECLIPSE PRIEST HAS RETURNED",
    "ONE SPELL. ONE MINUTE. ONE MOON.",
    "BEYOND THE FALLS OF AURORA",
    None,
]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background(idx):
    top, bottom, acc, acc2 = PALETTES[idx]
    small = Image.new("RGB", (1, 256))
    for y in range(256):
        small.putpixel((0, y), lerp(top, bottom, y / 255))
    img = small.resize((W, H)).convert("RGBA")
    rng = random.Random(1000 + idx)
    neb = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0))
    nd = ImageDraw.Draw(neb)
    for _ in range(26):
        cx, cy = rng.uniform(0, W // 2), rng.uniform(0, H // 2)
        r = rng.uniform(60, 230)
        col = rng.choice([acc, acc2, (150, 90, 255), (255, 110, 190)])
        nd.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62],
                   fill=col + (rng.randint(14, 34),))
    neb = neb.resize((W, H)).filter(ImageFilter.GaussianBlur(46))
    img.alpha_composite(neb)
    return img


BACKGROUNDS = [make_background(i) for i in range(8)]
STARS = []
for idx in range(8):
    rng = random.Random(5000 + idx)
    STARS.append([(rng.uniform(0, W), rng.uniform(0, H * 0.92),
                   rng.uniform(1.2, 3.6), rng.uniform(0, 6.28))
                  for _ in range(210)])


def glow(draw_img, cx, cy, r, color, alpha=120):
    rad = int(r * 2.1) + 30
    layer = Image.new("RGBA", (rad * 2, rad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(6, 0, -1):
        rr = r * i / 3.2
        d.ellipse([rad - rr, rad - rr, rad + rr, rad + rr],
                  fill=color + (max(4, alpha // (i * 2)),))
    draw_img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(18)),
                             (int(cx - rad), int(cy - rad)))


def draw_stars(d, idx, t):
    for x, y, r, ph in STARS[idx]:
        tw = 0.55 + 0.45 * math.sin(t * 2.4 + ph)
        a = int(235 * tw)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, a))
        if r > 3.0:
            d.line([x - r * 4, y, x + r * 4, y], fill=(255, 250, 235, a // 2), width=2)
            d.line([x, y - r * 4, x, y + r * 4], fill=(255, 250, 235, a // 2), width=2)


def planet(img, d, cx, cy, r, base, band, ring=True, t=0.0):
    glow(img, cx, cy, r * 1.15, band, 90)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=base + (255,))
    # airbrush bands clipped to the disc (local crop for speed)
    box = (int(cx - r), int(cy - r), int(cx + r), int(cy + r))
    bw, bh = box[2] - box[0], box[3] - box[1]
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, bw, bh], fill=255)
    bands = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bands)
    for i in range(7):
        yy = (i + 0.5) * bh / 7
        col = lerp(base, band, 0.25 + 0.11 * i)
        bd.rectangle([0, yy - r / 9, bw, yy + r / 9], fill=col + (92,))
    bd.ellipse([bw * 0.59, 0, bw * 1.22, bh], fill=(6, 4, 34, 104))
    img.paste(Image.composite(bands, Image.new("RGBA", (bw, bh), (0, 0, 0, 0)), mask),
              box[:2], mask)
    if ring:
        for k, (rw, col, wd) in enumerate([(2.05, (255, 220, 160), 16),
                                           (1.82, (140, 240, 255), 9),
                                           (2.28, (255, 150, 220), 7)]):
            box = [cx - r * rw, cy - r * rw * 0.30, cx + r * rw, cy + r * rw * 0.30]
            d.arc(box, start=8, end=172, fill=col + (235,), width=wd)
            d.arc(box, start=188, end=352, fill=col + (110,), width=wd)


def spires(d, base_y, color, seed, tall=520):
    rng = random.Random(seed)
    x = -60
    while x < W + 60:
        wdt = rng.uniform(90, 210)
        hgt = rng.uniform(tall * 0.45, tall)
        peak = x + wdt * rng.uniform(0.35, 0.65)
        d.polygon([(x, base_y), (peak, base_y - hgt), (x + wdt, base_y)],
                  fill=color + (255,))
        d.line([peak, base_y - hgt, peak + wdt * 0.16, base_y],
               fill=(255, 255, 255, 46), width=5)
        x += wdt * rng.uniform(0.55, 0.9)


def chrome_grid(d, horizon, color):
    for i in range(13):
        y = horizon + (i / 12) ** 2 * (H - horizon)
        d.line([0, y, W, y], fill=color + (120,), width=3)
    for i in range(-8, 9):
        d.line([W / 2 + i * 46, horizon, W / 2 + i * 230, H],
               fill=color + (120,), width=3)


def sorceress(img, d, cx, cy, s, t, robe=(38, 160, 190), robe2=(24, 60, 140),
              hair=(216, 205, 255), skin=(250, 214, 190), staff=True, flip=1):
    """Original star-sorceress Lyra. (cx, cy) is the head centre; s ~ head radius."""
    bob = math.sin(t * 1.7) * s * 0.06
    cy += bob
    # flowing cloak
    sway = math.sin(t * 1.3) * s * 0.35
    d.polygon([(cx - s * 1.15, cy + s * 0.9), (cx + s * 1.15, cy + s * 0.9),
               (cx + s * 2.5 + sway, cy + s * 7.6), (cx - s * 2.5 - sway, cy + s * 7.6)],
              fill=robe2 + (255,))
    # starfield on the cloak
    rng = random.Random(77)
    for _ in range(46):
        px = cx + rng.uniform(-2.1, 2.1) * s
        py = cy + rng.uniform(1.4, 7.3) * s
        if abs(px - cx) < s * (0.7 + (py - cy) / s * 0.24):
            r = rng.uniform(2, 5)
            d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 240, 200, 220))
    # gown
    d.polygon([(cx - s * 0.78, cy + s * 1.05), (cx + s * 0.78, cy + s * 1.05),
               (cx + s * 1.55, cy + s * 7.5), (cx - s * 1.55, cy + s * 7.5)],
              fill=robe + (255,))
    d.polygon([(cx - s * 0.30, cy + s * 1.1), (cx + s * 0.30, cy + s * 1.1),
               (cx + s * 0.62, cy + s * 7.5), (cx - s * 0.62, cy + s * 7.5)],
              fill=lerp(robe, (255, 255, 255), 0.35) + (255,))
    for fx in (-0.95, -0.48, 0.48, 0.95):  # gown folds
        d.line([cx + fx * s * 0.55, cy + s * 3.0, cx + fx * s * 1.35, cy + s * 7.45],
               fill=lerp(robe, (8, 20, 70), 0.45) + (170,), width=max(3, int(s * 0.07)))
    d.polygon([(cx - s * 0.62, cy + s * 1.02), (cx + s * 0.62, cy + s * 1.02),
               (cx, cy + s * 1.72)], fill=(255, 226, 170, 255))  # gold collar
    # gold belt + chest gem
    d.rectangle([cx - s * 0.86, cy + s * 2.55, cx + s * 0.86, cy + s * 2.95],
                fill=(240, 190, 80, 255))
    gem = s * 0.34
    d.polygon([(cx, cy + s * 1.45), (cx + gem, cy + s * 1.95),
               (cx, cy + s * 2.45), (cx - gem, cy + s * 1.95)],
              fill=(120, 255, 240, 255), outline=(255, 220, 140, 255), width=5)
    # hair mass behind shoulders
    d.polygon([(cx - s * 1.25, cy - s * 0.55), (cx + s * 1.25, cy - s * 0.55),
               (cx + s * 1.05, cy + s * 3.4), (cx + s * 0.55, cy + s * 2.2),
               (cx - s * 0.55, cy + s * 2.2), (cx - s * 1.05, cy + s * 3.4)],
              fill=hair + (255,))
    # face
    d.ellipse([cx - s * 0.72, cy - s * 0.95, cx + s * 0.72, cy + s * 0.95],
              fill=skin + (255,))
    # hair cap + side locks
    d.pieslice([cx - s * 0.92, cy - s * 1.28, cx + s * 0.92, cy + s * 0.55],
               start=180, end=360, fill=hair + (255,))
    for side in (-1, 1):
        d.polygon([(cx + side * s * 0.62, cy - s * 0.7),
                   (cx + side * s * 1.0, cy - s * 0.2),
                   (cx + side * s * 0.88, cy + s * 2.5),
                   (cx + side * s * 0.58, cy + s * 1.2)], fill=hair + (255,))
    # circlet with moonstone
    d.arc([cx - s * 0.78, cy - s * 1.05, cx + s * 0.78, cy + s * 0.35],
          start=195, end=345, fill=(245, 200, 90, 255), width=max(4, int(s * 0.11)))
    d.ellipse([cx - s * 0.17, cy - s * 0.78, cx + s * 0.17, cy - s * 0.44],
              fill=(140, 255, 245, 255), outline=(245, 200, 90, 255), width=4)
    # eyes, brows, lips, blush
    for side in (-1, 1):
        ex = cx + side * s * 0.34
        d.ellipse([ex - s * 0.13, cy - s * 0.06, ex + s * 0.13, cy + s * 0.22],
                  fill=(40, 30, 90, 255))
        d.ellipse([ex - s * 0.045, cy - s * 0.02, ex + s * 0.045, cy + s * 0.07],
                  fill=(255, 255, 255, 255))
        d.arc([ex - s * 0.17, cy - s * 0.34, ex + s * 0.17, cy - s * 0.02],
              start=200, end=340, fill=(90, 70, 130, 255), width=max(3, int(s * 0.06)))
        d.ellipse([cx + side * s * 0.48 - s * 0.14, cy + s * 0.34,
                    cx + side * s * 0.48 + s * 0.14, cy + s * 0.52],
                  fill=(255, 150, 170, 110))
    d.arc([cx - s * 0.20, cy + s * 0.34, cx + s * 0.20, cy + s * 0.62],
          start=25, end=155, fill=(205, 80, 110, 255), width=max(3, int(s * 0.07)))
    # arm + crescent staff
    if staff:
        hx = cx + flip * s * 1.85
        hy = cy + s * 2.1
        d.polygon([(cx + flip * s * 0.7, cy + s * 1.2), (hx, hy - s * 0.25),
                   (hx + flip * s * 0.42, hy + s * 0.55),
                   (cx + flip * s * 0.95, cy + s * 2.5)], fill=robe + (255,))
        d.line([hx, cy - s * 2.5, hx, cy + s * 6.4],
               fill=(245, 200, 90, 255), width=max(6, int(s * 0.14)))
        top = cy - s * 2.9
        glow(img, hx, top, s * 0.9, (140, 255, 245), 130)
        cr = int(s * 0.78) + 4
        cres = Image.new("RGBA", (cr * 2, cr * 2), (0, 0, 0, 0))
        ImageDraw.Draw(cres).ellipse([cr - s * 0.72, cr - s * 0.72,
                                      cr + s * 0.72, cr + s * 0.72],
                                     fill=(255, 220, 130, 255))
        cmask = Image.new("L", (cr * 2, cr * 2), 0)
        ImageDraw.Draw(cmask).ellipse([cr - s * 0.72, cr - s * 0.72,
                                       cr + s * 0.72, cr + s * 0.72], fill=255)
        ImageDraw.Draw(cmask).ellipse([cr - s * 0.18, cr - s * 0.66,
                                       cr + s * 0.92, cr + s * 0.66], fill=0)
        img.paste(cres, (int(hx - cr), int(top - cr)), cmask)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([hx - s * 0.22, top - s * 0.22, hx + s * 0.22, top + s * 0.22],
                  fill=(150, 255, 248, 255))
        d.ellipse([hx - s * 0.30, hy - s * 0.30, hx + s * 0.30, hy + s * 0.30],
                  fill=skin + (255,))


def orb_companion(img, d, cx, cy, r, t):
    cy += math.sin(t * 2.2) * r * 0.18
    glow(img, cx, cy, r * 1.2, (255, 210, 120), 110)
    for side in (-1, 1):  # little wings
        flap = math.sin(t * 6.0) * r * 0.22
        d.polygon([(cx + side * r * 0.7, cy - r * 0.1),
                   (cx + side * r * 2.0, cy - r * 0.85 - flap),
                   (cx + side * r * 1.7, cy + r * 0.35)], fill=(200, 240, 255, 230))
    for i in range(8, 0, -1):
        rr = r * i / 8
        col = lerp((255, 236, 180), (255, 160, 80), i / 8)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col + (255,))
    d.ellipse([cx - r * 0.34, cy - r * 0.30, cx + r * 0.34, cy + r * 0.38],
              fill=(30, 24, 70, 255))
    d.ellipse([cx - r * 0.13, cy - r * 0.20, cx + r * 0.13, cy + r * 0.06],
              fill=(255, 255, 255, 255))
    d.arc([cx - r * 1.25, cy - r * 1.55, cx + r * 1.25, cy - r * 0.55],
          start=200, end=340, fill=(255, 225, 150, 255), width=7)


def villain(img, d, cx, cy, s, t):
    # black sun with corona behind
    glow(img, cx, cy - s * 0.6, s * 3.4, (255, 90, 60), 120)
    for k in range(24):
        a = k * math.pi / 12 + t * 0.12
        r1, r2 = s * 2.55, s * (3.15 + 0.25 * math.sin(t * 3 + k))
        d.line([cx + math.cos(a) * r1, cy - s * 0.6 + math.sin(a) * r1,
                cx + math.cos(a) * r2, cy - s * 0.6 + math.sin(a) * r2],
               fill=(255, 170, 80, 230), width=9)
    d.ellipse([cx - s * 2.5, cy - s * 3.1, cx + s * 2.5, cy + s * 1.9],
              fill=(8, 4, 18, 255), outline=(255, 120, 70, 255), width=10)
    # tattered obsidian robe
    d.polygon([(cx - s * 1.1, cy + s * 0.8), (cx + s * 1.1, cy + s * 0.8),
               (cx + s * 2.6, cy + s * 7.8), (cx + s * 1.2, cy + s * 7.0),
               (cx, cy + s * 7.9), (cx - s * 1.2, cy + s * 7.0),
               (cx - s * 2.6, cy + s * 7.8)], fill=(22, 16, 44, 255))
    d.polygon([(cx - s * 0.55, cy + s * 1.0), (cx + s * 0.55, cy + s * 1.0),
               (cx + s * 0.9, cy + s * 7.4), (cx - s * 0.9, cy + s * 7.4)],
              fill=(52, 20, 66, 255))
    # horned eclipse mask
    for side in (-1, 1):
        d.polygon([(cx + side * s * 0.55, cy - s * 0.75),
                   (cx + side * s * 1.65, cy - s * 1.9),
                   (cx + side * s * 0.95, cy - s * 0.15)], fill=(240, 230, 210, 255))
    d.ellipse([cx - s * 0.68, cy - s * 1.0, cx + s * 0.68, cy + s * 0.95],
              fill=(242, 236, 224, 255))
    for side in (-1, 1):
        ex = cx + side * s * 0.32
        d.ellipse([ex - s * 0.15, cy - s * 0.12, ex + s * 0.15, cy + s * 0.20],
                  fill=(255, 70, 50, 255))
    d.line([cx, cy + s * 0.15, cx, cy + s * 0.55], fill=(120, 110, 100, 255), width=6)
    d.arc([cx - s * 0.3, cy + s * 0.42, cx + s * 0.3, cy + s * 0.85],
          start=200, end=340, fill=(90, 60, 70, 255), width=7)
    # clawed hands raised
    for side in (-1, 1):
        hx, hy = cx + side * s * 2.15, cy + s * 1.5 + math.sin(t * 2 + side) * s * 0.1
        d.line([cx + side * s * 0.9, cy + s * 1.6, hx, hy],
               fill=(22, 16, 44, 255), width=int(s * 0.55))
        for f in range(4):
            a = -0.9 + f * 0.55
            d.line([hx, hy, hx + side * math.cos(a) * s * 0.85,
                    hy + math.sin(a) * s * 0.85], fill=(242, 236, 224, 255), width=10)


def skywhale(img, d, cx, cy, s, t):
    drift = math.sin(t * 0.7) * 26
    cx += drift
    cy += math.sin(t * 1.1) * 18
    body = (86, 150, 235)
    # tail
    wag = math.sin(t * 2.0) * s * 0.22
    d.polygon([(cx - s * 2.5, cy), (cx - s * 4.1, cy - s * 1.15 + wag),
               (cx - s * 3.55, cy + wag * 0.4), (cx - s * 4.1, cy + s * 1.15 + wag)],
              fill=lerp(body, (20, 30, 110), 0.35) + (255,))
    # body
    d.ellipse([cx - s * 2.9, cy - s * 1.25, cx + s * 2.9, cy + s * 1.25],
              fill=body + (255,))
    d.ellipse([cx - s * 2.2, cy + s * 0.25, cx + s * 2.5, cy + s * 1.28],
              fill=(190, 230, 255, 255))
    for i in range(6):  # belly arcs
        xx = cx - s * 1.7 + i * s * 0.68
        d.arc([xx - s * 0.34, cy + s * 0.3, xx + s * 0.34, cy + s * 1.3],
              start=15, end=165, fill=(120, 180, 235, 255), width=6)
    # glowing spots + fin
    rng = random.Random(9)
    for _ in range(26):
        px, py = cx + rng.uniform(-2.4, 2.3) * s, cy + rng.uniform(-1.0, -0.1) * s
        r = rng.uniform(4, 11)
        d.ellipse([px - r, py - r, px + r, py + r], fill=(160, 255, 240, 235))
    d.polygon([(cx + s * 0.5, cy + s * 0.8), (cx + s * 1.9, cy + s * 2.0),
               (cx + s * 0.1, cy + s * 1.55)], fill=lerp(body, (20, 30, 110), 0.3) + (255,))
    # eye + smile
    d.ellipse([cx + s * 1.95, cy - s * 0.42, cx + s * 2.35, cy - s * 0.02],
              fill=(16, 20, 60, 255))
    d.ellipse([cx + s * 2.08, cy - s * 0.34, cx + s * 2.24, cy - s * 0.18],
              fill=(255, 255, 255, 255))
    d.arc([cx + s * 1.9, cy + s * 0.05, cx + s * 2.75, cy + s * 0.75],
          start=20, end=120, fill=(16, 20, 60, 255), width=8)
    # crystal horn
    d.polygon([(cx + s * 2.35, cy - s * 0.95), (cx + s * 3.6, cy - s * 1.85),
               (cx + s * 2.75, cy - s * 0.55)], fill=(170, 255, 245, 255))


def temple(img, d, cx, base_y, s, t):
    glow(img, cx, base_y - s * 3.1, s * 2.2, (140, 255, 230), 120)
    # portal
    for i in range(9, 0, -1):
        col = lerp((30, 200, 220), (220, 120, 255), i / 9)
        r = s * 1.75 * i / 9
        d.ellipse([cx - r, base_y - s * 3.1 - r * 1.28, cx + r, base_y - s * 3.1 + r * 1.28],
                  fill=col + (255,))
    for k in range(16):  # orbiting runes
        a = t * 0.55 + k * math.pi / 8
        px = cx + math.cos(a) * s * 2.15
        py = base_y - s * 3.1 + math.sin(a) * s * 2.72
        d.polygon([(px, py - 17), (px + 12, py), (px, py + 17), (px - 12, py)],
                  fill=(255, 230, 160, 255))
    # arch + pillars
    d.arc([cx - s * 2.55, base_y - s * 6.4, cx + s * 2.55, base_y - s * 0.6],
          start=180, end=360, fill=(238, 226, 205, 255), width=int(s * 0.42))
    for side in (-1, 1):
        x = cx + side * s * 2.35
        d.rectangle([x - s * 0.34, base_y - s * 3.6, x + s * 0.34, base_y],
                    fill=(226, 214, 196, 255))
        for i in range(5):
            yy = base_y - s * 3.3 + i * s * 0.72
            d.rectangle([x - s * 0.42, yy, x + s * 0.42, yy + s * 0.16],
                        fill=(190, 170, 150, 255))
        # crystal finial
        d.polygon([(x, base_y - s * 4.85), (x + s * 0.36, base_y - s * 3.95),
                   (x - s * 0.36, base_y - s * 3.95)], fill=(150, 255, 240, 255))
    for i in range(4):  # steps
        wdt = s * (3.1 + i * 0.55)
        yy = base_y + i * s * 0.34
        d.rectangle([cx - wdt, yy, cx + wdt, yy + s * 0.30],
                    fill=lerp((210, 196, 178), (90, 80, 130), i / 4) + (255,))


def magic_circle(img, d, cx, cy, r, t):
    glow(img, cx, cy, r * 1.05, (255, 215, 120), 110)
    for rr, wd, col in [(1.0, 10, (255, 225, 150)), (0.86, 5, (140, 240, 255)),
                        (0.62, 7, (255, 180, 230))]:
        d.ellipse([cx - r * rr, cy - r * rr, cx + r * rr, cy + r * rr],
                  outline=col + (255,), width=wd)
    pts = []
    for k in range(7):  # heptagram
        a = -math.pi / 2 + k * 4 * math.pi / 7 + t * 0.25
        pts.append((cx + math.cos(a) * r * 0.86, cy + math.sin(a) * r * 0.86))
    d.line(pts + [pts[0]], fill=(255, 240, 190, 255), width=7, joint="curve")
    for k in range(28):
        a = t * 0.4 + k * math.pi / 14
        px, py = cx + math.cos(a) * r * 0.93, cy + math.sin(a) * r * 0.93
        d.polygon([(px, py - 15), (px + 11, py), (px, py + 15), (px - 11, py)],
                  fill=(170, 255, 248, 255))


def islands(d, t):
    rng = random.Random(31)
    spots = [(190, 560, 210), (880, 430, 170), (760, 900, 250),
             (250, 1080, 180), (540, 700, 130)]
    for cx, cy, s in spots:
        cy += math.sin(t * 1.2 + cx) * 12
        d.polygon([(cx - s, cy), (cx + s, cy), (cx + s * 0.25, cy + s * 1.25),
                   (cx - s * 0.3, cy + s * 1.05)], fill=(74, 62, 120, 255))
        d.ellipse([cx - s, cy - s * 0.34, cx + s, cy + s * 0.34],
                  fill=(64, 190, 140, 255))
        for k in range(4):  # crystal trees
            tx = cx - s * 0.6 + k * s * 0.4
            d.polygon([(tx, cy - s * 0.95), (tx + s * 0.16, cy - s * 0.2),
                       (tx - s * 0.16, cy - s * 0.2)], fill=(150, 255, 235, 255))
        for k in range(5):  # waterfall into space
            xx = cx - s * 0.5 + k * s * 0.25
            d.line([xx, cy + s * 0.15, xx + math.sin(t * 3 + k) * 8, cy + s * 2.5],
                   fill=(170, 240, 255, 150), width=7)


def aurora(d, t):
    for band, col in enumerate([(90, 255, 190), (255, 140, 230), (120, 200, 255)]):
        pts_top, pts_bot = [], []
        for x in range(0, W + 40, 40):
            y = 240 + band * 95 + math.sin(x / 210 + t * 1.4 + band) * 62
            pts_top.append((x, y))
            pts_bot.append((x, y + 120))
        d.polygon(pts_top + pts_bot[::-1], fill=col + (52,))


def centred_text(d, cx, y, text, fnt, fill, spacing=0, shadow=(10, 4, 40)):
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, wdt in zip(text, widths):
        d.text((x + 4, y + 5), ch, font=fnt, fill=shadow + (200,))
        d.text((x, y), ch, font=fnt, fill=fill + (255,))
        x += wdt + spacing
    return total


def title_block(d, y, big="ASTRAL AGE", sub="PILOT \u2022 THE SEVENTH MOON"):
    centred_text(d, W / 2, y, big, TITLE_F, (255, 226, 160), spacing=10)
    d.line([W / 2 - 330, y + 156, W / 2 + 330, y + 156],
           fill=(140, 240, 255, 255), width=5)
    d.polygon([(W / 2, y + 138), (W / 2 + 20, y + 156), (W / 2, y + 174),
               (W / 2 - 20, y + 156)], fill=(255, 220, 140, 255))
    centred_text(d, W / 2, y + 188, sub, SUB_F, (205, 245, 255), spacing=7)


def caption(d, idx):
    text = CAPTIONS[idx]
    if not text:
        return
    fnt = CAP_F
    while d.textlength(text, font=fnt) > W - 110 and fnt.size > 34:
        fnt = font("DejaVuSans-Bold.ttf", fnt.size - 4)
    d.rounded_rectangle([46, H - 208, W - 46, H - 92], radius=34,
                        fill=(10, 6, 44, 168), outline=(140, 240, 255, 160), width=3)
    centred_text(d, W / 2, H - 178, text, fnt, (255, 244, 214))


def scene_frame(idx, t):
    """t is seconds inside the scene (0..6)."""
    img = BACKGROUNDS[idx].copy()
    d = ImageDraw.Draw(img, "RGBA")
    acc, acc2 = PALETTES[idx][2], PALETTES[idx][3]
    draw_stars(d, idx, t)

    if idx == 0:  # opening key visual
        planet(img, d, 540, 600, 330, (70, 60, 180), (255, 150, 200), t=t)
        d = ImageDraw.Draw(img, "RGBA")
        planet(img, d, 150, 470, 66, (40, 170, 190), (160, 255, 240), ring=False)
        d = ImageDraw.Draw(img, "RGBA")
        spires(d, 1560, (24, 16, 70), 4, tall=560)
        chrome_grid(d, 1560, acc2)
        sorceress(img, d, 540, 1180, 62, t)
        d = ImageDraw.Draw(img, "RGBA")
        orb_companion(img, d, 845, 1080, 52, t)
        d = ImageDraw.Draw(img, "RGBA")
        title_block(d, 96)

    elif idx == 1:  # heroine close-up
        planet(img, d, 905, 470, 150, (90, 50, 170), (255, 140, 220), t=t)
        d = ImageDraw.Draw(img, "RGBA")
        sorceress(img, d, 468, 560, 118, t)
        d = ImageDraw.Draw(img, "RGBA")
        orb_companion(img, d, 855, 830, 62, t)
        d = ImageDraw.Draw(img, "RGBA")
        centred_text(d, W / 2, 104, "LYRA", font("DejaVuSerif-Bold.ttf", 104),
                     (255, 226, 160), spacing=26)
        centred_text(d, W / 2, 238, "KEEPER OF THE SEVENTH MOON", SMALL_F,
                     (205, 245, 255), spacing=5)

    elif idx == 2:  # crystal temple portal
        planet(img, d, 150, 260, 92, (50, 160, 170), (170, 255, 230), ring=False)
        d = ImageDraw.Draw(img, "RGBA")
        temple(img, d, 540, 1420, 150, t)
        d = ImageDraw.Draw(img, "RGBA")
        spires(d, 1700, (18, 30, 74), 12, tall=380)
        sorceress(img, d, 262, 1240, 58, t, flip=1)
        d = ImageDraw.Draw(img, "RGBA")
        orb_companion(img, d, 790, 1160, 52, t)
        d = ImageDraw.Draw(img, "RGBA")

    elif idx == 3:  # skywhale ride
        planet(img, d, 850, 330, 150, (120, 70, 190), (255, 170, 120), t=t)
        d = ImageDraw.Draw(img, "RGBA")
        skywhale(img, d, 540, 1030, 132, t)
        d = ImageDraw.Draw(img, "RGBA")
        sorceress(img, d, 480, 742, 46, t)
        d = ImageDraw.Draw(img, "RGBA")
        orb_companion(img, d, 835, 650, 46, t)
        d = ImageDraw.Draw(img, "RGBA")
        spires(d, 1830, (20, 12, 64), 21, tall=330)

    elif idx == 4:  # eclipse priest
        spires(d, 1720, (16, 6, 34), 8, tall=640)
        villain(img, d, 540, 700, 104, t)
        d = ImageDraw.Draw(img, "RGBA")
        # shattered moon shards
        rng = random.Random(4)
        for _ in range(16):
            px, py = rng.uniform(60, W - 60), rng.uniform(120, 620)
            s = rng.uniform(16, 52)
            d.polygon([(px, py - s), (px + s * 0.8, py + s * 0.5),
                       (px - s * 0.7, py + s * 0.6)], fill=(225, 215, 235, 235))

    elif idx == 5:  # the great spell
        magic_circle(img, d, 540, 760, 400, t)
        d = ImageDraw.Draw(img, "RGBA")
        sorceress(img, d, 540, 760, 84, t)
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(10):  # rising motes
            a = t * 0.9 + k * 0.628
            px = 540 + math.cos(a) * (300 + 60 * math.sin(t + k))
            py = 760 + math.sin(a) * 300 - (t * 46 + k * 53) % 260
            glow(img, px, py, 26, acc, 130)
        d = ImageDraw.Draw(img, "RGBA")
        spires(d, 1800, (22, 14, 76), 15, tall=420)

    elif idx == 6:  # aurora falls journey
        aurora(d, t)
        planet(img, d, 868, 300, 92, (50, 150, 160), (190, 255, 210), t=t)
        d = ImageDraw.Draw(img, "RGBA")
        islands(d, t)
        skywhale(img, d, 500, 1450, 88, t)
        d = ImageDraw.Draw(img, "RGBA")
        sorceress(img, d, 462, 1246, 38, t)
        d = ImageDraw.Draw(img, "RGBA")
        orb_companion(img, d, 760, 1190, 38, t)
        d = ImageDraw.Draw(img, "RGBA")

    else:  # finale sunrise
        glow(img, 540, 1180, 420, (255, 190, 110), 150)
        d = ImageDraw.Draw(img, "RGBA")
        planet(img, d, 540, 1780, 540, (80, 60, 170), (255, 160, 140), ring=False)
        d = ImageDraw.Draw(img, "RGBA")
        d.arc([540 - 620, 1780 - 620, 540 + 620, 1780 + 620], start=195, end=345,
              fill=(255, 225, 170, 255), width=14)
        spires(d, 1330, (30, 18, 80), 6, tall=430)
        sorceress(img, d, 420, 1010, 56, t)
        d = ImageDraw.Draw(img, "RGBA")
        orb_companion(img, d, 700, 920, 50, t)
        d = ImageDraw.Draw(img, "RGBA")
        title_block(d, 150, sub="THE JOURNEY BEGINS")
        d.rounded_rectangle([150, H - 152, W - 150, H - 66], radius=30,
                            fill=(10, 6, 44, 175))
        centred_text(d, W / 2, H - 132, "AN ORIGINAL PILOT \u2022 1986 FOREVER",
                     SMALL_F, (255, 240, 210), spacing=4)

    caption(d, idx)
    # gentle vignette
    return img.convert("RGB")


def frame_at(time_s):
    idx = min(7, int(time_s // SCENE))
    local = time_s - idx * SCENE
    img = scene_frame(idx, local)
    if idx > 0 and local < 0.45:  # crossfade from previous scene
        prev = scene_frame(idx - 1, SCENE - 0.05)
        img = Image.blend(prev, img, local / 0.45)
    return img


def make_audio(path):
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    out = np.zeros((n, 2))
    # Am9 – Fmaj7 – Cmaj9 – G6, one chord per scene pair, original progression
    chords = [[110.0, 164.81, 261.63, 329.63, 493.88],
              [87.31, 174.61, 261.63, 329.63, 440.0],
              [130.81, 196.0, 293.66, 392.0, 493.88],
              [98.0, 196.0, 246.94, 329.63, 440.0]]
    for ci in range(8):
        start = int(ci * SCENE * sr)
        seg = slice(start, min(n, start + int(SCENE * sr)))
        tt = t[seg] - ci * SCENE
        env = np.minimum(1.0, tt / 1.6) * np.minimum(1.0, (SCENE - tt) / 1.6)
        chord = chords[ci % 4]
        for vi, f in enumerate(chord):
            for ch, det in enumerate((0.9985, 1.0015)):
                out[seg, ch] += 0.055 * env * (
                    np.sin(2 * np.pi * f * det * tt + vi)
                    + 0.35 * np.sin(2 * np.pi * f * 2 * det * tt))
        # slow bass root
        out[seg] += (0.10 * env * np.sin(2 * np.pi * chord[0] / 2 * tt))[:, None]
    # bell arpeggio, A minor pentatonic sparkle
    notes = [440.0, 523.25, 659.25, 783.99, 880.0, 659.25, 523.25, 587.33]
    for k in range(DUR * 2):
        start = int(k * 0.5 * sr)
        length = int(1.4 * sr)
        seg = slice(start, min(n, start + length))
        tt = np.arange(seg.stop - seg.start) / sr
        f = notes[k % len(notes)] * (2 if k % 16 >= 12 else 1)
        bell = 0.11 * np.exp(-tt * 3.2) * (
            np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * tt))
        pan = 0.5 + 0.35 * math.sin(k * 1.7)
        out[seg, 0] += bell * (1 - pan)
        out[seg, 1] += bell * pan
    fade = np.minimum(1.0, np.minimum(t / 1.2, (DUR - t) / 2.0))
    out *= fade[:, None]
    out = np.clip(out / max(1e-6, np.abs(out).max()) * 0.82, -1, 1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((out * 32767).astype("<i2").tobytes())


def main():
    audio = os.path.join(HERE, "_soundtrack.wav")
    make_audio(audio)
    video = os.path.join(HERE, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", audio,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", "-shortest", video]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = FPS * DUR
    for i in range(total):
        proc.stdin.write(frame_at(i / FPS).tobytes())
        if i % 120 == 0:
            print(f"frame {i}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(audio)
    print("wrote", video)


if __name__ == "__main__":
    main()
