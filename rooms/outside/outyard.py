"""Everything soft around the house: lawn, beds with river stone and mulch, the floor of the woods, the far ground, and the black fence. finish(C) sets out the plants."""
import json, math, random
import bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import ROOT, add, unroll
from bl.house import PLAIN, faces, mesh_of
from bl.plants import cards, lawn_map, place
from outkit import Sheet
from outplan import *

LAWN = [-26, -60, 19, 33]                                            # where real blades grow: as far as visitors come, and a few meters more
STONES = [[tuple(p) for p in g[0]] for g in DRAWN["stones"]]; NEAR = (-21, -24, 17, 31)


def coarse(o, k):
    if o: unroll(o.data, [tuple(v.co * k) for v in o.data.vertices])
    return o


def soil():
    t = YARD["mulch"]; c = t.mean(1); stony = np.array([any(inside(P, x, y) for P in STONES) for x, y, _ in c])
    coarse(mesh_of("bed-stones", t[stony], "stone-river-rust", **OUT), 0.7); coarse(mesh_of("bed-mulch", t[~stony], "soil-mulch", **OUT), 0.7); mesh_of("lawn-edge", YARD["edge"], "soil-potting", role="dynamic"); pebbles()


def lawn():
    t = YARD["lawn"]; c = t.mean(1); near = (c[:, 0] > NEAR[0]) & (c[:, 0] < NEAR[2]) & (c[:, 1] > NEAR[1]) & (c[:, 1] < NEAR[3]); coarse(mesh_of("ground-lawn", t[near], "ground-lawn", **OUT), 0.33); mesh_of("far-lawn", t[~near], "ground-lawn", role="dynamic"); mesh_of("ground-woods", faces("woods", "outside"), "soil-mulch", role="dynamic")


def pebbles(seed=3):
    """Loose river stones along the edges of the paving, where the picture of them would look flat."""
    rnd = random.Random(seed); lines = [P for P in (PLAN["pool_deck"]["outline"], PLAN["walkway"]["outline"], PLAN["patio"]["outline"])]; hard = [ccw(P) for P in lines] + [ccw(PLAN["driveway"]["outline"])]; H = [ccw(p) for p in json.loads((ROOT / "house/house.json").read_text())["levels"]["main"]["outline"]]; s = Sheet(); g = (1 + 5 ** 0.5) / 2; ico = [Vector(v).normalized() for v in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    tri = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)); V, F, UV = [], [], []
    for P in [*lines, *STONES]:
        P = ccw(P); own = P in [ccw(l) for l in lines]
        for a, b in zip(P, P[1:] + P[:1]):
            a, b = Vector(a), Vector(b); d = b - a; m = Vector((d.y, -d.x)).normalized()
            for _ in range(int(d.length * (20 if own else 5))):
                p = a + d * rnd.random() + m * (abs(rnd.gauss(0, 0.16)) + 0.012 if own else -abs(rnd.gauss(0, 0.5)) - 0.05); x, y = p
                if any(inside(Q, x, y) for Q in hard + H) or not any(inside(Q, x, y) for Q in STONES): continue
                r = rnd.uniform(0.010, 0.022); M = Matrix.Rotation(rnd.random() * 6.28, 3, "Z") @ Matrix.Rotation(rnd.gauss(0, 0.3), 3, "X") @ Matrix.Diagonal((1.35, 1.0, 0.68)); i = len(V); z = ground(x, y) + 0.014; u, v = rnd.random(), rnd.random()
                V += [tuple(M @ (q * r * rnd.uniform(0.85, 1.12)) + Vector((x, y, z))) for q in ico]; UV += [(u + q.x * 0.010, v + q.y * 0.010) for q in ico]; F += [tuple(i + k for k in f) for f in tri]
    me = bpy.data.meshes.new("pebbles"); me.from_pydata(V, [], F); o = add("pebbles", me, "stone-river-rust", role="dynamic"); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for l in me.loops for c in UV[l.vertex_index]]); me.polygons.foreach_set("use_smooth", [True] * len(F))


