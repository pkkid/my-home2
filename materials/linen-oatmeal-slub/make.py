"""Weaves plain cloth with uneven yarn and makes textures from it. Repeats without a seam.
    uv run --with numpy --with pillow make.py            all cloths of this family
"""
import numpy as np, pathlib, json
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
def smooth1(n, width, rng):                                # soft repeating noise along one line
    f = np.fft.rfftfreq(n) * n; a = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * np.exp(-(f * width / n) ** 2 * 5), n); return a / a.std()
def yarns(N, count, slub, wander, rng):
    """For every pixel: position across its yarn (-1 to 1), a number per yarn, and how thick the yarn is there."""
    x = np.arange(N); across = np.zeros((N, N)); idx = np.zeros((N, N), int); thick = np.zeros((N, N)); pitch = N / count
    off = np.stack([smooth1(N, N / 6, rng) for _ in range(8)]); T = np.stack([1 + slub * np.clip(smooth1(N, N / 14, rng), -1, 3) for _ in range(count)])
    base = rng.normal(0, 0.10, count)
    for y in range(N):
        c = x / pitch + wander * off[(x * 8 // N) % 8, y] * 0.0 + wander * np.interp(np.arange(N), np.arange(8) * N / 8, off[:, y], period=N)
        i = np.floor(c).astype(int) % count; across[y] = (c - np.floor(c)) * 2 - 1; idx[y] = i; thick[y] = T[i, y] + base[i]
    return across, idx, thick
def cloth(name, N, warp, weft, slub, color, vary, bump, seed, wander=0.12, hole=0.35):
    rng = np.random.default_rng(seed); out = ROOT / name
    a, i, ta = yarns(N, warp, slub, wander, rng); b, j, tb = yarns(N, weft, slub, wander, rng); b, j, tb = b.T, j.T, tb.T
    round_ = lambda t, k: np.sqrt(np.clip(1 - (t / np.clip(k, 0.45, 1.6)) ** 2, 0, 1))
    ha, hb = round_(a, ta), round_(b, tb); over = ((i + j) % 2) * 2 - 1          # plain weave, one over, one under
    wave_a, wave_b = 0.5 + 0.5 * over * np.cos(b * np.pi / 2), 0.5 - 0.5 * over * np.cos(a * np.pi / 2)
    top = np.maximum(ha * (0.45 + 0.55 * wave_a), hb * (0.45 + 0.55 * wave_b)); gap = np.maximum(ha, hb) < 0.18
    use = ha * (0.45 + 0.55 * wave_a) > hb * (0.45 + 0.55 * wave_b)
    ya, yb = rng.normal(0, 1, warp), rng.normal(0, 1, weft); tone = np.where(use, ya[i], yb[j]) * vary + np.where(use, ta, tb) * vary * 0.8
    f = np.fft.fftfreq(N) * N; R = np.hypot(*np.meshgrid(f, f)); fine = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(R / (N / 5)) ** 2)).real; fine /= fine.std()
    light = 1 + tone + fine * vary * 0.35 + (top - top.mean()) * 0.28; light[gap] *= 1 - hole; light = np.clip(light, 0.35, 1.5)
    want = np.array([int(color[k:k + 2], 16) / 255 for k in (1, 3, 5)]) ** 2.2; warm = np.dstack([np.ones_like(light) + tone * 0.10, np.ones_like(light), 1 - tone * 0.18])
    c = light[..., None] / light.mean() * want * warm; Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)).save(out / "color.jpg", quality=92)
    h = top * bump; gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(out / "normal.jpg", quality=92)
if __name__ == "__main__":
    # name, pixels, yarns each way, slub, color
    cloth("linen-oatmeal-slub", 2048, 330, 300, 0.22, "#c9b8a0", 0.085, 1.1, 1)          # 0.40 m wide: 1.2 to 1.3 mm yarn
    cloth("fabric-shade-tan", 1024, 200, 200, 0.10, "#cfb698", 0.035, 0.9, 2)            # 0.10 m: 0.5 mm yarn
    cloth("fabric-shade-cream", 1024, 180, 180, 0.14, "#dccdb6", 0.035, 0.9, 3)          # 0.12 m
