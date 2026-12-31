"""Draws the materials of the basement rooms and the garage: OSB, taped drywall, garage floor, ceiling tiles, bath tile, bedding, cushion cloth, and the made-up prints.

    uv run --with numpy --with opencv-python-headless materials/osb-board/make.py [id ...]
"""
import json, math, pathlib, shutil, sys
import cv2, numpy as np
R = pathlib.Path(__file__).resolve().parents[1]; WANT = sys.argv[1:]
MINE = dict(source="drawn by materials/osb-board/make.py", license="made for this project")
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def cloud(n, m, cells, rnd, octaves=4):
    """Tileable smooth noise between about -1 and 1."""
    out = np.zeros((n, m), np.float32); a = 1.0
    for _ in range(octaves):
        cy, cx = max(1, round(cells * n / m)), max(1, cells); g = rnd.normal(0, 1, (min(cy, n), min(cx, m))).astype(np.float32); g = np.pad(g, 2, mode="wrap"); fy, fx = n / (g.shape[0] - 4), m / (g.shape[1] - 4)
        big = cv2.resize(g, (round(g.shape[1] * fx), round(g.shape[0] * fy)), interpolation=cv2.INTER_CUBIC); oy, ox = round(2 * fy), round(2 * fx); out += a * big[oy:oy + n, ox:ox + m]; a *= 0.5; cells *= 2
    return out / out.std() * 0.5


def normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength; n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return (n * 127.5 + 127.5)


def save(mid, size, color=None, height=None, rough=None, strength=2.0, **more):
    d = R / mid; d.mkdir(exist_ok=True); files = {}
    def put(k, a): cv2.imwrite(str(d / f"{k}.jpg"), np.clip(a if a.ndim == 2 else a[..., ::-1], 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92]); files[k] = f"{k}.jpg"
    if color is not None: put("color", color)
    if height is not None: put("normal", normal(height, strength))
    if rough is not None: put("roughness", np.clip(rough, 0, 1) * 255)
    spec = {"id": mid, "color": "#ffffff", "roughness": 0.8, "metallic": 0, "size_m": size, "files": files, **MINE, **more}; (d / "material.json").write_text(json.dumps(spec, indent=2) + "\n"); print(mid)


def wrapped(draw, n, m, x, y, r):
    for oy in (-m * 0, ):
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                if -r < x + sx * m < m + r and -r < y + sy * n < n + r: draw(x + sx * m, y + sy * n)