def below(step=1.0, deep=0.12, x0=-18, x1=14, y0=-14, y1=30):
    """Dark soil a little under everything, or the sky shows through where the ground ends."""
    xs, ys = np.arange(x0, x1 + 0.01, step), np.arange(y0, y1 + 0.01, step); z = np.array([[ground(x, y) for x in xs] for y in ys]); low = z.copy()
    for d in (1, -1):
        for axis in (0, 1): low = np.minimum(low, np.roll(z, d, axis))
    low -= deep; H = [ccw(p) for p in json.loads((ROOT / "house/house.json").read_text())["levels"]["main"]["outline"]]; W = ccw(PLAN["pool"]["outline"]); out = []
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; p = [(xs[a], ys[b]) for a, b in q]
            if any(inside(P, *v) for v in (*p, (xs[i] + step / 2, ys[j] + step / 2)) for P in (*H, W)): continue      # not through the house or the pool
            a, b, c, d = [[*v, low[k, h]] for v, (h, k) in zip(p, q)]; out += [[a, b, c], [a, c, d]]
    mesh_of("ground-below", np.array(out, np.float32), "soil-mulch", role="dynamic")


def beyond(wide=110):
    """The land past the drawn part: lawns at the front and the sides, forest floor at the back. It sinks a little under the road, which goes on."""
    a, b, c, d = PLAN["site"]; xs = [a - wide, a - wide / 2, a - 14, *np.linspace(a, b, 23), b + 14, b + wide / 2, b + wide]; ys = [c - wide, c - wide / 2, c - 14, *np.linspace(c, d, 31), d + 14, d + wide / 2, d + wide]; out = {"far-lawn-beyond": [], "far-woods-beyond": []}
    z = lambda x, y: ground(x, y) - (0.05 if not (a <= x <= b) and -80 < y < -52 else 0.004)
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            m = ((x0 + x1) / 2, (y0 + y1) / 2)
            if a < m[0] < b and c < m[1] < d: continue
            p, q, r, s = ((x, y, z(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))); out["far-woods-beyond" if m[1] > 34 else "far-lawn-beyond"] += [[p, q, r], [p, r, s]]
    for k, t in out.items(): mesh_of(k, np.array(t, np.float32), "soil-mulch" if "woods" in k else "ground-lawn", role="dynamic")


def fence():
    """Black aluminum: posts, two rails above and one below, and square pickets between. The panels follow the slope. The gates are assets."""
    H = PLAN["fence"]["height"]; parts = []; posts = []; ends = {tuple(p) for g in PLAN["fence"]["gates"] for p in (g["from"], g["to"])}; up = Vector((0, 0, 1))
    for run in PLAN["fence"]["runs"]:
        for a, b in zip(run, run[1:]):
            a, b = Vector(a), Vector(b); L = (b - a).length; n = max(1, round(L / 1.9)); d = (b - a) / L; hang = [a + (b - a) * i / n for i in range(n + 1)]; posts += [tuple(p) for p in hang]
            for p, q in zip(hang, hang[1:]):
                za, zb = ground(*p), ground(*q); w = (q - p).length
                for h, t in ((H - 0.028, 0.030), (H - 0.185, 0.026), (0.115, 0.026)): parts.append(((*(p + d * 0.024), za + h), (*(q - d * 0.024), zb + h), 0.024, t, (-d.y, d.x, 0)))
                m = round((w - 0.05) / 0.112)
                for i in range(1, m): u = i / m; o = p.lerp(q, u); z = za + (zb - za) * u; parts.append(((*o, z + 0.055), (*o, z + H - 0.035), 0.016, 0.016, (d.x, d.y, 0)))
    P, seen = [], []
    for p in posts:
        if any(math.dist(p, q) < 0.03 for q in seen): continue
        seen.append(p); z = ground(*p); gate = any(math.dist(p, e) < 0.05 for e in ends); w = 0.075 if gate else 0.05; top = H + (0.10 if gate else 0.04); near = min((s for r in PLAN["fence"]["runs"] for s in zip(r, r[1:])), key=lambda s: abs(math.dist(s[0], p) + math.dist(p, s[1]) - math.dist(*s))); d = (Vector(near[1]) - Vector(near[0])).normalized(); way = (d.x, d.y, 0)
        P += [((*p, z - 0.1), (*p, z + top), w, w, way), ((*p, z + top), (*p, z + top + 0.012), w + 0.012, w + 0.012, way), ((*p, z + top + 0.012), (*p, z + top + 0.024), w * 0.7, w * 0.7, way)]
        if gate: ball(f"fence-ball-{len(seen)}", (*p, z + top + 0.024))
    from bl.common import smooth
    for name, q in (("fence", parts), ("fence-posts", P)): o = mesh_of(name, bars(q), "metal-black-powder", weld=0, role="dynamic"); smooth(o, 20)
    global HEIGHTS; HEIGHTS = {p: ground(*p) for p in seen}


