"""Draws the surfaces of the outdoor furniture and of the hardware on the outside walls: woven and wrapped resin wicker, brown plastic lumber, two canvas
cloths, outdoor paints, molded plastics, hoses, fins of a heat pump, lava rock, and a small solar cell. Everything repeats without a seam.

    uv run -q --with pillow --with numpy --with scipy materials/wicker-resin-brown/make.py [name ...]"""
import json, pathlib, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
M = pathlib.Path(__file__).resolve().parents[1]; ONLY = sys.argv[1:]
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
mix = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]; step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
pic = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def noisy(r, shape, s):
    """Soft noise that wraps around, mean 0, spread 1. s: size in pixels, down and across."""
    n = gaussian_filter(r.normal(size=shape), s, mode="wrap"); return (n - n.mean()) / n.std()


def save(name, size, color=None, rough=None, height=None, tint="#ffffff", **spec):
    """height in meters over the surface. size: what the picture covers, in meters."""
    d = M / name; d.mkdir(exist_ok=True); files = {}; q = spec.pop("quality", 90)
    if color is not None: pic(srgb(color)).save(d / "color.jpg", quality=q); files["color"] = "color.jpg"
    if height is not None:
        H, W = height.shape; gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * size[1] / H); gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * size[0] / W)
        n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); pic(n * .5 + .5).save(d / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    if rough is not None: lo, hi = float(rough.min()), float(rough.max()); pic((rough - lo) / (hi - lo)).save(d / "roughness.jpg", quality=85); files["roughness"] = "roughness.jpg"; spec["roughness_range"] = [round(lo, 3), round(hi, 3)]
    any_ = next(a for a in (color, rough, height) if a is not None)
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/wicker-resin-brown/make.py", "license": "made for this project", "color": tint, **spec, "size_m": list(size), "texels_per_m": round(any_.shape[1] / size[0]), "files": files}, indent=2) + "\n"); print(name)


# ---------------------------------------------------------------- wicker

STRANDS = ["#675149", "#57453f", "#745b51", "#5f4e49", "#4a3c39", "#6f5b55", "#634b43", "#7e6558"]


def weave(N=2048, S=.352, rows=44, bays=8):
    """Flat resin strands that go over one upright and under the next, half a bay apart from row to row. Strands are pressed oval, ribbed along their length."""
    r = np.random.default_rng(5); y, x = np.mgrid[0:N, 0:N] / N; row = np.floor(y * rows).astype(int); wob = .05 * noisy(r, (N, N), (3, 60)); v = (y * rows + wob * .6) % 1 * 2 - 1; shift = r.uniform(-.035, .035, rows)[row]
    along = x * bays + .5 * (row % 2) + shift + .02 * noisy(r, (N, N), (20, 60)); phase = along % 1; t = np.abs(phase - .5) * 2                 # 0: on top of its upright, 1: behind the next one
    long = 1 - step(.52, .93, t); wide = .80 - .30 * step(.55, .92, t) ** 2; inside = np.clip(1 - (np.abs(v) / wide) ** 2, 0, 1); body = np.sqrt(inside); up = -.0010 + .0036 * long
    strand = up + .0013 * (body - 1) * 1.0; strand = np.where(np.abs(v) < wide, strand, -.0012)
    rib = np.cos((x * bays + .5 * (row % 2)) * 2 * np.pi); stake = np.where(np.abs(rib) < 2, -.0004 + .0007 * -rib, 0)          # the uprights, seen in the gaps
    h = np.maximum(strand, stake - .0008); groove = noisy(r, (N, N), (1.1, 90)); h = h + .00004 * groove
    pal = np.array([lin(c) for c in STRANDS]); pick = r.integers(0, len(pal), rows * 2 + 2); k = (row * 2 + 0) % len(pick); c = pal[pick[k]] * .5 + pal[pick[(k * 7 + 3) % len(pick)]] * .5
    bay = np.floor(along).astype(int) % bays; tone = r.normal(0, .10, (rows, bays))[row, bay]; streak = noisy(r, (N, N), (1.6, 200)); c = c * np.exp(.17 * streak + tone + .10 * noisy(r, (N, N), (30, 90)))[..., None]
    light = np.clip(noisy(r, (N, N), (2.2, 260)) - .9, 0, 2); c = mix(c, lin("#8c6f60"), .35 * light)
    deep = step(-.0012, .0018, h); c = c * (.13 + .87 * deep)[..., None]; rough = .50 - .07 * deep + .035 * streak
    save("wicker-resin-brown", (S, S), c, np.clip(rough, .34, .62), h, normal_strength=1.0, about="Flat brown resin strands, woven. Strands run along u")


def wrap(N=1024, S=.128, rows=16):
    r = np.random.default_rng(8); y, x = np.mgrid[0:N, 0:N] / N; v = (y * rows + .03 * noisy(r, (N, N), (2, 80))) % 1 * 2 - 1; row = np.floor(y * rows).astype(int); h = .0011 * np.sqrt(np.clip(1 - np.abs(v) ** 2.6, 0, 1)); pal = np.array([lin(c) for c in STRANDS])
    c = pal[r.integers(0, len(pal), rows)][row]; s = noisy(r, (N, N), (1.6, 160)); c = c * np.exp(.16 * s + .06 * noisy(r, (N, N), (20, 60)))[..., None] * (.35 + .65 * step(0, .0008, h))[..., None]
    save("wicker-wrap-brown", (S, S), c, np.clip(.46 + .04 * s, .35, .6), h + .00004 * noisy(r, (N, N), (1.1, 70)), about="One resin strand wound around a post. The strand runs along u")


# ---------------------------------------------------------------- plastic lumber, cloth

def lumber(N=2048, S=.8):
    r = np.random.default_rng(11); fine = noisy(r, (N, N), (1.3, 70)); mid = noisy(r, (N, N), (4, 240)); pits = np.clip(noisy(r, (N, N), (.9, 7)) - 1.7, 0, 3); slow = noisy(r, (N, N), (70, 160)); cut = np.clip(noisy(r, (N, N), (1.4, 120)) - 1.2, 0, 3)
    c = lin("#4b3a35") * np.exp(.045 * fine + .05 * mid + .05 * slow - .10 * cut - .07 * pits)[..., None]; h = .00003 * fine + .00004 * mid - .00007 * cut - .00005 * pits
    save("poly-lumber-brown", (S, S), c, np.clip(.50 + .03 * fine + .03 * slow + .05 * cut, .38, .68), h, about="Dark brown plastic lumber with a faint pressed grain along u")


def canvas(name, hexcode, S=.064, N=1024, threads=128, light="#ffffff", **kw):
    r = np.random.default_rng(len(name)); y, x = np.mgrid[0:N, 0:N] / N; over = ((np.floor(x * threads) + np.floor(y * threads)) % 2) == 0; a, b = np.abs(np.sin(np.pi * x * threads)), np.abs(np.sin(np.pi * y * threads))
    h = np.where(over, .65 * a + .35, .65 * b + .35) * np.where(over, b ** .5, a ** .5); wv, hv = noisy(r, (N, N), (160, 1.8)), noisy(r, (N, N), (1.8, 160)); tone = np.where(over, wv, hv)
    c = lin(hexcode) * np.exp(.09 * (h - h.mean()) / h.std() * .8 + .05 * tone + .02 * noisy(r, (N, N), (50, 50)))[..., None]; c = mix(c, lin(light), .02 * np.clip(tone, 0, 2)); save(name, (S, S), c, None, h * .00009, normal_strength=.8, **kw)


# ---------------------------------------------------------------- paints and molded plastics

def coat(name, hexcode, rough, peel=6.0, bump=.000010, S=.25, N=1024, spread=.035, grain=0.0, **kw):
    r = np.random.default_rng(sum(map(ord, name))); o = noisy(r, (N, N), (peel, peel)); f = noisy(r, (N, N), (1.4, 1.4)); s = noisy(r, (N, N), (60, 60)); save(name, (S, S), None, np.clip(rough + spread * s * .7 + spread * .5 * noisy(r, (N, N), (8, 8)), .05, .95), bump * o + grain * f, tint=hexcode, **kw)


PAINTS = {
    "enamel-green-tap": ("#1f4a37", .42, 5, .000014, dict(about="Dark green paint on a cast tap wheel")),
    "enamel-ivory-outdoor": ("#d5d1c4", .40, 5, .000012, dict(about="Off-white powder paint of outdoor units")),
    "enamel-white-outdoor": ("#e4e4df", .34, 7, .000014, dict(about="White paint on outdoor steel and pipe covers")),
    "enamel-gray-outdoor": ("#8d9192", .46, 4, .000010, dict(about="Gray paint of an electric meter box")),
    "enamel-putty-outdoor": ("#a39d92", .44, 4, .000012, dict(about="Gray beige powder paint")),
    "enamel-black-porcelain": ("#0b0b0c", .15, 9, .000009, dict(spread=.02, about="Black baked enamel of a grill lid")),
    "powder-bronze-outdoor": ("#3a2f2a", .52, 3, .000022, dict(grain=.000006, about="Dark bronze powder paint with a fine grain")),
    "plastic-tan-cart": ("#a59b8d", .50, 2.6, .000012, dict(grain=.000005, S=.12, about="Molded tan plastic")),
    "plastic-magenta-pot": ("#c91f7c", .36, 5, .000008, dict(S=.12, about="Bright pink plastic pot", translucency=.04)),
    "resin-gray-planter": ("#6d6b68", .62, 3, .000024, dict(grain=.000010, S=.2, about="Gray molded planter")),
    "rubber-mat-black": ("#1a1a1b", .74, 1.6, .000020, dict(grain=.000012, S=.08, N=512, about="Recycled black rubber with a grainy skin")),
}


def hose(name, a, b, S=(.06, .06), N=512):
    """v runs around the hose, u along it: faint ridges and two lighter stripes."""
    r = np.random.default_rng(len(name)); y, x = np.mgrid[0:N, 0:N] / N; ridge = np.cos(y * 2 * np.pi * 18); s = noisy(r, (N, N), (2, 120)); c = lin(a) * np.exp(.05 * s + .03 * ridge)[..., None]; k = step(.86, .97, np.cos((y - .2) * 2 * np.pi)) + step(.93, .985, np.cos((y - .7) * 2 * np.pi)); c = mix(c, lin(b), .75 * np.clip(k, 0, 1)); save(name, S, c, np.clip(.36 + .03 * s, .28, .46), .00009 * ridge, about="Garden hose, u along it, v once around")


def fins(N=1024, S=.08, n=40):
    """The aluminum coil at the back of a heat pump: thin upright fins with dark gaps and the bends of the copper tubes behind them."""
    r = np.random.default_rng(3); y, x = np.mgrid[0:N, 0:N] / N; p = (x * n + .06 * noisy(r, (N, N), (60, 4))) % 1; edge = np.exp(-((p - .5) / .13) ** 2); tone = r.normal(0, .12, n)[np.floor(x * n).astype(int) % n]; c = mix(np.broadcast_to(lin("#1c1d1e"), (N, N, 3)), lin("#a9acae"), edge * np.exp(tone) * .8); tube = np.exp(-((((y * 3.2 + .3) % 1.0667) - .5) / .13) ** 2) * 0
    save("coil-fins-aluminum", (S, S), c, np.clip(.62 - .22 * edge, .3, .7), .0011 * edge, metallic=.35, about="Fins of an outdoor coil, upright along v")


def lava(N=1024, S=.12):
    r = np.random.default_rng(9); big, fine = noisy(r, (N, N), (9, 9)), noisy(r, (N, N), (2.5, 2.5)); holes = np.clip(big - .55, 0, 1.2) + .5 * np.clip(noisy(r, (N, N), (4, 4)) - 1.0, 0, 1.5); c = lin("#38322f") * np.exp(.16 * noisy(r, (N, N), (60, 60)) + .10 * fine - .95 * holes)[..., None]; c = mix(c, lin("#5a3f35"), .30 * step(.4, 2, noisy(r, (N, N), (40, 40))))
    save("stone-lava-dark", (S, S), c, np.clip(.88 + .03 * fine, .75, .97), .0003 * fine * .3 - .0012 * holes, about="Dark porous lava rock")


def solar(N=512, S=.10):
    """A dark blue cell cut to eight sides under glass, with fine silver lines, in a black disc. Printed once."""
    y, x = np.mgrid[0:N, 0:N] / N - .5; a, b = np.abs(x), np.abs(y); q = np.maximum(np.maximum(a, b) / .40, (a + b) / .60); cell = 1 - step(.985, 1.0, q); r = np.random.default_rng(2)
    c = mix(np.broadcast_to(lin("#0d0e10"), (N, N, 3)), lin("#141f3a") * np.exp(.10 * noisy(r, (N, N), (14, 14)))[..., None], cell); fine = np.exp(-((((y * 26) % 1) - .5) / .045) ** 2); bus = np.exp(-((a - .15) / .006) ** 2); c = mix(c, lin("#8d949c"), cell * np.clip(.30 * fine + .8 * bus, 0, 1)); save("solar-cell-dark", (S, S), c, None, None, roughness=.07, about="Small solar cell under glass, printed once")


def clay(N=1024, S=.24):
    """Fired clay: soft clouds, faint rings from the wheel along u, and fine grit."""
    r = np.random.default_rng(12); y = np.mgrid[0:N, 0:N][0] / N; cloud, mid, fine = noisy(r, (N, N), (70, 90)), noisy(r, (N, N), (9, 30)), noisy(r, (N, N), (1.3, 1.3)); rings = noisy(r, (N, 1), (5, 0.01)); pits = np.clip(noisy(r, (N, N), (2.2, 2.2)) - 2.3, 0, 1)
    c = lin("#b4694c") * np.exp(.055 * cloud + .045 * mid + .035 * fine + .02 * rings - .25 * pits)[..., None]; c = mix(c, lin("#c98f74"), .16 * step(.6, 2.2, cloud + .4 * mid)); save("terracotta-clay", (S, S), c, np.clip(.82 + .04 * mid, .7, .93), .000035 * fine + .00006 * rings - .0003 * pits, about="Orange fired clay of a flower pot, wheel rings along u")


ALL = {"terracotta-clay": clay, "wicker-resin-brown": weave, "wicker-wrap-brown": wrap, "poly-lumber-brown": lumber, "coil-fins-aluminum": fins, "stone-lava-dark": lava, "solar-cell-dark": solar,
       "cloth-canvas-sky": lambda: canvas("cloth-canvas-sky", "#5795d0", about="Sky blue outdoor cushion cloth", roughness=.80, sheen=.08, sheen_color="#cfe2f4", sheen_roughness=.5),
       "cloth-canvas-coral": lambda: canvas("cloth-canvas-coral", "#de7362", about="Coral red cloth of a patio umbrella", roughness=.78, sheen=.08, sheen_color="#ffd9cc", sheen_roughness=.5, translucency=.16),
       "hose-green-teal": lambda: hose("hose-green-teal", "#0d5a49", "#1d7a63"), "hose-green-dark": lambda: hose("hose-green-dark", "#1c3a2b", "#48705a"),
       **{k: (lambda k=k, v=v: coat(k, *v[:-1], **v[-1])) for k, v in PAINTS.items()}}
for name in ONLY or ALL: ALL[name]()
