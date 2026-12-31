"""Rustic acacia, the wood of both kids' bedroom sets: `wood-acacia-weathered` (light, wire brushed) and `wood-acacia-espresso` (nearly black stain).

    uv run -q --with pillow --with numpy --with scipy materials/wood-acacia-weathered/make.py

Two meters square, sixteen boards of 125 mm on top of each other. The top fourteen are boards glued from staves, the lowest two are end grain. The grain runs along u.
The fine figure comes from a CC0 veneer scan by Poly Haven, staves, drying cracks, and pores are drawn by code.
"""
import json, pathlib, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = pathlib.Path(__file__).resolve().parents[2]; CACHE = ROOT / "build/polyhaven"; N, ROWS = 2048, 16; H = N // ROWS
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); LUM = np.array([0.2126, 0.7152, 0.0722])


def scan(pid):
    p = CACHE / f"{pid}-Diffuse-2k.jpg"
    if not p.exists():
        g = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=180).read()
        p.write_bytes(g(json.loads(g(f"https://api.polyhaven.com/files/{pid}"))["Diffuse"]["2k"]["jpg"]["url"]))
    g = to(np.asarray(Image.open(p).convert("RGB").resize((2048, 2048)), float) / 255) @ LUM; g = g / nd.gaussian_filter(g, (60, 300), mode="wrap"); return np.clip(g, 0.2, 1.8)


r = np.random.default_rng(21); V = scan("walnut_veneer_02"); wob = lambda s, sh=(N, N): (lambda q: q / q.std())(nd.gaussian_filter(r.normal(size=sh), s, mode="wrap"))
fig, tone, warm, crack, joint = np.zeros((N, N)), np.ones((N, N)), np.zeros((N, N)), np.zeros((N, N)), np.zeros((N, N))
for k in range(ROWS - 2):
    y0 = k * H; x = int(r.integers(0, 300)); start = x; cuts = [x]
    while x < start + N - 500: x += int(r.integers(420, 1150)); cuts.append(x)
    cuts[-1] = start + N if start + N - cuts[-1] < 420 or cuts[-1] > start + N else cuts[-1]
    if cuts[-1] != start + N: cuts.append(start + N)
    for a, b in zip(cuts, cuts[1:]):                       # one stave: its own strip of the scan, tone, and warmth
        L = b - a; sq = r.uniform(1.4, 2.4); h = int(H * sq); sy, sx = r.integers(0, 2048 - h), r.integers(0, 2048); s = np.roll(V, -sx, 1)[sy:sy + h, :min(2048, L)]; s = nd.zoom(s, (H / h, L / s.shape[1]), order=1)[:H, :L]
        if r.random() < 0.5: s = s[:, ::-1]
        ix = np.arange(a, b) % N; fig[y0:y0 + H, ix] = s; tone[y0:y0 + H, ix] = r.normal(1, 0.085); warm[y0:y0 + H, ix] = r.normal(0, 0.5); joint[y0 + 1:y0 + H - 1, a % N] = 1
    joint[y0, :] = np.maximum(joint[y0, :], 0.6 * (nd.gaussian_filter1d(r.normal(size=N), 60, mode="wrap") * 8 > 0.1))
    for _ in range(int(r.integers(16, 26))):               # drying cracks and mineral streaks: long, thin, following the grain
        L = int(np.clip(r.lognormal(4.5, 0.75), 25, 620)); x, y = r.integers(0, N), r.uniform(5, H - 5); t = np.linspace(0, 1, L); path = y + np.cumsum(r.normal(0, 0.10, L)) + r.normal(0, 3) * t; w = r.uniform(0.5, 1.5) * np.sin(np.pi * t) ** 0.45 * (0.6 + 0.4 * np.abs(nd.gaussian_filter1d(r.normal(size=L), 6)) * 3); d = r.uniform(0.35, 1.0)
        for i in range(L):
            for j in range(int(path[i]) - 2, int(path[i]) + 4):
                if 0 <= j < H: v = d * max(0, min(1, w[i] + 0.5 - abs(j - path[i]))); X = (x + i) % N; crack[y0 + j, X] = max(crack[y0 + j, X], v)
    for _ in range(170):                                   # pores and worm pits
        x, y, L = r.integers(0, N), r.integers(2, H - 2), int(np.clip(r.lognormal(1.7, 0.6), 2, 26)); ix = np.arange(x, x + L) % N; crack[y0 + y, ix] = np.maximum(crack[y0 + y, ix], r.uniform(0.15, 0.6) * np.sin(np.pi * (np.arange(L) + 0.7) / (L + 0.4)) ** 0.7)
