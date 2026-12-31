"""Cut stems with glossy green leaves in a ribbed green glass vase. The stems lean toward the light of the opening on the left."""
from appliance import *
import random


def leaf(base, way, up, l, bow, R):
    """One leaf on a grid: pointed oval, folded a little along the middle, tip bent down."""
    side = way.cross(up).normalized(); up = side.cross(way).normalized(); nu, nv = 4, 7; V, U = [], []; k = R.uniform(0.20, 0.42)
    for j in range(nv + 1):
        t = j / nv; w = l * 0.31 * math.sin(math.pi * t ** 0.80) ** 0.85 if 0 < j < nv else l * (0.012 if j == 0 else 0.0)
        for i in range(nu + 1): u = i / nu * 2 - 1; V.append(base + way * (l * t) + side * (w * u) + up * (k * abs(u) * w * 0.6 - bow * l * t * t + 0.012 * l * math.sin(t * 9 + u * 3))); U.append((0.5 + u * 0.48 * (w / (l * 0.31)), 0.01 + 0.98 * t))
    F = [(a, a + 1, a + nu + 2, a + nu + 1) for j in range(nv) for a in (j * (nu + 1) + i for i in range(nu))]; m = len(V); F += [tuple(q + m for q in f[::-1]) for f in F]; V += V[:]; U += U[:]; me = bpy.data.meshes.new("leaf"); me.from_pydata(V, [], F); lay = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for q in p.loop_indices: lay.data[q].uv = U[me.loops[q].vertex_index]
    return add("leaf", me, "leaf-gloss-green")


def build():
    R = random.Random(12); stems = [((-0.075, 0.015, 0.345), 9), ((-0.125, 0.030, 0.285), 9), ((0.022, -0.025, 0.360), 9), ((0.100, -0.030, 0.255), 9), ((-0.045, -0.095, 0.275), 8), ((0.080, 0.020, 0.335), 8), ((-0.020, 0.040, 0.330), 7)]; P = []
    for n, (tip, count) in enumerate(stems):
        tip = Vector(tip); a = Vector((-tip.x * 0.06, -tip.y * 0.06, 0.061)); b = Vector((tip.x * 0.14, tip.y * 0.14, 0.135)); c = b.lerp(tip, 0.5) + Vector((0, 0, 0.040)); line = path([a, b, c, tip], 8); P.append(sweep("stem", line, ring(1.0, 7), "stem-green", up=(0.3, 0.9, 0.1), scale=lambda t: 0.0030 - 0.0016 * t, hard=False, angle=80)); m = len(line)
        for q in range(count):
            t = 0.46 + 0.52 * q / (count - 1); f = t * (m - 1); i = min(int(f), m - 2); p = line[i].lerp(line[i + 1], f - i); d = (line[i + 1] - line[i]).normalized(); s = d.cross(Vector((0, 0, 1))).normalized() * (1 if q % 2 else -1); last = q == count - 1
            s = Matrix.Rotation(R.uniform(-0.5, 0.5), 3, d) @ s; way = (d if last else d * R.uniform(0.45, 0.8) + s).normalized(); l = R.uniform(0.056, 0.076) * (0.86 if t > 0.9 or t < 0.58 else 1); up = Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((0, -1, 0)); stalk = p + way * 0.005
            P.append(sweep("stalk", [p, stalk], ring(0.0009, 5), "stem-green", up=(0.2, 0.3, 0.93), hard=False, angle=80)); o = leaf(stalk, way, (up + s * R.uniform(-0.25, 0.25)).normalized(), l, R.uniform(0.05, 0.28), R); P.append(o)
    lim = 0.103                                                 # the wall is behind it
    for o in P:
        for v in o.data.vertices: v.co.y = min(v.co.y, lim - 0.02 + 0.02 * math.tanh((v.co.y - lim + 0.02) / 0.02)) if v.co.y > lim - 0.02 else v.co.y
    for o in P: smooth(o, 60)
    o = join("plant", P); o["role"] = "shell"
    prof = [(0.0, 0.0050), (0.024, 0.0045), (0.0325, 0.0040), (0.0355, 0.0065), (0.0365, 0.0120), (0.0368, 0.0300), (0.0368, 0.0850), (0.0360, 0.0980), (0.0325, 0.1080), (0.0300, 0.1130), (0.0300, 0.1200), (0.0315, 0.1230)]
    fine = []
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]): m = 3 if 0.010 < z0 < 0.112 and z1 - z0 < 0.030 else 1; fine += [(r0 + (r1 - r0) * i / m, z0 + (z1 - z0) * i / m) for i in range(m)]      # more rows only where the ribs begin and end and on the shoulder
    V = lathe("vase", fine + [prof[-1], (0.0298, 0.1232), (0.0282, 0.1130), (0.0322, 0.1020), (0.0345, 0.0850), (0.0345, 0.0600), (0.0, 0.0600)], "glass-vase-green", segments=80)
    for v in V.data.vertices:
        z = v.co.z; k = max(0, min(1, (z - 0.012) / 0.01)) * max(0, min(1, (0.100 - z) / 0.012)); a = math.atan2(v.co.y, v.co.x); k *= math.hypot(v.co.x, v.co.y) > 0.0352; f = 1 + 0.028 * k * math.cos(20 * a); v.co.x *= f; v.co.y *= f
    smooth(V, 80); world_uv(V); V.name = "vase"
    for q in (o, V): q.data.transform(Matrix.Translation((0, 0, -0.0040)))
