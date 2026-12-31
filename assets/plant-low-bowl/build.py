"""Golden pothos in a low stoneware bowl: arching stalks, heart-shaped leaves of all sizes, a few trailing over the rim."""
import math, random
from bl.common import *
from leafkit import Leaves, Stalks, lathe_uv, soil

R, H = 0.078, 0.068


def heart(t):                                                  # half width along the leaf, widest a third of the way up
    return 0 if t >= 1 else min(1.0, 0.80 + 1.0 * t) * (1 - max(0, (t - 0.20) / 0.80) ** 1.7)


def build():
    pot = lathe_uv(lathe("bowl", [(0, 0.003), (0.036, 0.003), (0.038, 0), (0.043, 0), (0.045, 0.003), (0.058, 0.014), (0.070, 0.031), (0.0765, 0.050), (R, 0.064), (0.0775, 0.067), (0.0755, H), (0.0735, 0.0668), (0.0725, 0.062), (0.0715, 0.050)], "stoneware-light", segments=44, role="dynamic"), 0.12)
    soil("soil", lambda a: 0.0735, 0.054, dome=0.006); rnd = random.Random(12); L, S = Leaves(), Stalks(); n = 42; golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        q = (i + 0.5) / n; a = i * golden + rnd.uniform(-0.25, 0.25); out = 0.012 + 0.148 * q ** 0.75 + rnd.uniform(-0.010, 0.010); size = rnd.uniform(0.047, 0.066) * (0.72 + 0.45 * math.sin(math.pi * min(1, q * 1.15)))
        ex, ey = math.cos(a) * 1.0, math.sin(a) * 0.80; high = 0.176 - 0.108 * q ** 1.7 + rnd.uniform(-0.016, 0.012); trail = i in (35, 38, 41)
        if trail: out, high = 0.140, 0.046 + 0.008 * (i % 3); size = 0.05
        out = max(0.006, out - size * 0.42); base = Vector((ex * 0.028 * (0.4 + q), ey * 0.028 * (0.4 + q), 0.054)); tip = Vector((ex * out, ey * out, high))
        if math.hypot(tip.x, tip.y) > R - 0.006 and tip.z < H + 0.02 and not trail: tip.z = H + 0.02 + rnd.uniform(0, 0.012)
        mid = base.lerp(tip, 0.45) + Vector((-ex * 0.010, -ey * 0.010, 0.028 + 0.02 * q)); near = tip - Vector((ex * 0.012, ey * 0.012, -0.012 * q - 0.004))
        if trail: mid, near = Vector((ex * 0.055, ey * 0.055, 0.105)), Vector((ex * 0.112, ey * 0.112, 0.092))
        end, d = S.stalk([base, mid, near, tip], 0.0014, 0.0010, sides=5, steps=5)
        tilt = 0.10 + 0.55 * q + rnd.uniform(-0.15, 0.2); side = rnd.uniform(-0.55, 0.55); fx, fy = math.cos(a + side), math.sin(a + side) * 0.9; fwd = Vector((fx * math.cos(tilt), fy * math.cos(tilt), -math.sin(tilt))); up = Vector((rnd.uniform(-0.22, 0.22), rnd.uniform(-0.22, 0.22), 1)) + Vector((ex, ey, 0)) * (0.2 + 0.3 * q)
        L.leaf(end - fwd * 0.002, fwd, up, size, size * rnd.uniform(0.74, 0.88), heart, rnd.randrange(4), fold=rnd.uniform(0.15, 0.42), droop=rnd.uniform(0.35, 0.95), curl=0.30, nx=3, ny=7, lobe=0.12, seed=i)
    L.done("leaves", "leaf-pothos"); S.done("stalks", "stem-green")