fine = nd.gaussian_filter(r.normal(size=(N, N)), (0.55, 14), mode="wrap"); fine /= fine.std(); streak = nd.gaussian_filter(r.normal(size=(N, N)), (1.8, 90), mode="wrap"); streak /= streak.std(); cloud = nd.gaussian_filter(r.normal(size=(N, N)), (10, 60), mode="wrap"); cloud /= cloud.std()
# end grain: arcs of growth rings
y, x = np.mgrid[0:2 * H, 0:N].astype(float); e = np.zeros((2 * H, N)); seg = 256
for k in range(N // seg):
    cx, cy = (k + r.uniform(0.2, 0.8)) * seg, 2 * H * r.choice([-0.7, 1.6]); d = np.hypot(x - cx, y - cy) + nd.gaussian_filter(r.normal(size=(2 * H, N)), 16) * 60; q = (d / r.uniform(5, 9)) % 1; m = (x >= k * seg) & (x < (k + 1) * seg); e[m] = (q ** 2)[m]
crack = np.maximum(crack, nd.gaussian_filter(crack, (0.6, 1.0), mode="wrap") * 0.9); soft = nd.gaussian_filter(crack, (3.2, 9), mode="wrap")


def make(mid, dye, contrast, streaks, cracks, washed, rough, about):
    v = np.clip(fig, 0.3, None) ** contrast * tone * (1 + 0.050 * fine + streaks * streak + 0.05 * cloud); v = v * (1 - cracks * np.clip(crack, 0, 1)) * (1 - 0.55 * np.clip(soft * 1.6, 0, 1) * cracks) * (1 - 0.36 * nd.gaussian_filter(joint, 0.6, mode="wrap"))
    v = np.clip(v, 0.05, 1.75); top = (ROWS - 2) * H; v[top:] = 0.82 - 0.28 * e + 0.05 * fine[top:]; v[:top] /= v[:top].mean(); dark = np.clip(1 - v, 0, 1)[..., None]
    c = v[..., None] * rgb(dye); c = c * (1 + (0.07 * warm + 0.02 * cloud)[..., None] * np.array([0.5, 0.0, -0.9])) * (1 - dark * np.array([0.0, 0.10, 0.20]))
    g = (c @ LUM)[..., None]; w = np.clip(0.5 + 0.35 * cloud - 0.25 * streak, 0, 1)[..., None] * washed; c = c * (1 - w) + g * np.array([1.06, 1.0, 0.95]) * w
    h = -1.5 * np.clip(crack, 0, 1) + 0.09 * fine + 0.25 * nd.gaussian_filter(fig, (0.8, 2), mode="wrap") - 0.8 * joint; h[top:] = -0.35 * e
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; n = np.stack([-gx, gy, np.full_like(h, 1.5)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True)
    ro = np.clip(0.5 + 0.10 * cloud - 0.12 * (v - 1) + 0.4 * crack + 0.04 * fine, 0, 1); out = ROOT / "materials" / mid; out.mkdir(exist_ok=True); save = lambda a, f, q=92: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / f, quality=q)
    save(back(c), "color.jpg"); save(n * 0.5 + 0.5, "normal.jpg"); save(ro, "roughness.jpg", 88)
    (out / "material.json").write_text(json.dumps({"id": mid, "about": about, "source": "https://polyhaven.com/a/walnut_veneer_02 for the figure; staves, cracks, and end grain drawn by materials/wood-acacia-weathered/make.py", "license": "CC0-1.0", "size_m": [2.0, 2.0], "roughness_range": rough, "normal_strength": 0.8, "dyed": dye, "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")


make("wood-acacia-weathered", "#96785c", 1.0, 0.05, 0.74, 0.40, [0.42, 0.78], "Wire brushed acacia boards with drying cracks, light brown. Sixteen rows of 125 mm, the lowest two are end grain")
make("wood-acacia-espresso", "#372e2a", 1.35, 0.09, 0.62, 0.35, [0.34, 0.62], "The same acacia boards in a nearly black espresso stain. Sixteen rows of 125 mm, the lowest two are end grain")
