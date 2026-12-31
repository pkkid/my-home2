"""Draws two pages of piano music in black on white paper. The notes are made up here by rule, so this is nobody's piece. No title, no words, no names.
uv run -q --with pillow --with numpy materials/paper-sheet-music/draw.py"""
import math, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = pathlib.Path(__file__).parent; MM = 12; W, H = int(230 * MM), int(300 * MM); SP = 1.62 * MM            # SP: space between two staff lines
FONT, DIGIT = "/usr/share/fonts/urw-base35/C059-BdIta.otf", "/usr/share/fonts/urw-base35/C059-Bold.otf"          # only for p, mf, f, and the time signature
INK = 22

def curve(p, n=14):
    out = []
    for k in range(len(p) - 1):
        a, b, c, d = p[max(k - 1, 0)], p[k], p[k + 1], p[min(k + 2, len(p) - 1)]
        for i in range(n):
            t = i / n; out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)))
    return out + [p[-1]]

TREBLE = [(.12, -.42, .05), (-.28, -.12, .09), (-.18, .42, .12), (.38, .62, .16), (.92, .18, .15), (.88, -.55, .10), (.3, -.98, .08), (-.48, -.86, .14), (-1.08, -.12, .20), (-.98, .82, .21), (-.35, 1.75, .19), (.3, 2.5, .17), (.62, 3.3, .13), (.52, 4.1, .08), (.22, 4.45, .05), (-.1, 3.95, .06), (-.1, 3.0, .08), (.12, 1.4, .07), (.36, -.4, .06), (.55, -1.7, .06), (.34, -2.45, .07), (-.12, -2.62, .10), (-.48, -2.3, .16)]
BASS = [(-.72, -.05, .22), (-.86, .35, .10), (-.42, .86, .10), (.22, .82, .19), (.62, .25, .25), (.5, -.6, .20), (.0, -1.5, .13), (-.95, -2.35, .05)]

class Page:
    def __init__(s): s.im = Image.new("L", (W, H), 236); s.d = ImageDraw.Draw(s.im)
    def glyph(s, pts, x, y, k=1.0):
        for a, b, r in curve(pts): q = r * SP * k; s.d.ellipse([x + a * SP * k - q, y - b * SP * k - q, x + a * SP * k + q, y - b * SP * k + q], fill=INK)
    def line(s, x0, y0, x1, y1, w): s.d.line([x0, y0, x1, y1], fill=INK, width=max(1, round(w * SP)))
    def head(s, x, y, open_=False):
        t = math.radians(-22 if not open_ else -30); a, b = .66 * SP, .46 * SP
        for r, c in ((1, INK), (.62, 236)) if open_ else ((1, INK),):
            s.d.polygon([(x + a * r * math.cos(u) * math.cos(t) - b * (r if r == 1 else .42) * math.sin(u) * math.sin(t), y + a * r * math.cos(u) * math.sin(t) + b * (r if r == 1 else .42) * math.sin(u) * math.cos(t)) for u in (i * math.pi / 14 for i in range(28))], fill=c)
    def sharp(s, x, y):
        for o in (-.22, .22): s.line(x + o * SP, y - (1.3 - o * .3) * SP, x + o * SP, y + (1.3 + o * .3) * SP, .11)
        for o in (-.45, .45): s.d.polygon([(x - .5 * SP, y + (o + .24) * SP), (x + .5 * SP, y + (o - .04) * SP), (x + .5 * SP, y + (o - .32) * SP), (x - .5 * SP, y + (o - .04) * SP)], fill=INK)
    def rest(s, x, y):                                             # quarter rest
        s.glyph([(-.3, 1.3, .06), (.12, .65, .16), (-.12, .15, .17), (.3, -.55, .07), (-.12, -.5, .13), (-.2, -.95, .10), (.1, -1.35, .04)], x, y)
    def slur(s, x0, y0, x1, y1, up):
        k = -1 if up else 1; n = 40; top, bot = [], []
        for i in range(n + 1): t = i / n; b = 4 * t * (1 - t); x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; top.append((x, y + k * b * 1.55 * SP)); bot.append((x, y + k * b * 1.33 * SP))
        s.d.polygon(top + bot[::-1], fill=INK); s.d.line(top, fill=INK, width=2)
    def text(s, x, y, t, size, font=FONT): s.d.text((x, y), t, fill=INK, font=ImageFont.truetype(font, int(size * SP)), anchor="mm")

