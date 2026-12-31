"""Paints the bark of the peeling tree: thin plates that flake off and leave cream, tan, and gray patches.

    uv run --with numpy --with scipy --with opencv-python-headless materials/bark-stewartia/make.py
"""
import pathlib
import cv2, numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).parent; N, SIZE = 2048, 0.9; rng = np.random.default_rng(6)
fy, fx = np.meshgrid(np.fft.fftfreq(N, SIZE / N), np.fft.fftfreq(N, SIZE / N), indexing="ij")


def noise(cm, wide=1.0, soft=2.2, seed=None):
    """Smooth noise that repeats without a seam. cm: size of its patches, wide: stretched sideways."""
    r = rng if seed is None else np.random.default_rng(seed); f = np.hypot(fx * wide, fy) * cm / 100
    a = np.fft.ifft2(np.fft.fft2(r.normal(size=(N, N))) * f * np.exp(-f * soft) / (1 + f ** 3)).real; return (a - a.mean()) / a.std()


lin = lambda h: (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2
warp = [noise(1.6) * 7 + noise(0.5) * 2.2 for _ in range(2)]; yy, xx = np.mgrid[0:N, 0:N]
ragged = lambda a: ndimage.map_coordinates(a, [yy + warp[0], xx + warp[1]], order=1, mode="wrap")
# Newest skin first. Each older plate lies on top of it, so its edge casts a thin dark line.
color = np.ones((N, N, 3)) * lin("#cbbc98"); height = np.zeros((N, N))
soft = noise(9)[..., None]; color *= 1 + 0.06 * soft; color = color * (1 - 0.35 * np.clip(noise(6, 0.8)[..., None], 0, 1)) + lin("#c9a572") * 0.35 * np.clip(noise(6, 0.8, seed=3)[..., None], 0, 1)
for tone, share, cm, wide, rise in (("#bda67e", 0.36, 8, 0.8, 0.4), ("#a9977a", 0.30, 7, 0.75, 0.5), ("#8b7f66", 0.21, 6, 0.8, 0.7), ("#6e6552", 0.10, 5, 0.75, 0.8), ("#5b5347", 0.03, 3.2, 0.8, 0.8)):
    f = ragged(noise(cm, wide) + 0.35 * noise(2)); on = f > np.quantile(f, 1 - share); inside = ndimage.distance_transform_edt(np.pad(on, 64, mode="wrap"))[64:-64, 64:-64]
    k = np.clip(inside / 2.2, 0, 1); c = lin(tone) * (1 + 0.10 * noise(2.5)[..., None] + 0.05 * noise(0.6)[..., None]); rim = np.exp(-inside / 5) * on
    color = color * (1 - k[..., None]) + c * k[..., None] * (1 - 0.22 * rim[..., None]); height += k * rise * (1 + 0.5 * np.exp(-inside / 9))
    out = ndimage.distance_transform_edt(np.pad(~on, 64, mode="wrap"))[64:-64, 64:-64]; color *= (1 - 0.30 * np.exp(-out / 3.0) * ~on)[..., None]
lines = noise(0.9, 0.12); fine = noise(0.35); color *= (1 + 0.035 * lines + 0.03 * fine)[..., None]; height += 0.05 * lines + 0.04 * fine + 0.25 * noise(5)
pores = noise(0.7, 0.35); color *= (1 - 0.35 * np.clip(pores - 2.6, 0, 1))[..., None]
h = ndimage.gaussian_filter(height, 0.8, mode="wrap") * 0.0007 / (SIZE / N)                     # a plate is well under a millimeter thick
dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda name, a: cv2.imwrite(str(HERE / name), np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)[..., ::-1] if a.ndim == 3 else np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
save("color.jpg", np.clip(color * 0.86, 0, 1) ** (1 / 2.2)); save("normal.jpg", n * 0.5 + 0.5); save("roughness.jpg", np.clip(0.72 + 0.05 * noise(3) + 0.03 * fine, 0, 1))
