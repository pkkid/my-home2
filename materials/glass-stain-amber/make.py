"""Colored window glass of the octagon in the loft: streaky amber, pale blue, mauve, crackled golden yellow, and icy blue. Original patterns.
Run: uv run --with numpy --with pillow materials/glass-stain-amber/make.py"""
import json, pathlib
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; N = 512; yy, xx = np.mgrid[0:N, 0:N] / N


def cloud(seed, fx, fy, octaves=5, fall=0.55):
    """Smooth noise that repeats at the edges. fx, fy: how many swells fit along u and v."""
    r = np.random.default_rng(seed); out = np.zeros((N, N)); amp = total = 0; amp = 1.0
    for o in range(octaves):
        a, b = fx * 2 ** o, fy * 2 ** o
        if max(a, b) > N // 2: break
        g = r.random((b, a)); u, v = xx * a, yy * b; i, j = u.astype(int), v.astype(int); s, t = u - i, v - j; s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
        q = lambda dj, di: g[(j + dj) % b, (i + di) % a]
        out += amp * ((q(0, 0) * (1 - s) + q(0, 1) * s) * (1 - t) + (q(1, 0) * (1 - s) + q(1, 1) * s) * t); total += amp; amp *= fall
    return out / total


def bend(a, seed, by):
    """Pulls a pattern sideways by soft swirls."""
    d, e = ((cloud(seed + k, 3, 3, 3) - 0.5) * by * N for k in (0, 1)); j, i = (np.mgrid[0:N, 0:N]); return a[(j + d).astype(int) % N, (i + e).astype(int) % N]


def mix(stops, t):
    c = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for _, h in stops], float); p = [s for s, _ in stops]; return np.stack([np.interp(t, p, c[:, k]) for k in range(3)], -1)


soft = lambda a: sum(np.roll(a, (j, i), (0, 1)) * w * v for j, w in ((-2, .1), (-1, .2), (0, .4), (1, .2), (2, .1)) for i, v in ((-2, .1), (-1, .2), (0, .4), (1, .2), (2, .1)))


def chips(seed, count=1100):
    """Glue-chip glass: the surface broken into fern-like flakes, each with its own fine stripes. Repeats at the edges."""
    r = np.random.default_rng(seed); p = r.random((count, 2)) * N; d = np.full((N, N), 1e9); own = np.zeros((N, N), int); lean = r.random(count) * np.pi; long = r.uniform(2, 7, count); j, i = np.mgrid[0:N, 0:N]
    for k, (x, y) in enumerate(p):
        u, v = (i - x + N / 2) % N - N / 2, (j - y + N / 2) % N - N / 2; a, b = u * np.cos(lean[k]) + v * np.sin(lean[k]), -u * np.sin(lean[k]) + v * np.cos(lean[k]); q = np.hypot(a / long[k], b) * np.sqrt(long[k]); new = q < d; d[new] = q[new]; own[new] = k
    a = -(i - p[own, 0]) * np.sin(lean[own]) + (j - p[own, 1]) * np.cos(lean[own]); return soft(r.normal(0, 1, count)[own] * 0.8 + 0.35 * np.sin(a * r.uniform(0.35, 0.9, count)[own] + r.random(count)[own] * 6))


level = lambda a: np.clip((a - a.mean()) / a.std() * 0.22 + 0.5, 0, 1)
# Tints measured on the owner's photo of the window with daylight behind it. The colors are what the glass lets through, milky is how much of that is scattered.
LOOK = {
    "amber": (mix([(0, "#6a3204"), (0.25, "#985006"), (0.5, "#b8690e"), (0.75, "#cc8420"), (1, "#dea04a")], level(bend(cloud(1, 3, 10), 11, 0.22))), "Amber, streaky and cloudy with browner swirls", 0.40),
    "blue": (mix([(0, "#7fa4d2"), (0.45, "#93b4dc"), (0.75, "#a6c3e4"), (1, "#bdd3ea")], level(bend(cloud(2, 2, 7), 21, 0.30))), "Pale blue, clear, with soft wisps", 0.08),
    "violet": (mix([(0, "#64406c"), (0.5, "#7a5280"), (1, "#936a96")], level(0.55 * cloud(3, 3, 9) + 0.45 * bend(cloud(33, 6, 46, 2), 31, 0.05))), "Mauve with a fine ripple, clear", 0.05),
    "yellow": (mix([(0, "#a48a3c"), (0.5, "#bfa552"), (1, "#d8c478")], level(chips(4) + 0.6 * chips(6, 260) + 5 * bend(cloud(4, 3, 4), 41, 0.2))), "Golden yellow, clear, with a crackled surface like ferns of frost", 0.10),
    "ice": (mix([(0, "#8fb2dc"), (0.5, "#a3c2e4"), (1, "#c0d6ec")], level(bend(cloud(5, 4, 8), 51, 0.25))), "Icy blue, clear", 0.08),
}
for name, (img, note, milky) in LOOK.items():
    d = ROOT / f"glass-stain-{name}"; d.mkdir(exist_ok=True); Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(d / "color.jpg", quality=92)
    (d / "material.json").write_text(json.dumps({"id": f"glass-stain-{name}", "kind": "glass", "note": note + ". Light that passes takes on the color. milky: how much of it is scattered. Made by materials/glass-stain-amber/make.py",
        "source": "made for this project", "license": "Original work", "color": "#%02x%02x%02x" % tuple(int(v) for v in img.reshape(-1, 3).mean(0)), "roughness": 0.08, "milky": milky, "size_m": [0.2, 0.2], "texels_per_m": 1600, "files": {"color": "color.jpg"}}, indent=2) + "\n")
