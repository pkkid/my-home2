"""Makes the textures: brushed-on satin paint over iron bar. uv run --with numpy --with pillow make.py"""
import numpy as np, pathlib
from PIL import Image
N, out, rng = 512, pathlib.Path(__file__).parent, np.random.default_rng(4)
f = np.fft.fftfreq(N) * N; R = np.hypot(*np.meshgrid(f, f))
def noise(lo, hi):                                         # soft noise that repeats, between two sizes
    a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(R / hi) ** 2) * (1 - np.exp(-(R / lo) ** 2))).real
    return a / a.std()
h = noise(3, 14) * 0.7 + noise(20, 60) * 0.35 + noise(80, 200) * 0.08
gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); k = 0.45
n = np.dstack([-gx * k, gy * k, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(out / "normal.png")
r = np.clip(0.45 + noise(2, 10) * 0.16 + noise(30, 120) * 0.07, 0, 1); Image.fromarray((r * 255).astype(np.uint8)).save(out / "roughness.png")
