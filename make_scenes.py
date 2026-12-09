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
    """Three depth layers: faint far dust, mid stars, bright near stars
    with cross glints, so the sky has parallax instead of one flat field."""
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed)
    tints = [(255, 255, 255), CYAN, GOLD, (255, 190, 230), (180, 200, 255)]
    for _ in range(count):                       # far layer: tiny, dim
        x = rng.uniform(0, W)
        y = rng.uniform(0, H * ymax)
        r = rng.uniform(0.7, 1.6) * SS
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=rng.choice(tints) + (rng.randint(50, 130),))
    for _ in range(count // 2):                  # mid layer
        x = rng.uniform(0, W)
        y = rng.uniform(0, H * ymax)
        r = rng.uniform(1.6, 3.0) * SS
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=rng.choice(tints) + (rng.randint(140, 220),))
    for _ in range(max(10, count // 9)):         # near layer: glinting
        x = rng.uniform(0, W)
        y = rng.uniform(0, H * ymax)
        r = rng.uniform(2.6, 4.2) * SS
        tint = rng.choice(tints)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tint + (255,))
        sparkle(d, x, y, r * 3.4, tint + (150,), width=2 * SS)
    return img


def vignette(img, strength=0.42):
    """Soft dark corners: pulls the eye to the traveller and adds the
    airbrushed depth the flat gradients lacked. Caption is drawn after
    this in main(), so the caption band stays crisp."""
    small_w, small_h = 270, 480
    mask = Image.new("L", (small_w, small_h), 0)
    px = mask.load()
    cx, cy = small_w / 2.0, small_h * 0.42
    maxd = math.hypot(cx, cy)
    for yy in range(small_h):
        for xx in range(small_w):
            t = math.hypot(xx - cx, yy - cy) / maxd
            px[xx, yy] = int(255 * strength * max(0.0, t - 0.45) ** 1.6 / 0.55 ** 1.6) if t > 0.45 else 0
    mask = mask.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(30))
    dark = Image.new("RGBA", (W, H), (4, 2, 14, 255))
    dark.putalpha(mask)
    img.alpha_composite(dark)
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
    """Layered airbrush nebula: a broad soft wash, brighter cloud cores,
    dark dust lanes cutting across, and hot knots where stars ignite.
    Three blur depths give the sky volume a single flat wash cannot."""
    rng = random.Random(seed)
    cols = [(150, 40, 180), (30, 140, 190), (200, 60, 140),
            lerp((60, 30, 140), ORANGE, warm), (40, 200, 170), (230, 120, 70)]
    wash = []
    for _ in range(10):
        wash.append((rng.uniform(-0.1, 1.1) * W, rng.uniform(0.0, 0.8) * H,
                     rng.uniform(0.3, 0.55) * W, rng.choice(cols)))
    cores = []
    for _ in range(16):
        cores.append((rng.uniform(0.0, 1.0) * W, rng.uniform(0.02, 0.78) * H,
                      rng.uniform(0.08, 0.22) * W, rng.choice(cols)))
    lanes = []
    for _ in range(7):
        lanes.append((rng.uniform(0.0, 1.0) * W, rng.uniform(0.05, 0.75) * H,
                      rng.uniform(0.16, 0.34) * W, rng.uniform(-0.5, 0.5)))
    def draw_wash(d):
        for x, y, rx, c in wash:
            d.ellipse([x - rx, y - rx * 0.45, x + rx, y + rx * 0.45], fill=c + (38,))
    def draw_cores(d):
        for x, y, rx, c in cores:
            d.ellipse([x - rx, y - rx * 0.5, x + rx, y + rx * 0.5], fill=c + (64,))
            d.ellipse([x - rx * 0.4, y - rx * 0.2, x + rx * 0.4, y + rx * 0.2],
                      fill=lerp(c, (255, 255, 255), 0.35) + (70,))
    def draw_lanes(d):
        for x, y, rx, tilt in lanes:
            d.polygon([(x - rx, y - rx * 0.16 + tilt * rx * 0.2),
                       (x + rx, y - rx * 0.10 - tilt * rx * 0.2),
                       (x + rx * 0.8, y + rx * 0.14),
                       (x - rx * 0.8, y + rx * 0.18)], fill=(6, 3, 20, 74))
    img = glow_layer(img, draw_wash, 120 * SS // 2)
    img = glow_layer(img, draw_cores, 55 * SS // 2)
    img = glow_layer(img, draw_lanes, 34 * SS // 2)
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, rx, c in cores[::3]:               # hot knots: newborn stars
        sparkle(d, x, y, 10 * SS, (255, 255, 255, 220))
        d.ellipse([x - 3 * SS, y - 3 * SS, x + 3 * SS, y + 3 * SS],
                  fill=(255, 255, 255, 255))
    return img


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
    d.ellipse([cx - r * 1.10, cy - r * 1.10, cx + r * 1.10, cy + r * 1.10],
              outline=(255, 205, 110, 90), width=6 * SS)
    d.ellipse([cx - r * 1.05, cy - r * 1.05, cx + r * 1.05, cy + r * 1.05],
              outline=(140, 230, 255, 70), width=3 * SS)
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
    """The star familiar: a small horned comet-cat spirit. Pointed ears,
    a gold star mark, a curled comet tail and wing fins keep it from
    reading as a plain blob, and it keeps the same face every return."""
    # comet tail curling behind, drawn first so the body overlaps it
    tail = []
    for i in range(17):
        t = i / 16
        tail.append((cx - r * (0.7 + 1.15 * t),
                     cy + r * (0.55 - 0.75 * t) + math.sin(t * math.pi * 1.6) * r * 0.28))
    d.line(tail, fill=(70, 200, 230, 170), width=max(2, int(r * 0.16)))
    d.line(tail, fill=(190, 250, 255, 200), width=max(1, int(r * 0.07)))
    sparkle(d, tail[-1][0], tail[-1][1], r * 0.22, GOLD)
    # wing fins
    for sgn in (-1, 1):
        d.polygon([(cx + sgn * r * 0.72, cy - r * 0.28),
                   (cx + sgn * r * 1.42, cy - r * 0.78),
                   (cx + sgn * r * 1.18, cy - r * 0.05),
                   (cx + sgn * r * 1.38, cy + r * 0.10),
                   (cx + sgn * r * 0.78, cy + r * 0.22)],
                  fill=(90, 215, 235, 205))
        d.line([cx + sgn * r * 0.8, cy - r * 0.2, cx + sgn * r * 1.3, cy - r * 0.6],
               fill=(230, 255, 255, 200), width=2 * SS)
    # pointed ears with gold tips
    for sgn in (-1, 1):
        d.polygon([(cx + sgn * r * 0.30, cy - r * 0.72),
                   (cx + sgn * r * 0.86, cy - r * 1.34),
                   (cx + sgn * r * 0.92, cy - r * 0.55)], fill=(46, 190, 205))
        d.polygon([(cx + sgn * r * 0.55, cy - r * 0.82),
                   (cx + sgn * r * 0.86, cy - r * 1.34),
                   (cx + sgn * r * 0.80, cy - r * 0.72)], fill=GOLD)
        d.polygon([(cx + sgn * r * 0.52, cy - r * 0.74),
                   (cx + sgn * r * 0.78, cy - r * 1.05),
                   (cx + sgn * r * 0.76, cy - r * 0.62)], fill=(255, 170, 210))
    steps = 16
    for i in range(steps, 0, -1):
        t = i / steps
        col = lerp((16, 120, 150), (200, 255, 248), 1 - t)
        rr = r * t
        d.ellipse([cx - rr, cy - rr - (1 - t) * r * 0.22,
                   cx + rr, cy + rr - (1 - t) * r * 0.22], fill=col)
    # belly glow and rim
    d.ellipse([cx - r * 0.52, cy + r * 0.18, cx + r * 0.52, cy + r * 0.86],
              fill=(235, 255, 250, 150))
    d.arc([cx - r, cy - r, cx + r, cy + r], 300, 60, fill=(255, 255, 255), width=3 * SS)
    # gold star mark on the forehead: its signature
    sparkle(d, cx, cy - r * 0.52, r * 0.30, GOLD, width=max(2, int(r * 0.09)))
    # big eyes with highlights, tiny fangs, whisker dots
    for sgn in (-1, 1):
        ex = cx + sgn * r * 0.36
        d.ellipse([ex - r * 0.16, cy - r * 0.20, ex + r * 0.16, cy + r * 0.14],
                  fill=(18, 26, 58))
        d.ellipse([ex - r * 0.07, cy - r * 0.14, ex + r * 0.02, cy - r * 0.03],
                  fill=(255, 255, 255))
        d.ellipse([ex + sgn * r * 0.52 - r * 0.11, cy + r * 0.16,
                   ex + sgn * r * 0.52 + r * 0.11, cy + r * 0.30],
                  fill=(255, 150, 180, 170))
    d.arc([cx - r * 0.24, cy + r * 0.08, cx + r * 0.24, cy + r * 0.40],
          15, 165, fill=(18, 26, 58), width=max(2, int(r * 0.07)))
    for sgn in (-1, 1):                          # two tiny fangs
        fx = cx + sgn * r * 0.13
        d.polygon([(fx - r * 0.05, cy + r * 0.27), (fx + r * 0.05, cy + r * 0.27),
                   (fx, cy + r * 0.38)], fill=(255, 255, 255))
    # little paws
    for sgn in (-1, 1):
        d.ellipse([cx + sgn * r * 0.42 - r * 0.16, cy + r * 0.78,
                   cx + sgn * r * 0.42 + r * 0.16, cy + r * 1.02],
                  fill=(120, 230, 240))
    sparkle(d, cx, cy - r * 1.52, r * 0.30, GOLD)


def _star4(d, cx, cy, r, col):
    d.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
               (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
               (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
               (cx - r * 0.28, cy - r * 0.28)], fill=col)


def mage(d, cx, feet, h, pose="stand", hood=True, flip=1, mood="wonder", rim=1.0):
    """The star cartographer. feet = y of the robe hem, h = full height.

    mood drives the expression arc across the eight chapters (wonder,
    resolve, cast, awe, triumph, serene, joy). pose breaks the old
    trapezoid silhouette: stride leans with a trailing scarf and boots,
    kneel pools the robe on the ground, float billows the hem into
    waves with ribbon tails, raise spreads a wing cape, back turns her
    away into the gate as a rim-lit silhouette.
    """
    top = feet - h
    head_r = h * (0.112 if V4 else 0.085)
    head_cy = top + head_r * 1.55
    sh_y = top + h * 0.24
    sh_w = h * 0.16
    hem_w = h * (0.30 if pose != "kneel" else 0.42)
    hem_y = feet if pose != "float" else feet - h * 0.10
    lean = h * 0.055 * flip if pose == "stride" else 0.0
    tx = cx + lean                      # torso centre shifts when striding
    back = pose == "back"

    # trailing star-map scarf behind a striding traveller
    if pose == "stride":
        scarf = [(tx - flip * sh_w * 0.7, sh_y - h * 0.02),
                 (tx - flip * h * 0.34, sh_y + h * 0.10),
                 (tx - flip * h * 0.40, sh_y + h * 0.22),
                 (tx - flip * h * 0.20, sh_y + h * 0.20),
                 (tx - flip * sh_w * 0.4, sh_y + h * 0.10)]
        d.polygon(scarf, fill=(190, 60, 140))
        d.polygon([(tx - flip * sh_w * 0.7, sh_y - h * 0.02),
                   (tx - flip * h * 0.34, sh_y + h * 0.10),
                   (tx - flip * h * 0.20, sh_y + h * 0.20)],
                  fill=(230, 110, 180))
        for k in range(4):
            sparkle(d, tx - flip * h * (0.16 + k * 0.06),
                    sh_y + h * (0.10 + k * 0.03), h * 0.016, GOLD)

    # wing cape behind a raised-arms or back-view traveller
    if pose in ("raise", "back"):
        cape_w = h * (0.52 if pose == "raise" else 0.46)
        cape = [(tx - sh_w * 0.6, sh_y - h * 0.03),
                (tx - cape_w, sh_y + h * 0.34),
                (tx - cape_w * 0.86, hem_y - h * 0.06),
                (tx - cape_w * 0.42, hem_y + h * 0.02),
                (tx, hem_y - h * 0.05),
                (tx + cape_w * 0.42, hem_y + h * 0.02),
                (tx + cape_w * 0.86, hem_y - h * 0.06),
                (tx + cape_w, sh_y + h * 0.34),
                (tx + sh_w * 0.6, sh_y - h * 0.03)]
        d.polygon(cape, fill=(44, 22, 102))
        d.line(cape[1:5], fill=CYAN, width=max(2, int(3 * SS * rim)))
        d.line(cape[5:8], fill=GOLD, width=max(2, int(3 * SS * rim)))

    # robe body: shape depends on pose, never the same trapezoid twice
    if pose == "float":
        hem_pts = []
        for k in range(9):
            t = k / 8
            x = tx - hem_w * 1.18 + t * hem_w * 2.36
            y = hem_y + math.sin(t * math.pi * 3.0) * h * 0.022 + h * 0.01
            hem_pts.append((x, y))
        robe = [(tx - sh_w * 0.55, sh_y - h * 0.03), (tx + sh_w * 0.55, sh_y - h * 0.03),
                (tx + sh_w * 1.25, sh_y + h * 0.10), (tx + hem_w * 1.18, hem_y - h * 0.08)] \
            + list(reversed(hem_pts)) \
            + [(tx - hem_w * 1.18, hem_y - h * 0.08), (tx - sh_w * 1.25, sh_y + h * 0.10)]
        d.polygon(robe, fill=ROBE)
        for sgn in (-1, 1):             # robe tails streaming sideways-down
            d.polygon([(tx + sgn * hem_w * 0.45, hem_y - h * 0.03),
                       (tx + sgn * hem_w * 1.05, hem_y + h * 0.07),
                       (tx + sgn * hem_w * 0.92, hem_y + h * 0.13),
                       (tx + sgn * hem_w * 0.30, hem_y + h * 0.02)],
                      fill=(86, 48, 160))
            d.line([(tx + sgn * hem_w * 0.45, hem_y - h * 0.03),
                    (tx + sgn * hem_w * 1.05, hem_y + h * 0.07),
                    (tx + sgn * hem_w * 0.92, hem_y + h * 0.13)],
                   fill=GOLD, width=2 * SS)
    elif pose == "kneel":
        robe = [(tx - sh_w * 0.55, sh_y - h * 0.03), (tx + sh_w * 0.55, sh_y - h * 0.03),
                (tx + sh_w * 1.1, sh_y + h * 0.08), (tx + hem_w * 0.80, hem_y - h * 0.16),
                (tx + hem_w, hem_y - h * 0.03), (tx + hem_w * 0.55, hem_y + h * 0.015),
                (tx + hem_w * 0.12, hem_y - h * 0.02), (tx - hem_w * 0.30, hem_y + h * 0.015),
                (tx - hem_w * 0.72, hem_y - h * 0.015), (tx - hem_w, hem_y - h * 0.05),
                (tx - hem_w * 0.82, hem_y - h * 0.18), (tx - sh_w * 1.1, sh_y + h * 0.08)]
        d.polygon(robe, fill=ROBE)
        # one knee bump under the pooled robe, folds radiating from it
        kx, ky = tx + flip * hem_w * 0.42, hem_y - h * 0.10
        d.ellipse([kx - h * 0.075, ky - h * 0.05, kx + h * 0.075, ky + h * 0.045],
                  fill=ROBE_L)
        for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
            d.line([kx, ky, kx + math.sin(a) * hem_w * 0.55,
                    ky + math.cos(a) * h * 0.085], fill=ROBE_D, width=3 * SS)
    elif pose == "stride":
        robe = [(tx - sh_w * 0.55, sh_y - h * 0.03), (tx + sh_w * 0.55, sh_y - h * 0.03),
                (tx + sh_w * 1.05, sh_y + h * 0.07),
                (tx + hem_w * 0.78 + flip * h * 0.03, hem_y - h * 0.10),
                (tx + hem_w * 0.92 + flip * h * 0.05, hem_y - h * 0.045),
                (tx + hem_w * 0.30, hem_y - h * 0.085),
                (tx - hem_w * 0.18, hem_y - h * 0.02),
                (tx - hem_w * 0.95 - flip * h * 0.04, hem_y + h * 0.005),
                (tx - hem_w * 0.80, hem_y - h * 0.09),
                (tx - sh_w * 1.05, sh_y + h * 0.07)]
        d.polygon(robe, fill=ROBE)
        # two gold-tipped boots mid-stride below the slanted hem
        for bx, by, ang in [(tx + flip * hem_w * 0.62, hem_y + h * 0.012, 1),
                            (tx - flip * hem_w * 0.50, hem_y - h * 0.022, -1)]:
            d.polygon([(bx - h * 0.045, by - h * 0.07), (bx + h * 0.045, by - h * 0.07),
                       (bx + flip * ang * h * 0.10, by), (bx - h * 0.04, by)],
                      fill=(46, 26, 90))
            d.polygon([(bx + flip * ang * h * 0.055, by - h * 0.026),
                       (bx + flip * ang * h * 0.10, by), (bx + flip * ang * h * 0.035, by)],
                      fill=GOLD)
            d.line([bx - h * 0.045, by - h * 0.07, bx + h * 0.045, by - h * 0.07],
                   fill=GOLD, width=2 * SS)
    else:
        robe = [(tx - sh_w * 0.55, sh_y - h * 0.03), (tx + sh_w * 0.55, sh_y - h * 0.03),
                (tx + sh_w, sh_y + h * 0.05), (tx + hem_w * 0.92, hem_y - h * 0.05),
                (tx + hem_w, hem_y), (tx + hem_w * 0.4, hem_y + h * 0.012),
                (tx - hem_w * 0.4, hem_y + h * 0.012), (tx - hem_w, hem_y),
                (tx - hem_w * 0.92, hem_y - h * 0.05), (tx - sh_w, sh_y + h * 0.05)]
        d.polygon(robe, fill=ROBE)
    # robe shading: shadow flank, lit flank, soft fold lines, hem trim
    d.polygon([(tx - sh_w, sh_y), (tx - sh_w * 0.2, sh_y),
               (tx - hem_w * 0.25, hem_y), (tx - hem_w, hem_y)], fill=ROBE_D)
    d.polygon([(tx + sh_w * 0.25, sh_y), (tx + sh_w, sh_y),
               (tx + hem_w, hem_y), (tx + hem_w * 0.35, hem_y)], fill=ROBE_L)
    for t in (-0.55, -0.28, 0.28, 0.55):
        x0 = tx + t * sh_w * 1.6
        d.line([(x0, sh_y + h * 0.10),
                (tx + t * hem_w * 1.25, (sh_y + hem_y) / 2),
                (tx + t * hem_w * 1.45, hem_y - h * 0.02)],
               fill=(86, 52, 168, 150), width=2 * SS)
    if pose not in ("float",):
        d.line([(tx - hem_w * 0.96, hem_y - h * 0.012), (tx, hem_y + h * 0.006),
                (tx + hem_w * 0.96, hem_y - h * 0.012)], fill=GOLD, width=3 * SS)
    if pose == "kneel":
        # pooled robe spreading on the ground, wider than the torso cone
        d.ellipse([tx - hem_w * 1.38, hem_y - h * 0.05, tx + hem_w * 1.38, hem_y + h * 0.04],
                  fill=ROBE_L)
        d.ellipse([tx - hem_w * 1.18, hem_y - h * 0.06, tx + hem_w * 0.45, hem_y + h * 0.022],
                  fill=ROBE)
        d.arc([tx - hem_w * 1.38, hem_y - h * 0.05, tx + hem_w * 1.38, hem_y + h * 0.04],
              5, 175, fill=GOLD, width=3 * SS)
        for t in (-0.7, -0.35, 0.35, 0.7):
            d.arc([tx + t * hem_w - hem_w * 0.3, hem_y - h * 0.04,
                   tx + t * hem_w + hem_w * 0.3, hem_y + h * 0.03],
                  10, 170, fill=(160, 130, 230), width=2 * SS)
        kx, ky = tx + flip * hem_w * 0.42, hem_y - h * 0.10
        d.ellipse([kx - h * 0.075, ky - h * 0.05, kx + h * 0.075, ky + h * 0.045],
                  fill=(120, 78, 200))
        d.arc([kx - h * 0.075, ky - h * 0.05, kx + h * 0.075, ky + h * 0.045],
              180, 360, fill=GOLD, width=2 * SS)
    # diagonal star-map sash across the chest: breaks the vertical symmetry
    if not back:
        sash = [(tx - sh_w * 0.85, sh_y + h * 0.02), (tx - sh_w * 0.30, sh_y - h * 0.01),
                (tx + sh_w * 1.05, top + h * 0.47), (tx + sh_w * 0.55, top + h * 0.50)]
        d.polygon(sash, fill=(150, 44, 128))
        rng_s = random.Random(777)
        for k in range(5):
            t = k / 4
            sxp = tx - sh_w * 0.55 + t * sh_w * 1.5
            syp = sh_y + h * 0.01 + t * h * 0.43
            sparkle(d, sxp, syp, h * 0.014, rng_s.choice([GOLD, CYAN, (255, 255, 255)]))
        _star4(d, tx - sh_w * 0.62, sh_y + h * 0.03, h * 0.038, GOLD)  # asymmetric clasp
        _star4(d, tx - sh_w * 0.62, sh_y + h * 0.03, h * 0.018, (255, 246, 210))
    else:
        # back view: a big gold astrolabe sigil embroidered on the cape
        _star4(d, tx, top + h * 0.42, h * 0.085, GOLD)
        _star4(d, tx, top + h * 0.42, h * 0.040, (255, 246, 210))
        d.ellipse([tx - h * 0.11, top + h * 0.42 - h * 0.11,
                   tx + h * 0.11, top + h * 0.42 + h * 0.11],
                  outline=CYAN, width=3 * SS)
    # gold centre trim and belt
    if not back:
        d.line([tx, sh_y, tx, hem_y], fill=GOLD, width=3 * SS)
    belt_y = top + h * 0.52
    bw = sh_w + (hem_w - sh_w) * 0.45
    d.line([tx - bw, belt_y, tx + bw, belt_y], fill=GOLD, width=4 * SS)
    d.ellipse([tx - 8 * SS, belt_y - 8 * SS, tx + 8 * SS, belt_y + 8 * SS], fill=GOLD)
    if V4 and not back:
        rng = random.Random(4242)
        pts = []
        for _ in range(7):
            t = rng.uniform(0.56, 0.92)
            spread = sh_w + (hem_w - sh_w) * (t - 0.24) / 0.76
            pts.append((tx + rng.uniform(-0.6, 0.6) * spread, top + h * t))
        d.line(pts, fill=(150, 220, 255, 110), width=max(1, SS))
        for x, y in pts:
            sparkle(d, x, y, h * 0.02, rng.choice([GOLD, CYAN, (255, 255, 255)]))
        d.arc([tx - sh_w * 0.55, sh_y - h * 0.045, tx + sh_w * 0.55, sh_y + h * 0.07],
              15, 165, fill=GOLD, width=5 * SS)
    # rim light: layered so the silhouette separates from any background
    rw = max(2, int(4 * SS * rim))
    d.line([tx - sh_w, sh_y, tx - hem_w * (1.15 if pose == "float" else 1.0), hem_y],
           fill=(170, 240, 255), width=rw + 2 * SS)
    d.line([tx - sh_w, sh_y, tx - hem_w * (1.15 if pose == "float" else 1.0), hem_y],
           fill=CYAN, width=rw)
    d.line([tx + sh_w, sh_y, tx + hem_w * (1.15 if pose == "float" else 1.0), hem_y],
           fill=(255, 190, 230), width=rw + 2 * SS)
    d.line([tx + sh_w, sh_y, tx + hem_w * (1.15 if pose == "float" else 1.0), hem_y],
           fill=MAGENTA if not back else GOLD, width=rw)
    # arms
    aw = max(6, int(h * 0.028))
    sx = tx + flip * sh_w * 0.9
    sy = sh_y + h * 0.05
    hand_r = (tx + flip * hem_w * 0.95, belt_y + h * 0.02)
    hand_l = (tx - flip * hem_w * 0.8, belt_y + h * 0.10)
    if pose == "reach":
        hand_r = (tx + flip * h * (0.23 if V4 else 0.34), top + h * 0.10)
    elif pose == "cast":
        hand_r = (tx + flip * h * 0.32, top + h * 0.34)
        hand_l = (tx + flip * h * 0.26, top + h * 0.46)
    elif pose == "kneel":
        hand_r = (tx + flip * h * 0.30, top + h * 0.16)
        hand_l = (tx - flip * hem_w * 0.62, hem_y - h * 0.06)
    elif pose == "raise":
        hand_r = (tx + flip * h * 0.26, top + h * 0.06)
        hand_l = (tx - flip * h * 0.26, top + h * 0.06)
    elif pose == "float":
        hand_r = (tx + flip * h * 0.32, top + h * 0.34)
        hand_l = (tx - flip * h * 0.30, top + h * 0.44)
    elif pose == "stride":
        hand_r = (tx + flip * h * 0.20, belt_y - h * 0.04)
        hand_l = (tx - flip * h * 0.24, belt_y + h * 0.06)
    elif back:
        hand_r = (tx + flip * hem_w * 0.85, belt_y + h * 0.06)
        hand_l = (tx - flip * hem_w * 0.85, belt_y + h * 0.06)
    d.line([sx, sy, hand_r[0], hand_r[1]], fill=ROBE_L, width=aw)
    d.line([tx - flip * sh_w * 0.9, sy, hand_l[0], hand_l[1]], fill=ROBE_D, width=aw)
    for hx, hy in (hand_r, hand_l):
        d.ellipse([hx - aw * 0.45, hy - aw * 0.45, hx + aw * 0.45, hy + aw * 0.45],
                  fill=SKIN)
    # staff in the outer hand unless both hands are busy; diagonal when striding
    if pose in ("stand", "reach", "kneel", "stride", "back"):
        if pose == "stride":
            gx0, gy0 = hand_r[0] - flip * h * 0.10, top + h * 0.02
            gx1, gy1 = hand_r[0] + flip * h * 0.13, feet - h * 0.01
        else:
            gx0, gy0 = hand_r[0] + flip * h * 0.03, top + h * 0.04
            gx1, gy1 = gx0, feet - h * 0.02
        d.line([gx0, gy0, gx1, gy1], fill=(150, 105, 40), width=4 * SS)
        orb_y = gy0 - h * 0.025
        d.ellipse([gx0 - h * 0.035, orb_y - h * 0.035,
                   gx0 + h * 0.035, orb_y + h * 0.035], fill=CYAN)
        d.ellipse([gx0 - h * 0.02, orb_y - h * 0.025,
                   gx0 + h * 0.005, orb_y - h * 0.002], fill=(255, 255, 255))
    # head, hair, hood
    if not hood:
        # reveal hair: individual tapered strands with gaps, shaded in
        # three tones so it reads as hair, never a white block
        strand_cols = [(188, 198, 232), (158, 170, 218), (214, 222, 244),
                       (176, 160, 216), (200, 208, 238)]
        for k in range(19):
            t = k / 18
            ang = math.radians(-118 + t * 236)      # fan around the head
            x0 = tx + math.sin(ang) * head_r * 0.90
            y0 = head_cy - math.cos(ang) * head_r * 0.90
            sway = math.sin(k * 2.3) * head_r * 0.20
            ln = h * (0.20 + 0.12 * abs(math.sin(ang)) + 0.035 * ((k * 7) % 3))
            x1 = x0 + math.sin(ang) * head_r * 0.60 + sway
            y1 = y0 + ln * 0.55
            x2 = x0 + math.sin(ang) * head_r * 0.78 - sway * 0.6
            y2 = y0 + ln
            wd = head_r * 0.21
            d.polygon([(x0 - wd, y0), (x0 + wd, y0), (x1 + wd * 0.6, y1),
                       (x2, y2), (x1 - wd * 0.6, y1)], fill=strand_cols[k % 5])
            d.line([(x0, y0), (x1, y1), (x2, y2)], fill=(128, 140, 192),
                   width=max(1, int(2 * SS)))
            d.line([(x0 + wd * 0.4, y0), (x1 + wd * 0.3, y1), (x2, y2)],
                   fill=(240, 244, 255), width=max(1, int(1.5 * SS)))
    d.ellipse([tx - head_r, head_cy - head_r, tx + head_r, head_cy + head_r],
              fill=SKIN)
    if hood:
        d.polygon([(tx + head_r * 0.25, top - h * 0.055),
                   (tx - head_r * 1.75, head_cy + head_r * 1.35),
                   (tx - head_r * 1.15, sh_y + h * 0.02),
                   (tx - head_r * 1.02, head_cy - head_r * 0.55),
                   (tx - head_r * 0.45, head_cy - head_r * 1.18),
                   (tx + head_r * 0.55, head_cy - head_r * 1.05),
                   (tx + head_r * 1.02, head_cy - head_r * 0.55),
                   (tx + head_r * 1.15, sh_y + h * 0.02),
                   (tx + head_r * 1.75, head_cy + head_r * 1.35)], fill=ROBE_D)
        if back:
            # hood seen from behind: solid, gold-trimmed, rim-lit
            d.ellipse([tx - head_r * 0.98, head_cy - head_r * 1.02,
                       tx + head_r * 0.98, head_cy + head_r * 1.05], fill=ROBE)
            d.arc([tx - head_r * 1.02, head_cy - head_r * 1.06,
                   tx + head_r * 1.02, head_cy + head_r * 1.08], 300, 130,
                  fill=GOLD, width=max(2, int(4 * SS * rim)))
            d.arc([tx - head_r * 1.02, head_cy - head_r * 1.06,
                   tx + head_r * 1.02, head_cy + head_r * 1.08], 130, 300,
                  fill=CYAN, width=max(2, int(3 * SS * rim)))
            _star4(d, tx, head_cy - head_r * 0.1, head_r * 0.30, GOLD)
        else:
            d.ellipse([tx - head_r * 0.80, head_cy - head_r * 0.78,
                       tx + head_r * 0.80, head_cy + head_r * 0.92], fill=SKIN)
        d.arc([tx - head_r * 1.05, head_cy - head_r * 1.22,
               tx + head_r * 1.05, head_cy + head_r * 0.95], 175, 365,
              fill=GOLD, width=3 * SS)
        d.line([tx + head_r * 0.25, top - h * 0.055,
                tx - head_r * 1.75, head_cy + head_r * 1.35],
               fill=CYAN, width=max(2, int(3 * SS * rim)))
    else:
        # front fringe: short alternating strand tips over the forehead
        for k in range(8):
            t = k / 7
            fx = tx - head_r * 0.76 + t * head_r * 1.52
            drop = 0.30 + 0.14 * (1 if k % 2 else 0) + 0.10 * math.sin(t * math.pi)
            d.polygon([(fx - head_r * 0.11, head_cy - head_r * 1.08),
                       (fx + head_r * 0.11, head_cy - head_r * 1.08),
                       (fx + head_r * 0.05, head_cy - head_r * (1.08 - drop)),
                       (fx - head_r * 0.02, head_cy - head_r * (1.14 - drop))],
                      fill=(214, 222, 244) if k % 2 else (196, 206, 236))
            d.line([fx, head_cy - head_r * 1.06, fx, head_cy - head_r * (1.10 - drop)],
                   fill=(140, 152, 200), width=max(1, int(1.5 * SS)))
        d.arc([tx - head_r * 0.95, head_cy - head_r * 1.05,
               tx + head_r * 0.95, head_cy - head_r * 0.15], 190, 350,
              fill=GOLD, width=3 * SS)
        sparkle(d, tx, head_cy - head_r * 0.72, head_r * 0.22, TEAL)
    if back:
        return dict(hand_r=hand_r, hand_l=hand_l, head=(tx, head_cy), top=top)
    # face: the expression arc. Eyes are big amber with lash lines so the
    # mood reads at 248 px; brows and mouth carry the chapter's emotion.
    ey = head_cy + head_r * 0.02
    gaze = flip * head_r * 0.045 if pose == "stride" else 0.0
    brow_lift = {"wonder": -0.10, "awe": -0.12, "resolve": 0.05, "cast": 0.08,
                 "triumph": -0.06, "serene": -0.02, "joy": -0.08}.get(mood, 0.0)
    brow_tilt = {"resolve": 0.10, "cast": 0.14, "wonder": -0.03, "awe": -0.04,
                 "triumph": -0.02, "serene": 0.0, "joy": -0.03}.get(mood, 0.0)
    for sgn in (-1, 1):
        ex = tx + sgn * head_r * 0.34
        ew, eh = head_r * 0.185, head_r * 0.175
        if mood == "serene":
            eh *= 0.55
        d.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=(255, 176, 66))
        d.ellipse([ex - ew * 0.52 + gaze, ey - eh * 0.55,
                   ex + ew * 0.52 + gaze, ey + eh * 0.62], fill=(30, 22, 50))
        d.ellipse([ex - ew * 0.30 + gaze, ey - eh * 0.42,
                   ex - ew * 0.02 + gaze, ey - eh * 0.10], fill=(255, 255, 255))
        d.arc([ex - ew * 1.05, ey - eh * 1.25, ex + ew * 1.05, ey + eh * 0.5],
              195, 345, fill=(52, 32, 40), width=max(2, int(3 * SS)))
        by = ey - head_r * (0.34 - brow_lift)
        d.line([ex - head_r * 0.22, by + sgn * brow_tilt * head_r,
                ex + head_r * 0.22, by - sgn * brow_tilt * head_r],
               fill=(66, 40, 28), width=max(2, int(5 * SS)))
    if V4:
        gy = head_cy - head_r * 0.62
        d.polygon([(tx, gy - head_r * 0.20), (tx + head_r * 0.12, gy),
                   (tx, gy + head_r * 0.20), (tx - head_r * 0.12, gy)], fill=TEAL)
        d.polygon([(tx, gy - head_r * 0.20), (tx + head_r * 0.12, gy), (tx, gy)],
                  fill=(255, 255, 255))
    # cheek shading: soft warm discs under the eyes
    blush = 200 if mood in ("joy", "triumph") else 150
    for sgn in (-1, 1):
        d.ellipse([tx + sgn * head_r * 0.56 - head_r * 0.16,
                   head_cy + head_r * 0.20,
                   tx + sgn * head_r * 0.56 + head_r * 0.16,
                   head_cy + head_r * 0.38], fill=(248, 160, 138, blush))
    d.line([tx, head_cy + head_r * 0.16, tx - head_r * 0.03, head_cy + head_r * 0.26],
           fill=(214, 150, 110), width=max(1, int(2 * SS)))
    my = head_cy + head_r * 0.44
    if mood in ("wonder", "awe"):
        d.ellipse([tx - head_r * 0.10, my - head_r * 0.06,
                   tx + head_r * 0.10, my + head_r * 0.14], fill=(120, 52, 48))
        d.ellipse([tx - head_r * 0.05, my + head_r * 0.03,
                   tx + head_r * 0.05, my + head_r * 0.12], fill=(214, 110, 100))
    elif mood in ("resolve", "cast"):
        d.line([tx - head_r * 0.16, my + head_r * 0.04, tx + head_r * 0.16, my],
               fill=(130, 62, 54), width=max(2, int(4 * SS)))
        d.arc([tx - head_r * 0.16, my - head_r * 0.06, tx + head_r * 0.16, my + head_r * 0.08],
              25, 155, fill=(150, 80, 70), width=max(1, int(2 * SS)))
    elif mood in ("triumph", "joy"):
        d.pieslice([tx - head_r * 0.26, my - head_r * 0.14,
                    tx + head_r * 0.26, my + head_r * 0.20], 0, 180, fill=(120, 52, 48))
        d.pieslice([tx - head_r * 0.18, my + head_r * 0.02,
                    tx + head_r * 0.18, my + head_r * 0.18], 0, 180, fill=(230, 130, 115))
        d.line([tx - head_r * 0.26, my - head_r * 0.02, tx + head_r * 0.26, my - head_r * 0.02],
               fill=(255, 250, 240), width=max(2, int(3 * SS)))
    else:  # serene
        d.arc([tx - head_r * 0.24, my - head_r * 0.10,
               tx + head_r * 0.24, my + head_r * 0.16], 15, 165,
              fill=(150, 80, 70), width=max(2, int(3 * SS)))
    return dict(hand_r=hand_r, hand_l=hand_l, head=(tx, head_cy), top=top)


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
        info = mage(d, W * 0.46, feet, h, pose="reach", hood=True, mood="wonder")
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
    img = nebula(img, 19, v["warm"])
    img = stars(img, 102, 180, 0.45)
    d = ImageDraw.Draw(img, "RGBA")
    # chrome pyramid: banded metal faces, specular streak, gold edge.
    # Drawn as horizontal chrome bands so the faces catch the synthwave
    # sky instead of reading as flat white paper.
    px, py, pw, ph = W * 0.5, H * 0.60, W * 0.62, H * 0.30
    def chrome_face(x_base, lit):
        bands = 14
        for i in range(bands):
            t0, t1 = i / bands, (i + 1) / bands
            y0, y1 = py - ph * t0, py - ph * t1
            xl0 = px + (x_base - px) * (1 - t0)
            xl1 = px + (x_base - px) * (1 - t1)
            sky = lerp((96, 70, 190), (255, 190, 120), t0)
            metal = lerp(sky, CHROME, 0.55 if lit else 0.25)
            if 0.38 < t0 < 0.55:            # horizon reflection band
                metal = lerp(metal, MAGENTA, 0.38)
            d.polygon([(xl0, y0), (px, y0), (px, y1), (xl1, y1)], fill=metal)
    chrome_face(px - pw / 2, lit=False)
    chrome_face(px + pw / 2, lit=True)
    d.polygon([(px, py - ph), (px + pw * 0.10, py - ph * 0.55),
               (px + pw * 0.16, py), (px + pw * 0.04, py)],
              fill=(255, 255, 255, 150))     # specular streak
    d.polygon([(px - pw * 0.20, py), (px, py - ph), (px - pw * 0.06, py)],
              fill=(120, 96, 205, 120))      # violet shade facet
    d.line([px, py - ph, px, py], fill=(255, 255, 255), width=3 * SS)
    d.line([px - pw / 2, py, px, py - ph], fill=GOLD, width=3 * SS)
    d.line([px + pw / 2, py, px, py - ph], fill=CYAN, width=3 * SS)
    for i in range(5):                       # engraved glyphs on the lit face
        t = 0.22 + i * 0.15
        gx = px + pw * 0.5 * (1 - t) * 0.55
        gy = py - ph * t
        sparkle(d, gx, gy, 7 * SS, (255, 240, 190, 200))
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
        chrome_face(px - pw / 2, lit=False)
        chrome_face(px + pw / 2, lit=True)
        d.polygon([(px, py - ph), (px + pw * 0.10, py - ph * 0.55),
                   (px + pw * 0.16, py), (px + pw * 0.04, py)],
                  fill=(255, 255, 255, 150))
        d.line([px, py - ph, px, py], fill=(255, 255, 255), width=3 * SS)
        d.line([px - pw / 2, py, px, py - ph], fill=GOLD, width=3 * SS)
        d.line([px + pw / 2, py, px, py - ph], fill=CYAN, width=3 * SS)
        sparkle(d, px, py - ph, 20 * SS, GOLD)
        # pyramid reflection: short shimmer dashes on the grid floor
        rng_r = random.Random(97)
        for i in range(14):
            ry = H * (0.64 + i * 0.012)
            rw2 = W * (0.16 - i * 0.008)
            d.line([px - rw2 + rng_r.uniform(-8, 8) * SS, ry,
                    px + rw2 + rng_r.uniform(-8, 8) * SS, ry],
                   fill=(210, 200, 255, 90), width=2 * SS)
        feet = H * 0.89
        h = H * 0.335
        floor_shadow(d, W * 0.30, feet, h * 0.36)
        # warm halo behind the small traveller so she pops off the grid
        glow_layer(img, lambda g: g.ellipse(
            [W * 0.30 - h * 0.42, feet - h * 1.08, W * 0.30 + h * 0.42, feet + h * 0.04],
            fill=(255, 196, 110, 120)), 26)
        d = ImageDraw.Draw(img, "RGBA")
        mage(d, W * 0.30, feet, h, pose="stride", hood=True, mood="resolve", rim=1.7)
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
    info = mage(d, W * 0.38, feet, h, pose="kneel", hood=True, flip=1, mood="cast")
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
    img = nebula(img, 23, v["warm"])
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
    # tall temple doors swung open: chrome-banded slabs with inset
    # glyph medallions and gold trim, so the gate reads as worked metal
    def door(x_out, x_in, lit):
        bands = 10
        for i in range(bands):
            t0, t1 = i / bands, (i + 1) / bands
            y0 = H * (0.40 + 0.52 * t0)
            y1 = H * (0.40 + 0.52 * t1)
            xi0 = W * (x_in + (0.47 - 0.40) * 0)  # inner edge x stays x_in
            xo0 = W * x_out
            top_in = H * (0.47 - 0.07 * (1 - t0)) if False else None
            metal = lerp((70, 54, 140), (196, 210, 240), t0 if lit else t0 * 0.55)
            if 0.4 < t0 < 0.6:
                metal = lerp(metal, (255, 205, 120), 0.30)
            d.polygon([(xo0, y0 - (H * 0.07 if i == 0 else 0)), (W * x_in, y0 + H * 0.0 + (H * 0.07 * (1 - t0) if i == 0 else 0)),
                       (W * x_in, y1), (xo0, y1)], fill=metal)
        # slanted top edge and gold frame
        d.line([W * x_out, H * 0.40, W * x_in, H * 0.47], fill=GOLD, width=4 * SS)
        d.line([W * x_in, H * 0.47, W * x_in, H * 0.92], fill=(255, 240, 190), width=4 * SS)
        d.line([W * x_out, H * 0.40, W * x_out, H * 0.92], fill=CYAN, width=3 * SS)
        # inset medallions with glyph stars down the slab
        for i in range(3):
            mx = W * (x_out + (x_in - x_out) * 0.52)
            my = H * (0.56 + i * 0.14)
            mr = W * 0.045
            d.ellipse([mx - mr, my - mr, mx + mr, my + mr],
                      outline=GOLD, width=3 * SS)
            d.ellipse([mx - mr * 0.7, my - mr * 0.7, mx + mr * 0.7, my + mr * 0.7],
                      outline=(150, 220, 255), width=2 * SS)
            sparkle(d, mx, my, mr * 0.55, GOLD)
    door(0.16, 0.38, lit=False)
    door(0.84, 0.62, lit=True)
    for sgn, x0 in ((-1, 0.38), (1, 0.62)):
        for i in range(3):
            yy = H * (0.55 + i * 0.13)
            d.line([W * x0, yy, W * (x0 - sgn * 0.20), yy - H * 0.02],
                   fill=GOLD, width=3 * SS)
        d.ellipse([W * (x0 - sgn * 0.03) - 7 * SS, H * 0.66,
                   W * (x0 - sgn * 0.03) + 7 * SS, H * 0.66 + 14 * SS], fill=GOLD)
    # light through the gate: warm gradient core, brightest at centre
    for i in range(8):
        t = i / 8
        inset = W * 0.12 * t
        d.rectangle([W * 0.38 + inset, H * 0.47, W * 0.62 - inset, H * 0.92],
                    fill=lerp((255, 214, 140), (255, 248, 220), t))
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
        feet = H * 0.94
        h = H * 0.40
        floor_shadow(d, W * 0.5, feet, h * 0.36)
        # seen from behind, walking into the light: the dark cape and
        # gold sigil silhouette against the bright gate, rim-lit hard
        glow_layer(img, lambda g: g.ellipse(
            [W * 0.5 - h * 0.46, feet - h * 1.06, W * 0.5 + h * 0.46, feet + h * 0.03],
            fill=(255, 220, 150, 110)), 24)
        d = ImageDraw.Draw(img, "RGBA")
        mage(d, W * 0.5, feet, h, pose="back", hood=True, rim=1.9)
    else:
        feet = H * 0.94
        h = H * 0.41 * v["mage_scale"]
        floor_shadow(d, W * 0.5, feet, h * 0.34)
        mage(d, W * 0.5, feet, h, pose="stand", hood=True)
    return img


def scene4(v):
    img = vgrad([(0.0, (16, 8, 44)), (0.42, (46, 20, 96)),
                 (0.55, (24, 40, 110)), (1.0, (8, 16, 52))]).convert("RGBA")
    img = nebula(img, 29, v["warm"])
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
    # star leviathan: a great whale arcing out of the sea, head left,
    # fluke right. Scaled up against the mage so it feels ancient, with
    # a glowing belly, scale arcs, dorsal fins and star spots.
    body = []
    span = (0.05, 0.86) if V4 else (0.42, 0.52)
    arc = 0.20 if V4 else 0.115
    for i in range(41):
        t = i / 40
        x = W * (span[0] + span[1] * t)
        y = H * 0.575 - math.sin(t * math.pi) * H * arc
        body.append((x, y))
    def body_r(t):
        return H * (0.066 if V4 else 0.034) * math.sin(math.pi * (0.10 + 0.78 * t)) ** 0.65 + H * 0.005
    glow_layer(img, lambda g: [g.ellipse(
        [x - body_r(i / 40) * 1.5, y - body_r(i / 40) * 1.5,
         x + body_r(i / 40) * 1.5, y + body_r(i / 40) * 1.5],
        fill=(110, 190, 255, 60)) for i, (x, y) in enumerate(body[::4])], 30)
    d = ImageDraw.Draw(img, "RGBA")
    for i, (x, y) in enumerate(body):
        r = body_r(i / 40)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(52, 104, 205))
    for i, (x, y) in enumerate(body):            # lit back ridge: a rim arc only
        r = body_r(i / 40)
        d.arc([x - r * 0.92, y - r * 1.02, x + r * 0.92, y + r * 0.55],
              185, 345, fill=(170, 215, 255), width=max(2, int(3 * SS)))
    for i, (x, y) in enumerate(body):            # glowing belly: lower strip only
        r = body_r(i / 40)
        d.ellipse([x - r * 0.62, y + r * 0.42, x + r * 0.62, y + r * 0.98],
                  fill=(168, 224, 252))
    for i, (x, y) in enumerate(body[2:-2:2]):    # scale arcs along the flank
        r = body_r((i * 2 + 2) / 40)
        d.arc([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55],
              300, 90, fill=(210, 235, 255, 190), width=2 * SS)
        d.arc([x - r * 0.35, y - r * 0.30, x + r * 0.35, y + r * 0.40],
              300, 90, fill=(120, 180, 250, 170), width=2 * SS)
    for i in (10, 16, 22, 28):                   # dorsal fins, swept back
        x, y = body[i]
        r = body_r(i / 40)
        d.polygon([(x - r * 0.55, y - r * 0.8), (x + r * 0.30, y - r * 1.45),
                   (x + r * 0.62, y - r * 0.75)], fill=(96, 152, 232))
        d.line([x - r * 0.55, y - r * 0.8, x + r * 0.30, y - r * 1.45],
               fill=(210, 240, 255), width=2 * SS)
    tx, ty = body[-1]
    d.polygon([(tx, ty), (tx + W * 0.11, ty - H * 0.075), (tx + W * 0.055, ty - H * 0.005),
               (tx + W * 0.11, ty + H * 0.045)], fill=(120, 170, 250))
    d.line([tx, ty, tx + W * 0.11, ty - H * 0.075], fill=(230, 250, 255), width=2 * SS)
    hx, hy = body[3]
    hr = body_r(3 / 40)
    if V4:
        # horn fin, whisker barbels and a big amber eye: a face with age
        d.polygon([(hx + W * 0.01, hy - hr * 0.7), (hx + W * 0.085, hy - H * 0.11),
                   (hx + W * 0.09, hy - hr * 0.4)], fill=(120, 170, 250))
        d.line([hx + W * 0.01, hy - hr * 0.7, hx + W * 0.085, hy - H * 0.11],
               fill=(230, 250, 255), width=2 * SS)
        for sgn in (-1, 1):
            pts = [(hx - W * 0.02 + k * W * 0.012,
                    hy + hr * (0.35 + sgn * 0.1) + math.sin(k * 0.9) * H * 0.008)
                   for k in range(6)]
            d.line(pts, fill=(200, 235, 255), width=2 * SS)
        d.ellipse([hx - 17 * SS, hy - 20 * SS, hx + 17 * SS, hy + 12 * SS],
                  fill=(255, 200, 90))
        d.ellipse([hx - 8 * SS, hy - 12 * SS, hx + 8 * SS, hy + 5 * SS],
                  fill=(16, 24, 60))
        d.ellipse([hx - 5 * SS, hy - 10 * SS, hx + 1 * SS, hy - 4 * SS],
                  fill=(255, 255, 255))
        d.arc([hx - 20 * SS, hy - 26 * SS, hx + 20 * SS, hy + 2 * SS],
              200, 335, fill=(30, 50, 110), width=3 * SS)
    d.arc([hx - W * 0.045, hy + H * 0.006, hx + W * 0.025, hy + H * 0.038],
          20, 150, fill=(16, 24, 60), width=3 * SS)
    fx2, fy2 = body[13]
    fr = body_r(13 / 40)
    d.polygon([(fx2, fy2 + fr * 0.5), (fx2 + W * 0.07, fy2 + H * 0.075),
               (fx2 + W * 0.02, fy2 + H * 0.06)], fill=(80, 130, 225))
    d.line([fx2, fy2 + fr * 0.5, fx2 + W * 0.07, fy2 + H * 0.075],
           fill=(210, 240, 255), width=2 * SS)
    for i, (x, y) in enumerate(body[::3]):       # star spots along the back
        sparkle(d, x, y - body_r(i * 3 / 40) * 0.55, 7 * SS, (255, 255, 255))
    for i, (x, y) in enumerate(body[4::6]):      # glowing belly lights
        r = body_r((i * 6 + 4) / 40)
        d.ellipse([x - 5 * SS, y + r * 0.55, x + 5 * SS, y + r * 0.55 + 10 * SS],
                  fill=(255, 240, 180, 230))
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
    mage(d, W * mx2, feet, h, pose="stand", hood=True, flip=-1 if V4 else 1, mood="awe")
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
    mage(d, W * 0.5, feet, h, pose="raise", hood=True, mood="triumph")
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
    mage(d, W * 0.56, feet, h, pose="float", hood=True, flip=-1, mood="serene")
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
    img = nebula(img, 37, v["warm"])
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
    mage(d, W * 0.5, feet, h, pose="stand", hood=False, mood="joy")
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
            raw = vignette(raw)
            raw = caption(raw, i)
        img = finish(raw, v["contrast"])
        path = os.path.join(outdir, "scene-%d.png" % i)
        img.save(path, optimize=True)
        print("wrote %s (%d bytes)" % (path, os.path.getsize(path)))


if __name__ == "__main__":
    main()
