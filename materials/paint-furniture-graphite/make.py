"""Plain finishes of the office, and woods and velvet stained from materials we already have.

    uv run -q --with pillow --with numpy --with scipy materials/paint-furniture-graphite/make.py [id ...]"""
import json, math, pathlib, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parents[1]; WANT = sys.argv[1:]; ME = "materials/paint-furniture-graphite/make.py"; N = 512
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); hx = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255); srgb = lambda a: (lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055))(np.clip(a, 0, 1))
def noise(shape, sigma, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode="wrap"); return a / a.std()
def img(a, path, q=92): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=q, subsampling=0)
def normal(h, size, path):
    H, W = h.shape; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / (size[0] / W), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / (size[1] / H); n = np.dstack([-gx, gy, np.ones_like(h)]); img(n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, path)
def write(mid, about, size, source, lic, **k): (ROOT / mid / "material.json").write_text(json.dumps({"id": mid, "about": about, "source": source, "license": lic, "size_m": size, **k}, indent=2) + "\n"); print(mid)
def wanted(mid): (ROOT / mid).mkdir(exist_ok=True) if not WANT or mid in WANT else None; return not WANT or mid in WANT


def plain(mid, about, color, rough, size=.2, grain=1.6, depth=6e-6, seed=1, **k):
    """One color with the fine unevenness that spraying or molding leaves."""
    if not wanted(mid): return
    h = noise((N, N), grain, seed) * .7 + noise((N, N), grain * 6, seed + 1) * 1.2; normal(h * depth, [size, size], ROOT / mid / "normal.jpg"); img(.5 + .16 * noise((N, N), 30, seed + 2) + .05 * noise((N, N), 3, seed + 3), ROOT / mid / "roughness.jpg")
    write(mid, about, [size, size], f"drawn by {ME}", "made for this project", color=color, roughness_range=rough, normal_strength=.6, **k, files={"normal": "normal.jpg", "roughness": "roughness.jpg"})


def filament(mid, about, color, rough):
    """Plastic strand wound on a spool: 1.75 mm rows across v, with a slight silk shine."""
    if not wanted(mid): return
    R = 16; y, x = np.mgrid[0:N, 0:N] / N; w = .06 * noise((N, N), (4, 40), 3); r = np.random.default_rng(4).normal(size=R); t = (y * R + w) % 1; row = np.floor(y * R + w).astype(int) % R; h = np.sqrt(np.clip(1 - ((t - .5) / .5) ** 2, 0, 1))
    c = hx(color) * (.55 + .45 * h ** .7)[..., None] * np.exp(.05 * r[row] + .03 * noise((N, N), (2, 60), 5))[..., None]; img(srgb(c), ROOT / mid / "color.jpg"); size = [.05, .0175 * 1.6]; normal(h * .0006, size, ROOT / mid / "normal.jpg")
    write(mid, about, size, f"drawn by {ME}", "made for this project", roughness=rough, normal_strength=.8, files={"color": "color.jpg", "normal": "normal.jpg"})


def dyed(mid, about, base, color, keep=.5, contrast=1.0, **k):
    """A copy of one of our textures in another color."""
    if not wanted(mid): return
    s = json.loads((ROOT / base / "material.json").read_text()); a = lin(np.asarray(Image.open(ROOT / base / s["files"]["color"]).convert("RGB"), float) / 255); m = a.mean((0, 1)); l = (a @ [.2126, .7152, .0722]) / (m @ [.2126, .7152, .0722]); hue = (a / m) / np.maximum((a / m).mean(2, keepdims=True), 1e-6)
    c = hx(color) * (np.clip(l, .05, 4) ** contrast)[..., None] * hue ** keep; c *= hx(color) / c.mean((0, 1)); img(srgb(c), ROOT / mid / "color.jpg")
    for f in ("normal", "roughness"):
        if f in s["files"]: (ROOT / mid / s["files"][f]).write_bytes((ROOT / base / s["files"][f]).read_bytes())
    write(mid, about, s["size_m"], f"{s['source'].split(',')[0]}, stained by {ME}", s["license"], **{x: s[x] for x in ("roughness", "roughness_range", "normal_strength") if x in s} | k, files={**s["files"], "color": "color.jpg"})


