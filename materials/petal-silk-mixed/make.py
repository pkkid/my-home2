"""Draws the petals and leaves of the flower arrangements in the dining room and the breakfast nook. Every picture holds four pieces, base at the bottom:
petals of cloth peonies (yellow, golden, navy, blush), of pink blossom, of hanging white orchids, and of sunflowers (two yellow, two orange), the heart of a
sunflower, dark cloth leaves with pressed veins, and long dark straps.

    uv run -q --with pillow --with numpy --with scipy materials/petal-silk-mixed/make.py"""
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
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/petal-silk-mixed/make.py", "license": "made for this project", "color": "#ffffff", **spec, "files": files}, indent=2) + "\n")


def uvs(H, W): v, u = np.mgrid[0:H, 0:W]; return 1 - (v + .5) / H, (u + .5) / W * 2 - 1


def petal(seed, base, body, tip, H=512, W=256, a=.35, b=.95, vein=.05, blot=.05, fan=.55):
    """Color runs from the base to the tip; fine veins fan out from the base."""
    r = np.random.default_rng(seed); v, u = uvs(H, W); f = u / (fan + (1 - fan) * v); line = noisy(r, (1, 2048), (0, 2.2))[0]; ray = line[np.clip(((f * .22 + .5) * 2048).astype(int), 0, 2047)]; cloud = noisy(r, (H, W), 34); weave = noisy(r, (H, W), .7)
    k = np.clip(v + .07 * cloud + .02 * ray, 0, 1); c = mixc(np.broadcast_to(lin(base), (H, W, 3)), lin(body), step(0, a, k)); c = mixc(c, lin(tip), step(a, b, k)); return c * np.exp(vein * ray * (1 - .4 * v) + blot * cloud + .018 * weave)[..., None]


grid = lambda t: np.concatenate([np.concatenate([t[2], t[3]], 1), np.concatenate([t[0], t[1]], 1)], 0)                  # cell 0 is at the lower left
C = [("#c98a12", "#f0b81c", "#f6cc3c"), ("#b87a2a", "#dfa640", "#ecc272"), ("#0d1120", "#161d36", "#222c4c"), ("#b98a5c", "#dcae92", "#e9c9b4")]
save("petal-silk-mixed", grid([petal(3 + i, *c, vein=.022) for i, c in enumerate(C)]), about="Cloth peony petals: yellow, golden, navy, blush", size_m=[.080, .100], roughness=.72, translucency=.22)
C = [("#a83360", "#d25f88", "#e288a6"), ("#a83a62", "#c9557e", "#da7899"), ("#a23059", "#d86c92", "#eaa0b8"), ("#b04068", "#ce5a83", "#e08ba8")]
save("petal-blossom-pink", grid([petal(13 + i, *c, H=256, W=256, vein=.06) for i, c in enumerate(C)]), about="Petals of pink cloth blossom, four in one picture", size_m=[.028, .032], roughness=.70, translucency=.30)
C = [("#c9cf9c", "#e9e8e2", "#f1f0ec"), ("#d4d5a8", "#ecebe5", "#f3f2ee"), ("#c4cb98", "#e6e5e0", "#efeeea"), ("#d8d7b0", "#ebeae6", "#f2f1ee")]
save("petal-orchid-white", grid([petal(23 + i, *c, a=.22, vein=.030, blot=.018) for i, c in enumerate(C)]), about="Petals of a hanging white orchid, four in one picture", size_m=[.056, .058], roughness=.62, translucency=.30)
C = [("#c4660c", "#eda312", "#f5bd2c"), ("#b95a0a", "#e8980f", "#f3b322"), ("#7c1d08", "#d2521a", "#e8792c"), ("#8a220a", "#c94816", "#e36c24")]
save("petal-sunflower", grid([petal(33 + i, *c, H=512, W=128, a=.45, vein=.10, fan=.9) for i, c in enumerate(C)]), about="Petals of cloth sunflowers: two yellow, two orange", size_m=[.028, .090], roughness=.70, translucency=.28)

# the heart: seeds on a spiral, green-brown in the middle, dark toward the rim
N = 768; v, u = uvs(N, N); v = v * 2 - 1; r = np.random.default_rng(5); best = np.full((N, N), 9.); idx = np.zeros((N, N), int); n = 620
for i in range(n):
    q = .985 * np.sqrt((i + .5) / n); a = i * 2.39996; x, y = q * np.cos(a), q * np.sin(a); s = slice(max(0, int((1 - (y + 1) / 2) * N) - 26), int((1 - (y + 1) / 2) * N) + 26), slice(max(0, int((x + 1) / 2 * N) - 26), int((x + 1) / 2 * N) + 26); e = np.hypot(u[s] - x, v[s] - y); k = e < best[s]; best[s] = np.where(k, e, best[s]); idx[s] = np.where(k, i, idx[s])