def group(pg, notes, base, up=None):
    """notes: (x, [steps above the bottom line], beams or None, open). One beamed group, or single notes."""
    ys = lambda st: base - st * SP / 2
    allsteps = [k for n in notes for k in n[1]]; up = (sum(allsteps) / len(allsteps) < 4) if up is None else up; sgn = 1 if up else -1
    ends = []
    for x, st, b, o in notes:
        for k in st:
            pg.head(x, ys(k), o)
            for l in range(-2, k - 1, -2) if k < -1 else range(10, k + 1, 2) if k > 9 else (): pg.line(x - 1.05 * SP, ys(l), x + 1.05 * SP, ys(l), .13)
        ends.append((x + sgn * .60 * SP, ys(max(st) if up else min(st))))
    tip = lambda st: ys(max(st)) - 3.4 * SP if up else ys(min(st)) + 3.4 * SP
    beams = notes[0][2] or 0
    if len(notes) > 1 and beams:
        a, b = tip(notes[0][1]), tip(notes[-1][1]); slope = max(-1.0 * SP, min(1.0 * SP, (b - a) * .5)); x0, x1 = ends[0][0], ends[-1][0]
        f = lambda x: slope * (x - x0) / (x1 - x0); lift = (min if up else max)(tip(n[1]) - f(e[0]) for n, e in zip(notes, ends))
        for (ex, _), n in zip(ends, notes): pg.line(ex, ys(min(n[1]) if up else max(n[1])) - sgn * .12 * SP, ex, lift + f(ex), .12)
        for k in range(beams):
            o = sgn * k * .78 * SP; t = sgn * .5 * SP; pg.d.polygon([(x0 - .06 * SP, lift + o), (x1 + .06 * SP, lift + slope + o), (x1 + .06 * SP, lift + slope + o + t), (x0 - .06 * SP, lift + o + t)], fill=INK)
    else:
        for (ex, _), n in zip(ends, notes):
            y1 = tip(n[1]); pg.line(ex, ys(min(n[1]) if up else max(n[1])) - sgn * .12 * SP, ex, y1, .12)
            for k in range(n[2] or 0): pg.glyph([(0, -sgn * k * .8, .10), (.55, -sgn * (.9 + k * .8), .09), (.95, -sgn * (1.7 + k * .8), .05), (.7, -sgn * (2.5 + k * .8), .03)], ex, y1)

# Broken chords in the left hand under a line that walks by step: four bars to a system, chords given as steps of the scale.
CHORDS = [0, 5, 3, 4, 0, 2, 5, 4, 3, 1, 4, 0, 5, 3, 1, 4, 2, 5, 3, 4, 0, 3, 4, 0, 5, 1, 4, 4, 3, 2, 1, 0, 0, 5, 3, 4]

