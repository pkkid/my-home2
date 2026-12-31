"""The bottles and glasses of the bar. Bottles that are poured have a body no wider than 66 mm, because the hand that holds the soda can (assets/hand-drink) holds them too."""
import math, sys
from bl.common import *
from tablekit import *

SHEET = 0.40
def label(name, i, r, z, wide=0.074, high=0.074, turn_=0.0, n=16, crop=(0.0, 0.0, 1.0, 1.0)):
    """Label i of materials/label-bar around a bottle, looking to -Y. crop: which part of it, as x0, y0, x1, y1."""
    a = wide / r; me = bpy.data.meshes.new(name); V = [((r + 0.0003) * math.sin(a * (k / n - 0.5) + turn_), -(r + 0.0003) * math.cos(a * (k / n - 0.5) + turn_), q) for q in (z, z + high) for k in range(n + 1)]; me.from_pydata(V, [], [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)]); uv = me.uv_layers.new(name="UVMap")
    x0, y0 = (i % 4) * 0.1, (i // 4) * 0.1; m = 0.0
    for l in me.loops: k = l.vertex_index; u, v = (k % (n + 1)) / n, k // (n + 1); uv.data[l.index].uv = ((x0 + m + (0.1 - 2 * m) * (crop[0] + u * (crop[2] - crop[0]))) / SHEET, (y0 + m + (0.1 - 2 * m) * (crop[1] + v * (crop[3] - crop[1]))) / (SHEET / 2))
    o = add(name, me, "label-bar", role="dynamic"); smooth(o, 60); return o


def bottle(body, fill, liquid, cap, i, label_z, shell="glass-clear", cap_mat="metal-black", label_size=(0.074, 0.074), segments=32):
    """body: outline from the middle of the bottom to the mouth. fill: how high the drink stands. shell: clear glass, or a dark one that hides what is in it."""
    r = max(q for q, _ in body); parts = []
    if shell == "glass-clear":
        inner = [(max(0, q - 0.0028), max(z, 0.006)) for q, z in body if z < fill]; q1 = inner[-1][0]; o = lathe("glass", body, shell, segments=segments, role="glass"); smooth(o, 50); world_uv(o)
        parts.append(turned("drink", [(0, 0.006), *[p for p in inner if p[0] > 0], (q1, fill), (0, fill)], liquid, segments=segments, angle=50))
    else: parts.append(turned("glass", body, shell, segments=segments, angle=50))
    top = turned("cap", cap, cap_mat, segments=24, angle=40); top["role"] = "dynamic"; [world_uv(q) for q in [*parts, top]]; parts.append(label("label", i, r, label_z, *label_size))
    o = fuse("bottle", parts); o["role"] = "dynamic"; return o


def round_body(r, shoulder, neck, high, rn=0.0135, foot=0.004):
    """An ordinary round bottle: straight sides, a shoulder, and a neck with a lip."""
    s = smooth_line([(r, shoulder), (r * 0.94, shoulder + (neck - shoulder) * 0.35), (r * 0.62, shoulder + (neck - shoulder) * 0.75), (rn + 0.001, neck)], 6)
    return [(0, 0.006), (r * 0.6, 0.005), (r * 0.82, 0.0004), (r - 0.003, 0.0006), (r - 0.0006, foot), (r, foot + 0.004), *s, (rn, neck + 0.008), (rn, high - 0.010), (rn + 0.0016, high - 0.009), (rn + 0.0016, high - 0.002), (rn, high)]


def cap(z, r=0.0152, h=0.018): return [(r - 0.001, z), (r, z + 0.001), (r, z + h - 0.0015), (r - 0.0015, z + h), (0, z + h)]
