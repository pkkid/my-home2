"""The dark dining chair: back posts that run on into swept-back rear legs, a deep curved crest rail, one wide splat, and an upholstered seat that
is round at the back. The chairs at the ends of the table have taupe cloth, the ones along its sides rust-red cloth."""
import sys
from bl.common import *
from tablekit import *

WOOD = "wood-espresso-red"
POST = [(0.229, 0.000, 0.032), (0.195, 0.110, 0.042), (0.163, 0.235, 0.056), (0.136, 0.360, 0.080), (0.127, 0.440, 0.092), (0.133, 0.540, 0.074), (0.150, 0.680, 0.054), (0.171, 0.800, 0.043), (0.1825, 0.864, 0.0342)]      # y, z, depth of the post


def back_at(z):                                            # y of the middle line of the back at a height
    for (y0, z0, _), (y1, z1, _) in zip(POST, POST[1:]):
        if z <= z1: t = (z - z0) / (z1 - z0); return y0 + (y1 - y0) * t
    (y0, z0, _), (y1, z1, _) = POST[-2:]; return y1 + (z - z1) * (y1 - y0) / (z1 - z0)


def chair(cloth):
    parts = []; line = smooth_line(POST, 22); bow = lambda x: 0.029 * (1 - (x / 0.2) ** 2)          # the back is curved, its middle farther back
    side = lambda z: 0.1965 - 0.012 * math.sin(math.pi * min(1, z / 0.9)) if z < 0.9 else 0.1965
    for s in (-1, 1): parts.append(bar("post", [(s * side(z), y, z) for y, z, _ in line], [0.024 + 0.004 * math.sin(math.pi * z / 0.95) for _, z, _ in line], [d for _, _, d in line], WOOD, across=(1, 0, 0), r=0.006, ease=0.0015, seed=3 + s, uv_shift=(0.1 + s * 0.2, 0.3)))
    # crest: a deep board, curved in plan and leaning back, with lower corners that flow into the posts
    rings = []; n = 30; half = 0.2092; lean = (back_at(0.98) - back_at(0.87)) / 0.11
    for i in range(n + 1):
        u = 2 * i / n - 1; x = half * math.copysign(1 - (1 - abs(u)) ** 1.55, u); e = abs(x) / half; low = 0.872 - 0.022 * min(1, max(0, (e - 0.74) / 0.14)) ** 2.4; high = 0.980 - 0.003 * max(0, (e - 0.9) / 0.1) ** 2; t = 0.0225 + 0.0125 * min(1, max(0, (e - 0.70) / 0.17)) ** 1.5; slope = -0.068 * x / 0.04 * 0; tan = Vector((1, -2 * 0.029 * x / 0.04, 0)).normalized(); nor = Vector((-tan.y, tan.x, 0)); q = []
        inset = 0.0025 if i in (0, n) else 0
        for a, b in rect(high - low - 2 * inset, t - 2 * inset, 0.0055 if t > 0.014 else 0.004, 3): z = (low + high) / 2 + a; q.append(Vector((x, back_at(z) + bow(x), z)) + nor * b)
        rings.append(q)
    parts.append(loft("crest", rings, WOOD, seed=8, angle=40))
    # splat: wide at the seat, narrower at two thirds, wide again under the crest; bent like the posts
    rings = []; m = 14
    for i in range(m + 1):
        t = i / m; z = 0.392 + (0.884 - 0.392) * t; w = 0.118 + 0.050 * (1 - t) ** 1.8 + 0.022 * t ** 3; q = []
        for a, b in rect(w, 0.013, 0.004, 2): q.append(Vector((a, back_at(z) + bow(a) + 0.002 + b, z)))
        rings.append(q)
    parts.append(loft("splat", rings, WOOD, seed=21, angle=40))
    # seat frame: straight sides that widen to the front, a bowed front, a round back
    out = [(x, -0.236 - 0.014 * (1 - (x / 0.2) ** 2)) for x in np.linspace(-0.176, 0.176, 11)]; hoop = [(0.197 * math.cos(a) ** 0.72 if math.cos(a) > 0 else -0.197 * (-math.cos(a)) ** 0.72, 0.066 + 0.107 * math.sin(a)) for a in (math.radians(d) for d in range(0, 181, 12))]
    arc = lambda s: [(s * (0.1765 + 0.037 * math.sin(a)), -0.1985 - 0.037 * math.cos(a)) for a in (math.radians(d) for d in (22, 44, 66, 88))]; edge = arc(-1)[::-1] + out + arc(1) + [(0.2115, -0.13), (0.205, -0.03)] + hoop + [(-0.205, -0.03), (-0.2115, -0.13)]
    parts.append(slab("rail", edge, 0.372, 0.424, WOOD, edge=0.004, seed=5, steps=2, angle=30))
    for s in (-1, 1):                                      # front legs
        k = 6; path = [Vector((s * (0.186 + 0.006 * t), -0.212 - 0.014 * t ** 2, 0.374 * (1 - t))) for t in (i / k for i in range(k + 1))]; wd = [0.044 - 0.016 * (i / k) ** 0.9 for i in range(k + 1)]; parts.append(bar("leg", path, wd, wd, WOOD, across=(1, 0, 0), r=0.005, ease=0.0015, seed=31 + s))
    ground(fuse("chair-frame", parts))
    c = np.array(edge) * [0.985, 0.985] + [0, -0.001]; back = c[:, 1] > 0.05; c[back, 1] = 0.05 + (c[back, 1] - 0.05) * 0.80; cushion("seat", [tuple(p) for p in c], 0.422, 0.474, cloth, edge=0.021, crown=0.014, bulge=0.003, seed=2)
