"""Older 42 inch television with a glossy frame on an oval foot, screen off."""
from lowerkit import *


from bl.common import *


def build():
    """The screen is its own object, uv from 0 to 1."""
    K, G = "plastic-black-gloss", "plastic-black-satin"; W, z0, z1 = 0.51, 0.075, 0.69; p = [mitred("bezel", [(0, 0.0), (0, 0.030), (0.004, 0.036), (0.030, 0.034), (0.034, 0.029), (0.034, 0.0)], W, (z1 - z0) / 2, K)]; p[0].data.transform(Matrix.Translation((0, -0.012, (z0 + z1) / 2)))
    p.append(box("speaker", (-0.42, -0.0465, z0 + 0.004), (0.42, -0.040, z0 + 0.024), "metal-pewter-dark", 0.002, role="dynamic")); p.append(prism("back", [(0, 0.47, 0.27, 0.02), (0.045, 0.44, 0.24, 0.03), (0.075, 0.30, 0.17, 0.05)], G, corner=5, wall=True, center=(0, (z0 + z1) / 2)))
    for v in p[-1].data.vertices: v.co.y = -v.co.y - 0.013
    p[-1].data.flip_normals(); p[-1].data.update(); harden(p[-1]); a, b = W - 0.032, (z1 - z0) / 2 - 0.032; c = (z0 + z1) / 2
    p.append(bar("neck", [(0, 0.012, 0.012), (0, 0.012, 0.14)], 0.16, 0.030, G, across=(1, 0, 0), r=0.010)); f = [(0.235 * math.cos(t), 0.13 * math.sin(t)) for t in (2 * math.pi * i / 48 for i in range(48))]; p.append(extrude("foot", f, 0.014, K, axis="z", bevel=0.004)); fuse("tv", p)
    s = pane("screen", [(-a, -0.0415, c - b), (a, -0.0415, c - b), (a, -0.0415, c + b), (-a, -0.0415, c + b)], "screen-black-gloss", "dynamic"); uv = s.data.uv_layers[0].data
    for l, q in zip(uv, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = q
