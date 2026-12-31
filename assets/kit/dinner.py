"""Eggs with peppers and cheese: raw, set, half of it, and cut on a plate. Shared by the pan and the plates, so that it looks the same in both."""
import math, pathlib, random, sys
from garagekit import *
from groceries import SKIN
EGG = "food-egg-cooked"


def curds(radius, high, seed):
    """How high scrambled egg lies: soft lumps that touch each other."""
    r = random.Random(seed); C = [(radius * math.sqrt(r.random()) * math.cos(a), radius * math.sqrt(r.random()) * math.sin(a), r.uniform(0.010, 0.017), r.uniform(0.55, 1)) for a in (r.uniform(0, 6.28) for _ in range(46))]
    return lambda x, y: high * (0.42 + 0.58 * max(k * math.exp(-((x - a) ** 2 + (y - b) ** 2) / w ** 2) for a, b, w, k in C))


def mass(name, inside, middle, z, height, mat=EGG, seed=1, uneven=0.05, rings=7, n=40):
    """A flat heap with a round edge. inside: whether a spot belongs to it, seen from `middle` in every direction."""
    r = random.Random(seed); ph = [r.uniform(0, 6.28) for _ in range(3)]; v, f = [], []
    for i in range(n):
        a = i * math.tau / n; far = 0.0
        while inside(middle[0] + far * math.cos(a), middle[1] + far * math.sin(a)) and far < 0.2: far += 0.0005
        far *= 1 - uneven * (0.5 + 0.3 * math.sin(3 * a + ph[0]) + 0.2 * math.sin(7 * a + ph[1]) + 0.2 * math.sin(11 * a + ph[2]))
        for k in range(rings + 1): t = 1 - (k / rings) ** 1.5; x, y = middle[0] + far * t * math.cos(a), middle[1] + far * t * math.sin(a); v.append((x, y, z + height(x, y) * (1 - t ** 9) ** 0.5))
    m = rings + 1
    for i in range(n):
        j = (i + 1) % n
        for k in range(rings): q = (i * m + k, j * m + k, j * m + k + 1, i * m + k + 1); f.append(q if k < rings - 1 else q[:3])
    for i in range(1, n): v[i * m + rings] = v[rings]
    return mesh(name, v, f, mat, 75, sharp=False, role="dynamic")