def osb_board():
    rnd = np.random.default_rng(3); n = 1536; c = np.zeros((n, n, 3), np.float32) + rgb("#a8683a"); h = np.zeros((n, n), np.float32); tones = [rgb(t) for t in ("#c08350", "#b57643", "#a5673a", "#cc9560", "#96592f", "#bb7a48", "#d3a171", "#8a5230")]
    for k in range(7000):
        L, W = rnd.uniform(40, 130), rnd.uniform(9, 46); a = rnd.normal(0, 0.55) if rnd.random() < 0.75 else rnd.uniform(0, math.pi); x, y = rnd.uniform(0, n, 2); t = (tones[rnd.integers(len(tones))] * .5 + rgb("#b07444") * .5) * rnd.uniform(0.94, 1.05); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]]); s = [rnd.uniform(-9, 9) for _ in range(4)]
        P = np.array([-u * (L / 2 + s[0]) - v * W / 2, u * (L / 2 + s[1]) - v * W / 2, u * (L / 2 + s[2]) + v * W / 2, -u * (L / 2 + s[3]) + v * W / 2]); z = float(rnd.uniform(0.2, 1))
        def one(px, py):
            q = np.round(P + (px, py)).astype(np.int32); cv2.fillPoly(c, [q], t.tolist(), cv2.LINE_AA); cv2.polylines(c, [q], True, (t * 0.86).tolist(), 1, cv2.LINE_AA); cv2.fillPoly(h, [q], z, cv2.LINE_AA)
            for g in range(int(W // 7)): o = v * (-W / 2 + 4 + g * 7); e0, e1 = np.round(-u * L * 0.42 + o + (px, py)).astype(int), np.round(u * L * 0.42 + o + (px, py)).astype(int); cv2.line(c, tuple(map(int, e0)), tuple(map(int, e1)), (t * 0.92).tolist(), 1, cv2.LINE_AA)
        wrapped(one, n, n, x, y, 130)
    save("osb-board", [1.2, 1.2], c, h, 0.62 + 0.25 * h, 1.6)


def drywall_taped():
    rnd = np.random.default_rng(8); n = 2048; S = 2.44; px = n / S; y, x = np.mgrid[0:n, 0:n] / px; wob = cloud(n, n, 5, rnd) * 0.012; m = np.zeros((n, n), np.float32)
    for x0 in (0.61, 1.83): d = np.abs(x - x0 + wob); m = np.maximum(m, np.clip((0.082 + 0.02 * np.roll(wob, 300, 0) / 0.012 * 0.5 - d) / 0.012, 0, 1))
    yy = np.minimum(y, S - y); m = np.maximum(m, np.clip((0.070 - yy + wob) / 0.012, 0, 1))
    for xs in (0.02, 1.22, 0.42, 0.82, 1.42, 1.62, 2.03, 2.23):
        for ys in np.arange(0.22, 2.4, 0.405):
            a, b = xs + rnd.uniform(-.02, .02), ys + rnd.uniform(-.05, .05); w, l, t = rnd.uniform(.020, .036), rnd.uniform(.05, .095), rnd.normal(0, .5); u = (x - a) * math.cos(t) + (y - b) * math.sin(t); v = -(x - a) * math.sin(t) + (y - b) * math.cos(t); m = np.maximum(m, np.clip((1 - np.sqrt((u / w) ** 2 + (v / l) ** 2 + 1e-9) + wob * 9) / 0.25, 0, 1) * rnd.uniform(.7, 1))
    streak = cv2.GaussianBlur(rnd.normal(0, 1, (n, n)).astype(np.float32), (0, 0), 2, sigmaY=26); streak /= streak.std(); m = np.clip(m * (0.88 + 0.07 * streak), 0, 1)
    fine = cloud(n, n, 200, rnd, 2); paper = rgb("#cdbfab") * (1 + 0.018 * cloud(n, n, 6, rnd) + 0.010 * fine)[..., None]; mud = rgb("#e9e4da") * (1 + 0.012 * streak)[..., None]; c = paper * (1 - m[..., None]) + mud * m[..., None]
    save("drywall-taped", [S, S], c, cv2.GaussianBlur(m, (0, 0), 6) * 3 + fine * 0.05, 0.85 - 0.12 * m, 1.0)


def floor_garage_tan():
    rnd = np.random.default_rng(5); n = 1536; c = np.zeros((n, n, 3), np.float32) + rgb("#a89f92"); c *= (1 + 0.030 * cloud(n, n, 4, rnd))[..., None]; h = np.zeros((n, n), np.float32); tones = [rgb(t) for t in ("#7d766d", "#c9c1b3", "#8f7c67", "#5e5a55", "#d9d3c7", "#9a8d7c")]
    for k in range(52000):
        x, y = rnd.uniform(0, n, 2); r = rnd.uniform(1.2, 4.2); t = tones[rnd.integers(len(tones))]; P = np.array([[math.cos(a) * r * rnd.uniform(.6, 1.2), math.sin(a) * r * rnd.uniform(.6, 1.2)] for a in np.linspace(0, 6.28, 6)[:-1]])
        def one(px, py): q = np.round((P + (px, py)) * 8).astype(np.int32); cv2.fillPoly(c, [q], t.tolist(), cv2.LINE_AA, 3); cv2.fillPoly(h, [q], 1.0, cv2.LINE_AA, 3)
        wrapped(one, n, n, x, y, 6)
    save("floor-garage-tan", [2.0, 2.0], c, h, 0.50 + 0.12 * h + 0.05 * cloud(n, n, 8, rnd), 0.5, untile=1.3)


def ceiling_tile_fissured():
    rnd = np.random.default_rng(6); n = 1024; h = 0.10 * cloud(n, n, 150, rnd, 2); pit = np.zeros((n, n), np.float32)
    for k in range(1150):
        x, y = rnd.uniform(0, n, 2); a = rnd.normal(0.35, 0.35); L = abs(rnd.normal(0, 13)) + 3; w = int(rnd.integers(1, 5)); pts = [np.array([0, 0.])]
        for _ in range(4): pts.append(pts[-1] + np.array([math.cos(a), math.sin(a)]) * L / 4 + rnd.normal(0, 1.8, 2))
        def one(px, py): cv2.polylines(pit, [np.round(np.array(pts) + (px, py)).astype(np.int32)], False, 1.0, w, cv2.LINE_AA)
        wrapped(one, n, n, x, y, 60)
    for k in range(5200): x, y = rnd.integers(0, n, 2); cv2.circle(pit, (int(x), int(y)), int(rnd.integers(1, 3)), 0.8, -1, cv2.LINE_AA)
    c = rgb("#ebe9e4") * (1 - 0.13 * pit + 0.02 * h)[..., None]; save("ceiling-tile-fissured", [0.6096, 0.6096], c, h - pit * 1.4, None, 1.6, roughness=0.95)


def tile_floor_tan():
    rnd = np.random.default_rng(12); n = 1536; k = 4; s = n // k; c = np.zeros((n, n, 3), np.float32); h = np.zeros((n, n), np.float32); base = cloud(n, n, 9, rnd, 5); fine = cloud(n, n, 60, rnd, 3); g = 4
    for i in range(k):
        for j in range(k):
            q = np.roll(base, (int(rnd.integers(n)), int(rnd.integers(n))), (0, 1))[:s, :s]; t = rgb("#c4a988") * rnd.uniform(.95, 1.04) * (1 + 0.055 * q + 0.022 * fine[i * s:(i + 1) * s, j * s:(j + 1) * s])[..., None]; t += q[..., None] * np.array([3, -1, -6.]); c[i * s:(i + 1) * s, j * s:(j + 1) * s] = t; h[i * s:(i + 1) * s, j * s:(j + 1) * s] = 1 + 0.05 * q
    y, x = np.mgrid[0:n, 0:n]; d = np.minimum(np.minimum(x % s, s - x % s), np.minimum(y % s, s - y % s)); m = np.clip((d - g) / 2.5, 0, 1); grout = rgb("#93806a") * (1 + .05 * fine)[..., None]; c = grout * (1 - m[..., None]) + c * m[..., None]; save("tile-floor-tan", [1.32, 1.32], c, h * m * 2, 0.34 + .5 * (1 - m) + .05 * base, 1.3)


def scribble(c, x, y, rx, ry, col, rnd, turns=17, w=3):
    """Loops drawn by a restless hand: ovals of every size and tilt inside one outline."""
    P = []; a = rnd.uniform(0, 6.28); K = [rnd.uniform(.25, 1.0) for _ in range(turns + 2)]; T = [rnd.uniform(-.7, .7) for _ in range(turns + 2)]; O = [rnd.uniform(-1, 1, 2) for _ in range(turns + 2)]; n = 16; K[::3] = [1.0] * len(K[::3])
    for i in range(turns * n):
        a += 2 * math.pi / n * rnd.uniform(.8, 1.2); j, t = divmod(i / n, 1); j = int(j); k = K[j] * (1 - t) + K[j + 1] * t; th = (T[j] * (1 - t) + T[j + 1] * t) * (1 - .6 * k); o = (O[j] * (1 - t) + O[j + 1] * t) * (1 - k) * .8
        u, v = math.cos(a) * k, math.sin(a) * k * rnd.uniform(.86, 1.05); u, v = u * math.cos(th) - v * math.sin(th) + o[0], u * math.sin(th) + v * math.cos(th) + o[1]; r = math.hypot(u, v); q = 1 / max(r, 1); P.append((x + u * q * rx, y + v * q * ry))
    cv2.polylines(c, [np.round(np.array(P) * 8).astype(np.int32)], False, col.tolist(), w, cv2.LINE_AA, 3)


def print_scribble_dots():
    """White cotton with loose scribbled ovals in rows: charcoal, pink, aqua, lilac. Our own drawing of that kind of print."""
    rnd = np.random.default_rng(21); W, H = 2.36, 2.20; ppm = 1024; w, h = round(W * ppm), round(H * ppm); c = np.zeros((h, w, 3), np.float32) + rgb("#eceae8"); cols = [rgb(t) for t in ("#2c2c33", "#e0557f", "#93cdc8", "#a396c2")]; last = {}
    for j in range(18):
        for i in range(14):
            opts = [k for k in range(4) if k not in (last.get((i - 1, j)), last.get((i, j - 1)), last.get((i + (1 if j % 2 else -1), j - 1)))]; k = int(rnd.choice(opts)); last[(i, j)] = k; x = (i + 0.5 * (j % 2)) * 0.183 + rnd.uniform(-.012, .012); y = j * 0.127 + rnd.uniform(-.010, .010); col = cols[k]; rx, ry = rnd.uniform(.082, .094), rnd.uniform(.056, .066)
            if k >= 1: q = c.copy(); cv2.ellipse(q, (round(x * ppm), round(y * ppm)), (round(rx * ppm * .90), round(ry * ppm * .90)), 0, 0, 360, col.tolist(), -1, cv2.LINE_AA); c = c * .5 + q * .5
            scribble(c, x * ppm, y * ppm, rx * ppm, ry * ppm, col, rnd, 24 if k == 0 else 20, 3)
    weave = np.tile(np.array([[1, .985], [.985, 1]], np.float32), (h // 2 + 1, w // 2 + 1))[:h, :w]; save("print-scribble-dots", [W, H], c * weave[..., None], roughness=0.92)


def fabric_tropical_teal():
    rnd = np.random.default_rng(31); n = 1536; ppm = n / .75; c = np.zeros((n, n, 3), np.float32) + rgb("#10394a"); tones = [rgb(t) for t in ("#1fa7a0", "#39c08a", "#0f6f86", "#8ed35c", "#22d0b4", "#0d5567")]
    for k in range(95):
        x, y = rnd.uniform(0, n, 2); a = rnd.uniform(0, 6.28); L = rnd.uniform(.16, .30) * ppm; col = tones[rnd.integers(6)] * rnd.uniform(.85, 1.1); m = int(rnd.integers(8, 13)); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]])
        def one(px, py):
            for i in range(m):
                t = (i + .7) / m; b = np.array([px, py]) + u * L * t
                for s in (-1, 1):
                    l = L * .55 * math.sin(math.pi * min(1, t * .8 + .18)); tip = b + u * l * .55 + v * s * l * .85; mid = (b + tip) / 2; nrm = np.array([-(tip - b)[1], (tip - b)[0]]) * .10; cv2.fillPoly(c, [np.round(np.array([b, mid + nrm, tip, mid - nrm]) * 8).astype(np.int32)], (col * (1.08 if s > 0 else .90)).tolist(), cv2.LINE_AA, 3)
            cv2.line(c, tuple(int(q) for q in (px, py)), tuple(int(q) for q in np.array([px, py]) + u * L), (col * .7).tolist(), 3, cv2.LINE_AA)
        wrapped(one, n, n, x, y, 700)
    save("fabric-tropical-teal", [.75, .75], c, cloud(n, n, 300, rnd, 1), None, .5, roughness=.9)


def fabric_taupe_ring():
    rnd = np.random.default_rng(32); n = 768; c = np.zeros((n, n, 3), np.float32) + rgb("#d8d4cd"); s = n / 6
    for j in range(6):
        for i in range(6): 
            def one(px, py): cv2.circle(c, (round(px), round(py)), round(s * .33), rgb("#b9b3ab").tolist(), -1, cv2.LINE_AA); cv2.circle(c, (round(px), round(py)), round(s * .16), rgb("#cfcac2").tolist(), -1, cv2.LINE_AA)
            wrapped(one, n, n, (i + .5 * (j % 2)) * s, (j + .5) * s, s)
    save("fabric-taupe-ring", [.27, .27], c, cloud(n, n, 250, rnd, 1), None, .4, roughness=.92)


def tinted(new, old, color, **kw):
    d = R / new; d.mkdir(exist_ok=True); s = json.loads((R / old / "material.json").read_text())
    for f in s["files"].values(): shutil.copy(R / old / f, d / f)
    s.update(id=new, color=color, **kw); s["source"] = f"{s['source']}, tinted by materials/osb-board/make.py"; (d / "material.json").write_text(json.dumps(s, indent=2) + "\n"); print(new)


def wood_maple_honey(): tinted("wood-maple-honey", "wood-maple", "#ffdcb4", roughness_range=[.30, .55])


def hills(w, h, rnd, sky, layers, sun=None):
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1); a, b = rgb(sky[0]), rgb(sky[1]); k = np.clip(y / .6, 0, 1)[..., None]; c = a * (1 - k) + b * k; c *= (1 + .03 * cloud(h, w, 3, rnd))[..., None]
    if sun: d = np.hypot((x - sun[0]) * w / h, y - sun[1]); c += np.exp(-(d / .16) ** 2)[..., None] * 60 + np.clip((.045 - d) / .004, 0, 1)[..., None] * 60
    for i, (z, amp, col) in enumerate(layers):
        q = np.cumsum(rnd.normal(0, 1, w)); q = cv2.GaussianBlur(q[None].astype(np.float32), (0, 0), 14 / (1 + i * .5))[0]; q = (q - np.linspace(q[0], q[-1], w)); q /= np.abs(q).max(); line = z + amp * q; m = np.clip((y - line[None]) * h, 0, 1)[..., None]; c = c * (1 - m) + rgb(col) * (1 + .05 * cloud(h, w, 30, rnd))[..., None] * m
    return np.clip(c, 0, 255).astype(np.float32)