def page(number, seed):
    pg, rnd = Page(), random.Random(seed); bar = 0; walk = 4
    for sysn in range(5):
        top = 24 * MM + sysn * 54.5 * MM; low = top + 13.8 * SP; x0, x1 = 19 * MM + (9 * MM if sysn == 0 and number % 2 == 0 else 0), W - 13 * MM; bt, bb = top + 4 * SP, low + 4 * SP
        for y in (top, low):
            for k in range(5): pg.line(x0, y + k * SP, x1, y + k * SP, .13)
        pg.line(x0, top, x0, bb, .16)
        h = (bb - top) / 2; mid = top + h                                          # brace
        for s in (-1, 1):
            pts = [(-.35 * SP - .75 * SP * math.sin(math.pi * t) * (1 if t < .5 else 1) - .55 * SP * t ** 6, h * (1 - t)) for t in (i / 40 for i in range(41))]
            for (a, b), t in zip(pts, (i / 40 for i in range(41))): r = (.09 + .22 * math.sin(math.pi * t)) * SP; pg.d.ellipse([x0 + a - r, mid + s * b - r * 1.6, x0 + a + r, mid + s * b + r * 1.6], fill=INK)
        pg.glyph(TREBLE, x0 + 1.9 * SP, bt - SP); pg.glyph(BASS, x0 + 1.8 * SP, low + SP)
        for o in (.5, -.5): r = .2 * SP; cx, cy = x0 + 3.05 * SP, low + SP - o * SP; pg.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
        kx = x0 + 4.3 * SP
        for i, (a, b) in enumerate(((8, 6), (5, 3), (9, 7))): pg.sharp(kx + i * 1.05 * SP, bt - a * SP / 2); pg.sharp(kx + i * 1.05 * SP, bb - b * SP / 2)
        x = kx + 3.6 * SP
        if sysn == 0 and number % 2 == 0:
            for y in (top, low): pg.text(x + .5 * SP, y + 1.0 * SP, "3", 2.65, DIGIT); pg.text(x + .5 * SP, y + 3.0 * SP, "4", 2.65, DIGIT)
            x += 2.6 * SP
        bars = 4 if sysn % 2 == 0 else 3; wide = (x1 - x) / bars
        for m in range(bars):
            c = CHORDS[(bar + number * 7) % len(CHORDS)]; bx = x + m * wide; step = (wide - 2.4 * SP) / 6; at = lambda q: bx + 1.7 * SP + q * step * 1.0
            kind = rnd.choice(("eighths", "run", "sing", "sing", "chords")); peak = []
            root = c - 1 if c < 4 else c - 8                                        # left hand, steps from the bottom line of the bass staff
            pattern = (root, root + 4, root + 7, root + 9, root + 7, root + 4)
            if bar % 8 == 7: group(pg, [(at(0), [root, root + 4], 0, True)], bb); pg.rest(at(4.2), bb - 2 * SP)
            else: group(pg, [(at(q), [pattern[q]], 1, False) for q in range(6)], bb)
            tones = [c + o + k for o in (-7, 0, 7) for k in (0, 2, 4)]; near = lambda v: min(tones, key=lambda t: abs(t - v)) + 0
            clamp = lambda v: max(-2, min(11, v))
            if kind == "eighths":
                ns = []
                for q in range(6): walk = clamp(near(walk + rnd.choice((-2, -1, 1, 2, 3)))) if q % 2 == 0 else clamp(walk + rnd.choice((-1, 1))); ns.append((at(q), [walk], 1, False)); peak.append(walk)
                group(pg, ns, bt)
            elif kind == "run":
                walk = clamp(near(walk)); d = -1 if walk > 5 else 1
                for q in range(3): ns = []; [ns.append((at(q * 2 + j * .5), [clamp(walk + d * j)], 2, False)) for j in range(4)]; group(pg, ns, bt); peak += [n[1][0] for n in ns]; walk = clamp(near(walk + d * 3 + rnd.choice((-1, 0, 1))))
            elif kind == "sing":
                walk = clamp(near(walk + rnd.choice((-1, 1, 2)))); group(pg, [(at(0), [walk], 0, False)], bt); r = .17 * SP; cx, cy = at(0) + 1.25 * SP, bt - (walk | 1) * SP / 2; pg.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK); peak.append(walk)
                walk = clamp(walk + rnd.choice((-1, 1))); group(pg, [(at(3), [walk], 1, False)], bt); peak.append(walk); walk = clamp(near(walk + 1)); group(pg, [(at(4), [walk], 0, False)], bt); peak.append(walk)
            else:
                for q in (0, 2, 4): v = near(walk + rnd.choice((-1, 0, 1))); v = max(0, min(6, v)); group(pg, [(at(q), [v, v + 2, v + (4 if q else 7)], 0, False)], bt); peak.append(v + 7); walk = v + 2
            if m % 2 == 0 and max(peak) < 10: y = bt - (max(peak) + 1.6 + (6 if sum(peak) / len(peak) < 4 else 0)) * SP / 2; pg.slur(at(0), y, at({"run": 5.5, "eighths": 5}.get(kind, 4)), y, True)
            if m == 0 and sysn in (0, 2, 3): pg.text(at(.1), (bt + low) / 2 + .2 * SP, {0: "p", 2: "mf", 3: "p"}[sysn] if number % 2 == 0 else {0: "mf", 2: "f", 3: "p"}[sysn], 2.0)
            if m == 1 and sysn in (1, 3):                                            # hairpin
                y = (bt + low) / 2; pg.line(at(0), y, at(5.5), y - .7 * SP, .12); pg.line(at(0), y, at(5.5), y + .7 * SP, .12)
            bx2 = bx + wide; last = m == bars - 1; pg.line(bx2, top, bx2, bb, .14 if not (last and sysn == 4 and number % 2) else .5); bar += 1
            if last and sysn == 4 and number % 2: pg.line(bx2 - .75 * SP, top, bx2 - .75 * SP, bb, .14)
    return pg.im

two = Image.new("L", (2 * W, H)); two.paste(page(0, 5), (0, 0)); two.paste(page(1, 23), (W, 0))
a = np.asarray(two.resize((4096, 2048), Image.LANCZOS), float) / 255; n = np.random.default_rng(1).standard_normal((2048, 4096))
fiber = np.asarray(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255 - .5
rgb = np.stack([a * k + fiber * .03 for k in (1.0, .992, .962)], -1)
Image.fromarray((rgb.clip(0, 1) * 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS).save(HERE / "color.jpg", quality=93)
