"""Draws the leaves of the vegetable beds and herbs: four leaves in one picture, base at the bottom, midrib in the middle.
Writes leaf-lettuce-green, leaf-lettuce-red, leaf-onion-green, leaf-pea, leaf-strawberry, leaf-basil, leaf-herb-fine, berry-strawberry.

    uv run -q --with numpy --with scipy --with opencv-python-headless materials/leaf-lettuce-green/make.py [names]"""
import pathlib, sys
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import cloud, mix, step, lin, srgb, rgb, relief
import json
M = pathlib.Path(__file__).resolve().parents[1]; N = 512
v, u = np.mgrid[0:N, 0:N].astype(np.float32); v = 1 - (v + .5) / N; u = (u + .5) / N * 2 - 1; S = np.abs(u)


def out(name, about, size, cells, rough, trans, strength=1.0, heights=None, px=None):
    d = M / name; d.mkdir(exist_ok=True); g = lambda t: np.concatenate([np.concatenate(t[2:], 1), np.concatenate(t[:2], 1)], 0); c = np.clip(g(cells), 0, 1); files = {"color": "color.jpg"}
    cv2.imwrite(str(d / "color.jpg"), (c[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 91])
    if heights is not None:
        h = cv2.GaussianBlur(g(heights).astype(np.float32), (0, 0), .8); gy, gx = np.gradient(h); n = np.dstack([-gx * px, gy * px, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); cv2.imwrite(str(d / "normal.jpg"), ((n[..., ::-1] * .5 + .5) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 91]); files["normal"] = "normal.jpg"
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/leaf-lettuce-green/make.py", "license": "Original work", "about": about, "color": "#ffffff", "size_m": size, "roughness": rough, "translucency": trans, "normal_strength": strength, "files": files}, indent=2) + "\n"); print(name)


def veins(seed, n, sweep, wide, bend=.85, warp=.10):
    """Side veins that leave the midrib in pairs and bend toward the tip, with a net of finer ones between them. Returns ridge heights 0 to 1 and the net."""
    w = cloud((N, N), N, seed, .6, .05, 1.2) * warp; q = (v - sweep * S ** bend) * n + w + (u > 0) * .42; d = np.abs(q % 1 - .5); line = lambda d, k: np.exp(-(d / k) ** 2); main = line(.5 - d, wide * n) * np.clip(1.25 - S, 0, 1) * np.clip(1.1 - .5 * S, 0, 1)
    f = np.abs(((S * 7 + w * 2 + (np.floor(q) % 2) * .5) % 1) - .5); fine = line(.5 - f, .10) * .5; rib = line(u, .018 + .05 * (1 - v) ** 2); return np.maximum(rib * np.clip(1.15 - v, .15, 1), main), fine, rib


def blade(seed, dark, light, vein, n=9, sweep=.35, wide=.007, k_vein=.7, k_fine=.12, blister=.5, edge=None, base=None, warp=.10):
    m, f, rib = veins(seed, n, sweep, wide, warp=warp); c1, c2 = cloud((N, N), N, seed + 1, .7, .08, 1.2), cloud((N, N), N, seed + 2, .05, .004, .5); t = np.clip(.5 + .22 * c1 + .10 * c2 + .15 * (v - .5), 0, 1)
    c = mix(rgb(dark)[None, None], rgb(light)[None, None], t)
    if edge: hexc, a, b = edge; c = mix(c, rgb(hexc)[None, None], step(a, b, np.maximum(S * .95, v) + .07 * c1 + .02 * c2) * .9)
    if base: c = mix(c, rgb(base)[None, None], step(.42, .0, v + .10 * S) * .85)
    c = mix(c, rgb(vein)[None, None], np.clip(k_vein * m + k_fine * f, 0, 1)); h = blister * (1 - m) * (1 - f) + .04 * c2 - .5 * rib; return c, h


def four(f, **k): r = [f(s * 11 + 3, **k) for s in range(4)]; return [q[0] for q in r], [q[1] for q in r]


def lettuce_green(): c, h = four(blade, dark="#648f38", light="#94b656", vein="#c9dc94", n=7, sweep=.55, wide=.009, k_vein=.75, k_fine=.25, blister=.9, base="#dfe8bd", warp=.13); out("leaf-lettuce-green", "Soft green lettuce", [.24, .32], c, .5, .32, 1, h, 7)
def lettuce_red(): c, h = four(blade, dark="#5c8a30", light="#7fa644", vein="#b9c58a", n=7, sweep=.55, wide=.009, k_vein=.6, k_fine=.18, blister=.9, base="#d6deb0", warp=.13, edge=("#7a2c33", .52, 1.05)); out("leaf-lettuce-red", "Lettuce with wine red edges", [.24, .32], c, .48, .26, 1, h, 7)
def pea(): c, h = four(blade, dark="#4f8a49", light="#74a862", vein="#a7c793", n=8, sweep=.40, wide=.005, k_vein=.55, k_fine=.10, blister=.3); out("leaf-pea", "Blue green pea leaflets", [.08, .11], c, .55, .28, .8, h, 4)
def strawberry(): c, h = four(blade, dark="#33632b", light="#53853d", vein="#9dbb70", n=10, sweep=.42, wide=.006, k_vein=.55, k_fine=.14, blister=.8, warp=.05); out("leaf-strawberry", "Strawberry leaflets with sunk veins", [.12, .14], c, .5, .2, 1, h, 6)
def basil(): c, h = four(blade, dark="#3f8526", light="#67a93a", vein="#9cc86c", n=6, sweep=.50, wide=.007, k_vein=.45, k_fine=.10, blister=1.0, warp=.06); out("leaf-basil", "Glossy basil", [.08, .11], c, .38, .25, 1, h, 6)


def onion():
    C, H = [], []
    for s in range(4): c1, c2 = cloud((N, N), N, 71 + s, .6, .05, 1.2, stretch=5, turn=90), cloud((N, N), N, 81 + s, .08, .004, .4, stretch=14, turn=90); t = np.clip(.5 + .2 * c1 + .16 * c2, 0, 1); c = mix(rgb("#3f7a45")[None, None], rgb("#6b9f5f")[None, None], t); c = mix(c, rgb("#eef0dc")[None, None], step(.20, .06, v)); c = mix(c, rgb("#9db56a")[None, None], step(.9, 1.0, v) * .6); C.append(c); H.append(.1 * c2)
    out("leaf-onion-green", "Tubes of spring onions and chives, white at the foot", [.02, .4], C, .45, .15, .8, H, 3)


def fine(): c, h = four(blade, dark="#4c7a35", light="#7ba554", vein="#a4c27e", n=5, sweep=.5, wide=.008, k_vein=.4, k_fine=.05, blister=.4); out("leaf-herb-fine", "Parsley, thyme, and young tomato leaves", [.04, .05], c, .6, .25, .8, h, 4)


def berry():
    """Skin of a ripe strawberry: rows of sunk seeds. Wraps around: u once around, v from the tip to the leaves."""
    C, H = [], []
    for s in range(4):
        y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N; ny, nx = 9, 7; yy = y * ny; row = np.floor(yy); xx = x * nx + (row % 2) * .5; dx, dy = (xx % 1 - .5) / nx * 1.25, (yy % 1 - .5) / ny; d = np.hypot(dx * 1.5, dy); seed_ = step(.024, .017, d); dip = np.exp(-(d / .034) ** 2); c1 = cloud((N, N), N, 5 + s, .5, .05, 1.2)
        c = mix(rgb("#b3121a")[None, None], rgb("#d6262a")[None, None], np.clip(.5 + .25 * c1, 0, 1)); c = mix(c, rgb("#ecc9a0")[None, None], step(.90, 1.0, v) * .5); c = c * (1 - .28 * dip)[..., None]; c = mix(c, rgb("#d9b24c")[None, None], seed_); C.append(c); H.append(-1.2 * dip + .8 * seed_)
    out("berry-strawberry", "Ripe strawberry", [.03, .035], C, .32, .1, 1, H, 7)


ALL = {"leaf-lettuce-green": lettuce_green, "leaf-lettuce-red": lettuce_red, "leaf-pea": pea, "leaf-strawberry": strawberry, "leaf-basil": basil, "leaf-onion-green": onion, "leaf-herb-fine": fine, "berry-strawberry": berry}
for n in sys.argv[1:] or ALL: ALL[n]()