def art_guest_dusk():
    rnd = np.random.default_rng(41); c = hills(1024, 819, rnd, ("#5b3f86", "#f2b04a"), [(.52, .06, "#a3527c"), (.62, .06, "#7a3b66"), (.72, .05, "#4a2c50"), (.84, .05, "#251a33")], (.62, .46)); save("art-guest-dusk", [.305, .244], c, roughness=.7)


def art_basement_falls():
    rnd = np.random.default_rng(42); w, h = 1000, 800; c = hills(w, h, rnd, ("#d2d2d0", "#8a8a88"), [(.42, .05, "#55565a"), (.50, .03, "#3a3b3e")]); y, x = np.mgrid[0:h, 0:w]
    s = cv2.GaussianBlur(rnd.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2, sigmaY=30); s /= s.std(); m = np.clip((y - 400) / 8, 0, 1) * np.clip((640 - y) / 60, 0, 1) * np.clip((x - 170) / 25, 0, 1) * np.clip((850 - x) / 25, 0, 1); c = c * (1 - m[..., None]) + (178 + 34 * s)[..., None] * m[..., None]
    mist = np.exp(-((y - 640) / 70.) ** 2)[..., None] * (.75 + .2 * cloud(h, w, 6, rnd))[..., None]; c = c * (1 - np.clip(mist, 0, 1)) + 190 * np.clip(mist, 0, 1); save("art-basement-falls", [.20, .16], c * (1 + .02 * rnd.normal(0, 1, (h, w)))[..., None], roughness=.4)


