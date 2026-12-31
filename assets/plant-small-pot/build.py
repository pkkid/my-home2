"""Pilea with round, coin-like leaves on long stalks, in a plain matte pot with a saucer."""
import math, random
from bl.common import *
from leafkit import Leaves, Stalks, lathe_uv, soil

coin = lambda t: math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2)) if 0 < t < 1 else 0.0


def build():
    pot = lathe("pot", [(0, 0.0065), (0.0285, 0.0065), (0.0300, 0.0085), (0.0345, 0.040), (0.0372, 0.066), (0.0388, 0.0675), (0.0392, 0.0815), (0.0382, 0.0832), (0.0366, 0.0830), (0.0358, 0.0815), (0.0352, 0.068)], "ceramic-matte-sage", segments=36, role="dynamic")
    dish = lathe("dish", [(0, 0), (0.032, 0), (0.034, 0.001), (0.0425, 0.010), (0.0422, 0.0116), (0.0408, 0.0114), (0.034, 0.0045), (0, 0.0045)], "ceramic-matte-sage", segments=36, role="dynamic")
    lathe_uv(join("pot", [pot, dish]), 0.12); soil("soil", lambda a: 0.0364, 0.073, dome=0.005, segments=16, rings=5); rnd = random.Random(5); L, S = Leaves(), Stalks()
    crown = Vector((0.002, 0.001, 0.098)); S.stalk([(0, 0, 0.074), (0.002, -0.001, 0.088), crown], 0.0034, 0.0026, sides=7, steps=4); n = 23; golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        q = (i + 0.5) / n; a = i * golden + rnd.uniform(-0.2, 0.2); size = (0.022 + 0.027 * min(1, q * 1.7)) * rnd.uniform(0.9, 1.1); reach = 0.011 + 0.057 * q ** 0.8; z = 0.211 - 0.115 * q ** 1.5 + rnd.uniform(-0.007, 0.007); ex, ey = math.cos(a), math.sin(a)
        base = crown + Vector((ex * 0.002, ey * 0.002, -0.016 * q)); tip = Vector((ex * reach, ey * reach, z)); mid = base.lerp(tip, 0.55) + Vector((ex * 0.004, ey * 0.004, 0.016 + 0.018 * q)); end, d = S.stalk([base, mid, tip], 0.0011, 0.0008, steps=5)
        lean = 0.12 + 0.95 * q + rnd.uniform(-0.12, 0.12); up = Vector((ex * math.sin(lean), ey * math.sin(lean), math.cos(lean))) + Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), 0)); up.normalize(); fwd = Vector((ex, ey, 0)); fwd = (fwd - up * fwd.dot(up)).normalized()
        L.leaf(end - fwd * size * 0.36 + up * 0.0016, fwd, up, size, size * 0.98, coin, rnd.randrange(4), nx=3, ny=9, disc=True, fold=rnd.uniform(-0.18, 0.12), droop=rnd.uniform(-0.05, 0.4), curl=0.16, thick=0.0009, seed=i)
    L.done("leaves", "leaf-pilea"); S.done("stalks", "stem-green")