def dice(spots, height, z, seed=5):
    """Pieces of pepper that stick out of the egg. spots: where."""
    r = random.Random(seed); out = []
    for i, (x, y) in enumerate(spots):
        w, d = r.uniform(0.0042, 0.0062), r.uniform(0.0030, 0.0044); o = box("dice", (-w, -d, -0.0016), (w, d, 0.0016), "produce-skins", bevel=0, role="dynamic"); c = SKIN.index("pepper-yellow" if i % 3 == 1 else "pepper-red"); u = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
        for f in o.data.polygons:                                # each cell of the sheet shows 15 cm
            for l in f.loop_indices: q = o.data.vertices[o.data.loops[l].vertex_index].co; k = [q.y, q.z] if abs(f.normal.x) > 0.7 else [q.x, q.z] if abs(f.normal.y) > 0.7 else [q.x, q.y]; u.data[l].uv = ((c % 4 + 0.5) / 4 + k[0] / 0.6, (c // 4 + 0.5) / 4 + k[1] / 0.6)
        o.data.transform(Matrix.Translation((x, y, z + height(x, y) + 0.0004)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(r.uniform(-0.5, 0.5), 4, "X") @ Matrix.Rotation(r.uniform(-0.3, 0.3), 4, "Y")); out.append(o)
    return out


def scatter(n, radius, seed, keep=lambda x, y: True):
    r = random.Random(seed); P = [(radius * math.sqrt((i + 0.5) / n) * math.cos(i * 2.39996 + r.uniform(-0.3, 0.3)), radius * math.sqrt((i + 0.5) / n) * math.sin(i * 2.39996 + r.uniform(-0.3, 0.3))) for i in range(n)]
    return [p for p in P if keep(*p)]


def melted(spots, height, z, half=0.021, keep=lambda x, y: True):
    """Slices of cheese that have gone soft and follow what is under them."""
    return [mass("cheese", lambda x, y, cx=cx, cy=cy, a=a: abs((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) ** 4 + abs((y - cy) * math.cos(a) - (x - cx) * math.sin(a)) ** 4 < half ** 4 and keep(x, y), (cx, cy), z, lambda x, y: height(x, y) + 0.0013, "food-cheese-american", seed=7 + i, uneven=0.12, rings=4, n=20) for i, (cx, cy, a) in enumerate(spots)]


def in_pan(z, radius=0.086):
    """Everything that can be in a pan. z: its bottom. Which part belongs to which state is in asset.json."""
    H, disk = curds(radius, 0.0165, 3), lambda x, y: x * x + y * y < radius ** 2; half = lambda x, y: disk(x, y) and y > 0.002; flat = lambda x, y: 0.0052 + 0.0006 * math.sin(x * 160) * math.sin(y * 140); CH = ((-0.030, 0.026, 0.3), (0.034, 0.030, 1.0), (0.004, -0.036, 0.1))
    P = [mass("white", lambda x, y, a=a, b=b: (x - a) ** 2 + (y - b) ** 2 < 0.043 ** 2 and disk(x, y), (a, b), z + 0.0002 * i, lambda x, y: 0.0026, "food-egg-white-raw", seed=11 + i, uneven=0.25, rings=4, n=26) for i, (a, b) in enumerate(((-0.030, 0.022), (0.032, 0.020), (0.0, -0.034)))]
    P += [turned([(0.0168, 0.0), (0.0172, 0.0040), (0.0150, 0.0085), (0.0095, 0.0118), (0, 0.0130)], (a, b, z + 0.0012), (0, 0, 1), "food-egg-yolk", 16, 80, role="dynamic") for a, b in ((-0.028, 0.026), (0.036, 0.014), (-0.002, -0.036))]
    fuse("eggs", P, "dynamic"); fuse("batter", [mass("batter", disk, (0, 0), z, flat, "food-egg-raw", seed=4, uneven=0.02, rings=5)], "dynamic"); fuse("peppers", dice(scatter(20, radius * 0.86, 2), flat, z), "dynamic")
    fuse("omelet", [mass("omelet", disk, (0, 0), z, H), *dice(scatter(20, radius * 0.86, 2), H, z)], "dynamic"); fuse("cheese", melted(CH, H, z), "dynamic")
    fuse("rest", [mass("rest", half, (0, radius * 0.42), z, H), *dice(scatter(20, radius * 0.86, 2, lambda x, y: y > 0.008), H, z)], "dynamic"); fuse("rest-cheese", melted(CH[:2], H, z, keep=half), "dynamic")


def on_plate(z, at=(0.0, -0.012), radius=0.078, count=3):
    """Half of it, cut into pieces that are eaten one after the other."""
    H, U = curds(radius, 0.0150, 8), radius * 2 / count; whole = lambda x, y: x * x + y * y < radius ** 2 and y > 0; move = Matrix.Translation((*at, 0)); S = scatter(20, radius * 0.93, 6)
    for i in range(count):
        a, b = -radius + U * i + 0.0010, -radius + U * (i + 1) - 0.0010; own = lambda x, y, a=a, b=b: whole(x, y) and a < x < b; mid = (min(max((a + b) / 2, -0.058), 0.058), 0.026)
        fuse(f"dinner-{i + 1}", [mass("piece", own, mid, z, H, seed=20 + i, uneven=0.03, n=28, rings=5), *dice([p for p in S if own(*p) and own(p[0] * 1.08, p[1] - 0.005)], H, z)], "dynamic").data.transform(move)
        fuse(f"cheese-{i + 1}", melted(((mid[0] * 0.92, 0.030, 0.2 + i),), H, z, 0.019, own), "dynamic").data.transform(move)
