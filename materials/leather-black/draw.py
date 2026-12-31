"""Draws the soft black leatherette of the massage chair: fine pebbled grain with a few longer creases. Repeats without a seam.
uv run -q --with numpy --with scipy --with pillow materials/leather-black/draw.py"""
import pathlib, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).parent; N, SIZE = 2048, 0.18; rng = np.random.default_rng(7)

def cloud(cells, seed):                                   # smooth noise that repeats, from -1 to 1
    r = np.random.default_rng(seed); a = gaussian_filter(r.standard_normal((N, N)), N / cells / 2.5, mode="wrap"); return a / np.abs(a).max()

yy, xx = np.mgrid[0:N, 0:N] / N
warp = 0.004; px, py = (xx + warp * cloud(26, 1)) % 1, (yy + warp * cloud(26, 2)) % 1
def pebbles(count, seed):                                 # rounded cells with narrow valleys between them
    r = np.random.default_rng(seed); g = int(count ** 0.5); base = np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2)
    pts = ((base + r.uniform(0.05, 0.95, base.shape)) / g) % 1; tree = cKDTree(pts, boxsize=1)
    d, _ = tree.query(np.stack([px.ravel(), py.ravel()], 1), k=2, workers=8); d = d * g; gap = (d[:, 1] - d[:, 0]).reshape(N, N)
    return np.clip(gap / 0.45, 0, 1) ** 0.6
h = 0.75 * gaussian_filter(pebbles(150 ** 2, 3), 1.4, mode="wrap") + 0.45 * gaussian_filter(pebbles(52 ** 2, 4), 3, mode="wrap") * (0.55 + 0.45 * cloud(9, 5))
h = gaussian_filter(h, 0.8, mode="wrap") + 0.12 * cloud(300, 6)
depth = 0.00006 * h; k = N / SIZE                         # meters
dx, dy = (np.roll(depth, -1, 1) - np.roll(depth, 1, 1)) * k / 2, (np.roll(depth, 1, 0) - np.roll(depth, -1, 0)) * k / 2
n = np.stack([-dx, -dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
hh = (h - h.min()) / (h.max() - h.min())
Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(HERE / "normal.jpg", quality=94)
Image.fromarray(np.clip((0.50 - 0.30 * (hh - 0.5) + 0.22 * cloud(7, 8) + 0.10 * cloud(40, 9)) * 255, 0, 255).astype(np.uint8)).convert("RGB").save(HERE / "roughness.jpg", quality=92)
base = np.array([0x17, 0x17, 0x18]); v = 0.86 + 0.18 * hh + 0.06 * cloud(5, 10)
Image.fromarray(np.clip(base * v[..., None], 0, 255).astype(np.uint8)).save(HERE / "color.jpg", quality=94)
