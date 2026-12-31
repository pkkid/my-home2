"""Shared tools for the scripts that make building surfaces (materials/<id>/make.py): noise that wraps around, a different piece of
stone or wood for every tile or board, and saving. Heights are meters, colors sRGB from 0 to 1. The first row of a picture is the top (v = 1)."""
import json, pathlib, urllib.request
import cv2, numpy as np
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parents[2]; CACHE = ROOT / "build/floor"
MIX = np.array([1, 1, 1], np.float32)


def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def lin(c): return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
def srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, k): k = np.asarray(k, np.float32)[..., None]; return a * (1 - k) + b * k


def ramp(x, stops, soft=False):
    """Colors along a line of (value, "#hex") stops."""
    at = [a for a, _ in stops]
    if soft: m, r = (at[0] + at[-1]) / 2, (at[-1] - at[0]) / 2; x = m + r * np.tanh((x - m) / r)      # tails bend in, so no flat patches appear at the ends
    c = np.array([rgb(h) for _, h in stops]); return np.dstack([np.interp(x, at, c[:, k]) for k in range(3)]).astype(np.float32)


def cloud(shape, k, seed, big, small, slope=1.0, stretch=1.0, turn=0.0):
    """Noise that wraps. Features from `big` down to `small` meters, k pixels per meter. slope 0 gives all sizes the same weight, 2 mostly big ones.
    stretch makes it longer along `turn` degrees (0: along u)."""
    H, W = shape; f = np.fft.rfft2(np.random.default_rng(seed).standard_normal(shape).astype(np.float32)); fy = np.fft.fftfreq(H)[:, None] * k; fx = np.fft.rfftfreq(W)[None] * k
    a = np.radians(turn); u, v = fx * np.cos(a) - fy * np.sin(a), fx * np.sin(a) + fy * np.cos(a); r = np.hypot(u * stretch ** 0.5, v / stretch ** 0.5); r[0, 0] = 1e-6
    f *= r ** (-slope / 1.0) * np.exp(-(r * small) ** 2) * (1 - np.exp(-(r * big) ** 2)); f[0, 0] = 0
    n = np.fft.irfft2(f, s=shape).astype(np.float32); return n / n.std()


def at(field, y, x):
    return cv2.remap(np.pad(field, ((0, 1), (0, 1)) + ((0, 0),) * (field.ndim - 2), mode="wrap").astype(np.float32), (x % field.shape[1]).astype(np.float32), (y % field.shape[0]).astype(np.float32), cv2.INTER_LINEAR)


def grid(shape, nx, ny, shift=0.0):
    """Tiles in a grid: per pixel the column, row, and distance in pixels to the left and top edge of its tile. shift moves every other row."""
    H, W = shape; y, x = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5; py, px = H / ny, W / nx; row = np.minimum((y / py).astype(int), ny - 1); xs = (x + (row % 2) * shift * px) % W; col = np.minimum((xs / px).astype(int), nx - 1)
    return col, row, xs - col * px, y - row * py, px, py


def pieces(fields, col, row, nx, ny, seed, turns=(0,)):
    """Gives every tile its own part of each picture in fields, sometimes turned by quarter turns or mirrored."""
    rng = np.random.default_rng(seed); n = nx * ny; i = row * nx + col; H, W = fields[0].shape[:2]; oy, ox = rng.uniform(0, H, n), rng.uniform(0, W, n); t = rng.choice(turns, n); m = rng.choice((-1, 1), n)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); c, s = np.cos(np.radians(t)), np.sin(np.radians(t)); x = x * m[i]
    yy, xx = x * s[i] + y * c[i] + oy[i], x * c[i] - y * s[i] + ox[i]; return [at(f, yy, xx) for f in fields]


def each(n, seed, *shape): return np.random.default_rng(seed).standard_normal((n, *shape)).astype(np.float32)


def rounded(u, v, w, h, r):
    """Distance in pixels inside a rounded rectangle of w x h whose corner is at 0, 0. Negative outside."""
    qx, qy = np.abs(u - w / 2) - w / 2 + r, np.abs(v - h / 2) - h / 2 + r; return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def relief(height, k, soft=0.5):
    """OpenGL style bump directions from heights in meters."""
    h = ndimage.gaussian_filter(height.astype(np.float32), soft, mode="wrap") * k if soft else height * k
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; n = np.dstack([-gx, gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True)


def hollow(height, k, radius):
    """How deep a spot lies below its surroundings, for dirt and shade in narrow joints."""
    return np.clip((ndimage.gaussian_filter(height, radius * k, mode="wrap") - height), 0, None)


def veneer(name, size=1.0, k=1000, drift=(60, 200)):
    """A CC0 wood veneer by Poly Haven as plain grain: mean 0, spread 1, k pixels per meter. Downloaded once into build/floor/."""
    CACHE.mkdir(parents=True, exist_ok=True); f = CACHE / f"{name}.jpg"
    if not f.exists():
        get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read(); f.write_bytes(get(json.loads(get(f"https://api.polyhaven.com/files/{name}"))["Diffuse"]["2k"]["jpg"]["url"]))
    a = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY).astype(np.float32); a -= ndimage.gaussian_filter(a, drift, mode="wrap"); a = cv2.resize(a, (round(k * size),) * 2, interpolation=cv2.INTER_AREA); return a / a.std()


def save(mid, color, normal, rough, size, note, source="made for this project", license="Original work", texels=None, **more):
    d = ROOT / "materials" / mid; d.mkdir(exist_ok=True); w = lambda f, a: cv2.imwrite(str(d / f), a, [cv2.IMWRITE_JPEG_QUALITY, 93]); rng = np.random.default_rng(1)
    b = lambda a: np.clip(a * 255 + rng.uniform(0, 1, a.shape), 0, 255).astype(np.uint8)                # a little noise instead of steps
    w("color.jpg", b(color[..., ::-1])); w("normal.jpg", ((normal * 0.5 + 0.5)[..., ::-1] * 255 + 0.5).astype(np.uint8)); w("roughness.jpg", b(np.clip(rough, 0.02, 1)))
    spec = {"id": mid, "note": note + f". Made by materials/{mid}/make.py", "source": source, "license": license, "size_m": [round(float(s), 4) for s in size], **({"texels_per_m": texels} if texels else {}), **more, "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}
    (d / "material.json").write_text(json.dumps(spec, indent=2) + "\n"); m = srgb(lin(color).mean((0, 1))); print(mid, "mean color #" + "".join(f"{int(v * 255 + 0.5):02x}" for v in m), "roughness", round(float(rough.mean()), 3))
