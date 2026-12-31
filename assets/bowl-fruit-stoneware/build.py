"""A wide stoneware bowl with apples, oranges, and lemons. The fruit was dropped into the bowl by a small simulation, so every piece rests on others."""
from groceries import *


def inner(r): return 0.0105 + 0.0725 * (r / 0.138) ** 2.6      # height of the inside of the bowl at a distance from its middle


def settle(balls, seed=3):
    """Spheres sink into the bowl and push each other apart until they rest."""
    P = np.array([b[:3] for b in balls], float); R = np.array([b[3] for b in balls]); prof = np.array([(q, inner(q)) for q in np.linspace(0, 0.150, 160)])
    for step in range(2600):
        P[:, 2] -= 0.00035 * max(0.06, 1 - step / 2300)
        for _ in range(4):
            for i in range(len(P)):
                for j in range(i):
                    d = P[i] - P[j]; L = np.linalg.norm(d); g = R[i] + R[j] + 0.0004 - L
                    if g > 0: P[i] += d / L * g / 2; P[j] -= d / L * g / 2
                q = math.hypot(P[i][0], P[i][1]); e = np.array([q - prof[:, 0], P[i][2] - prof[:, 1]]); L = np.hypot(*e); k = L.argmin(); below = P[i][2] < np.interp(q, prof[:, 0], prof[:, 1])
                if L[k] < R[i] or below: n = np.array([-(prof[min(k + 1, 159), 1] - prof[max(k - 1, 0), 1]), prof[min(k + 1, 159), 0] - prof[max(k - 1, 0), 0]]); n /= np.linalg.norm(n); c = prof[k] + n * R[i]; u = P[i][:2] / max(q, 1e-6); P[i][:2] = u * c[0]; P[i][2] = c[1]
    return P


def gala(seed):
    """The apple of the kitchen, smoother and with a skin of its own."""
    objs = apple(seed); o = objs[0]; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-3 and False], cuts=1); bm.to_mesh(o.data); bm.free(); me = o.data; me.materials.clear(); me.materials.append(material("apple-skin-gala")); uv = me.uv_layers["UVMap"]; H = max(v.co.z for v in me.vertices); s = {}
    for f in me.polygons:
        a = [math.atan2(me.vertices[v].co.y, me.vertices[v].co.x) / math.tau for v in f.vertices]
        for q, v, b in zip(f.loop_indices, f.vertices, a): c = me.vertices[v].co; b += round(a[0] - b); rr = math.hypot(c.x, c.y); uv.data[q].uv = (b + seed * 0.37, min(0.995, max(0.005, c.z / H if rr > 0.021 or c.z < H * 0.5 else 1 - 0.02 * (0.021 - rr) / 0.021)))
    return objs


def build():
    side = [(0, 0.004), (0.050, 0.004), (0.052, 0.0004), (0.057, 0.0004), (0.059, 0.004)] + [(q, inner(q) - 0.0062 + 0.0006 * (q / 0.14)) for q in np.linspace(0.066, 0.1405, 14)] + [(0.1432, 0.0850), (0.1430, 0.0868), (0.1412, 0.0874), (0.1394, 0.0862)] + [(q, inner(q)) for q in np.linspace(0.137, 0.010, 18)] + [(0, inner(0))]
    o = lathe("bowl", side, "stoneware-light", segments=60, role="dynamic"); uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; k = 1 + 0.35 * c.z / 0.09; uv.data[l].uv = (c.x * k / 0.12 + (0 if p.normal.z > 0 else 0.37), c.y * k / 0.12)
    smooth(o, 45); r = random.Random(9); kinds = [("apple", 0.0365), ("orange", 0.0365), ("apple", 0.0365), ("lemon", 0.0290), ("orange", 0.0365), ("lemon", 0.0290), ("apple", 0.0365), ("orange", 0.0365), ("apple", 0.0365)]
    B = [(0.082 * math.cos(i * 2 * math.pi / 6), 0.082 * math.sin(i * 2 * math.pi / 6), 0.075, k[1]) for i, k in enumerate(kinds[:6])] + [(0.045 * math.cos(i * 2.094 + 0.4), 0.045 * math.sin(i * 2.094 + 0.4), 0.150, k[1]) for i, k in enumerate(kinds[6:])]
    P = settle(B); parts = []
    for i, ((kind, R), c) in enumerate(zip(kinds, P)):
        objs = gala(i) if kind == "apple" else orange(10 + i) if kind == "orange" else lemon(4 + i); pts = [v.co for q in objs[:1] for v in q.data.vertices]; mid = (Vector([min(p[k] for p in pts) for k in range(3)]) + Vector([max(p[k] for p in pts) for k in range(3)])) / 2; big = max((p - mid).length for p in pts); t = (r.uniform(-28, 28), r.uniform(-28, 28), r.uniform(0, 360)) if kind != "lemon" else (82, r.uniform(-10, 10), r.uniform(0, 360))
        for q in objs: q.data.transform(Matrix.Translation(-mid)); place(q, tuple(c), t); parts.append(q)
        print("FRUIT", kind, [round(v, 4) for v in c], "radius", R, "real", round(big, 4))
    together("fruit", parts, "dynamic")
