"""Draws the flowers of the spring pots, base of each petal or leaf at the bottom: pansies (six cells: upper, side, and lower petal, violet and yellow),
geranium petals and round leaves, white daisy petals and their yellow heart, pansy leaves.

    uv run -q --with pillow --with numpy --with scipy materials/petal-pansy/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
M = pathlib.Path(__file__).resolve().parents[1]
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
mix = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]; step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); pic = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def noisy(r, shape, s): n = gaussian_filter(r.normal(size=shape), s, mode="reflect"); return n / n.std()
def grid(H, W): v, u = np.mgrid[0:H, 0:W]; return 1 - (v + .5) / H, (u + .5) / W * 2 - 1


def save(name, cells, heights=None, bump=.1, **spec):
    d = M / name; d.mkdir(exist_ok=True); files = {"color": "color.jpg"}; pic(srgb(np.concatenate(cells, 1))).save(d / "color.jpg", quality=92)
    if heights is not None: gy, gx = np.gradient(np.concatenate(heights, 1)); n = np.dstack([-gx * bump, gy * bump, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); pic(n * .5 + .5).save(d / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/petal-pansy/make.py", "license": "made for this project", "color": "#ffffff", **spec, "files": files}, indent=2) + "\n"); print(name)


def pansy(kind, warm, seed, H=512, W=256):
    r = np.random.default_rng(seed); v, u = grid(H, W); b, n = noisy(r, (H, W), 30), noisy(r, (H, W), (26, 3)); fan = np.arctan2(u, v + .25); vein = np.cos(fan * 46 + .6 * b) * .5 + .5; edge = np.hypot(u * .92, v * 1.0)
    main, rim, blot, eye = (lin("#e6a90f"), lin("#f3c832"), lin("#4a1212"), lin("#f2a200")) if warm else (lin("#4a2a8e"), lin("#7a5cc0"), lin("#160a33"), lin("#e8b01c"))
    c = mix(np.broadcast_to(main, (H, W, 3)), rim, step(.55, 1.05, edge + .06 * b)) * np.exp(.05 * n + .05 * b - .07 * vein ** 6)[..., None]
    if kind: reach = (.42 if kind == 1 else .52) + .07 * np.cos(fan * 22) + .03 * b; c = mix(c, blot, 1 - step(reach - .07, reach + .10, v + .30 * u * u)); c = mix(c, blot, (vein ** 9) * (1 - step(.5, .78, v)) * .8)
    if kind == 2: c = mix(c, eye, 1 - step(.10, .17, np.hypot(u * .7, v)))
    return c


save("petal-pansy", [pansy(k, w, 3 + k + 5 * w) for w in (0, 1) for k in (0, 1, 2)], about="Pansy petals: upper, side, lower in violet, then the same in yellow", size_m=[.15, .028], roughness=.70, sheen=.25, sheen_color="#c9b8ff", sheen_roughness=.4, translucency=.22)


def simple(seed, base, tip, H=384, W=192, veins=30, k=.06):
    r = np.random.default_rng(seed); v, u = grid(H, W); b, n = noisy(r, (H, W), 28), noisy(r, (H, W), (24, 2.5)); fan = np.cos(np.arctan2(u, v + .5) * veins); return mix(np.broadcast_to(lin(base), (H, W, 3)), lin(tip), step(0, .45, v + .05 * b)) * np.exp(k * n * .7 + k * fan * .5 + .03 * b)[..., None]


save("petal-geranium", [simple(1, "#c2264a", "#dc3a55"), simple(2, "#c42a4c", "#e24a62"), simple(3, "#b71f43", "#d43350"), simple(4, "#c52b50", "#e4566c")], about="Coral red geranium petals, four in one picture", size_m=[.048, .017], roughness=.62, translucency=.28)
save("petal-daisy-white", [simple(s, "#dcdcc4", "#e6e6e2", 512, 128, 60, .035) for s in (5, 6, 7, 8)], about="White daisy petals, four in one picture", size_m=[.036, .024], roughness=.60, translucency=.30)
r = np.random.default_rng(4); v, u = grid(512, 512); R = np.hypot(u, v * 2 - 1); d = noisy(r, (512, 512), 5); save("daisy-heart-yellow", [mix(np.broadcast_to(lin("#c98a08"), (512, 512, 3)), lin("#e9bd1e"), step(-.6, 1.2, d)) * np.exp(-.35 * (1 - step(0, .4, R)))[..., None]], [d], .35, about="Heart of a daisy, seen from above", size_m=[.012, .012], roughness=.8)


def round_leaf(seed, N=768):
    """A geranium leaf, stem in the middle: rays to the scalloped rim, a darker horseshoe, soft hairs."""
    r = np.random.default_rng(seed); v, u = grid(N, N); y = v * 2 - 1; R, A = np.hypot(u, y), np.arctan2(u, y); b, n = noisy(r, (N, N), 34), noisy(r, (N, N), 1.6); lobes = 7; ray = np.abs(((A / (2 * np.pi) * lobes + .02 * b) % 1) - .5) * 2 / lobes * np.pi * R; rib = np.exp(-(ray / (.020 - .010 * R)) ** 2); fork = np.exp(-(np.abs(ray - .20 * np.clip(R - .42, 0, 1) * 1.5) / .012) ** 2) * step(.40, .50, R)
    c = lin("#4f7a2e") * np.exp(.10 * b + .035 * n)[..., None]; zone = np.exp(-((R - .55 - .03 * b) / .11) ** 2); c = mix(c, lin("#33501f"), .55 * zone); c = mix(c, lin("#86a85a"), .50 * rib + .30 * fork); return c, 1.0 * n * .3 - 2.2 * rib - 1.1 * fork + .8 * noisy(r, (N, N), 9)


L = [round_leaf(s) for s in (3, 9)]; save("leaf-geranium", [l[0] for l in L], [l[1] for l in L], .16, about="Round geranium leaves, two in one picture, stem in the middle", size_m=[.12, .06], roughness=.66, translucency=.16, normal_strength=.7)


def pansy_leaf(seed, H=512, W=256):
    r = np.random.default_rng(seed); v, u = grid(H, W); b, n = noisy(r, (H, W), 26), noisy(r, (H, W), 2); s = np.abs(u); rib = np.exp(-(u / .04) ** 2); side = np.maximum(0, np.cos((v - s * .42) * 2 * np.pi * 4.5)) ** 26 * np.clip(1.1 - s, 0, 1); c = lin("#3f6d2a") * np.exp(.10 * b + .04 * n)[..., None]; return mix(c, lin("#88ad5c"), .55 * rib + .34 * side), .3 * n - 1.8 * rib - 1.1 * side


L = [pansy_leaf(s) for s in (1, 5, 7, 8)]; save("leaf-pansy", [l[0] for l in L], [l[1] for l in L], .12, about="Pansy leaves, four in one picture", size_m=[.072, .045], roughness=.52, translucency=.18, normal_strength=.7)