def pegboard():
    """Black plastic pegboard: upright slots 5 x 15 mm, 40 mm apart, every other row moved by half."""
    mid = "pegboard-black-slots"
    if not wanted(mid): return
    y, x = np.mgrid[0:N, 0:N] / N * .04; d = np.full((N, N), 1.0)
    for cx, cy in ((.01, .01), (.03, .03)):
        px = (x - cx + .02) % .04 - .02; py = (y - cy + .02) % .04 - .02; d = np.minimum(d, np.hypot(px, np.maximum(np.abs(py) - .005, 0)) - .0026)
    inside = 1 / (1 + np.exp(d / .00012)); h = -np.clip(-(d - .0006) / .0012, 0, 1) * .0009; c = hx("#1a1a1b") * (1 - inside)[..., None] + hx("#040404") * inside[..., None]; img(srgb(c), ROOT / mid / "color.jpg"); normal(h + noise((N, N), 1.5, 9) * 3e-6, [.04, .04], ROOT / mid / "normal.jpg"); img(.45 + .45 * inside + .05 * noise((N, N), 4, 8), ROOT / mid / "roughness.jpg")
    write(mid, "Black plastic pegboard with upright slots", [.04, .04], f"drawn by {ME}", "made for this project", roughness_range=[.3, .95], normal_strength=1.0, files={"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"})


def deskmat():
    """A dark violet gray mat with an original pattern: soft wave lines and two leaping fish as plain shapes. One picture, 0.80 x 0.30 m."""
    from PIL import ImageDraw
    mid = "mat-desk-wave"
    if not wanted(mid): return
    W, H, Q = 2048, 768, 2; im = Image.new("L", (W * Q, H * Q), 0); d = ImageDraw.Draw(im); m = W * Q / .80
    def fish(cx, cy, a, s):
        body = [(s * (t - .5), s * .19 * math.sin(math.pi * t ** .75) * (1 if t < 1 else 0)) for t in np.linspace(0, 1, 30)]; pts = body + [(x, -y * .8) for x, y in body[::-1]]
        shapes = [pts, [(s * .44, 0), (s * .78, s * .20), (s * .66, s * .02), (s * .80, -s * .16)], [(-s * .12, s * .12), (s * .06, s * .36), (s * .12, s * .12)], [(-s * .10, -s * .10), (s * .10, -s * .28), (s * .08, -s * .08)]]
        for p in shapes:
            q = [((cx + (x * math.cos(a) - (y + .12 * x * x / s) * math.sin(a))) * m, H * Q - (cy + (x * math.sin(a) + (y + .12 * x * x / s) * math.cos(a))) * m) for x, y in p]; d.polygon(q, fill=255)
    fish(.085, .055, .35, .062); fish(.70, .235, 2.7, .058); r = np.random.default_rng(3)
    for k in range(11):
        x, y, l = .60 + .012 * k + r.uniform(-.01, .01), .040 + (k % 5) * .011, r.uniform(.02, .07); d.rounded_rectangle([x * m, H * Q - (y + .0045) * m, (x + l) * m, H * Q - y * m], radius=.0022 * m, fill=255)
    a = np.asarray(im.resize((W, H), Image.LANCZOS), float)[..., None] / 255; weave = noise((H, W), .8, 5) * .035 + noise((H, W), 25, 6) * .02; c = (hx("#35303d") * (1 - a) + hx("#b9aeb0") * a) * np.exp(weave)[..., None]; img(srgb(c), ROOT / mid / "color.jpg"); normal(noise((H, W), .9, 5) * 1.2e-5, [.80, .30], ROOT / mid / "normal.jpg")
    write(mid, "Cloth desk mat, dark violet gray with an original fish and wave pattern. One picture", [.80, .30], f"drawn by {ME}", "made for this project", roughness=.88, normal_strength=.7, files={"color": "color.jpg", "normal": "normal.jpg"})


plain("paint-furniture-graphite", "Dark gray lacquered furniture", "#47484a", [.36, .52])
plain("plastic-gray-shell", "Metallic gray molded housing", "#74767a", [.34, .48], metallic=.25, seed=5)
plain("plastic-smoke-dark", "Dark gray see-through plastic, drawn solid", "#1c1d1f", [.06, .16], seed=9, depth=1e-6)
plain("paper-white-roll", "White wrapping paper", "#e4dfd2", [.72, .86], seed=11, depth=1.2e-5)
filament("filament-purple", "Purple printing filament on its spool", "#54349b", .34); filament("filament-gray", "Gray printing filament", "#8b8d90", .4); filament("filament-orange", "Orange printing filament", "#d4601c", .36); filament("filament-green", "Soft green printing filament", "#7f9a7c", .4); filament("filament-red-smoked", "Red filament as it looks behind a smoked lid", "#6a231d", .4); filament("filament-charcoal", "Charcoal printing filament", "#34363a", .4)
dyed("wood-birch-amber", "Birch with an old amber varnish", "wood-boxwood", "#a4642f", contrast=1.35, roughness_range=[.28, .46])
dyed("wood-russet-varnished", "Reddish brown stained and varnished hardwood", "wood-cherry-rubbed", "#5f3423", roughness=.27)
dyed("velvet-black", "Black velvet", "velvet-navy", "#0d0d10", keep=0, sheen=.10, sheen_color="#5a5a66", sheen_roughness=.35)
pegboard(); deskmat()
