"""Draws two small rugs and the sheer curtain cloth of the primary bedroom:
  rug-taupe-quatrefoil   taupe pile with an ivory lattice of curled lines and a four-petal flower in every cell. Whole rug, uv 0 to 1
  rug-black-border       black loop pile with ivory bands. Whole rug, uv 0 to 1
  fabric-sheer-leaf      white voile printed with gray outlined leaves, 0.5 x 1.0 m, repeats
Run: uv run -q --with numpy --with pillow --with scipy materials/rug-taupe-quatrefoil/make.py"""
import json, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = pathlib.Path(__file__).resolve().parent.parent
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def noise(shape, sigma, rng, wrap=False):
    n = gaussian_filter(rng.standard_normal(shape), sigma, mode="wrap" if wrap else "reflect"); return n / n.std()


def normal(h, mm, strength=1.0):
    """h in millimeters, mm per pixel."""
    gy, gx = np.gradient(h / mm); n = np.dstack([-gx * strength, gy * strength, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * .5 + .5


def save(mid, files, spec):
    d = OUT / mid; d.mkdir(exist_ok=True)
    for k, a in files.items(): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(d / f"{k}.jpg", quality=91, subsampling=0)
    json.dump({"id": mid, "source": "made for this project (materials/rug-taupe-quatrefoil/make.py)", "license": "Original work", **spec, "files": {k: f"{k}.jpg" for k in files}}, open(d / "material.json", "w"), indent=1)


def poly(d, pts, s, fill=255): d.polygon([(x * s, y * s) for x, y in pts], fill=fill)


def stroke(d, pts, w, s, fill=255):
    """A line with changing width. pts in meters, w in meters."""
    pts = np.array(pts); w = np.broadcast_to(w, len(pts))
    for (a, b, q) in zip(pts[:-1], pts[1:], w): d.line([tuple(a * s), tuple(b * s)], fill=fill, width=max(1, int(round(q * s))))
    for p, q in zip(pts, w): r = q * s / 2; d.ellipse([p[0] * s - r, p[1] * s - r, p[0] * s + r, p[1] * s + r], fill=fill)


def smooth_line(p, n=60):
    p = np.array(p, float); t = np.linspace(0, len(p) - 1, n); i = np.clip(t.astype(int), 0, len(p) - 2); u = (t - i)[:, None]; g = lambda k: p[np.clip(i + k, 0, len(p) - 1)]
    return .5 * (2 * g(0) + (g(1) - g(-1)) * u + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * u ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * u ** 3)


def quatrefoil(rng):
    W, H, P, s = 1.12, .68, .227, 2048 / 1.12; w, h = 2048, round(.68 * s); big = 2; im = Image.new("L", (w * big, h * big)); d = ImageDraw.Draw(im); S = s * big
    half = P / 2                                                           # one bracket line runs from knot to knot, bulging out and pinched in the middle
    brace = np.array([(0, 0), (.040, .030), (.080, .064), (.13, .084), (.21, .093), (.29, .096), (.36, .108), (.42, .140), (.465, .184), (.50, .220), (.535, .184), (.58, .140), (.64, .108), (.71, .096), (.79, .093), (.87, .084), (.92, .064), (.96, .030), (1, 0)]) * P
    line = smooth_line(brace, 130); ox, oy = W / 2 - 2.5 * P, H / 2 - 1.5 * P
    for i in range(-1, 8):
        for j in range(-1, 6):
            x, y = ox + i * P, oy + j * P
            for sgn in (-1, 1): stroke(d, [(x + a, y + sgn * b) for a, b in line], .0142, S); stroke(d, [(x + sgn * b, y + a) for a, b in line], .0142, S)
            r = .0100; d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=255)
            cx, cy = x + half, y + half
            for q in range(4):                                              # petals on the diagonals, with a slim gap in the middle, and short stamens between
                a = np.pi / 4 + q * np.pi / 2; u = np.array([np.cos(a), np.sin(a)]); v = np.array([-u[1], u[0]]); t = np.linspace(0, 1, 30); wd = .0190 * np.sin(np.pi * t ** .86) ** .80
                L_ = .0070 + .0800 * t; side = lambda sg: [np.array([cx, cy]) + u * l + v * (sg * k + .0045 * np.sin(np.pi * tt)) for l, k, tt in zip(L_, wd, t)]; poly(d, side(1) + side(-1)[::-1], S)
                b = q * np.pi / 2; u = np.array([np.cos(b), np.sin(b)]); c = np.array([cx, cy]); stroke(d, [c + u * 0, c + u * .0330], [.0085, .0060], S); e = c + u * .0345; r = .0040; d.ellipse([(e[0] - r) * S, (e[1] - r) * S, (e[0] + r) * S, (e[1] + r) * S], fill=255)
    m = np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255; mm = 1000 / s
    yy, xx = np.mgrid[0:h, 0:w].astype(float); jx, jy = noise((h, w), 2.2, rng) * .8, noise((h, w), 2.2, rng) * .8; m = map_coordinates(m, [yy + jy, xx + jx], order=1, mode="nearest"); m = np.clip((gaussian_filter(m, 1.6) - .5) * 1.35 + .5, 0, 1)
    tuft = noise((h, w), .9, rng) * .6 + noise((h, w), 2.0, rng) * .5; cloud = noise((h, w), 45, rng); shade = 1 + tuft * .055 + cloud * .022
    col = (hexc("#665c54")[None, None] * (1 - m[..., None]) + hexc("#c9c1b3")[None, None] * m[..., None]) * shade[..., None]
    hgt = tuft * .16 + gaussian_filter(m, 2.5) * .9 + noise((h, w), 30, rng) * .10
    save("rug-taupe-quatrefoil", {"color": col, "normal": normal(hgt, mm)}, {"about": "Whole small rug, uv 0 to 1: ivory curled lattice and flowers on taupe", "color": "#ffffff", "size_m": [W, H], "roughness": .95, "normal_strength": .55, "sheen": .16, "sheen_color": "#d8d0c4", "sheen_roughness": .6, "texels_per_m": round(s)})


def border(rng):
    W, H, s = .90, .50, 2048 / .90; w, h = 2048, round(.5 * s); mm = 1000 / s; yy, xx = np.mgrid[0:h, 0:w].astype(float)
    wob = noise((h, w), 6, rng) * .9; row = 5.2 / mm / 2; near = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / s * 1000 + wob * mm * .6
    along = np.where(np.minimum(xx, w - 1 - xx) < np.minimum(yy, h - 1 - yy), yy, xx)
    near = near + .9 * np.sign(np.sin(along * mm * 2 * np.pi / 5.0)) * .55       # loops along the edges of the bands
    step = lambda a: np.clip((near - a) / .7 + .5, 0, 1); bandy = lambda a, b: step(a) * (1 - step(b)); m = bandy(46, 58) + bandy(70, 120) + bandy(132, 144); wide = bandy(70, 120)
    # loops: little ovals in rows, turned like a cord
    pitch, lane = 4.2 / mm, 3.1 / mm; r = np.floor(yy / lane); q = (xx / pitch + .5 * (r % 2)); f = ((q % 1) - .5) * 2; g = ((yy / lane) % 1 - .5) * 2; loop = np.clip(1 - (f + .35 * g) ** 2 * .9 - g ** 2 * .85, 0, 1) ** .6
    cell = (r * 971 + np.floor(q) * 379).astype(np.int64); per = rng.random(4096)[cell % 4096]; zig = ((xx + yy) / (15 / mm)).astype(int) % 2 == (yy / (15 / mm)).astype(int) % 2
    speck = gaussian_filter(wide * (per > np.where(zig, .945, .985)) * loop ** .5, .8); m = m * (1 - .80 * speck); tone = .88 + .17 * loop + (per - .5) * .07 + noise((h, w), 1, rng) * .02 + noise((h, w), 50, rng) * .02
    col = (hexc("#17171a")[None, None] * (1 - m[..., None]) + hexc("#b7ae9c")[None, None] * m[..., None]) * tone[..., None]
    save("rug-black-border", {"color": col, "normal": normal(loop * .75 + m * .15, mm)}, {"about": "Whole small rug, uv 0 to 1: black loops with ivory bands", "color": "#ffffff", "size_m": [W, H], "roughness": .94, "normal_strength": .6, "sheen": .1, "sheen_color": "#b9b4ab", "sheen_roughness": .6, "texels_per_m": round(s)})


def leaf(d, at, ang, size, s, rng, mirror=1):
    """An outlined leaf with ribs and a long curling stem, drawn on every wrapped copy."""
    t = np.linspace(0, 1, 34); L = size; wd = size * .27 * np.sin(np.pi * t ** .78) ** .9; bend = size * .10 * mirror * np.sin(np.pi * t); mid = np.stack([t * L, bend], 1); up, dn = mid + np.stack([0 * t, wd], 1), mid - np.stack([0 * t, wd * .92], 1)
    parts = [(up, .0019), (dn, .0019), (mid, .0014)]
    for k in np.linspace(.16, .84, 7):
        i = int(k * 33); j = min(33, i + 5)
        for e in (up, dn): parts.append((smooth_line([mid[i], (mid[i] + e[j]) / 2 + (0, .05 * (e[j][1] - mid[i][1])), mid[j] + (e[j] - mid[j]) * .92], 8), .0010))
    stem = smooth_line([(0, 0), (-.20 * L, -.05 * L * mirror), (-.48 * L, -.02 * L * mirror), (-.80 * L, .13 * L * mirror), (-1.02 * L, .10 * L * mirror)], 40); parts.append((stem, np.linspace(.0017, .0010, 40)))
    c, q = np.cos(ang), np.sin(ang); R = np.array([[c, -q], [q, c]])
    for dx in (-.5, 0, .5):
        for dy in (-1, 0, 1):
            o = np.array(at) + (dx, dy)
            if -.2 < o[0] < .7 and -.2 < o[1] < 1.2:
                yield_fill = [(p @ R.T + o) for p in (np.concatenate([up, dn[::-1]]),)][0]; poly(d[1], yield_fill, s)
                for p, w in parts: stroke(d[0], p @ R.T + o, w, s)


def sheer(rng):
    s, big = 2048, 2; w, h = 1024, 2048; line, fill = Image.new("L", (w * big, h * big)), Image.new("L", (w * big, h * big)); d = (ImageDraw.Draw(line), ImageDraw.Draw(fill))
    spots = [(.09, .07, 70), (.33, .16, 205), (.20, .31, -40), (.43, .40, 115), (.07, .50, 160), (.29, .60, 20), (.44, .73, -75), (.13, .78, 60), (.30, .91, 190)]
    for i, (x, y, a) in enumerate(spots): leaf(d, (x, y), np.radians(a), .066 + .016 * rng.random(), s * big, rng, 1 if i % 2 else -1)
    L_, F = [np.asarray(q.resize((w, h), Image.LANCZOS), float) / 255 for q in (line, fill)]; wash = np.clip(noise((h, w), 14, rng, True) * .3 + .5, 0, 1)
    ink = np.clip(L_ * .66 + F * (1 - L_) * .24 * wash, 0, 1); yy, xx = np.mgrid[0:h, 0:w].astype(float)
    weave = np.cos(2 * np.pi * xx / 4) * .5 + np.cos(2 * np.pi * yy / 4) * .5; slub = gaussian_filter(rng.standard_normal((h, w)), (.6, 30), mode="wrap") * 2.2 + gaussian_filter(rng.standard_normal((h, w)), (30, .6), mode="wrap") * 2.2
    base = hexc("#e6e6e5")[None, None] * (1 + .010 * weave + .009 * slub)[..., None]; col = base * (1 - ink[..., None]) + hexc("#5c5e62")[None, None] * ink[..., None]
    save("fabric-sheer-leaf", {"color": col}, {"about": "Thin white voile printed with gray outlined leaves", "color": "#ffffff", "size_m": [.5, 1.0], "roughness": .88, "translucency": .68, "texels_per_m": 2048})


quatrefoil(np.random.default_rng(3)); border(np.random.default_rng(5)); sheer(np.random.default_rng(8))
