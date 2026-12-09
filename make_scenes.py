#!/usr/bin/env python3
"""Paint the eight shots of 'Astral Age Sprint' r2 with Pillow.

Every shape is drawn here: the mage, the star familiar, the chrome
pyramid, the astral sea and the leviathan. Seeded randomness only, so
two runs write byte-identical PNGs. Output: scenes/scene-0.png ..
scene-7.png at 1080x1920 (drawn at 2x, downscaled for clean edges).

Usage: python3 make_scenes.py [variant] [outdir]
Variants 1..3 are the iteration rounds recorded in the checkpoint.
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

SS = 2                      # supersample factor
W, H = 1080 * SS, 1920 * SS

INDIGO = (14, 6, 38)
VIOLET = (52, 18, 104)
MAGENTA = (196, 58, 158)
ORANGE = (255, 154, 61)
GOLD = (255, 215, 106)
TEAL = (47, 216, 200)
CYAN = (110, 231, 255)
CHROME = (232, 244, 255)
SKIN = (247, 205, 168)
ROBE = (62, 32, 132)
ROBE_D = (38, 18, 88)
ROBE_L = (96, 58, 178)

VARIANTS = {
    1: dict(glow=90, mage_scale=1.00, warm=0.0, sparkle=26, contrast=1.00),
    2: dict(glow=130, mage_scale=1.14, warm=0.25, sparkle=40, contrast=1.06),
    3: dict(glow=155, mage_scale=1.22, warm=0.45, sparkle=52, contrast=1.12),
    4: dict(glow=175, mage_scale=1.24, warm=0.5, sparkle=64, contrast=1.16),
}

V4 = False  # set by main() for variant 4: bigger amber-eyed mage, varied shots, captions

TITLES = ["THE CARTOGRAPHER", "THE STAR MAP", "FIRST SPELL", "THE GOLDEN GATE",
          "THE ASTRAL SEA", "THE GLYPH RING", "ASCENSION", "THE REVEAL"]


def caption(img, idx):
    """Bottom chapter caption, readable at thumbnail size."""
    from PIL import ImageFont
    band_h = int(H * 0.085)
    band = Image.new("RGBA", (W, band_h), (5, 2, 18, 205))
    img.alpha_composite(band, (0, H - band_h))
    d = ImageDraw.Draw(img, "RGBA")
    d.line([0, H - band_h, W, H - band_h], fill=GOLD, width=3 * SS)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                              62 * SS)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                               40 * SS)
    ty = H - band_h + int(band_h * 0.16)
    d.text((W * 0.07, ty), TITLES[idx], font=font, fill=(255, 244, 214))
    num = "%02d/08" % (idx + 1)
    tw = d.textlength(num, font=small)
    d.text((W * 0.93 - tw, ty + 10 * SS), num, font=small, fill=GOLD)
    for k in range(8):
        x = W * 0.07 + k * 26 * SS
        y = H - band_h + int(band_h * 0.78)
        col = GOLD if k == idx else (120, 110, 160)
        d.ellipse([x - 5 * SS, y - 5 * SS, x + 5 * SS, y + 5 * SS], fill=col)
    return img


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(stops, w=W, h=H):
    """Vertical gradient image from [(pos0to1, rgb), ...]."""
    small = Image.new("RGB", (1, 512))
    px = small.load()
    for y in range(512):
        t = y / 511
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                px[0, y] = lerp(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                break
        else:
            px[0, y] = stops[-1][1]
    return small.resize((w, h))


def stars(img, seed, count=260, ymax=0.85):
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed)
    for _ in range(count):
        x = rng.uniform(0, W)
        y = rng.uniform(0, H * ymax)
        r = rng.uniform(1.2, 3.6) * SS
        a = rng.randint(90, 255)
        tint = rng.choice([(255, 255, 255), CYAN, GOLD, (255, 190, 230)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=tint + (a,))
    return img


def sparkle(d, x, y, r, color, width=None):
    w = width or max(2, int(r * 0.16))
    d.line([x - r, y, x + r, y], fill=color, width=w)
    d.line([x, y - r, x, y + r], fill=color, width=w)
    d.line([x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45],
           fill=color, width=max(1, w // 2))
    d.line([x - r * 0.45, y + r * 0.45, x + r * 0.45, y - r * 0.45],
           fill=color, width=max(1, w // 2))


def glow_layer(img, draw_fn, blur, alpha_scale=1.0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer, "RGBA"))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    if alpha_scale != 1.0:
        a = layer.split()[3].point(lambda v: int(v * alpha_scale))
        layer.putalpha(a)
    img.alpha_composite(layer)
    return img


def nebula(img, seed, warm=0.0):
    rng = random.Random(seed)
    def blobs(d):
        cols = [(150, 40, 180), (30, 140, 190), (200, 60, 140),
                lerp((60, 30, 140), ORANGE, warm)]
        for _ in range(14):
            x = rng.uniform(-0.1, 1.1) * W
            y = rng.uniform(0.02, 0.75) * H
            rx = rng.uniform(0.14, 0.4) * W
            ry = rx * rng.uniform(0.35, 0.6)
            c = rng.choice(cols)
            d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=c + (46,))
    return glow_layer(img, blobs, 90 * SS // 2)


def chrome_ball(d, cx, cy, r, bands=True):
    steps = 26
    for i in range(steps, 0, -1):
        t = i / steps
        col = lerp((70, 60, 160), CHROME, 1 - t)
        if bands and 0.35 < t < 0.75:
            col = lerp(col, MAGENTA, 0.35)
        rr = r * t
        d.ellipse([cx - rr, cy - rr * 0.92 - (1 - t) * r * 0.22,
                   cx + rr, cy + rr * 0.92 - (1 - t) * r * 0.22], fill=col)
    d.ellipse([cx - r * 0.44, cy - r * 0.54, cx - r * 0.16, cy - r * 0.28],
               fill=(255, 255, 255, 205))
    d.arc([cx - r, cy - r, cx + r, cy + r], 200, 330, fill=CYAN, width=4 * SS)


def ringed_planet(d, cx, cy, r, tilt=0.32):
    chrome_ball(d, cx, cy, r)
    rw = r * 1.9
    rh = rw * tilt
    d.arc([cx - rw, cy - rh, cx + rw, cy + rh], 0, 180, fill=GOLD, width=7 * SS)
    d.arc([cx - rw * 0.82, cy - rh * 0.82, cx + rw * 0.82, cy + rh * 0.82],
          0, 180, fill=CYAN, width=4 * SS)
    d.arc([cx - rw, cy - rh, cx + rw, cy + rh], 180, 360, fill=GOLD, width=7 * SS)
    d.arc([cx - rw * 0.82, cy - rh * 0.82, cx + rw * 0.82, cy + rh * 0.82],
          180, 360, fill=(255, 240, 200), width=3 * SS)


def crystal(d, cx, base, h, wdt, hue_shift=0):
    top = base - h
    cols = [lerp(TEAL, CYAN, 0.4), lerp((90, 60, 200), MAGENTA, hue_shift),
            lerp(CYAN, CHROME, 0.3)]
    d.polygon([(cx - wdt, base), (cx, top), (cx, base)], fill=cols[0])
    d.polygon([(cx, top), (cx + wdt, base), (cx, base)], fill=cols[1])
    d.polygon([(cx - wdt * 0.45, base), (cx, top + h * 0.3), (cx, base)],
              fill=cols[2])
    d.line([cx, top, cx, base], fill=(255, 255, 255), width=2 * SS)


def astrolabe(d, cx, cy, r, seed=7, warm=0.0):
    rng = random.Random(seed)
    cols = [GOLD, CYAN, lerp(MAGENTA, ORANGE, warm), GOLD]
    for i, rr in enumerate([1.0, 0.8, 0.6, 0.38]):
        d.ellipse([cx - r * rr, cy - r * rr, cx + r * rr, cy + r * rr],
                  outline=cols[i % len(cols)], width=(5 - i) * SS)
    for k in range(36):
        a = k * math.pi / 18
        r1 = r * 0.92
        r2 = r * (1.0 if k % 3 == 0 else 0.97)
        d.line([cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                cx + r2 * math.cos(a), cy + r2 * math.sin(a)],
               fill=GOLD, width=2 * SS)
    pts = []
    for _ in range(7):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.3, 0.75) * r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.line(pts, fill=CYAN, width=2 * SS)
    for x, y in pts:
        sparkle(d, x, y, 9 * SS, (255, 255, 255))
    d.ellipse([cx - 12 * SS, cy - 12 * SS, cx + 12 * SS, cy + 12 * SS], fill=GOLD)


def familiar(d, cx, cy, r):
    for sgn in (-1, 1):
        d.ellipse([cx + sgn * r * 0.5 - r * 0.55, cy - r * 0.75,
                   cx + sgn * r * 0.5 + r * 0.55, cy - r * 0.1],
                  fill=CYAN + (170,) if isinstance(CYAN, tuple) else CYAN)
    steps = 14
    for i in range(steps, 0, -1):
        t = i / steps
        col = lerp((20, 140, 150), (190, 255, 245), 1 - t)
        rr = r * t
        d.ellipse([cx - rr, cy - rr - (1 - t) * r * 0.2,
                   cx + rr, cy + rr - (1 - t) * r * 0.2], fill=col)
    d.ellipse([cx - r * 0.38, cy - r * 0.1, cx - r * 0.16, cy + r * 0.12],
               fill=(20, 30, 60))
    d.ellipse([cx + r * 0.16, cy - r * 0.1, cx + r * 0.38, cy + r * 0.12],
               fill=(20, 30, 60))
    d.arc([cx - r * 0.2, cy + r * 0.05, cx + r * 0.2, cy + r * 0.35],
          15, 165, fill=(20, 30, 60), width=3 * SS)
    sparkle(d, cx, cy - r * 1.25, r * 0.35, GOLD)


def mage(d, cx, feet, h, pose="stand", hood=True, flip=1):
    """The star cartographer. feet = y of the robe hem, h = full height."""
    top = feet - h
    head_r = h * (0.108 if V4 else 0.085)
    head_cy = top + head_r * 1.55
    sh_y = top + h * 0.24
    sh_w = h * 0.16
    hem_w = h * (0.30 if pose != "kneel" else 0.38)
    hem_y = feet if pose != "float" else feet - h * 0.10
    # robe body with curved shoulders and a soft hem
    d.polygon([(cx - sh_w * 0.55, sh_y - h * 0.03), (cx + sh_w * 0.55, sh_y - h * 0.03),
               (cx + sh_w, sh_y + h * 0.05), (cx + hem_w * 0.92, hem_y - h * 0.05),
               (cx + hem_w, hem_y), (cx + hem_w * 0.4, hem_y + h * 0.012),
               (cx - hem_w * 0.4, hem_y + h * 0.012), (cx - hem_w, hem_y),
               (cx - hem_w * 0.92, hem_y - h * 0.05), (cx - sh_w, sh_y + h * 0.05)],
              fill=ROBE)
    d.polygon([(cx - sh_w, sh_y), (cx - sh_w * 0.2, sh_y),
               (cx - hem_w * 0.25, hem_y), (cx - hem_w, hem_y)], fill=ROBE_D)
    d.polygon([(cx + sh_w * 0.25, sh_y), (cx + sh_w, sh_y),
               (cx + hem_w, hem_y), (cx + hem_w * 0.35, hem_y)], fill=ROBE_L)
    # gold centre trim and belt
    d.line([cx, sh_y, cx, hem_y], fill=GOLD, width=3 * SS)
    belt_y = top + h * 0.52
    bw = sh_w + (hem_w - sh_w) * 0.45
    d.line([cx - bw, belt_y, cx + bw, belt_y], fill=GOLD, width=4 * SS)
    d.ellipse([cx - 8 * SS, belt_y - 8 * SS, cx + 8 * SS, belt_y + 8 * SS],
              fill=GOLD)
    sparkle(d, cx, top + h * 0.38, h * 0.035, GOLD)
    if V4:
        # constellation embroidery on the robe: her own star map, worn
        rng = random.Random(4242)
        pts = []
        for _ in range(7):
            t = rng.uniform(0.48, 0.92)
            spread = sh_w + (hem_w - sh_w) * (t - 0.24) / 0.76
            pts.append((cx + rng.uniform(-0.6, 0.6) * spread, top + h * t))
        d.line(pts, fill=(150, 220, 255, 110), width=max(1, SS))
        for x, y in pts:
            sparkle(d, x, y, h * 0.02, rng.choice([GOLD, CYAN, (255, 255, 255)]))
        # gold collar crescent
        d.arc([cx - sh_w * 0.55, sh_y - h * 0.045, cx + sh_w * 0.55, sh_y + h * 0.07],
              15, 165, fill=GOLD, width=5 * SS)
    # rim light
    d.line([cx - sh_w, sh_y, cx - hem_w, hem_y], fill=CYAN, width=4 * SS)
    d.line([cx + sh_w, sh_y, cx + hem_w, hem_y], fill=MAGENTA, width=4 * SS)
    # arms
    aw = max(6, int(h * 0.028))
    sx = cx + flip * sh_w * 0.9
    sy = sh_y + h * 0.05
    hand_r = (cx + flip * hem_w * 0.95, belt_y + h * 0.02)
    hand_l = (cx - flip * hem_w * 0.8, belt_y + h * 0.10)
    if pose == "reach":
        hand_r = (cx + flip * h * (0.23 if V4 else 0.34), top + h * 0.10)
    elif pose == "cast":
        hand_r = (cx + flip * h * 0.32, top + h * 0.34)
        hand_l = (cx + flip * h * 0.26, top + h * 0.46)
    elif pose == "raise":
        hand_r = (cx + flip * h * 0.26, top + h * 0.06)
        hand_l = (cx - flip * h * 0.26, top + h * 0.06)
    elif pose == "float":
        hand_r = (cx + flip * h * 0.32, top + h * 0.34)
        hand_l = (cx - flip * h * 0.30, top + h * 0.44)
    d.line([sx, sy, hand_r[0], hand_r[1]], fill=ROBE_L, width=aw)
    d.line([cx - flip * sh_w * 0.9, sy, hand_l[0], hand_l[1]],
           fill=ROBE_D, width=aw)
    for hx, hy in (hand_r, hand_l):
        d.ellipse([hx - aw * 0.45, hy - aw * 0.45, hx + aw * 0.45, hy + aw * 0.45],
                  fill=SKIN)
    # staff in the outer hand unless both hands are busy
    if pose in ("stand", "reach", "kneel"):
        gx = hand_r[0] + flip * h * 0.03
        d.line([gx, top + h * 0.04, gx, feet - h * 0.02], fill=(150, 105, 40),
               width=4 * SS)
        orb_y = top + h * 0.015
        d.ellipse([gx - h * 0.035, orb_y - h * 0.035,
                   gx + h * 0.035, orb_y + h * 0.035], fill=CYAN)
        d.ellipse([gx - h * 0.02, orb_y - h * 0.025,
                   gx + h * 0.005, orb_y - h * 0.002], fill=(255, 255, 255))
    # head, hair, hood
    if not hood:
        if V4:
            # flowing silver hair: a soft rounded fall behind the shoulders
            d.ellipse([cx - head_r * 1.55, head_cy - head_r * 1.35,
                       cx + head_r * 1.55, sh_y + h * 0.20], fill=(214, 224, 242))
            for sgn in (-1, 1):
                for k in range(5):
                    x0 = cx + sgn * head_r * (0.55 + k * 0.22)
                    sway = sgn * head_r * 0.16 * (1 if k % 2 else -0.5)
                    d.line([(x0, head_cy - head_r * 0.9),
                            (x0 + sway, head_cy + head_r * 0.6),
                            (x0 - sway * 0.5, sh_y + h * (0.14 + k * 0.02))],
                           fill=(188, 202, 230), width=4 * SS)
        else:
            d.polygon([(cx - head_r * 1.5, head_cy - head_r * 0.4),
                       (cx + head_r * 1.5, head_cy - head_r * 0.4),
                       (cx + head_r * 1.9, sh_y + h * 0.10),
                       (cx - head_r * 1.9, sh_y + h * 0.10)], fill=(225, 232, 245))
    d.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
              fill=SKIN)
    if hood:
        # tall pointed hood framing the face, drawn over the head circle
        d.polygon([(cx + head_r * 0.25, top - h * 0.055),
                   (cx - head_r * 1.75, head_cy + head_r * 1.35),
                   (cx - head_r * 1.15, sh_y + h * 0.02),
                   (cx - head_r * 1.02, head_cy - head_r * 0.55),
                   (cx - head_r * 0.45, head_cy - head_r * 1.18),
                   (cx + head_r * 0.55, head_cy - head_r * 1.05),
                   (cx + head_r * 1.02, head_cy - head_r * 0.55),
                   (cx + head_r * 1.15, sh_y + h * 0.02),
                   (cx + head_r * 1.75, head_cy + head_r * 1.35)], fill=ROBE_D)
        d.ellipse([cx - head_r * 0.80, head_cy - head_r * 0.78,
                   cx + head_r * 0.80, head_cy + head_r * 0.92], fill=SKIN)
        d.arc([cx - head_r * 1.05, head_cy - head_r * 1.22,
               cx + head_r * 1.05, head_cy + head_r * 0.95], 175, 365,
              fill=GOLD, width=3 * SS)
        d.line([cx + head_r * 0.25, top - h * 0.055,
                cx - head_r * 1.75, head_cy + head_r * 1.35],
               fill=CYAN, width=3 * SS)
    else:
        d.pieslice([cx - head_r * 1.05, head_cy - head_r * 1.25,
                    cx + head_r * 1.05, head_cy + head_r * 0.35],
                   180, 360, fill=(235, 240, 250))
        for sgn in (-1, 1):
            if V4:
                for k in range(3):
                    base_x = cx + sgn * head_r * (0.82 + k * 0.17)
                    d.polygon([(base_x - head_r * 0.09, head_cy - head_r * 0.3),
                               (base_x + head_r * 0.09, head_cy - head_r * 0.3),
                               (base_x + sgn * head_r * 0.05, sh_y + h * (0.05 + k * 0.025)),
                               (base_x - sgn * head_r * 0.04, sh_y + h * (0.02 + k * 0.02))],
                              fill=(232 - k * 8, 238 - k * 6, 250))
            else:
                base_x = cx + sgn * head_r * 0.88
                d.polygon([(base_x - head_r * 0.22, head_cy - head_r * 0.25),
                           (base_x + head_r * 0.22, head_cy - head_r * 0.25),
                           (base_x + head_r * 0.16, sh_y + h * 0.02),
                           (base_x, sh_y + h * 0.075),
                           (base_x - head_r * 0.16, sh_y + h * 0.02)],
                          fill=(235, 240, 250))
        d.arc([cx - head_r * 0.95, head_cy - head_r * 1.05,
               cx + head_r * 0.95, head_cy - head_r * 0.15], 190, 350,
              fill=GOLD, width=3 * SS)
        sparkle(d, cx, head_cy - head_r * 0.72, head_r * 0.22, TEAL)
    # face
    ey = head_cy + head_r * 0.02
    for sgn in (-1, 1):
        ex = cx + sgn * head_r * 0.34
        if V4:
            # big amber eyes with a determined brow: readable at thumbnail size
            d.ellipse([ex - head_r * 0.15, ey - head_r * 0.13,
                       ex + head_r * 0.15, ey + head_r * 0.15], fill=(255, 176, 66))
            d.ellipse([ex - head_r * 0.07, ey - head_r * 0.08,
                       ex + head_r * 0.07, ey + head_r * 0.10], fill=(30, 22, 50))
            d.ellipse([ex - head_r * 0.045, ey - head_r * 0.07,
                       ex + head_r * 0.01, ey - head_r * 0.015], fill=(255, 255, 255))
            d.line([ex - head_r * 0.20, ey - head_r * 0.30 - sgn * head_r * 0.02,
                    ex + head_r * 0.20, ey - head_r * 0.30 + sgn * head_r * 0.06],
                   fill=(70, 44, 30), width=4 * SS)
        else:
            d.ellipse([ex - head_r * 0.09, ey - head_r * 0.07,
                       ex + head_r * 0.09, ey + head_r * 0.09], fill=(30, 22, 50))
            d.arc([ex - head_r * 0.16, ey - head_r * 0.30,
                   ex + head_r * 0.16, ey - head_r * 0.08], 200, 340,
                  fill=(90, 60, 40), width=2 * SS)
    if V4:
        # forehead crystal gem on a gold circlet
        gy = head_cy - head_r * 0.62
        d.polygon([(cx, gy - head_r * 0.20), (cx + head_r * 0.12, gy),
                   (cx, gy + head_r * 0.20), (cx - head_r * 0.12, gy)], fill=TEAL)
        d.polygon([(cx, gy - head_r * 0.20), (cx + head_r * 0.12, gy), (cx, gy)],
                  fill=(255, 255, 255))
    d.arc([cx - head_r * 0.22, head_cy + head_r * 0.28,
           cx + head_r * 0.22, head_cy + head_r * 0.52], 20, 160,
          fill=(150, 80, 70), width=3 * SS)
    for sgn in (-1, 1):
        d.ellipse([cx + sgn * head_r * 0.55 - head_r * 0.13,
                   head_cy + head_r * 0.22,
                   cx + sgn * head_r * 0.55 + head_r * 0.13,
                   head_cy + head_r * 0.36], fill=(248, 170, 150))
    return dict(hand_r=hand_r, hand_l=hand_l, head=(cx, head_cy), top=top)


def base(warm=0.0):
    img = vgrad([(0.0, INDIGO), (0.45, lerp(VIOLET, (80, 24, 120), warm)),
                 (0.8, lerp((30, 12, 70), (90, 30, 90), warm)),
                 (1.0, (10, 4, 28))]).convert("RGBA")
    return img


def floor_shadow(d, cx, y, wdt):
    d.ellipse([cx - wdt, y - 14 * SS, cx + wdt, y + 14 * SS], fill=(0, 0, 0, 120))


def scene0(v):
    img = base(v["warm"])
    img = nebula(img, 11, v["warm"])
    img = stars(img, 101, 300, 0.9)
    d = ImageDraw.Draw(img, "RGBA")
    # sunburst behind the ringed planet
    cx, cy, r = W * 0.52, H * 0.26, W * 0.30
    glow_layer(img, lambda g: g.ellipse([cx - r * 1.7, cy - r * 1.7,
                                         cx + r * 1.7, cy + r * 1.7],
                                        fill=(255, 180, 80, v["glow"])), 60)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(24):
        a = k * math.pi / 12
        r1, r2 = r * 1.15, r * (1.55 if k % 2 == 0 else 1.32)
        d.line([cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                cx + r2 * math.cos(a), cy + r2 * math.sin(a)],
               fill=(255, 200, 110, 150), width=3 * SS)
    ringed_planet(d, cx, cy, r)
    # comet diagonal
    d.line([W * 0.06, H * 0.10, W * 0.34, H * 0.20], fill=(200, 240, 255),
           width=5 * SS)
    d.line([W * 0.06, H * 0.10, W * 0.30, H * 0.185], fill=CYAN, width=3 * SS)
    sparkle(d, W * 0.36, H * 0.205, 16 * SS, (255, 255, 255))
    # horizon crystals, two of them large in the foreground
    for x, hh, ww in [(0.08, 0.16, 0.05), (0.88, 0.20, 0.06), (0.76, 0.11, 0.035)]:
        crystal(d, W * x, H * 0.97, H * hh, W * ww, 0.4)
    crystal(d, W * 0.03, H * 1.0, H * 0.24, W * 0.055, 0.1)
    crystal(d, W * 0.98, H * 1.0, H * 0.28, W * 0.06, 0.6)
    if V4:
        # opening bust: face large, hand reaching to the planet with a crystal
        feet = H * 1.04
        h = H * 0.80
        info = mage(d, W * 0.46, feet, h, pose="reach", hood=True)
        hx, hy = info["hand_r"]
        glow_layer(img, lambda g: g.ellipse([hx - 70 * SS, hy - 70 * SS,
                                             hx + 70 * SS, hy + 70 * SS],
                                            fill=(110, 231, 255, 150)), 22)
        d = ImageDraw.Draw(img, "RGBA")
        r = 34 * SS
        d.polygon([(hx, hy - r), (hx + r * 0.62, hy), (hx, hy + r),
                   (hx - r * 0.62, hy)], fill=TEAL)
        d.polygon([(hx, hy - r), (hx + r * 0.62, hy), (hx, hy)], fill=(255, 255, 255))
        astrolabe(d, W * 0.50, H * 0.20, W * 0.36, seed=5, warm=v["warm"])
    else:
        feet = H * 0.94
        h = H * 0.52 * v["mage_scale"]
        floor_shadow(d, W * 0.5, feet, h * 0.34)
        mage(d, W * 0.5, feet, h, pose="reach", hood=True)
    rng = random.Random(5)
    for _ in range(v["sparkle"]):
        sparkle(d, rng.uniform(0.05, 0.95) * W, rng.uniform(0.05, 0.6) * H,
                rng.uniform(5, 11) * SS, rng.choice([GOLD, CYAN, (255, 255, 255)]))
    return img


def scene1(v):
    img = vgrad([(0.0, (24, 8, 54)), (0.4, lerp((90, 26, 110), MAGENTA, v["warm"])),
                 (0.58, lerp((200, 80, 90), ORANGE, v["warm"])),
                 (0.62, (40, 16, 70)), (1.0, (12, 5, 30))]).convert("RGBA")
    img = stars(img, 102, 180, 0.45)
    d = ImageDraw.Draw(img, "RGBA")
    # chrome pyramid
    px, py, pw, ph = W * 0.5, H * 0.60, W * 0.62, H * 0.30
    d.polygon([(px - pw / 2, py), (px, py - ph), (px, py)], fill=(150, 170, 215))
    d.polygon([(px, py - ph), (px + pw / 2, py), (px, py)], fill=(235, 244, 255))
    d.polygon([(px - pw / 2, py), (px, py - ph), (px - pw * 0.12, py)],
              fill=(110, 90, 190))
    d.line([px, py - ph, px, py], fill=(255, 255, 255), width=3 * SS)
    sparkle(d, px, py - ph, 20 * SS, GOLD)
    glow_layer(img, lambda g: g.ellipse([px - 90 * SS, py - ph - 90 * SS,
                                         px + 90 * SS, py - ph + 90 * SS],
                                        fill=(255, 210, 120, v["glow"])), 40)
    d = ImageDraw.Draw(img, "RGBA")
    # 80s grid floor
    gy = H * 0.62
    for i in range(9):
        y = gy + (H - gy) * (i / 8) ** 1.6
        d.line([0, y, W, y], fill=(120, 60, 200, 130), width=2 * SS)
    for i in range(-6, 7):
        d.line([W * 0.5 + i * W * 0.05, gy, W * 0.5 + i * W * 0.24, H],
               fill=(120, 60, 200, 110), width=2 * SS)
    # path of light
    d.polygon([(W * 0.47, gy), (W * 0.53, gy), (W * 0.62, H), (W * 0.38, H)],
              fill=(255, 190, 110, 60))
    for x, hh, ww, hs in [(0.10, 0.30, 0.07, 0.2), (0.86, 0.36, 0.08, 0.5),
                          (0.70, 0.18, 0.045, 0.0), (0.24, 0.15, 0.04, 0.7)]:
        crystal(d, W * x, H * 0.99, H * hh, W * ww, hs)
    chrome_ball(d, W * 0.80, H * 0.14, W * 0.07)
    if V4:
        # synthwave sun behind the pyramid, traveller small at left on the path
        d.ellipse([px - W * 0.20, py - ph - W * 0.02, px + W * 0.20, py - ph + W * 0.38],
                  fill=(255, 170, 90))
        for i in range(4):
            y = py - ph + W * (0.16 + i * 0.055)
            d.line([px - W * 0.20, y, px + W * 0.20, y], fill=(160, 40, 110),
                   width=(3 + i * 2) * SS)
        d.polygon([(px - pw / 2, py), (px, py - ph), (px, py)], fill=(150, 170, 215))
        d.polygon([(px, py - ph), (px + pw / 2, py), (px, py)], fill=(235, 244, 255))
        feet = H * 0.88
        h = H * 0.30
        floor_shadow(d, W * 0.30, feet, h * 0.34)
        mage(d, W * 0.30, feet, h, pose="stand", hood=True)
    else:
        feet = H * 0.90
        h = H * 0.34 * v["mage_scale"]
        floor_shadow(d, W * 0.5, feet, h * 0.34)
        mage(d, W * 0.5, feet, h, pose="stand", hood=True)
    return img


def scene2(v):
    if V4:
        img = vgrad([(0.0, (6, 40, 60)), (0.45, (10, 90, 110)),
                     (0.8, (14, 40, 90)), (1.0, (6, 16, 44))]).convert("RGBA")
    else:
        img = base(v["warm"])
    img = nebula(img, 13, v["warm"])
    img = stars(img, 103, 280, 0.9)
    d = ImageDraw.Draw(img, "RGBA")
    astrolabe(d, W * 0.64, H * 0.22, W * (0.35 if V4 else 0.30), seed=21, warm=v["warm"])
    feet = H * 0.95
    h = H * 0.54 * v["mage_scale"]
    floor_shadow(d, W * 0.38, feet, h * 0.34)
    info = mage(d, W * 0.38, feet, h, pose="cast", hood=True, flip=1)
    # spiral magic stream from hands to the familiar
    fx, fy = W * 0.81, H * 0.43
    sx, sy = info["hand_r"]
    glow_layer(img, lambda g: g.line([sx, sy, fx, fy], fill=(110, 231, 255, 170),
                                     width=24 * SS), 20)
    d = ImageDraw.Draw(img, "RGBA")
    pts = []
    for i in range(41):
        t = i / 40
        x = sx + (fx - sx) * t
        y = sy + (fy - sy) * t + math.sin(t * math.pi * 4) * H * 0.018 * (1 - t * 0.5)
        pts.append((x, y))
    d.line(pts, fill=(220, 250, 255), width=5 * SS)
    rng = random.Random(9)
    for x, y in pts[::3]:
        sparkle(d, x + rng.uniform(-14, 14) * SS, y + rng.uniform(-14, 14) * SS,
                rng.uniform(5, 9) * SS, rng.choice([CYAN, GOLD]))
    familiar(d, fx, fy, W * (0.115 if V4 else 0.088))
    for x, hh, ww in [(0.08, 0.13, 0.04), (0.92, 0.16, 0.05)]:
        crystal(d, W * x, H * 0.99, H * hh, W * ww, 0.3)
    return img


def scene3(v):
    img = base(v["warm"])
    img = stars(img, 104, 200, 0.5)
    d = ImageDraw.Draw(img, "RGBA")
    # big planet seen through the gate
    ringed_planet(d, W * 0.5, H * 0.20, W * 0.24)
    # chrome pillars
    for x in (0.06, 0.94):
        d.rectangle([W * x - W * 0.035, H * 0.06, W * x + W * 0.035, H * 0.92],
                    fill=(170, 185, 220))
        d.rectangle([W * x - W * 0.035, H * 0.06, W * x - W * 0.012, H * 0.92],
                    fill=(240, 248, 255))
        d.rectangle([W * x - W * 0.055, H * 0.045, W * x + W * 0.055, H * 0.075],
                    fill=GOLD)
    # tall temple doors swung open, seen in perspective
    d.polygon([(W * 0.16, H * 0.40), (W * 0.38, H * 0.47), (W * 0.38, H * 0.92),
               (W * 0.16, H * 0.92)], fill=(88, 66, 158))
    d.polygon([(W * 0.84, H * 0.40), (W * 0.62, H * 0.47), (W * 0.62, H * 0.92),
               (W * 0.84, H * 0.92)], fill=(118, 92, 192))
    for sgn, x0 in ((-1, 0.38), (1, 0.62)):
        for i in range(3):
            yy = H * (0.55 + i * 0.13)
            d.line([W * x0, yy, W * (x0 - sgn * 0.20), yy - H * 0.02],
                   fill=GOLD, width=3 * SS)
        d.ellipse([W * (x0 - sgn * 0.03) - 7 * SS, H * 0.66,
                   W * (x0 - sgn * 0.03) + 7 * SS, H * 0.66 + 14 * SS], fill=GOLD)
    d.rectangle([W * 0.38, H * 0.47, W * 0.62, H * 0.92], fill=(255, 226, 160))
    glow_layer(img, lambda g: g.polygon([(W * 0.485, H * 0.50), (W * 0.515, H * 0.50),
                                         (W * 0.66, H * 0.98), (W * 0.34, H * 0.98)],
                                        fill=(255, 215, 130, v["glow"] + 40)), 26)
    d = ImageDraw.Draw(img, "RGBA")
    # floating diamonds
    rng = random.Random(31)
    for _ in range(9):
        x = rng.uniform(0.14, 0.86) * W
        y = rng.uniform(0.30, 0.62) * H
        r = rng.uniform(10, 22) * SS
        col = rng.choice([CYAN, MAGENTA, GOLD, TEAL])
        d.polygon([(x, y - r), (x + r * 0.6, y), (x, y + r), (x - r * 0.6, y)],
                  fill=col)
        d.polygon([(x, y - r), (x + r * 0.6, y), (x, y)], fill=(255, 255, 255))
    # steps
    for i in range(3):
        y = H * (0.92 + i * 0.025)
        d.rectangle([W * (0.16 - i * 0.04), y, W * (0.84 + i * 0.04), y + H * 0.02],
                    fill=(60, 40, 110))
    if V4:
        # gold rays spill from the gate around a smaller traveller
        for k in range(9):
            a = math.radians(55 + k * 9)
            x2 = W * 0.5 + math.cos(a) * W * 0.55
            y2 = H * 0.52 + math.sin(a) * H * 0.42
            d.line([W * 0.5, H * 0.52, x2, y2], fill=(255, 215, 130, 110),
                   width=5 * SS)
        feet = H * 0.93
        h = H * 0.36
        floor_shadow(d, W * 0.5, feet, h * 0.34)
        mage(d, W * 0.5, feet, h, pose="stand", hood=True)
    else:
        feet = H * 0.94
        h = H * 0.41 * v["mage_scale"]
        floor_shadow(d, W * 0.5, feet, h * 0.34)
        mage(d, W * 0.5, feet, h, pose="stand", hood=True)
    return img


def scene4(v):
    img = vgrad([(0.0, (16, 8, 44)), (0.42, (46, 20, 96)),
                 (0.55, (24, 40, 110)), (1.0, (8, 16, 52))]).convert("RGBA")
    img = stars(img, 105, 240, 0.5)
    d = ImageDraw.Draw(img, "RGBA")
    # crescent moon and planet
    mx, my, mr = W * 0.20, H * 0.14, W * 0.085
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(245, 238, 205))
    d.ellipse([mx - mr * 0.35, my - mr * 1.02, mx + mr * 1.3, my + mr * 0.9],
              fill=(24, 12, 60))
    ringed_planet(d, W * 0.78, H * 0.16, W * 0.10)
    # sea: reflection dashes
    rng = random.Random(41)
    for _ in range(240):
        y = rng.uniform(0.56, 0.99) * H
        x = rng.uniform(0.02, 0.98) * W
        ln = rng.uniform(10, 44) * SS * (0.5 + (y / H - 0.56))
        col = rng.choice([CYAN, TEAL, GOLD, (200, 220, 255), MAGENTA])
        d.line([x, y, x + ln, y], fill=col + (170,), width=3 * SS)
    # moon reflection column
    for i in range(16):
        y = H * (0.58 + i * 0.024)
        wdt = W * (0.05 + i * 0.006)
        d.line([mx - wdt, y, mx + wdt, y], fill=(245, 238, 205, 150),
               width=4 * SS)
    # star leviathan: a whale arcing out of the sea, head left, fluke right
    body = []
    span = (0.08, 0.80) if V4 else (0.42, 0.52)
    arc = 0.17 if V4 else 0.115
    for i in range(33):
        t = i / 32
        x = W * (span[0] + span[1] * t)
        y = H * 0.565 - math.sin(t * math.pi) * H * arc
        body.append((x, y))
    for i, (x, y) in enumerate(body):
        t = i / 32
        r = H * (0.048 if V4 else 0.034) * math.sin(math.pi * (0.12 + 0.76 * t)) ** 0.7 + H * 0.004
        d.ellipse([x - r, y - r, x + r, y + r], fill=(96, 150, 240))
    for i, (x, y) in enumerate(body):
        t = i / 32
        r = H * 0.024 * math.sin(math.pi * (0.12 + 0.76 * t)) ** 0.7
        d.ellipse([x - r, y - r * 1.15, x + r, y + r * 0.4], fill=(150, 195, 255))
    tx, ty = body[-1]
    d.polygon([(tx, ty), (tx + W * 0.09, ty - H * 0.055), (tx + W * 0.045, ty),
               (tx + W * 0.09, ty + H * 0.03)], fill=(120, 170, 250))
    hx, hy = body[3]
    if V4:
        # horn fin and a big readable eye on the leviathan head
        d.polygon([(hx + W * 0.01, hy - H * 0.03), (hx + W * 0.07, hy - H * 0.085),
                   (hx + W * 0.075, hy - H * 0.02)], fill=(120, 170, 250))
        d.ellipse([hx - 13 * SS, hy - 16 * SS, hx + 13 * SS, hy + 8 * SS],
                  fill=(255, 200, 90))
        d.ellipse([hx - 6 * SS, hy - 10 * SS, hx + 6 * SS, hy + 3 * SS],
                  fill=(16, 24, 60))
    d.ellipse([hx - 7 * SS, hy - 10 * SS, hx + 7 * SS, hy + 4 * SS],
              fill=(16, 24, 60))
    d.arc([hx - W * 0.035, hy + H * 0.004, hx + W * 0.02, hy + H * 0.03],
          20, 150, fill=(16, 24, 60), width=3 * SS)
    fx2, fy2 = body[12]
    d.polygon([(fx2, fy2 + H * 0.02), (fx2 + W * 0.05, fy2 + H * 0.055),
               (fx2 + W * 0.015, fy2 + H * 0.045)], fill=(80, 130, 225))
    for x, y in body[::3]:
        sparkle(d, x, y - H * 0.016, 7 * SS, (255, 255, 255))
    for x, y in (body[0], body[-1]):
        for k in range(5):
            d.arc([x - (14 + k * 12) * SS, H * 0.56 - 6 * SS,
                   x + (14 + k * 12) * SS, H * 0.56 + 10 * SS], 0, 180,
                  fill=CYAN, width=2 * SS)
    mx2 = 0.72 if V4 else 0.30
    feet = H * 0.94
    h = H * (0.42 if V4 else 0.48 * v["mage_scale"])
    d.ellipse([W * mx2 - h * 0.3, feet - 10 * SS, W * mx2 + h * 0.3, feet + 16 * SS],
              fill=(10, 20, 60))
    d.arc([W * mx2 - h * 0.3, feet - 10 * SS, W * mx2 + h * 0.3, feet + 16 * SS],
          0, 360, fill=TEAL, width=3 * SS)
    mage(d, W * mx2, feet, h, pose="stand", hood=True, flip=-1 if V4 else 1)
    familiar(d, W * (0.50 if V4 else 0.52), H * 0.66, W * 0.05)
    return img


def scene5(v):
    if V4:
        img = vgrad([(0.0, (8, 48, 38)), (0.45, (14, 96, 70)),
                     (0.8, (10, 44, 60)), (1.0, (6, 20, 30))]).convert("RGBA")
    else:
        img = base(v["warm"])
    img = nebula(img, 15, v["warm"])
    img = stars(img, 106, 300, 0.85)
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = W * 0.5, H * (0.27 if V4 else 0.30), W * (0.44 if V4 else 0.38)
    glow_layer(img, lambda g: g.ellipse([cx - r * 1.25, cy - r * 1.25,
                                         cx + r * 1.25, cy + r * 1.25],
                                        fill=(255, 160, 200, v["glow"])), 55)
    d = ImageDraw.Draw(img, "RGBA")
    astrolabe(d, cx, cy, r, seed=33, warm=v["warm"])
    # light column down to the mage
    glow_layer(img, lambda g: g.polygon([(cx - W * 0.03, cy + r * 0.3),
                                         (cx + W * 0.03, cy + r * 0.3),
                                         (cx + W * 0.16, H * 0.95),
                                         (cx - W * 0.16, H * 0.95)],
                                        fill=(255, 220, 150, 90)), 30)
    d = ImageDraw.Draw(img, "RGBA")
    feet = H * 0.96
    h = H * 0.44 * v["mage_scale"]
    floor_shadow(d, W * 0.5, feet, h * 0.4)
    mage(d, W * 0.5, feet, h, pose="raise", hood=True)
    # ground ring of glyphs
    gy = feet + H * 0.008
    d.ellipse([W * 0.5 - W * 0.34, gy - H * 0.02, W * 0.5 + W * 0.34, gy + H * 0.02],
              outline=GOLD, width=3 * SS)
    rng = random.Random(53)
    for k in range(18):
        a = k * math.pi / 9
        x = W * 0.5 + W * 0.34 * math.cos(a)
        y = gy + H * 0.02 * math.sin(a)
        sparkle(d, x, y, 6 * SS, rng.choice([GOLD, CYAN]))
    for x, hh, ww in [(0.07, 0.12, 0.035), (0.93, 0.12, 0.035)]:
        crystal(d, W * x, H * 0.99, H * hh, W * ww, 0.5)
    return img


def scene6(v):
    if V4:
        img = vgrad([(0.0, (58, 28, 16)), (0.45, (110, 56, 30)),
                     (0.8, (66, 30, 44)), (1.0, (30, 12, 30))]).convert("RGBA")
    else:
        img = base(v["warm"])
    img = nebula(img, 17, v["warm"])
    img = stars(img, 107, 340, 0.95)
    d = ImageDraw.Draw(img, "RGBA")
    chrome_ball(d, W * 0.16, H * 0.12, W * 0.06)
    ringed_planet(d, W * 0.84, H * 0.10, W * 0.07)
    # ribbon trail sweeping up
    pts = []
    for i in range(61):
        t = i / 60
        x = W * (0.18 + 0.55 * t)
        y = H * (0.92 - 0.52 * t) + math.sin(t * math.pi * 3) * H * 0.02
        pts.append((x, y))
    glow_layer(img, lambda g: g.line(pts, fill=(255, 180, 220, 150),
                                     width=30 * SS), 18)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts, fill=(255, 230, 250), width=7 * SS)
    pts2 = [(x, y + 14 * SS) for x, y in pts]
    d.line(pts2, fill=(140, 230, 255, 170), width=3 * SS)
    rng = random.Random(61)
    for x, y in pts[::4]:
        sparkle(d, x + rng.uniform(-16, 16) * SS, y + rng.uniform(-16, 16) * SS,
                rng.uniform(5, 10) * SS, rng.choice([GOLD, CYAN, MAGENTA]))
    # small astrolabes orbiting
    astrolabe(d, W * 0.20, H * 0.42, W * 0.09, seed=71)
    astrolabe(d, W * 0.86, H * 0.52, W * 0.07, seed=73, warm=v["warm"])
    feet = H * (0.61 if V4 else 0.58)
    h = H * (0.49 if V4 else 0.50 * v["mage_scale"])
    mage(d, W * 0.56, feet, h, pose="float", hood=True, flip=-1)
    if V4:
        # orbit ring with three small planets around the floating traveller
        ocx, ocy = W * 0.56, feet - h * 0.52
        d.ellipse([ocx - W * 0.40, ocy - H * 0.055, ocx + W * 0.40, ocy + H * 0.055],
                  outline=GOLD, width=4 * SS)
        chrome_ball(d, ocx - W * 0.40, ocy, W * 0.045)
        ringed_planet(d, ocx + W * 0.38, ocy + H * 0.02, W * 0.05)
        chrome_ball(d, ocx + W * 0.10, ocy - H * 0.055, W * 0.032)
    familiar(d, W * 0.30, H * 0.30, W * 0.055)
    return img


def scene7(v):
    img = vgrad([(0.0, lerp((30, 12, 70), (70, 26, 90), v["warm"])),
                 (0.5, lerp((90, 30, 110), (190, 80, 110), v["warm"])),
                 (0.78, lerp((200, 110, 90), ORANGE, v["warm"])),
                 (1.0, (30, 14, 60))]).convert("RGBA")
    img = stars(img, 108, 170, 0.55)
    d = ImageDraw.Draw(img, "RGBA")
    # sunrise disc and halo ring behind the head
    cx, cy = W * 0.5, H * 0.34
    glow_layer(img, lambda g: g.ellipse([cx - W * 0.42, cy - W * 0.42,
                                         cx + W * 0.42, cy + W * 0.42],
                                        fill=(255, 190, 110, v["glow"] + 30)), 60)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - W * 0.30, cy - W * 0.30, cx + W * 0.30, cy + W * 0.30],
              fill=lerp((255, 200, 120), (255, 170, 90), v["warm"]))
    for i in range(5):
        y = cy + W * (0.02 + i * 0.055)
        d.line([cx - W * 0.30, y, cx + W * 0.30, y], fill=(120, 40, 110),
               width=(3 + i * 2) * SS)
    d.ellipse([cx - W * 0.37, cy - W * 0.37, cx + W * 0.37, cy + W * 0.37],
              outline=GOLD, width=6 * SS)
    d.ellipse([cx - W * 0.42, cy - W * 0.42, cx + W * 0.42, cy + W * 0.42],
              outline=CYAN, width=3 * SS)
    # bust portrait: hood down, face large
    feet = H * 1.02
    h = H * (0.92 if V4 else 0.86 * v["mage_scale"])
    mage(d, W * 0.5, feet, h, pose="stand", hood=False)
    if V4:
        # familiar perched at her shoulder
        familiar(d, W * 0.76, H * 0.50, W * 0.075)
    else:
        familiar(d, W * 0.80, H * 0.62, W * 0.06)
    rng = random.Random(83)
    for _ in range(v["sparkle"] // 2):
        sparkle(d, rng.uniform(0.05, 0.95) * W, rng.uniform(0.04, 0.5) * H,
                rng.uniform(5, 10) * SS, rng.choice([GOLD, (255, 255, 255)]))
    return img


SCENES = [scene0, scene1, scene2, scene3, scene4, scene5, scene6, scene7]


def finish(img, contrast):
    out = img.convert("RGB").resize((1080, 1920), Image.LANCZOS)
    if contrast != 1.0:
        from PIL import ImageEnhance
        out = ImageEnhance.Contrast(out).enhance(contrast)
        out = ImageEnhance.Color(out).enhance(1.0 + (contrast - 1.0) * 0.8)
    return out


def main():
    global V4
    variant = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    V4 = variant >= 4
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "scenes")
    os.makedirs(outdir, exist_ok=True)
    v = VARIANTS[variant]
    for i, fn in enumerate(SCENES):
        raw = fn(v)
        if V4:
            raw = caption(raw, i)
        img = finish(raw, v["contrast"])
        path = os.path.join(outdir, "scene-%d.png" % i)
        img.save(path, optimize=True)
        print("wrote %s (%d bytes)" % (path, os.path.getsize(path)))


if __name__ == "__main__":
    main()
