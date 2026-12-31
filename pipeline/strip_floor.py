#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Lays a strip floor as a seamless texture: every board gets its own length, piece of oak, and shade of stain.

    pipeline/strip_floor.py <id>       writes materials/<id>/. The ids are in FLOORS

The grain comes from two CC0 oak veneers by Poly Haven, downloaded into build/floor/ the first time."""
import json, pathlib, sys, urllib.request
import cv2, numpy as np
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent; SRC = ROOT / "build/floor"; SRC.mkdir(parents=True, exist_ok=True)
FLOORS = {
    "floor-oak-dark": dict(board=0.057, rows=48, dark="4a2811", mid="87522c", light="bd7a3c", grain=0.23, tone=0.38, streak=0.15, gap=0.55, rough=0.27, note="Red oak strip, 57 mm, boards along x, dark warm brown stain, semi-gloss. Living room, landing, loft, and upstairs"),
    "floor-laminate-honey": dict(board=0.065, rows=42, dark="8a5630", mid="b9824f", light="d3a06c", grain=0.07, tone=0.30, streak=0.10, gap=0.22, rough=0.33, note="Honey laminate printed as 65 mm strips, almost no grain, satin. Foyer"),
}
ID = sys.argv[1]; F = FLOORS[ID]; BOARD, ROWS, PX = F["board"], F["rows"], 2048; SIZE = BOARD * ROWS; K = PX / SIZE
STAIN = {k: tuple(bytes.fromhex(F[k])) for k in ("dark", "mid", "light")}; rng = np.random.default_rng(11)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)


def oak(name):
    f = SRC / f"{name}.jpg"
    if not f.exists():
        get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()
        f.write_bytes(get(json.loads(get(f"https://api.polyhaven.com/files/{name}"))["Diffuse"]["2k"]["jpg"]["url"]))
    a = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY).astype(np.float32); a -= ndimage.gaussian_filter(a, (60, 200), mode="wrap")
    a = cv2.resize(a, (round(K), round(K)), interpolation=cv2.INTER_AREA); return a / a.std()          # both show 1 m


veneers = [oak("red_oak_veneer"), oak("oak_veneer_05"), oak("red_oak_veneer")[::-1, ::-1]]
grain, tone, seam, tilt, gloss = (np.zeros((PX, PX), np.float32) for _ in range(5)); edges = [round(i * PX / ROWS) for i in range(ROWS + 1)]; before = []
for r in range(ROWS):
    y0, y1 = edges[r], edges[r + 1]
    while True:                                              # joints stay away from those in the row before
        cuts = np.sort(rng.uniform(0, SIZE, rng.integers(3, 6))); gaps = np.diff([*cuts, cuts[0] + SIZE])
        if gaps.min() > 0.3 and gaps.max() < 1.15 and all(abs((a - b + SIZE / 2) % SIZE - SIZE / 2) > 0.13 for a in cuts for b in before): break
    before = cuts
    for a, length in zip(cuts, gaps):
        x0, n = round(a * K), round((a + length) * K) - round(a * K); v = veneers[rng.integers(len(veneers))]; h = y1 - y0
        yy = (rng.integers(0, v.shape[0]) + np.arange(h)[:, None] * rng.uniform(0.75, 1.1)) % v.shape[0]; xx = (rng.integers(0, v.shape[1]) + np.arange(n)[None] * rng.choice([-1, 1])) % v.shape[1]
        piece = ndimage.map_coordinates(v, np.broadcast_arrays(yy, xx), order=1, mode="wrap"); at = (np.arange(n) + x0) % PX
        grain[y0:y1, at] = piece * rng.uniform(0.75, 1.15); tone[y0:y1, at] = np.clip(rng.normal(0, 0.55), -1.1, 1.1); tilt[y0:y1, at] = rng.normal(0, 1); gloss[y0:y1, at] = rng.normal(0, 1)
        seam[y0:y1, x0 % PX] = 1
    seam[y0] = 1
gap = np.maximum(ndimage.gaussian_filter(seam, 0.55, mode="wrap") * 1.9, 0).clip(0, 1)
broad = ndimage.gaussian_filter(rng.normal(0, 1, (PX, PX)).astype(np.float32), (4, 90), mode="wrap"); broad /= broad.std()
g = np.where(grain < 0, grain * 1.25, grain * 0.7)              # stain settles in the pores, so the dark lines get darker
level = np.clip(0.02 + F["tone"] * tone + F["grain"] * g + F["streak"] * broad, -1.6, 1.3)
d, m, l = (lin(np.array(STAIN[k]) / 255) for k in ("dark", "mid", "light")); k = level[..., None]
color = np.where(k < 0, m * (d / m) ** np.minimum(-k, 1.5), m * (l / m) ** k) * (1 - F["gap"] * gap[..., None])
cavity = np.clip(-grain - 0.9, 0, 2) * 0.00003; height = -gap * 0.00035 - cavity - (np.abs((np.arange(PX) * ROWS / PX % 1) - 0.5)[:, None] * 2) ** 8 * 0.00012
dx, dy = (np.gradient(np.pad(height, 1, mode="wrap"), 1 / K, axis=a)[1:-1, 1:-1] for a in (1, 0)); dx, dy = (ndimage.gaussian_filter(q, 0.5, mode="wrap") for q in (dx, dy))
wave = ndimage.gaussian_filter(rng.normal(0, 1, (PX, PX)).astype(np.float32), (14, 60), mode="wrap"); wave /= np.abs(wave).max(); wx, wy = np.gradient(wave, axis=1) * 0.16, np.gradient(wave, axis=0) * 0.08
n = np.stack([-(dx + wx), (dy + wy) + tilt * 0.0022, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)      # each board sits at its own tiny angle
rough = np.clip(F["rough"] + 0.018 * gloss + 0.05 * np.clip(-grain, 0, 2) + 0.3 * gap + 0.02 * broad, 0, 1)
out = ROOT / "materials" / ID; out.mkdir(exist_ok=True); save = lambda f, a: cv2.imwrite(str(out / f), a, [cv2.IMWRITE_JPEG_QUALITY, 93])
save("color.jpg", (np.clip(srgb(color), 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8)); save("normal.jpg", ((n * 0.5 + 0.5)[..., ::-1] * 255 + 0.5).astype(np.uint8)); save("roughness.jpg", (rough * 255 + 0.5).astype(np.uint8))
(out / "material.json").write_text(json.dumps({"id": ID, "note": F["note"] + ". Made by pipeline/strip_floor.py", "source": ["https://polyhaven.com/a/red_oak_veneer", "https://polyhaven.com/a/oak_veneer_05"], "license": "CC0-1.0", "screen_reflections": True, "size_m": [round(SIZE, 4)] * 2,
    "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
print("mean color", "#" + "".join(f"{int(v * 255 + 0.5):02x}" for v in srgb(color.mean((0, 1)))))
