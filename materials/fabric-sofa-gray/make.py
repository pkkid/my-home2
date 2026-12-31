"""Draws the sofa cloth after the owner's close photo: a herringbone tweed, beige threads up and down, charcoal and navy ones across.

    uv run -q --with pillow --with numpy --with scipy materials/fabric-sofa-gray/make.py

Every thread is drawn: it goes over and under, changes thickness, and its color drifts between light, dark, warm, and cool along
its length. The picture repeats after 0.6 m in both directions without a seam."""
import pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = pathlib.Path(__file__).parent; N, SIZE = 2048, 0.6; rng = np.random.default_rng(11)
WARP, WEFT, COLUMN = 576, 500, 24         # threads across the tile, about 1.1 and 1.2 mm apart, and how many make one column of the herringbone
MEAN = "#79736d"


def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def noise(shape, sigma, seed):             # smooth noise that wraps around, about -1..1
    a = gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode="wrap"); return a / a.std()


def threads(count, seed, palette, chance):
    """Color, thickness, and height of a set of threads running along the second axis. Returns arrays count x N."""
    r = np.random.default_rng(seed); base = r.choice(len(palette), size=count, p=chance)
    drift = noise((count, N), (0, 22), seed + 1) * .8 + noise((count, N), (0, 7), seed + 2) * .5      # heather: flecks 2 to 15 mm long
    alt = r.choice(len(palette), size=count, p=chance); k = 1 / (1 + np.exp(-(drift - .25) * 4))[..., None]
    col = palette[base][:, None] * (1 - k) + palette[alt][:, None] * k
    col = col * np.exp(.17 * noise((count, N), (0, 5), seed + 3) + .10 * noise((count, N), (0, 40), seed + 5) + .05 * r.normal(size=(count, 1)))[..., None]
    slub = 1 + .16 * noise((count, N), (0, 30), seed + 4) + .07 * noise((count, N), (0, 6), seed + 6)
    return col, slub


pale = np.array([lin(h) for h in ("#b9ab98", "#a99b89", "#c6baa8", "#9c968f", "#8b8078", "#ad9c86", "#71747c")])
dark = np.array([lin(h) for h in ("#34353a", "#2f323a", "#403c3a", "#4c4a4a", "#282a30", "#3d424c", "#5c554e")])
warp_c, warp_s = threads(WARP, 100, pale, [.22, .22, .13, .15, .09, .14, .05]); weft_c, weft_s = threads(WEFT, 200, dark, [.22, .18, .18, .12, .14, .11, .05])
y, x = np.mgrid[0:N, 0:N].astype(float)
wx = noise((N, N), 14, 1) * 1.0 + noise((N, N), 3, 2) * .35; wy = noise((N, N), 14, 3) * 1.0 + noise((N, N), 3, 4) * .35     # threads are never quite straight


def draw(count, u, along, col, slub):
    """u runs across the threads in thread widths."""
    i = np.floor(u).astype(int) % count; f = u - np.floor(u) - .5; a = along.astype(int) % N
    w = slub[i, a]; h = np.sqrt(np.clip(1 - (f / (.56 * np.clip(w, .6, 1.4))) ** 2, 0, 1)); return i, h, col[i, a]


uw, uf = (x + wx) / N * WARP, (y + wy) / N * WEFT
iw, hw, cw = draw(WARP, uw, y, warp_c, warp_s); jf, hf, cf = draw(WEFT, uf, x, weft_c, weft_s)
# Two over, two under, one thread further in every row. The slant turns around from column to column, and the lines break there.
turn = (iw // COLUMN) % 2; step = np.where(turn == 0, iw % COLUMN, COLUMN - 1 - iw % COLUMN) + 2 * turn; up = ((step + jf) % 4 < 2).astype(float)
wave = gaussian_filter(up * 2 - 1, 1.1, mode="wrap")
zw, zf = hw * .7 + wave * .75, hf * .7 - wave * .75
k = 1 / (1 + np.exp(-(zw - zf) * 5)); height = np.maximum(zw, zf); color = cw * k[..., None] + cf * (1 - k[..., None])
fuzz = np.random.default_rng(5).normal(size=(N, N)); fuzz = gaussian_filter(fuzz, (.5, 1.6), mode="wrap") * (1 - k) + gaussian_filter(fuzz, (1.6, .5), mode="wrap") * k; fuzz /= fuzz.std()
height += fuzz * .10
gap = np.clip((height + .1) / 1.1, 0, 1); color = color * (.60 + .40 * gap)[..., None] * np.exp(fuzz * .10)[..., None]   # yarn seen deep between threads is a darker yarn, not a shadow
color *= np.exp(.06 * noise((N, N), 90, 21) + .10 * noise((N, N), 26, 22))[..., None]
lum = color @ [.2126, .7152, .0722]; color = lum[..., None] + (color - lum[..., None]) * 1.05
color = gaussian_filter(color, (.6, .6, 0), mode="wrap"); color *= lin(MEAN) / color.mean((0, 1))      # chenille is fuzzy: no hard thread edges
Image.fromarray((srgb(color) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=93, subsampling=0)

px = SIZE / N; z = gaussian_filter(height, .7, mode="wrap") * .00038
gx, gy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2 / px, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2 / px
n = np.dstack([-gx, gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=93, subsampling=0)
Image.fromarray((np.clip(.86 + .05 * fuzz - .06 * gap, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=90)
