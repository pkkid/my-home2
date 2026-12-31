#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""The surfaces of the basement: kraft paper of wall insulation, poured concrete with the marks of its forms, a troweled floor, old joists, stair carpet, and a paisley rug.
    materials/insulation-kraft/make.py [material ...]"""
import json, math, pathlib, sys
import cv2, numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

HOME = pathlib.Path(__file__).resolve().parents[1]
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
unit = lambda a: (a - a.mean()) / max(a.std(), 1e-6)


def clouds(rng, shape, size, wrap=True): return unit(gaussian_filter(rng.standard_normal(shape).astype(np.float32), size, mode="wrap" if wrap else "nearest"))


def save(id, color, height, rough, size, note, depth, **more):
    """color 0 to 1, height in meters, size in meters (u, v)."""
    if height.shape[0] == 2048: color, height, rough = (a if a is None else cv2.resize(a.astype(np.float32), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) for a in (color, height, rough))
    d = HOME / id; d.mkdir(exist_ok=True); h, w = height.shape; files = {}
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * size[0] / w) * depth; gy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / (2 * size[1] / h) * depth
    n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); maps = dict(color=color, normal=n * 0.5 + 0.5)
    if rough is not None: maps["roughness"] = np.repeat(rough[..., None], 3, 2)
    for k, m in maps.items(): cv2.imwrite(str(d / f"{k}.jpg"), (np.clip(m, 0, 1) * 255).round().astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92]); files[k] = f"{k}.jpg"
    (d / "material.json").write_text(json.dumps(dict(id=id, note=f"{note} Made by materials/insulation-kraft/make.py", source="made for this project", license="Original work", size_m=list(size), texels_per_m=round(w / size[0]), **more, files=files), indent=2) + "\n")


def kraft():
    rng = np.random.default_rng(3); n = 1024; y, x = np.mgrid[0:n, 0:n].astype(np.float32); warp = [clouds(rng, (n, n), s) * a for s, a in ((60, 26), (60, 26))]
    ridges = sum(a * (1 - np.abs(np.clip(map_coordinates(clouds(rng, (n, n), s), [y + warp[0], x + warp[1]], order=1, mode="wrap"), -1.2, 1.2)) / 1.2) ** 3 for s, a in ((34, 0.0021), (15, 0.0009), (7, 0.0004)))
    fiber = clouds(rng, (n, n), (0.6, 5)) * 0.5 + clouds(rng, (n, n), 1.0) * 0.5; tone = 1 + 0.05 * clouds(rng, (n, n), 90) + 0.03 * fiber + 0.05 * unit(ridges)
    c = rgb("#9a7249") * tone[..., None]; tar = np.clip(clouds(rng, (n, n), 45) - 0.6, 0, 1)[..., None]; c = c * (1 - 0.07 * tar)
    save("insulation-kraft", c, ridges + fiber * 0.00004, 0.72 - 0.06 * unit(ridges) * 0.5, (0.8, 0.8), "Brown kraft paper facing of glass wool insulation, crumpled, no print.", 1.0)


def concrete():
    rng = np.random.default_rng(8); n = 2048; pits = np.zeros((n, n), np.float32)
    for r, count in ((2, 1500), (3, 700), (5, 140), (8, 26)):
        for px, py in rng.integers(0, n, (count, 2)): cv2.circle(pits, (int(px), int(py)), r, 1.0, -1, cv2.LINE_AA)
    pits = gaussian_filter(pits, 1.0, mode="wrap"); y, x = np.mgrid[0:n, 0:n].astype(np.float32); cloud = clouds(rng, (n, n), 160) * 0.5 + clouds(rng, (n, n), 50) * 0.35 + clouds(rng, (n, n), 12) * 0.2
    streak = clouds(rng, (n, n), (140, 7)) * 0.4; sand = clouds(rng, (n, n), 1.1)
    seam = np.exp(-((x - n / 2) / 3.0) ** 2)                                    # one joint of the forms per repeat
    c = rgb("#9d9a92") * (1 + 0.075 * cloud + 0.035 * streak + 0.03 * sand - 0.24 * pits - 0.10 * seam)[..., None]; c *= 1 + np.clip(cloud, -1, 2)[..., None] * np.array([0.010, 0.0, -0.016])
    save("concrete-foundation", c, -0.0016 * pits + 0.00010 * sand + 0.0005 * clouds(rng, (n, n), 24) + 0.0016 * seam, 0.88 - 0.03 * cloud, (2.0, 2.0), "Poured foundation wall, air holes, faint joints of the forms, clean.", 0.8)


def floor():
    rng = np.random.default_rng(12); n = 2048; cloud = clouds(rng, (n, n), 190) * 0.55 + clouds(rng, (n, n), 60) * 0.4 + clouds(rng, (n, n), 16) * 0.22; sand = clouds(rng, (n, n), 1.0); trowel = np.zeros((n, n), np.float32)
    for _ in range(260):
        cx, cy = rng.integers(0, n, 2); r = rng.integers(200, 700); a = rng.integers(0, 360); layer = np.zeros((n, n), np.float32); cv2.ellipse(layer, (int(cx), int(cy)), (int(r), int(r)), 0, float(a), float(a + rng.integers(20, 60)), float(rng.uniform(0.2, 1)), 2, cv2.LINE_AA); trowel += layer
    trowel = gaussian_filter(trowel, 1.4); c = rgb("#8f8b83") * (1 + 0.09 * cloud + 0.022 * sand - 0.025 * trowel)[..., None]; c *= 1 + np.clip(cloud, -1, 2)[..., None] * np.array([0.012, 0.002, -0.014])
    save("concrete-floor-basement", c, 0.00004 * sand + 0.00022 * cloud - 0.00008 * trowel, 0.62 - 0.07 * cloud + 0.02 * sand, (2.4, 2.4), "Troweled basement floor, bare and clean, soft clouds.", 0.8)


def joist():
    """Seven board faces along v, grain along u."""
    rng = np.random.default_rng(21); h, w = 1024, 2048; C = np.zeros((h, w, 3), np.float32); H = np.zeros((h, w), np.float32); rows = np.linspace(0, h, 8).astype(int)
    for a, b in zip(rows, rows[1:]):
        m = b - a; y, x = np.mgrid[0:m, 0:w].astype(np.float32); bend = np.zeros((m, w), np.float32); knots = np.zeros((m, w), np.float32)
        for _ in range(rng.integers(3, 7)):
            kx, ky, r = rng.integers(0, w), rng.integers(10, m - 10), rng.uniform(5, 13); dx = (x - kx + w / 2) % w - w / 2; d = np.hypot(dx / 2.4, y - ky); bend += np.sign(y - ky) * r * 1.5 * np.exp(-(d / (r * 2.6)) ** 2); knots = np.maximum(knots, np.exp(-(np.hypot(dx / 1.3, y - ky) / r) ** 4))
        wave = np.stack([np.sin(2 * math.pi * (x * k / w) + p) * q for k, p, q in ((1, rng.uniform(0, 6), 5), (2, rng.uniform(0, 6), 3), (5, rng.uniform(0, 6), 1.2))]).sum(0); v = (y - bend + wave) / m; mid = rng.uniform(-0.6, 1.6); rings = 0.5 + 0.5 * np.sin(2 * math.pi * rng.uniform(5, 9) * np.sqrt((v - mid) ** 2 + 0.02) * (1 + 0.1 * np.sin(v * 9)))
        fine = unit(gaussian_filter(rng.standard_normal((m, w)).astype(np.float32), (0.6, 26), mode=("nearest", "wrap"))); saw = np.sin(2 * math.pi * x / w * 170 + y * 0.05) * 0.5; tone = rng.uniform(0.88, 1.12)
        C[a:b] = (rgb("#a97642") * (1 - rings[..., None]) + rgb("#8c5d33") * rings[..., None]) * (tone * (1 + 0.05 * fine + 0.012 * saw))[..., None] * (1 - 0.55 * knots[..., None]); H[a:b] = 0.00007 * fine - 0.00008 * rings + 0.00006 * saw
    save("lumber-fir-old", C, H, None, (2.048, 1.024), "Framing lumber that has darkened to orange brown over the years, seven board faces along v, grain along u.", 0.9, roughness=0.78)


def carpet():
    rng = np.random.default_rng(31); n = 1024; tuft = clouds(rng, (n, n), 2.2) * 0.7 + clouds(rng, (n, n), 4.5) * 0.5; cloud = clouds(rng, (n, n), 70); fleck = clouds(rng, (n, n), 1.0)
    c = rgb("#8d8178") * (1 + 0.13 * tuft + 0.05 * cloud + 0.07 * fleck)[..., None]
    save("carpet-taupe-stairs", c, 0.0011 * tuft + 0.0002 * fleck, None, (0.6, 0.6), "Dense cut pile carpet of the basement stairs, warm gray.", 0.8, roughness=0.97, sheen=0.25, sheen_color="#b9ada2", sheen_roughness=0.6)


def rug():
    """An original paisley: large curled drops with leafy rims and small flowers, on black, inside a tan border."""
    rng = np.random.default_rng(5); W, D, px = 2.3, 1.6, 800; w, h = int(W * px), int(D * px); K = {k: rgb(v) for k, v in dict(black="#1b1a1c", tan="#a3875c", brown="#74512f", sand="#c9b78d", green="#77806a", red="#5b2a27", cream="#d8cca6").items()}
    im = np.zeros((h, w, 3), np.float32) + K["black"]; S = 8
    def fill(pts, col): cv2.fillPoly(im, [np.round(np.array(pts) * px * S).astype(np.int32)], K[col].tolist(), cv2.LINE_AA, 3)
    def line(pts, col, t): cv2.polylines(im, [np.round(np.array(pts) * px * S).astype(np.int32)], False, K[col].tolist(), max(1, round(t * px)), cv2.LINE_AA, 3)
    def drop(scale, grow=0.0):
        """The outline of a paisley: a fat round foot that bends over into a curled tip."""
        T = np.linspace(0, 1, 60); a = 0.4 + 3.6 * T ** 1.5; mid = np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) / 60, 0); d = np.gradient(mid, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nrm = np.stack([-d[:, 1], d[:, 0]], 1); wide = 0.215 * np.sqrt(np.clip(1 - ((T - 0.26) / 0.262).clip(-1, 0) ** 2, 0, 1)) * (1 - ((T - 0.26) / 0.74).clip(0, 1) ** 1.25) + 0.012 + grow
        return np.concatenate([mid + nrm * wide[:, None], (mid - nrm * wide[:, None])[::-1]]) * scale, mid * scale, nrm, wide * scale
    def flower(c, r, col, heart, n=8):
        for k in range(n): a = 2 * math.pi * k / n; q = np.linspace(0, 2 * math.pi, 14); e = np.stack([r * 0.62 + r * 0.42 * np.cos(q), r * 0.17 * np.sin(q)], 1) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); fill(e + c, col)
        q = np.linspace(0, 2 * math.pi, 16); fill(np.stack([np.cos(q), np.sin(q)], 1) * r * 0.27 + c, heart)
    def leaf(c, a, L, col, rib): q = np.linspace(0, 1, 16); half = 0.24 * L * np.sin(math.pi * q ** 0.8); half = half * (1 + 0.16 * np.sin(q * 40)); M = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); fill(np.concatenate([np.stack([q * L, half], 1), np.stack([q * L, -half], 1)[::-1]]) @ M + c, col); line(np.stack([q * L * 0.94, 0 * q], 1) @ M + c, rib, 0.0022)
    def paisley(c, a, s, flip):
        M = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); put = lambda p: (p * [1, -1 if flip else 1]) @ M + c; o, mid, nrm, wide = drop(s, 0.028)
        for k in range(2, 50, 4):                                           # leafy rim along the back
            p = put(mid[k] - nrm[k] * wide[k] * 0.9); q = put(mid[k] - nrm[k] * (wide[k] + 0.09 * s)); v = q - p; leaf(p, math.atan2(v[1], v[0]) + 0.5 * (-1 if flip else 1), 0.13 * s, "green" if k % 8 == 2 else "tan", "sand")
        fill(put(o), "sand"); fill(put(drop(s)[0]), "brown"); q, m2, n2, w2 = drop(s, -0.055); fill(put(q[(np.arange(len(q)) < 38) | (np.arange(len(q)) >= len(q) - 38)]), "tan")
        for k in range(4, 52, 6): flower(put(mid[k] + nrm[k] * wide[k] * 0.70), 0.026 * s, ("red", "cream", "green")[k // 6 % 3], "sand", 5)
        for k in range(8, 54, 6): flower(put(mid[k] - nrm[k] * wide[k] * 0.66), 0.024 * s, ("cream", "green", "red")[k // 6 % 3], "tan", 5)
        i = drop(s, -0.105)[0]; keep = (np.arange(len(i)) > 3) & (np.arange(len(i)) < 26) | (np.arange(len(i)) >= len(i) - 26) & (np.arange(len(i)) < len(i) - 3); fill(put(i[keep]), "sand"); i = drop(s, -0.125)[0]; fill(put(i[keep]), "green"); flower(put(mid[15]), 0.050 * s, "cream", "red", 6)
    b = 0.17; cells = [(x, y) for y in np.linspace(b + 0.23, D - b - 0.23, 3) for x in np.linspace(b + 0.27, W - b - 0.27, 4)]
    for k, (x, y) in enumerate(cells):
        a = rng.uniform(-0.5, 0.5) + (math.pi if (k // 5 + k) % 2 else 0) + 0.9; M = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); flip = k % 3 == 1; s = rng.uniform(0.56, 0.62); at = np.array([x, y]) - (drop(s)[1].mean(0) * [1, -1 if flip else 1]) @ M; paisley(at, a, s, flip)
    for x in np.linspace(b + 0.05, W - b - 0.05, 14):
        for y in np.linspace(b + 0.05, D - b - 0.05, 10):
            p = np.array([x, y]) + rng.uniform(-0.03, 0.03, 2); i, j = (p * px).astype(int); q = im[max(0, j - 26):j + 26, max(0, i - 26):i + 26]
            if np.abs(q - K["black"]).max() < 0.02: flower(p, 0.034, "cream", "tan", 8)
    for _ in range(1500):                                                      # small leaves fill what is still empty
        p = np.array([rng.uniform(b + 0.05, W - b - 0.05), rng.uniform(b + 0.05, D - b - 0.05)]); i, j = (p * px).astype(int); q = im[max(0, j - 30):j + 30, max(0, i - 30):i + 30]
        if np.abs(q - K["black"]).max() < 0.02: a = rng.uniform(0, 6.3); [leaf(p - 0.012 * np.array([math.cos(a), math.sin(a)]), a + t, 0.05, c, "sand") for t, c in ((-0.8, "brown"), (0.8, "green"), (0, "tan"))]
    inner = im.copy(); im[:] = K["black"]; e = 0.022; cv2.rectangle(im, (int(e * px), int(e * px)), (w - int(e * px), h - int(e * px)), K["tan"].tolist(), -1)
    for side, L, base in ((0, W, b / 2 + e / 2), (0, W, D - b / 2 - e / 2), (1, D, b / 2 + e / 2), (1, D, W - b / 2 - e / 2)):
        n = round((L - b) / 0.155)
        for k in range(n + 1):
            t = b / 2 + (L - b) * k / n; p = np.array([t, base] if side == 0 else [base, t])
            if k % 2: flower(p, 0.046, "red", "cream", 8); flower(p, 0.026, "sand", "brown", 6)
            else: [leaf(p, a, 0.052, "green" if j % 2 else "brown", "sand") for j, a in enumerate(np.arange(6) * math.pi / 3)]
    for g, col in ((e + 0.006, "brown"), (b - 0.010, "red"), (b - 0.020, "sand")): line([(g, g), (W - g, g), (W - g, D - g), (g, D - g), (g, g)], col, 0.006)
    i = int(b * px); im[i:h - i, i:w - i] = inner[i:h - i, i:w - i]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); jit = [clouds(rng, (h, w), 1.6) * 1.5 for _ in (0, 1)]; im = np.dstack([map_coordinates(im[..., k], [y + jit[0], x + jit[1]], order=1, mode="nearest") for k in range(3)])
    tuft = clouds(rng, (h, w), 1.3); lum = im.mean(2); im = im * (1 + 0.11 * tuft + 0.04 * clouds(rng, (h, w), 60))[..., None]; save("rug-paisley-black", im, 0.00045 * tuft + 0.0008 * gaussian_filter(lum, 2.5), None, (W, D), "Black wool rug with an original paisley pattern in tan, green, and dark red.", 0.8, roughness=0.95, sheen=0.2, sheen_color="#b7a88c", sheen_roughness=0.6)


ALL = {"insulation-kraft": kraft, "concrete-foundation": concrete, "concrete-floor-basement": floor, "lumber-fir-old": joist, "carpet-taupe-stairs": carpet, "rug-paisley-black": rug}
for k in sys.argv[1:] or ALL: ALL[k](); print(k)
