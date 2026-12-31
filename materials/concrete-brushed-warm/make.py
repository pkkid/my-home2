#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""What the pool and the walks are made of: brushed concrete, pavers in three colors, the pool liner, ripples on water, and the river stone and boulder pictures in the colors of the video.

    materials/concrete-brushed-warm/make.py [id ...]"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
SRC = dict(source="made for this project", license="Original work")
def tint(s, h): return np.broadcast_to(rgb(h), (*s, 3)).astype(np.float32).copy()
def light(c, f): return srgb(np.clip(lin(c) * f[..., None], 0, 1))


def concrete():
    n = 2048; s = (n, n); k = 1024; sand = cloud(s, k, 121, 0.006, 0.0008, 0.3); brush = cloud(s, k, 122, 0.012, 0.0012, 0.4, 90, 0); big = cloud(s, k, 123, 1.2, 0.08, 1.2); mott = cloud(s, k, 124, 0.2, 0.01, 1.1)
    c = mix(tint(s, "#a3978a"), rgb("#b5aa9d"), np.clip(0.5 + 0.26 * big, 0, 1)); c = light(c, np.exp(0.030 * sand + 0.035 * brush + 0.022 * mott))
    save("concrete-brushed-warm", c, relief(0.00010 * sand + 0.00022 * brush, k, 0.7), 0.84 + 0.03 * brush + 0.02 * sand, (2, 2), "Broom finished concrete, warm gray, clean. Brush lines run along u", texels=k, untile=2.2, **SRC)


def pavers():
    n = 1024; s = (n, 3 * n); k = 1024; sand = cloud(s, k, 131, 0.005, 0.0009, 0.2); mott = cloud(s, k, 132, 0.09, 0.008, 0.9); big = cloud(s, k, 133, 0.5, 0.10, 0.8); pits = np.clip(cloud(s, k, 134, 0.007, 0.0015, 0) - 2.1, 0, 1); x = 0.35 * mott + 0.8 * big; third = np.arange(3 * n)[None] // n
    tan = ramp(x, [(-2.4, "#9a8264"), (-0.3, "#ad9576"), (0.7, "#b9a386"), (2.4, "#c2b094")], True); rust = ramp(x, [(-2.4, "#7d5440"), (-0.3, "#97694f"), (0.7, "#a57a5d"), (2.4, "#ae8b6e")], True); gray = ramp(x, [(-2.4, "#746e66"), (0, "#8b857c"), (2.4, "#a09a8f")], True)
    c = np.where((third == 0)[..., None], tan, np.where((third == 1)[..., None], rust, gray)).astype(np.float32); c = light(c, np.exp(0.13 * sand) * (1 - 0.45 * pits))
    save("paver-tan-rust-gray", c, relief(0.00035 * sand - 0.0013 * pits, k, 0.7), 0.87 + 0.03 * sand, (3, 1), "Tumbled concrete pavers: tan in the first meter along u, rust in the second, gray in the third. Every paver takes its own spot", texels=k, **SRC)


def liner():
    n = 1024; s = (n, n); k = 512; a = cloud(s, k, 141, 0.10, 0.012, 0.6); b = cloud(s, k, 142, 0.03, 0.006, 0.4); speck = step(0.2, 1.1, a + 0.4 * b)
    c = mix(tint(s, "#8fcbe2"), rgb("#b4dfee"), speck * 0.75); c = mix(c, rgb("#6fb4d2"), step(0.9, 1.8, -a + 0.3 * b) * 0.6)
    save("pool-liner-blue", c, relief(0.00004 * b, k, 0.7), 0.42 + 0.02 * b, (2, 2), "Pale blue vinyl pool liner with a faint pebble print", texels=k, untile=1.7, **SRC)


def water():
    n = 1024; s = (n, n); k = 256; h = 0.55 * cloud(s, k, 151, 0.9, 0.16, 1.6) * 0.010 + 0.0016 * cloud(s, k, 152, 0.28, 0.06, 1.3)
    g = relief(h, k, 0.8); out = ROOT / "materials/water-pool"; cv2.imwrite(str(out / "normal.jpg"), ((g[..., ::-1] * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    (out / "material.json").write_text(json.dumps(dict(id="water-pool", note="Still pool water with soft ripples. The bump picture tiles over 4 m; the browser may slide two copies of it over each other. Made by materials/concrete-brushed-warm/make.py", **SRC, kind="glass", milky=0.04, color="#cfeef2", roughness=0.03, ior=1.33, ripples="normal.jpg", ripple_m=[4, 4], absorb_per_m=[0.42, 0.09, 0.05]), indent=1) + "\n")


def border():
    w, h = 1024, 236; s = (h, w); k = 1024; a = cloud(s, k, 161, 0.05, 0.008, 0.8); y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / k, 1 - y / h; c = mix(tint(s, "#3f86ad"), rgb("#6fb0cf"), step(-0.8, 1.2, a))
    for i in range(8): wave = 0.5 + 0.17 * np.sin(u * 2 * np.pi * 4 + i * 0.8) * (1 - abs(i - 3.5) / 9) + (i - 3.5) * 0.085; c = mix(c, rgb("#d7ecf2" if i % 2 else "#255f8a"), (1 - step(0.010, 0.026, np.abs(v - wave))) * 0.75)
    for e in (0.03, 0.97): c = mix(c, rgb("#e3eff2"), 1 - step(0.012, 0.018, np.abs(v - e)))
    save("pool-liner-border", c, relief(0.00003 * a, k, 0.7), 0.42 + 0.01 * a, (1.0, 0.23), "Border at the top of the pool liner: soft blue waves. v counts in meters from the bottom of the band", texels=k, **SRC)


def recolor():
    """The scans from Poly Haven in the colors of the video."""
    for id_, mul, gray, more in (("stone-river-rust", (1.12, 0.80, 0.62), 0.0, dict(size_m=[1.05, 1.05], untile=1.3, note="River stone of 2 to 4 cm, rust, tan, and gray, scanned stones shown at half their size")), ("stone-boulder-brown", (0.47, 0.42, 0.38), 0.45, dict(size_m=[1.3, 1.3], note="Weathered boulder, gray brown"))):
        d = ROOT / "materials" / id_; raw = d / "color.jpg"; keep = ROOT / "build/polyhaven" / f"{id_}-color.jpg"; keep.parent.mkdir(exist_ok=True)
        if not keep.exists(): keep.write_bytes(raw.read_bytes())
        a = lin(cv2.imread(str(keep))[..., ::-1].astype(np.float32) / 255); g = (a @ np.array([0.21, 0.72, 0.07], np.float32))[..., None]; a = (a * (1 - gray) + g * gray) * np.array(mul, np.float32); cv2.imwrite(str(raw), (srgb(np.clip(a, 0, 1))[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
        m = json.loads((d / "material.json").read_text()); m.update(more, edited="Colors changed by materials/concrete-brushed-warm/make.py"); (d / "material.json").write_text(json.dumps(m, indent=1) + "\n")


ALL = {"concrete-brushed-warm": concrete, "paver-tan-rust-gray": pavers, "pool-liner-blue": liner, "water-pool": water, "pool-liner-border": border, "stones": recolor}
if __name__ == "__main__":
    for i in sys.argv[1:] or ALL: ALL[i]()
