"""Small painted, plated, and glass surfaces with soft unevenness. uv run --with numpy --with pillow make.py"""
import numpy as np, pathlib
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; N = 512; f = np.fft.fftfreq(N) * N; X, Y = np.meshgrid(f, f)
def noise(rng, ax, ay=None):
    a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(X / ax) ** 2 - (Y / (ay or ax)) ** 2)).real; return a / a.std()
def save(name, file, a): Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(ROOT / name / file, quality=93)
def normal(name, h):
    gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, "normal.jpg", n * 0.5 + 0.5)
mix = lambda a, b, k: np.array(a) * (1 - k[..., None]) + np.array(b) * k[..., None]
r = np.random.default_rng(1); streak = noise(r, 60, 3); spots = noise(r, 26, 9); fine = noise(r, 90)       # cream gold leaf, rubbed through to brown
rub = np.clip((streak * 0.85 + spots * 0.55 - 0.70) * 0.55, 0, 1); c = mix([0.84, 0.72, 0.54], [0.30, 0.20, 0.13], rub * 0.8) * (1 + 0.05 * fine + 0.075 * streak)[..., None]
save("metal-gold-distressed", "color.jpg", c); save("metal-gold-distressed", "roughness.jpg", 0.35 + rub * 0.5 + 0.05 * fine); normal("metal-gold-distressed", fine * 0.12 - rub * 0.6)
r = np.random.default_rng(2); a, b = noise(r, 14), noise(r, 60)                                          # dark brown bronze
save("metal-bronze-dark", "color.jpg", mix([0.120, 0.096, 0.088], [0.158, 0.120, 0.102], np.clip(0.4 + a * 0.22, 0, 1)) * (1 + 0.04 * b)[..., None]); save("metal-bronze-dark", "roughness.jpg", 0.5 + a * 0.12 + b * 0.05); normal("metal-bronze-dark", b * 0.10 + a * 0.2)
r = np.random.default_rng(3); save("metal-nickel-polished", "roughness.jpg", 0.4 + noise(r, 6) * 0.14 + noise(r, 40) * 0.05)
r = np.random.default_rng(4); s = noise(r, 4, 3) + 0.7 * noise(r, 9, 5); vein = np.exp(-(s * 2.4) ** 2)     # cream alabaster glass, faint cloudy swirl
save("glass-frosted-cream", "color.jpg", mix([0.915, 0.865, 0.775], [0.955, 0.925, 0.865], np.clip(0.5 + 0.35 * noise(r, 5), 0, 1)) * (1 - 0.012 * vein)[..., None])
r = np.random.default_rng(5); a = noise(r, 60) * 0.5 + noise(r, 25) * 0.4; save("enamel-white-warm", "roughness.jpg", 0.5 + noise(r, 10) * 0.13 + noise(r, 40) * 0.05); normal("enamel-white-warm", a * 0.14)   # sprayed enamel, slight orange peel
