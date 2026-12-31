"""Three slim white birds with a black band, standing on thin wire legs."""
from shapes import *


def bird(x, y, H, yaw, seed):
    h = H; legs = .36 * h; k = (h - legs) / .235; path = [(-.050, .000, .004), (-.040, .012, .016), (-.018, .034, .026), (.004, .064, .031), (.016, .100, .029), (.020, .138, .021), (.020, .170, .0155), (.017, .198, .0165), (.010, .218, .0150), (.004, .230, .008), (.002, .235, .001)]; P = smooth_line(path, 26); rings = []
    for i, (px, pz, r) in enumerate(P):
        a, b = Vector(P[max(i - 1, 0)][:2]), Vector(P[min(i + 1, len(P) - 1)][:2]); d = (b - a).normalized(); n = Vector((-d.y, d.x)); rings.append([((px + n.x * r * math.cos(t)) * k, r * .86 * math.sin(t) * k, legs + (pz + n.y * r * math.cos(t)) * k) for t in (2 * math.pi * j / 16 for j in range(16))])
    parts = [loft("body", rings, "paint-furniture-white", seed=seed, angle=70, hard=False)]
    i0 = 7; band_ = [[tuple(Vector(p) + (Vector(p) - Vector([sum(c) / 16 for c in zip(*R)])).normalized() * .0007) for p in R] for R in rings[i0:i0 + 3]]; parts.append(loft("band", band_, "paint-black-wood", caps=False, seed=2, angle=60, hard=False))
    parts.append(rod("beak", [(.004 * k, 0, legs + .216 * k), (-.018 * k, 0, legs + .213 * k), (-.038 * k, 0, legs + .206 * k)], [.0052, .0036, .0006], "paint-black-wood", 8))
    for s in (-1, 1): parts.append(rod("leg", [(-.004 * k, s * .010, legs + .040 * k), (0, s * .012, legs * .5), (.004, s * .014, .003), (-.022, s * .016, .0022)], .0022, "metal-black-powder", 6)); parts.append(rod("toe", [(.004, s * .014, .0024), (.022, s * .020, .0022)], .0020, "metal-black-powder", 5))
    M_ = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in parts: o.data.transform(M_)
    return parts


def build(): fuse("birds", bird(-.150, .0, .34, 14, 1) + bird(-.045, .02, .41, -8, 2) + bird(.165, -.01, .35, 6, 3))