R = np.hypot(u, v); bump = np.clip(1 - best / .040, 0, 1); tone = r.normal(size=n)[idx]; c = mixc(np.broadcast_to(lin("#6f6a30"), (N, N, 3)), lin("#4a2d14"), step(.18, .55, R)); c = mixc(c, lin("#23150c"), step(.5, .92, R)); c = c * np.exp(.18 * tone)[..., None] * (.35 + .65 * bump ** .6)[..., None]
save("heart-sunflower", c, None, bump * 7, (.5, .5), about="Heart of a sunflower", size_m=[.046, .046], roughness=.80, normal_strength=1.0)


def leaf(seed, base, H=768, W=512):
    """A cloth leaf with pressed veins that curve toward the tip."""
    r = np.random.default_rng(seed); v, u = uvs(H, W); s = np.abs(u); cloud = noisy(r, (H, W), 40); weave = noisy(r, (H, W), .8); q = (v - .42 * s ** .85) * 6.5 + .06 * noisy(r, (H, W), 60); d = np.abs((q % 1) - .5); side = np.exp(-((.5 - d) / .045) ** 2) * np.clip(1.15 - s, 0, 1); rib = np.exp(-(u / .022) ** 2)
    c = lin(base) * np.exp(.13 * cloud + .03 * weave)[..., None]; c = mixc(c, lin("#7f9a63"), .42 * side + .7 * rib); return mixc(c, lin("#5d7a45"), .25 * step(.8, 1, s)), .25 * weave - 2.2 * rib - 1.3 * side


L = [leaf(s, b) for s, b in ((2, "#2f4a31"), (4, "#274129"), (6, "#38553a"), (9, "#2c4a35"))]; save("leaf-silk-dark", grid([l[0] for l in L]), None, grid([l[1] for l in L]), (.12, .12), about="Dark cloth leaves, four in one picture", size_m=[.080, .130], roughness=.66, normal_strength=.7, translucency=.14)
save("leaf-silk-small", grid([l[0][::2, ::2] for l in L]), None, None, None, about="The same cloth leaves for small ones", size_m=[.030, .068], roughness=.66, translucency=.14)


def strap(seed, base, H=1536, W=128):
    r = np.random.default_rng(seed); v, u = uvs(H, W); st = noisy(r, (H, W), (120, 1.2)); cl = noisy(r, (H, W), (60, 30)); c = lin(base) * np.exp(.09 * st + .10 * cl)[..., None]; rib = np.exp(-(u / .10) ** 2); c = mixc(c, lin("#7d9a58"), .30 * rib); c = mixc(c, lin("#94a868"), .7 * step(.10, 0, v)); return c, .5 * st - 1.6 * rib


L = [strap(s, b) for s, b in ((3, "#2c4a2a"), (5, "#335430"), (7, "#274427"), (8, "#3a5c34"))]; save("leaf-strap-dark", grid([l[0] for l in L]), None, grid([l[1] for l in L]), (.10, .10), about="Long dark strap leaves, four in one picture", size_m=[.034, .400], roughness=.44, normal_strength=.5, translucency=.14)
C = [("#5a4a8c", "#6f5aa6", "#8b78bd"), ("#4e4080", "#66529c", "#7f6bb3"), ("#62539a", "#7a67b0", "#9987c6"), ("#524586", "#6b58a2", "#8370b6")]
save("petal-lavender", grid([petal(43 + i, *c, H=128, W=128, vein=.08) for i, c in enumerate(C)]), about="Lavender blossom, four shades in one picture", size_m=[.009, .012], roughness=.80, translucency=.20)
save("leaf-lavender", grid([petal(53 + i, *c, H=256, W=64, vein=.05, fan=.95) for i, c in enumerate([("#5d7358", "#7d9376", "#8fa388"), ("#566c52", "#748b6e", "#889d82"), ("#637a5e", "#859b7d", "#97aa8f"), ("#5a7055", "#798f72", "#8ca085")])]), about="Gray-green needles of lavender", size_m=[.008, .070], roughness=.75, translucency=.15)
save("leaf-grass-soft", grid([petal(63 + i, *c, H=512, W=32, vein=.05, fan=1) for i, c in enumerate([("#6d8a45", "#5f8a3c", "#7ba24f"), ("#64823f", "#547d36", "#719747"), ("#7a9650", "#6b9545", "#8ab05c"), ("#5f7d3b", "#4e7632", "#6b9143")])]), about="Blades of soft grass", size_m=[.0075, .180], roughness=.55, translucency=.25)
