"""Draws the cloths of a made bed: gray cotton sateen, white percale, gray plush fleece with a brushed nap, and black ticking for a bed deck.
All repeat without a seam.
    uv run -q --with numpy --with pillow materials/fabric-sateen-gray/make.py
"""
import json, pathlib
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
MADE = {"source": "made for this project (materials/fabric-sateen-gray/make.py)", "license": "Original work"}


def noise(N, low, high, rng, aspect=1.0):
    """Repeating noise with details between N/high and N/low pixels. aspect > 1 stretches it along x."""
    f = np.fft.fftfreq(N) * N; fx, fy = np.meshgrid(f, f); r = np.hypot(fx * aspect, fy) + 1e-9
    a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(r / high) ** 2) * (1 - np.exp(-(r / low) ** 2))).real; return a / a.std()


def rgb(hexcode): return np.array([int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)]) ** 2.2


def save(name, color, light, height, strength, spec, rough=None, tint=None):
    out = ROOT / name; out.mkdir(exist_ok=True); c = (light / light.mean())[..., None] * rgb(color)
    if tint is not None: c = c * tint
    Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)).save(out / "color.jpg", quality=92)
    h = height * strength; gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).round().astype(np.uint8)).save(out / "normal.jpg", quality=92); files = {"color": "color.jpg", "normal": "normal.jpg"}
    if rough is not None: Image.fromarray((np.clip(rough, 0, 1) * 255).round().astype(np.uint8)).save(out / "roughness.jpg", quality=90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": name, **MADE, **spec, "files": files}, indent=2) + "\n")


def weave(N, count, float_, rng, vary):
    """float_ 1: plain weave. More: sateen, the yarn along y passes over that many before it dives. Returns height and tone."""
    y, x = np.mgrid[0:N, 0:N]; p = N / count; i, j = (x / p).astype(int) % count, (y / p).astype(int) % count; a, b = (x / p) % 1 * 2 - 1, (y / p) % 1 * 2 - 1
    warp, weft = np.sqrt(np.clip(1 - (a * .92) ** 2, 0, 1)), np.sqrt(np.clip(1 - (b * .92) ** 2, 0, 1)); k = float_ + 1
    dive = ((i * 2 + j) % k == 0) if float_ > 1 else ((i + j) % 2 == 0); h = np.where(dive, .55 * weft, warp * (1 if float_ > 1 else 1)); ya, yb = rng.normal(size=count), rng.normal(size=count)
    return h, 1 + vary * np.where(dive, yb[j], ya[i]) + (h - h.mean()) * .10


def main():
    rng = np.random.default_rng(11); N = 1024
    h, t = weave(N, 256, 4, rng, .010); m = noise(N, 1, 6, rng)
    save("fabric-sateen-gray", "#8f8c8d", t * (1 + .012 * m), h, .45, {"color": "#ffffff", "size_m": [.13, .13], "roughness": .50, "normal_strength": .35, "sheen": .22, "sheen_color": "#e4e0de", "sheen_roughness": .38, "texels_per_m": 7876, "about": "Fine gray cotton sateen with a soft shine"})
    h, t = weave(N, 256, 1, rng, .012)
    save("fabric-percale-white", "#e3e1dc", t * (1 + .008 * noise(N, 1, 6, rng)), h, .5, {"color": "#ffffff", "size_m": [.13, .13], "roughness": .72, "normal_strength": .4, "sheen": .08, "sheen_color": "#ffffff", "sheen_roughness": .5, "translucency": .06, "texels_per_m": 7876, "about": "Plain white bed linen"})
    # plush: short dense hair. The nap lies this way and that where hands brushed it, which shows as lighter and darker clouds
    N = 2048; nap = .55 * noise(N, 2, 6, rng, 1.6) + .45 * noise(N, 6, 20, rng, 1.3); nap = np.tanh(nap * .7); hair = noise(N, 200, 700, rng, .45); lock = noise(N, 60, 200, rng, .5)
    save("plush-gray-brushed", "#88868c", 1 + .10 * nap + .06 * hair + .03 * lock, .55 * hair + .35 * lock + 1.2 * noise(N, 5, 18, rng, 1.3), .10, {"color": "#ffffff", "size_m": [.9, .9], "roughness": .95, "normal_strength": .55, "sheen": .8, "sheen_color": "#dedce2", "sheen_roughness": .34, "texels_per_m": 2275, "about": "Smooth gray fleece blanket, the nap brushed in soft clouds"})
    N = 1024; h, t = weave(N, 128, 1, rng, .05)
    save("fabric-ticking-black", "#17171a", t * (1 + .05 * noise(N, 2, 9, rng)), h, .8, {"color": "#ffffff", "size_m": [.16, .16], "roughness": .84, "normal_strength": .7, "sheen": .12, "sheen_color": "#8a8a92", "sheen_roughness": .5, "texels_per_m": 6400, "about": "Coarse black cloth on a bed deck"})


main()
