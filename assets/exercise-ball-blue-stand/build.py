"""Blue exercise ball on a low dark wood stand."""
from cellarkit import *


def build():
    R = 0.285; prof = []
    for k in range(65): a = -math.pi / 2 + math.pi * k / 64; r = R - (0.0016 if k % 4 == 0 and 10 < k < 54 else 0); prof.append((r * math.cos(a) if 0 < k < 64 else 0, r * math.sin(a) + 0.86 - R))
    lathe("ball", prof, "vinyl-blue", 56); T = "wood-brown-black"; w = []
    for a in (45, 135, 225, 315): o = box("leg", (-0.022, -0.016, 0), (0.022, 0.016, 0.40), T, 0.004); world_uv(o, "x"); o.data.transform(Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation((0.235, 0, 0)) @ Matrix.Rotation(math.radians(-5), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "Z")); w.append(o)
    for a in (45, 135): o = box("bar", (-0.245, -0.014, 0.20), (0.245, 0.014, 0.245 + a * 1e-5), T, 0.003); world_uv(o); o.data.transform(Matrix.Translation((0, 0, 0.0455 if a > 90 else 0)) @ Matrix.Rotation(math.radians(a), 4, "Z")); w.append(o)
    ring_ = lathe("ring", [(0.185, 0.372), (0.215, 0.372), (0.218, 0.376), (0.218, 0.398), (0.214, 0.402), (0.190, 0.402), (0.183, 0.394), (0.183, 0.374), (0.185, 0.372)], T, 40); world_uv(ring_); w.append(ring_); join("stand", w); drop()
