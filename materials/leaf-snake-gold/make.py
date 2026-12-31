"""Draws four materials for the office: leaves of a yellow-edged snake plant (four leaves, base at the bottom), petals of an orange chrysanthemum
(four petals), its
leaves, and the pressed white cloth of a cellular shade.

    uv run -q --with pillow --with numpy --with scipy materials/leaf-snake-gold/make.py"""
import json, pathlib, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
M = pathlib.Path(__file__).resolve().parents[1]
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
mixc = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]; pic = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noisy(r, shape, s, mode="reflect"): n = gaussian_filter(r.normal(size=shape), s, mode=mode); return n / n.std()


def save(name, color, rough=None, height=None, px=None, **spec):
    d = M / name; d.mkdir(exist_ok=True); files = {"color": "color.jpg"}; pic(srgb(color)).save(d / "color.jpg", quality=92)
    if rough is not None: pic(rough).save(d / "roughness.jpg", quality=88); files["roughness"] = "roughness.jpg"
    if height is not None: gy, gx = np.gradient(height); n = np.dstack([-gx * px[0], gy * px[1], np.ones_like(height)]); n /= np.linalg.norm(n, axis=2, keepdims=True); pic(n * .5 + .5).save(d / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/leaf-snake-gold/make.py", "license": "made for this project", "color": "#ffffff", **spec, "files": files}, indent=2) + "\n")


def snake(seed, H=1024, W=256):
    """One leaf: dark green with ragged gray-green cross bands and a yellow margin of uneven width."""
    r = np.random.default_rng(seed); v, u = np.mgrid[0:H, 0:W]; v = 1 - (v + .5) / H; u = (u + .5) / W * 2 - 1; streak = noisy(r, (H, W), (90, 1.6)); band = noisy(r, (H, W), (5.5, 26)) + .55 * noisy(r, (H, W), (13, 60)); slow = noisy(r, (H, W), (120, 40))
    c = lin("#4a6340") * np.exp(.10 * slow + .07 * streak)[..., None]; c = mixc(c, lin("#93a583"), step(.35, 1.5, band) * .62); c = mixc(c, lin("#2f4a29"), step(.5, 1.7, -band) * .55); c = mixc(c, lin("#8c9f52"), step(.30, 0, v) * .55)
    edge = .74 + .035 * noisy(r, (H, 1), (70, 0)) + .012 * noisy(r, (H, 1), (12, 0)); s = np.abs(u + .02 * noisy(r, (H, 1), (160, 0))); k = step(edge - .02, edge + .03, s); yellow = lin("#c9c768") * np.exp(.08 * slow + .05 * streak)[..., None]; line = np.exp(-((s - edge + .05) / .02) ** 2) * .35
    c = mixc(c, lin("#8fa65a"), line); c = mixc(c, yellow, k); rough = .42 + .05 * streak * .5 + .05 * k; h = .5 * streak + 1.4 * np.exp(-(u / .12) ** 2); return c, rough, h


def petal(seed, H=256, W=128):
    r = np.random.default_rng(seed); v, u = np.mgrid[0:H, 0:W]; v = 1 - (v + .5) / H; u = (u + .5) / W * 2 - 1; b = noisy(r, (H, W), 26); n = noisy(r, (H, W), (30, 3)); f = np.cos(u * 9.4); k = np.clip(v + .10 * b, 0, 1)
    c = mixc(np.broadcast_to(lin("#b5300c"), (H, W, 3)), lin("#e64f14"), step(0, .5, k)); c = mixc(c, lin("#f58136"), step(.55, 1.05, k)); return c * np.exp(.045 * n + .06 * f + .04 * b)[..., None]


grid = lambda t: np.concatenate([np.concatenate([t[2], t[3]], 1), np.concatenate([t[0], t[1]], 1)], 0)                  # cell 0 is at the lower left
L = [snake(s) for s in (3, 5, 8, 13)]; save("leaf-snake-gold", grid([l[0] for l in L]), grid([l[1] for l in L]), grid([l[2] for l in L]), (.05, .05), about="Leaves of a yellow-edged snake plant, four in one picture", size_m=[.075, .55], roughness_range=[.35, .52], normal_strength=.5, translucency=.10)
save("petal-mum-orange", grid([petal(s) for s in (1, 2, 3, 4)]), about="Petals of an orange chrysanthemum, four in one picture", size_m=[.016, .060], roughness=.60, translucency=.35)


def leaf(seed, H=512, W=256):
    r = np.random.default_rng(seed); v, u = np.mgrid[0:H, 0:W]; v = 1 - (v + .5) / H; u = (u + .5) / W * 2 - 1; b = noisy(r, (H, W), 24); n = noisy(r, (H, W), 2); s = np.abs(u); rib = np.exp(-(u / .035) ** 2); side = np.maximum(0, np.cos((v - s * .30) * 2 * np.pi * 6)) ** 22 * np.clip(1.1 - s, 0, 1)
    c = lin("#41602f") * np.exp(.12 * b + .04 * n)[..., None]; return mixc(c, lin("#8aa566"), .6 * rib + .38 * side), .3 * n - 1.6 * rib - 1.1 * side


L = [leaf(s) for s in (2, 4, 6, 9)]; save("leaf-mum", grid([l[0] for l in L]), None, grid([l[1] for l in L]), (.10, .10), about="Leaves of a chrysanthemum, four in one picture", size_m=[.055, .085], roughness=.60, normal_strength=.6, translucency=.18)
r = np.random.default_rng(6); N = 512; f = sum(noisy(r, (N, N), s, "wrap") for s in ((.8, 7), (7, .8), (4, 4))); save("fabric-cellular-white", np.broadcast_to(lin("#ecebe6"), (N, N, 3)) * np.exp(.016 * f)[..., None], None, f, (.05, .05), about="Pressed white cloth of a cellular shade", size_m=[.10, .10], roughness=.85, normal_strength=.4, translucency=.24)