def ball(name, at, r=0.043):
    from bl.common import lathe
    o = lathe(name, [(0, 2 * r + 0.012), *[(r * math.sin(a), r + 0.012 + r * math.cos(a)) for a in (math.radians(d) for d in range(20, 161, 20))], (0.02, 0.008), (0.026, 0.0)], "metal-black-powder", segments=20, role="dynamic"); o.data.transform(Matrix.Translation(at)); return o


def equipment():
    """Pads under the pool filter with its pump, a step lower under the heater, and under the air conditioner. Their tops are in house/layout/side-yard.json too."""
    from bl.common import box
    for k, (y0, y1, top) in enumerate(((4.95, 6.41, -2.02), (6.42, 7.35, -2.30), (2.18, 3.02, -1.37))): z = min(ground(x, y) for x in (6.80, 7.72) for y in (y0, y1)); box(f"equipment-pad-{k + 1}", (6.80, y0, z - 0.25), (7.72, y1, top), "concrete-slab-gray", bevel=0.012, role="dynamic")


def build(C):
    lawn(); soil(); below(); beyond(); fence(); equipment()
    for p in C.items:
        if p.room != "street": continue                                     # neighbors take their light from the probes
        for n, o in p.objects.items():
            if n.startswith("night-window"): o["lamp"] = "street-windows"; C.lamps["street-windows"] = dict(room="street", lumens=270, color="#ffa648", on_at=["night"], unbaked=True)
            else: o["role"] = "dynamic"
            o.pop("atlas", None)


# ---------------------------------------------------------------- plants

def stops():
    """What stops visitors although it cannot be seen: how far the yard goes, tree trunks, and steps, all from the plain house."""
    limit = [p[:2] for p in PLAIN["edge"][:-1]]; near = [t for t in PLAIN["trees"] if min(math.dist(t["at"][:2], p) for p in limit) < 30]
    return dict(edge=limit, trunks=[[*t["at"], round(t["trunk"] / 2 if t["height"] > 4 else t["crown"] * 0.3, 3)] for t in near], beds=[[p[:2] for p in b] for b in PLAIN["beds"]], steps=[round(float(v), 3) for v in faces("none", "outside").reshape(-1)])


def finish(C):
    """Plants come last: they are not part of the exported shapes."""
    lawn_map(ROOT / "build/house", LAWN); grown = json.loads((ROOT / "house/plants.json").read_text()); W = json.loads((ROOT / "build/plants/woods.json").read_text()); plants = [{k: v for k, v in p.items() if k != "id"} for l in (*(v for k, v in grown.items() if k != "note"), W["trees"], W["plants"]) for p in l]
    place(plants); [cards(w, (0, 8)) for w in W["cards"]]
    return dict(woods=W["cards"], plants=plants, stops=stops())