def art_basement_newspaper():
    """A front page that never was: made-up name, one famous event, columns of gray lines that say nothing."""
    rnd = np.random.default_rng(43); w, h = 1100, 1250; c = np.zeros((h, w, 3), np.float32) + rgb("#d9c9a4"); c *= (1 + .025 * cloud(h, w, 4, rnd))[..., None]; ink = rgb("#2e2a24").tolist(); F = cv2.FONT_HERSHEY_TRIPLEX
    def text(t, y, s, th): (tw, _), _ = cv2.getTextSize(t, F, s, th); k = np.zeros((h, w), np.uint8); cv2.putText(k, t, ((w - tw) // 2, y), F, s, 255, th, cv2.LINE_AA); c[:] = c * (1 - k[..., None] / 255.) + np.array(ink) * (k[..., None] / 255.)
    text("THE EVENING LANTERN", 92, 2.0, 4); cv2.line(c, (50, 118), (w - 50, 118), ink, 3); cv2.line(c, (50, 150), (w - 50, 150), ink, 2); text("MEN WALK", 290, 4.2, 12); text("ON THE MOON", 425, 3.9, 12)
    cv2.rectangle(c, (400, 480), (w - 60, 860), rgb("#23221f").tolist(), -1); cv2.circle(c, (850, 610), 74, rgb("#b8b09a").tolist(), -1, cv2.LINE_AA); q = c[480:860, 400:w - 60]; g = hills(w - 460, 380, rnd, ("#1c1b19", "#1c1b19"), [(.68, .05, "#a89f88")]); k = np.clip((np.mgrid[0:380, 0:w - 460][0] - 210) / 30, 0, 1)[..., None]; q[:] = q * (1 - k) + g * k
    for i in range(5):
        x0 = 55 + i * 201
        for yy in range(475 if i < 2 and x0 + 185 < 400 else 885, h - 50, 13):
            if x0 + 180 > 400 and yy < 885: continue
            L = 180 if rnd.random() > .14 else rnd.uniform(50, 160); x = x0
            while x < x0 + L - 8: e = min(x0 + L, x + rnd.uniform(12, 44)); cv2.line(c, (int(x), yy), (int(e), yy), rgb("#5a5143").tolist(), 4, cv2.LINE_AA); x = e + 6
    save("art-basement-newspaper", [.50, .3909], c[:860],      # folded, only the upper half shows
          roughness=.9)


for f in (osb_board, drywall_taped, floor_garage_tan, ceiling_tile_fissured, tile_floor_tan, print_scribble_dots, fabric_tropical_teal, fabric_taupe_ring, wood_maple_honey, art_guest_dusk, art_basement_falls, art_basement_newspaper):
    if not WANT or f.__name__.replace("_", "-") in WANT: f()
