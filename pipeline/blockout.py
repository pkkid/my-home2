#!/usr/bin/env python3
"""The whole house and yard as plain shapes to walk through, from house/ alone.
    uv run --with shapely --with numpy --with scipy --with manifold3d pipeline/blockout.py
Writes build/blockout/blockout.json and shell.bin, and checks that every room can be reached on foot."""
import scipy.sparse, scipy.sparse.csgraph
import heapq, json, math, re, sys
import numpy as np
import shapely
from scipy.interpolate import RBFInterpolator
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union
from forms import form
from house import H, LAYOUT, LIGHTS, OPENINGS, ROOMS, ROOT, YARD, cut, name_of, paved, piece, shape
from shell import PLANES, Z, build

OUT = ROOT / "build/blockout"; OUT.mkdir(parents=True, exist_ok=True)
r3 = lambda v: [round(float(x), 3) for x in v]
RADIUS, STEP, TALL = 0.2, 0.26, 1.7
meshes = []                                    # (kind, room, triangles)
SITE = tuple(YARD["site"])                     # the ground that is drawn: x from, to, y from, to

# ---------------------------------------------------------------- ground
P = lambda o: Polygon(o["outline"] if isinstance(o, dict) else o).buffer(0)
known = [(*p["xy"], p["z"]) for p in H["grade"]["points"]]
known += [(x, s["y"], s["z"][k]) for s in YARD["slope"] for k, x in enumerate((-16, 2, 20))] + [(x, y, -0.55 - 0.012 * abs(x + 2)) for x in (-14, -6, 2, 9) for y in (-8, -13)] + [(3, -20, -0.72), (3, -30, -0.95), (3, -42, -1.2), (3, -52, -1.4), (14, -45, -1.4), (-16, -45, -1.35), (28, -45, -1.6), (-34, -45, -1.4)] + [(-12, -22, -0.75), (-12, -30, -0.95), (-12, -38, -1.1), (6, -20, -0.7), (6, -30, -0.95), (22, -20, -1.1), (22, -4, -1.3), (20, 10, -2.0), (17, 20, -2.75), (-22, -10, -0.8), (-22, 4, -1.2), (-20, 14, -1.9), (-16, 22, -2.6), (-30, -20, -1.0), (-34, 6, -1.2), (-34, 24, -2.4), (34, -20, -1.4), (34, 20, -2.7), (-40, 44, -3.2), (36, 44, -3.6)]
known += [(x, y, -1.55) for x in range(-44, 45, 14) for y in (-59, -63, -67, -72)]
flat = unary_union([P(YARD["pool_deck"]), P(YARD["patio"])]); known += [(x, y, -2.68 - 0.007 * max(0, y - 8)) for x in np.arange(-8, 9.1, 1.6) for y in np.arange(8.4, 24, 1.6) if flat.buffer(0.4).contains(Point(x, y))]      # paving is nearly level
known = np.array(sorted({(round(a, 2), round(b, 2)): c for a, b, c in known}.items()), dtype=object)
pts = np.array([k for k in known[:, 0]], float); hs = known[:, 1].astype(float)
rbf = RBFInterpolator(pts, hs, kernel="linear", smoothing=0.05, neighbors=24)
CELL = 0.8; gx, gy = np.arange(SITE[0], SITE[1] + CELL / 2, CELL), np.arange(SITE[2], SITE[3] + CELL / 2, CELL)
grid = rbf(np.stack(np.meshgrid(gx, gy), -1).reshape(-1, 2)).reshape(len(gy), len(gx))
for _ in range(1): grid[1:-1, 1:-1] = (grid[1:-1, 1:-1] * 4 + grid[:-2, 1:-1] + grid[2:, 1:-1] + grid[1:-1, :-2] + grid[1:-1, 2:]) / 8


def ground(x, y):
    i, j = np.clip((x - gx[0]) / CELL, 0, len(gx) - 1.001), np.clip((y - gy[0]) / CELL, 0, len(gy) - 1.001); a, b = int(i), int(j); u, v = i - a, j - b
    p, q, r, s = grid[b, a], grid[b, a + 1], grid[b + 1, a], grid[b + 1, a + 1]     # two triangles per cell, split from the lower left to the upper right
    return float(p + u * (q - p) + v * (s - q) if u >= v else p + v * (r - p) + u * (s - r))


def left_turn(q): return (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0
def triangles(g):
    out = []
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and p.area > 1e-6: out += [np.array(t.exterior.coords[:3]) for t in shapely.constrained_delaunay_triangles(p).geoms if t.area > 1e-8]
        elif p.geom_type in ("MultiPolygon", "GeometryCollection"): out += triangles(p)
    return out


def drape(area):
    """Lays a plan shape on the ground."""
    x0, y0, x1, y1 = area.bounds; out = []; shapely.prepare(area)
    for a in range(max(0, int((x0 - gx[0]) / CELL)), min(len(gx) - 1, int((x1 - gx[0]) / CELL) + 1)):
        for b in range(max(0, int((y0 - gy[0]) / CELL)), min(len(gy) - 1, int((y1 - gy[0]) / CELL) + 1)):
            c = [(gx[a], gy[b]), (gx[a + 1], gy[b]), (gx[a + 1], gy[b + 1]), (gx[a], gy[b + 1])]
            for t in ((c[0], c[1], c[2]), (c[0], c[2], c[3])):
                tri = Polygon(t)
                if not area.intersects(tri): continue
                for q in triangles(tri if area.contains(tri) else area.intersection(tri)):
                    if not left_turn(q): q = q[::-1]
                    out.append([(px, py, ground(min(px, gx[-1]), min(py, gy[-1]))) for px, py in q])
    return np.array(out, np.float32).reshape(-1, 3, 3)


def slab(p, z0, z1):
    """A plan shape as a solid block."""
    p = shapely.geometry.polygon.orient(Polygon(p) if not hasattr(p, "exterior") else p); out = []
    for q in triangles(p):
        if not left_turn(q): q = q[::-1]
        out += [[(*v, z1) for v in q], [(*v, z0) for v in q[::-1]]]
    c = list(p.exterior.coords)
    for a, b in zip(c, c[1:]): out += [[(*a, z0), (*b, z0), (*b, z1)], [(*a, z0), (*b, z1), (*a, z1)]]
    return np.array(out, np.float32)


def hull(points):
    from scipy.spatial import ConvexHull
    p = np.array(points, float); h = ConvexHull(p); mid = p.mean(0); out = []
    for s in h.simplices:
        t = p[s]; out.append(t if np.dot(np.cross(t[1] - t[0], t[2] - t[0]), t[0] - mid) > 0 else t[::-1])
    return np.array(out, np.float32)


house_plan = unary_union([Polygon(p).buffer(0) for p in H["levels"]["main"]["outline"]]).difference(unary_union([P(H[k]["plan"]) for k in ("nook", "dining_bay")]).buffer(0.001)).buffer(-0.001).buffer(0.001)
porch = unary_union([P(H["porch"][k]) for k in ("slab", "step")]); D = YARD["deck"]; dm = unary_union([P(D["main"]), P(D["landing"])]).buffer(0.001).buffer(-0.001); pool, pool_deck = P(YARD["pool"]), P(YARD["pool_deck"]); drive_plan, walk_plan = P(YARD["driveway"]), P(YARD["walkway"])
left = box(SITE[0], SITE[2], SITE[1], SITE[3]).difference(unary_union([house_plan.buffer(-0.02), porch.buffer(-0.02), pool.buffer(YARD["pool"]["rim"])]))
def rounded(g, r): return g.buffer(0.3).buffer(-0.3 - r).buffer(2 * r).buffer(-r)
def flowing(line, step=0.5, sway=0.35):
    """A soft, slightly uneven line through measured points, like the edge of a wood."""
    P = [np.array(p, float) for p in line]; out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
        for t in np.arange(0, 1, step / max(math.dist(b, c), step)): q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); out.append((q[0], q[1] + sway * (math.sin(q[0] * 0.9) * 0.6 + math.sin(q[0] * 2.3 + 1) * 0.4)))
    return out + [tuple(P[-1])]
# Beds have soft outlines, as somebody with a spade cuts them. Slivers of lawn between them become bed.
hard = unary_union([drive_plan, walk_plan, P(YARD["patio"]), pool_deck, pool.buffer(YARD["pool"]["rim"]), house_plan, porch, P(YARD["road"]), P(YARD["neighbor_drive"])])
stony = unary_union([P(b) for b in YARD["beds"] if b["ground"] == "river-stone"]); soft = rounded(unary_union([hard, *[P(b).buffer(0.05) for b in YARD["beds"]]]), 0.4)
woods = Polygon([(SITE[0], SITE[3]), *[(float(np.clip(x, *SITE[:2])), y) for x, y in flowing(YARD["woods_edge"])], (SITE[1], SITE[3])]).buffer(0)
green = left.difference(unary_union([soft, hard])); lawn = green.buffer(-0.3).buffer(0.3); beds_all = soft.union(green.difference(lawn).intersection(soft.buffer(0.7))).difference(hard).buffer(0)
beds = [g for g in getattr(beds_all, "geoms", [beds_all]) if g.area > 0.05 and any(g.intersection(P(b)).area > 0.1 for b in YARD["beds"])]
for kind, area in [("asphalt", P(YARD["road"])), ("asphalt", drive_plan), ("asphalt", P(YARD["neighbor_drive"])), ("stone", walk_plan), ("pavers", P(YARD["patio"])), ("concrete", pool_deck), ("gravel", unary_union(beds).intersection(stony.buffer(0.6))), ("mulch", unary_union(beds)), ("woods", woods), ("lawn", left)]:
    part = left.intersection(area.buffer(0)); left = left.difference(area.buffer(0)); meshes.append((kind, "outside", drape(part))); lawn_plan = part

for x0, x1 in ((SITE[0] - 25, SITE[0]), (SITE[1], SITE[1] + 25)):      # more ground behind the edge, plain
    meshes.append(("beside", "outside", np.array([t for y0, y1 in zip(gy, gy[1:]) for a, b in [(ground(x0, y0), ground(x0, y1))] for t in ([(x0, y0, a), (x1, y0, a), (x1, y1, b)], [(x0, y0, a), (x1, y1, b), (x0, y1, b)])], np.float32)))
meshes.append(("beside", "outside", np.array([t for a, b in zip([SITE[0] - 25, *gx], [*gx, SITE[1] + 25]) for p, q in [(ground(a, SITE[2]), ground(b, SITE[2]))] for t in ([(a, SITE[2] - 20, p + 0.06), (b, SITE[2] - 20, q + 0.06), (b, SITE[2], q)], [(a, SITE[2] - 20, p + 0.06), (b, SITE[2], q), (a, SITE[2], p)])], np.float32)))
# The same yard as visitors see it: beds lie a little lower than the lawn along its cut edge, then rise into a soft mound. rooms/outside/outyard.py puts it on screen.
bed_plan = unary_union(beds)
def mound(x, y):
    p = Point(x, y); d, e = p.distance(lawn_plan), p.distance(hard); return min(np.interp(d, [0.03, 0.16, 0.5, 1.1], [-0.05, -0.012, 0.022, 0.04]), np.interp(e, [0.05, 0.4, 1.0], [-0.012, 0.02, 0.04])) + 0.007 * (math.sin(x * 5.1 + 1.3 * math.sin(y * 3.7)) + math.sin(y * 6.3 + 1.7 * math.sin(x * 2.9)))
def finely(area, cell, lift):
    x0, y0, x1, y1 = area.bounds; out = []; shapely.prepare(area)
    for a in np.arange(math.floor(x0 / cell), x1 / cell):
        for b in np.arange(math.floor(y0 / cell), y1 / cell):
            c = box(a * cell, b * cell, (a + 1) * cell, (b + 1) * cell)
            if area.intersects(c): out += [[(px, py, ground(px, py) + lift(px, py)) for px, py in (q if left_turn(q) else q[::-1])] for q in triangles(area.intersection(c))]
    return np.array(out, np.float32).reshape(-1, 3, 3)
def edge(area, others, deep):
    """The cut side of the lawn, seen from a bed."""
    line = area.boundary.intersection(others.buffer(0.002)); out = []
    for l in getattr(line, "geoms", [line]):
        if l.geom_type != "LineString": continue
        for (x0, y0), (x1, y1) in zip(l.coords, l.coords[1:]):
            m = Point((x0 + x1) / 2 - (y1 - y0) * 1e-2 / max(math.dist((x0, y0), (x1, y1)), 1e-6), (y0 + y1) / 2 + (x1 - x0) * 1e-2 / max(math.dist((x0, y0), (x1, y1)), 1e-6))
            if area.contains(m): x0, y0, x1, y1 = x1, y1, x0, y0
            A, B, C, D = (x0, y0, ground(x0, y0)), (x1, y1, ground(x1, y1)), (x1, y1, ground(x1, y1) - deep), (x0, y0, ground(x0, y0) - deep); out += [(A, B, C), (A, C, D)]
    return np.array(out, np.float32).reshape(-1, 3, 3)
rims = [bed_plan.buffer(-k) for k in (0.05, 0.16, 0.45)]; bands = [bed_plan.difference(rims[0]), rims[0].difference(rims[1]), rims[1].difference(rims[2]), rims[2]]
gone = Polygon()
np.savez_compressed(OUT / "yard.npz", mulch=np.concatenate([finely(b, 0.4, mound) for b in bands if not b.is_empty]), edge=edge(lawn_plan, bed_plan, 0.09), lawn=drape(lawn_plan), ground=np.array([[x, y, ground(x, y)] for y in gy for x in gx], np.float32))
def rings(v, e=0.01): return [[[[round(x, 3), round(y, 3)] for x, y in r.coords] for r in (g.exterior, *g.interiors)] for g in getattr(shapely.simplify(v, e), "geoms", [v]) if g.geom_type == "Polygon" and g.area > 0.02]
(OUT / "yard.json").write_text(json.dumps({"about": "Outlines after smoothing, in house x and y. Rings: the first is the outside, the others are holes", "grid": {"x0": float(gx[0]), "y0": float(gy[0]), "cell": CELL, "nx": len(gx), "ny": len(gy)}, **{k: rings(v) for k, v in (("beds", bed_plan), ("stones", bed_plan.intersection(stony.buffer(0.6))), ("lawn", lawn_plan), ("woods", woods), ("hard", unary_union(list(paved().values()))))}}))

# ---------------------------------------------------------------- house and outdoor structures
faces, _ = build(); meshes += [(k, r, a) for (k, r), a in faces.items()]
dz = D["top_z"]; meshes.append(("deck", "outside", slab(dm.difference(house_plan.union(P(H["nook"]["plan"])).buffer(0.001)), dz - 0.27, dz)))
PZ = YARD["pool"]["water_z"]; meshes += [("water", "outside", slab(pool, PZ - 0.02, PZ))]; rim = pool.buffer(YARD["pool"]["rim"]).difference(pool); pool_z = ground(0, 15.8)
meshes.append(("concrete", "outside", np.concatenate([slab_ring for slab_ring in [np.array([[(*v, pool_z + 0.02) for v in (q if left_turn(q) else q[::-1])] for q in triangles(rim)], np.float32)]])))
c = list(shapely.geometry.polygon.orient(pool).exterior.coords); meshes.append(("concrete", "outside", np.array([t for a, b in zip(c, c[1:]) for t in ([(*b, PZ - 1.4), (*a, PZ - 1.4), (*a, pool_z + 0.02)], [(*b, PZ - 1.4), (*a, pool_z + 0.02), (*b, pool_z + 0.02)])], np.float32)))
meshes.append(("none", "outside", slab(pool.buffer(0.02), pool_z - 0.4, pool_z + 1.1)))      # nobody walks on water
ds = D["stairs"]; sx, sy, n = ds["x"], ds["y"], ds["risers"]; foot = ground(sum(sx) / 2, sy[1]); run = (sy[1] - sy[0]) / (n - 1); rise = (dz - foot) / n
DECK_STAIRS = box(sx[0], sy[0], sx[1], sy[1]); meshes += [("deck", "outside", slab(box(sx[0], sy[0] + run * k, sx[1], sy[0] + run * (k + 1) + 0.02), dz - rise * (k + 1) - 0.045, dz - rise * (k + 1))) for k in range(n - 1)]
meshes.append(("none", "outside", hull([(x, y, z) for x in sx for y, z in ((sy[0], dz), (sy[0], dz - 0.6), (sy[1] + run, foot), (sy[1] + run, foot - 0.3))])))      # feet glide up a slope
meshes += [("trim", "outside", hull([(x + q, y, z + k) for q in (0, 0.04) for y, z in ((sy[0], dz - 0.06), (sy[1], foot + 0.12)) for k in (-0.26, 0)])) for x in (sx[0] - 0.02, sx[1] - 0.02)]
for x, y, w, d, h in YARD["neighbors"]:      # neighbors, invented
    z = ground(min(max(x, gx[0] + 1), gx[-1] - 1), max(y, gy[0] + 1)) - 0.5; b = [(x + i * w / 2, y + j * d / 2) for i in (-1, 1) for j in (-1, 1)]; meshes.append(("far", "outside", hull([(*q, z) for q in b] + [(*q, z + h * 0.7) for q in b] + [(x - w / 2, y, z + h), (x + w / 2, y, z + h)])))

boxes = []                                     # loose boxes in world space: (kind, x, y, z, w, d, h, turn in degrees, solid)
def post(kind, x, y, z0, z1, t, solid=True): boxes.append((kind, x, y, z0, t, t, z1 - z0, 0, solid))
blockers = []                                  # lines nobody can cross, for the walking check
for x, y in D["posts"]: post("wood", x, y, ground(x, y) - 0.1, dz - 0.27, 0.14)
for a, b in D["rails"]:
    a, b = np.array(a), np.array(b); L = math.dist(a, b); m = (a + b) / 2; turn = math.degrees(math.atan2(*(b - a)[::-1])); n = max(1, round(L / 1.8)); blockers.append(LineString([a, b]))
    boxes += [("trim", *m, dz + 0.96, L, 0.07, 0.05, turn, True), ("trim", *m, dz + 0.09, L, 0.05, 0.05, turn, True)] + [("iron", *(a + (b - a) * i / (L / 0.12)), dz + 0.12, 0.02, 0.02, 0.85, turn, False) for i in range(1, int(L / 0.12))]; [post("trim", *(a + (b - a) * i / n), dz - 0.02, dz + 1.08, 0.12) for i in range(n + 1)]
    boxes.append(("none", *m, dz, L, 0.05, 1.05, turn, True))
for x in (sx[0] + 0.04, sx[1] - 0.04): meshes += [("trim", "outside", hull([(x + q, y, z + k) for q in (-0.03, 0.03) for y, z in ((sy[0], dz + 0.98), (sy[1], foot + rise + 0.98)) for k in (0, 0.05)])), ("none", "outside", hull([(x + q, y, z + k) for q in (-0.02, 0.02) for y, z in ((sy[0], dz), (sy[1], foot + rise)) for k in (0, 1)]))]; post("trim", x, sy[1], foot, foot + rise + 1.05, 0.12)
FH = YARD["fence"]["height"]; fence_lines = []
for r in YARD["fence"]["runs"]:
    fence_lines.append(LineString(r))
    for a, b in zip(r, r[1:]):
        a, b = np.array(a), np.array(b); L = math.dist(a, b); turn = math.degrees(math.atan2(*(b - a)[::-1])); n = max(1, round(L / 1.9)); hang = [a + (b - a) * i / n for i in range(n + 1)]; zs = [ground(*q) for q in hang]
        for p, q, za, zb in zip(hang, hang[1:], zs, zs[1:]):
            w = np.array([b[1] - a[1], a[0] - b[0]]) / L * 0.013; meshes += [("iron", "outside", hull([(*(o + s * w), z + h + k) for o, z in ((p, za), (q, zb)) for s in (-1, 1) for k in (0, 0.03)])) for h in (0.12, FH - 0.2, FH - 0.05)]
            boxes += [("iron", *(p + (q - p) * i / 17), za + (zb - za) * i / 17 + 0.05, 0.016, 0.016, FH - 0.05, turn, False) for i in range(1, 17)]
            meshes.append(("none", "outside", hull([(*(o + s * w), z + k) for o, z in ((p, za), (q, zb)) for s in (-1, 1) for k in (0, 1.6)])))
        for q, z in zip(hang, zs): post("iron", *q, z - 0.05, z + FH + 0.04, 0.05)


def rail(path, z0s, z1s):
    """An iron railing: foot and hand height at both ends of the path."""
    p = [np.array(q) for q in path]; total = sum(math.dist(a, b) for a, b in zip(p, p[1:])); done = 0; blockers.append(LineString(path))
    for a, b in zip(p, p[1:]):
        L = math.dist(a, b); f, g = done / total, (done + L) / total; done += L; n = np.array([b[1] - a[1], a[0] - b[0]]) / L * 0.02; lo = [z0s[0] + (z0s[1] - z0s[0]) * k for k in (f, g)]; hi = [z1s[0] + (z1s[1] - z1s[0]) * k for k in (f, g)]
        bar = lambda za, zb, t: hull([(*(q + s * n), z + k) for q, z in ((a, za), (b, zb)) for s in (-1, 1) for k in (0, t)]); meshes.append(("iron", "stairs", bar(*hi, 0.03))); meshes.append(("iron", "stairs", bar(*lo, 0.02)))
        meshes.append(("none", "stairs", hull([(*(q + s * n), z) for q, za, zb in ((a, lo[0], hi[0]), (b, lo[1], hi[1])) for s in (-1, 1) for z in (za, zb)])))
        k = max(1, round(L / 0.13)); [post("iron", *(a + (b - a) * i / k), lo[0] + (lo[1] - lo[0]) * i / k, hi[0] + (hi[1] - hi[0]) * i / k, 0.016, False) for i in range(k + 1)]


for q in H["railings"]:
    if "path" not in q: continue
    rail(q["path"], q["foot"], q["hand"])
WALL = {"front": (0, 1, 180), "back": (0, -1, 0), "left": (1, 0, 90), "right": (-1, 0, 270)}      # into the room, and how a thing on that wall is turned
for h in H["heaters"]:
    a, b = np.array(h["from"]), np.array(h["to"]); nx, ny, _ = WALL[h["wall"]]; m = (a + b) / 2 + np.array([nx, ny]) * 0.03; L = math.dist(a, b); boxes.append(("heater", *m, Z[h["level"]], *((L, 0.06) if ny else (0.06, L)), h["height"], 0, False))

# windows, and doors that stay shut
for o in OPENINGS:
    z, w, d = Z[o["level"]], o["width"], o["depth"]; turn = 90 if o["wall"] in ("left", "right") else o.get("angle", 0)
    if o["kind"] == "window":
        h = o["top"] - o["bottom"]; c = o["center"]; along = np.array([math.cos(math.radians(turn)), math.sin(math.radians(turn))]); boxes.append(("glass", *c, z + o["bottom"], w, 0.015, h, turn, True))
        if o.get("shape"): continue
        t = 0.05; boxes += [("trim", *c, z + o["bottom"], w, 0.06, t, turn, False), ("trim", *c, z + o["top"] - t, w, 0.06, t, turn, False)] + [("trim", *(c + along * s * (w - t) / 2), z + o["bottom"], t, 0.06, h, turn, False) for s in (-1, 1)] + [("trim", *(c + along * (w * k)), z + o["bottom"], t, 0.06, h, turn, False) for k in ([-0.28, 0.28] if w > 2.5 else [0] if o.get("units") == 2 else [])] + ([] if o.get("casement") or h < 0.5 or o.get("glass_block") else [("trim", *c, z + o["bottom"] + h * 0.5 - 0.02, w, 0.05, 0.04, turn, False)])
    if o["kind"] == "overhead-door": boxes.append(("trim", *o["center"], z - 0.02, w, 0.05, o["top"] + 0.02, 0, True))

for q in H["porch"]["columns"]: post("none", *q["xy"], *q["z"], q["size"])
# ---------------------------------------------------------------- lights, switches, pictures
labels = []; fans = []
for l in LIGHTS["lights"]:
    x, y, z = l["position"]; k = l["kind"]; outdoors = l["room"] not in ROOMS
    if outdoors and k == "exterior" and "path" in l["id"]: z = ground(x, y) + 0.35
    if k == "fan-light": boxes += [("lamp", x, y, z - 0.05, 0.28, 0.28, 0.14, 0, False), ("dark", x, y, z + 0.09, 0.14, 0.14, 0.14, 0, False)]; fans.append(dict(room=l["room"], at=r3((x, y, z + 0.14))))
    elif k in ("table", "floor"): boxes += [("lamp", x, y, z - 0.1, 0.26, 0.26, 0.22, 0, False), ("dark", x, y, z - (0.42 if k == "table" else 1.45), 0.05, 0.05, 0.32 if k == "table" else 1.35, 0, False)]
    elif k == "chandelier": boxes += [("lamp", x, y, z - 0.1, 0.75 if l["room"] == "dining" else 0.5, 0.12 if l["room"] == "dining" else 0.5, 0.2, 0, False), ("dark", x, y, z + 0.1, 0.03, 0.03, 0.5, 0, False)]
    else: boxes.append(("lamp", x, y, z - 0.05, 0.16, 0.16, 0.1, 0, False))
switches = [dict(id=s["id"], room=s["room"], at=r3((*s["position"][:2], s["position"][2] - 0.06)), size=[0.075 if len(s["levers"]) < 2 else 0.13] * 2 + [0.115], fan=any(v["runs"] == "fan" for v in s["levers"])) for s in LIGHTS["switches"]]
for r, lay in LAYOUT.items():
    for a in lay.get("art", []):
        wall = str(a.get("wall", "")).split(" ")[0].strip(",") ; turn = WALL.get(wall, (0, 0, 0))[2]
        if wall not in WALL: continue
        x, y, z = a["center"]; w, h = a["size"][:2]; nx, ny, _ = WALL[wall]; boxes.append(("art", x + nx * 0.012, y + ny * 0.012, z - h / 2, w, 0.02, h, turn, False)); labels.append(dict(text="Picture: " + (lambda s: s if len(s) < 46 else s[:46].rsplit(" ", 1)[0].rstrip(",") + "...")(re.split(r"[.;(]", (a.get("picture") or a.get("look", "")))[0].strip()), at=r3((x + nx * 0.03, y + ny * 0.03, z)), room=r, size=r3((w, 0.02, h))))

# ---------------------------------------------------------------- furniture
items = []; SKIP = re.compile("outlet|^sink|^bedding|^gazebo|line-set|register|^shower-door")
nook_plan = P(H["nook"]["plan"])
def surface(x, y):
    p = Point(x, y); return dz if dm.contains(p) else H["porch"]["slab"]["top_z"] if P(H["porch"]["slab"]).contains(p) else H["porch"]["step"]["top_z"] if porch.contains(p) else ground(x, y)
for r, lay in LAYOUT.items():
    for f in lay["items"]:
        if SKIP.search(f["asset"]) or r == "street": continue      # the street stays plain boxes here
        x, y, z = f["position"]
        if r not in ROOMS and not (r == "exterior" and z > 0.2): z += surface(x, y)
        parts, seats, opens = form(f["asset"], f["size"]); items.append(dict(f=f, id=f["id"], room=r, asset=f["asset"], label=name_of(f), at=[x, y, z], turn=f["rotation"], size=f["size"], parts=parts, seats=seats, opens=opens, solid=f.get("solid", True)))
trees = []
BIG = {"maple": (0.36, 6), "oak": (0.5, 8), "spruce-norway": (0.44, 5), "hemlock": (0.4, 5)}      # trunk and crown of the grown trees that stand in the neighbors' yards
for q in json.loads((ROOT / "house/plants.json").read_text())["garden"] + json.loads((ROOT / "house/plants.json").read_text())["street"]:
    x, y = q["position"][:2]; big = q.get("tree") or next((v for k, v in BIG.items() if q["plant"].startswith(k)), None)
    if big: trees.append(dict(at=r3((x, y, ground(x, y))), trunk=big[0], height=q.get("height", 11), crown=big[1], kind="cone" if re.search("spruce|pine", q["plant"]) else "round", clear=q.get("clear", 0.3 if "spruce" in q["plant"] else 3), label=q.get("label", "Tree")))
    elif q.get("height", 0) > 0.4: trees.append(dict(at=r3((x, y, ground(x, y))), trunk=0.05, height=q["height"], crown=q.get("crown", 0.8), kind="round", clear=-0.12, label=q.get("label", "Shrub")))
if not trees:      # until the real plants are placed: what the aerial photo shows
    for q in YARD["trees"] + YARD["shrubs"]:
        x, y = q["at"]; big = q in YARD["trees"]; tall = 14 if "tall" in q["kind"] else 4 * q["r"] if "spruce" in q["kind"] else 3 * q["r"]
        trees.append(dict(at=r3((x, y, ground(x, y))), trunk=0.35 if big else 0.05, height=tall if big else 1.2 * q["r"], crown=2 * q["r"], kind="cone" if "spruce" in q["kind"] else "round", clear=(4 if "bare" in q["kind"] else 0.3 if "spruce" in q["kind"] else 1.6) if big else -0.12, label=q["kind"].split(",")[0].capitalize()))
rng = np.random.default_rng(4); shapely.prepare(woods)
for _ in range(4000):
    if len(trees) > 230: break
    x, y = rng.uniform(SITE[0] + 1, SITE[1] - 1), rng.uniform(-10, SITE[3] - 1)
    if woods.contains(Point(x, y).buffer(0.8)) and all(math.dist(t["at"][:2], (x, y)) > 2.4 for t in trees): trees.append(dict(at=r3((x, y, ground(x, y))), trunk=round(rng.uniform(0.12, 0.3), 2), height=round(rng.uniform(9, 16), 1), crown=round(rng.uniform(3.5, 6), 1), kind="round", clear=4.0, label="Tree in the woods"))

# ---------------------------------------------------------------- where people can walk
def footprint(i, only=None):
    """Plan shapes of the parts of an item that a walking body would hit."""
    base = Z[ROOMS[i["room"]]["level"]] if i["room"] in ROOMS else surface(*i["at"][:2]); out = []
    for bx, by, bz, w, d, h, tone in i["parts"]:
        z0 = i["at"][2] + bz
        if z0 < base + TALL and z0 + h > base + STEP: out.append(translate(rotate(translate(box(-w / 2, -d / 2, w / 2, d / 2), bx, by), i["turn"], origin=(0, 0)), *i["at"][:2]))
    return unary_union(out) if out else Polygon()


edge = Polygon(YARD["limit"]).buffer(0)      # how far visitors can go: the lawn, up to the road and the woods
edge = max(getattr(edge.difference(woods.buffer(0.1)).buffer(-0.6), 'geoms', [edge.difference(woods.buffer(0.1)).buffer(-0.6)]), key=lambda p: p.area).buffer(0.6); edge = Polygon(edge.exterior).simplify(0.05)
RAILS = {l: [LineString(q["path"]) for q in H["railings"] if q["level"] == l] for l in ("main", "upper")}; well = [Polygon(t).bounds for t in H["stairs"][0]["treads"]]
def leaf(s, at):                                # a door leaf on the plan, at "from" or "to"
    a = math.radians(s[at]); x, y = s["hinge"]; return LineString([(x, y), (x + s["width"] * math.cos(a), y + s["width"] * math.sin(a))]).buffer(0.03)
opening = lambda o: cut(o, 0.16 if o.get("angle") else 0.05) if o["bottom"] < 0.2 and o["id"] not in ("garage-overhead", "garage-service-door") else Polygon()
def free(levels, moved=()):
    """Free floor for the middle of a body, on the levels that make one connected map."""
    rooms = [r for r in ROOMS if ROOMS[r]["level"] in levels]; space = [shape(r) for r in rooms] + [opening(o) for o in OPENINGS if o["level"] in levels]
    lines = RAILS["main"] if "main" in levels else RAILS["upper"] if "upper" in levels else []; lines = list(lines); space = [g.difference(shape("stairs")) if "main" in levels else g for g in space]
    stuff = [footprint(i) for i in items if i["solid"] and i["id"] not in moved and (i["room"] in rooms or ("main" in levels and i["room"] not in ROOMS))]
    stuff += [leaf(s, "to") for o in OPENINGS if o["level"] in levels and o.get("opens") == "yes" and not any(r.startswith("closet") or r in ("pantry", "shower") for r in o["rooms"]) for s in o.get("swing", [])]      # doors between rooms stand open, but the one to the basement would close the passage
    if "main" in levels:
        yard = edge.difference(unary_union([house_plan, nook_plan, P(H["dining_bay"]["plan"]), pool, DECK_STAIRS, dm])); space.append(yard); lines += fence_lines
        stuff += [Point(t["at"][:2]).buffer(t["trunk"] / 2 if t["height"] > 4 else t["crown"] * 0.3).difference(house_plan) for t in trees] + [Point(*c["xy"]).buffer(0.13) for c in H["porch"]["columns"]] + [Point(*p).buffer(0.09) for p in D["posts"]]
    if "deck" in levels: space.append(dm.difference(nook_plan)); lines += blockers
    g = unary_union(space).buffer(-RADIUS, join_style=2).difference(unary_union([s for s in stuff if not s.is_empty] + [l.buffer(0.01) for l in lines]).buffer(RADIUS)); return g


levels_low = ["main", "garage"]
def part_with(g, p): return next((q for q in getattr(g, "geoms", [g]) if q.buffer(0.02).contains(Point(p))), None)
START = (-2.6, -10.5); AT = {"foyer": (0.0, 1.0), "deck": (0.5, 10.6), "up": (-1.2, 2.95), "down": (-1.5, 2.6), "patio": (0.5, 12.6)}
inside_ = free(levels_low); upper = free(["upper"]); cellar = free(["basement"])
# The yard, the main floor, and the basement meet at the doors: three maps that share points, because the ground outside is at two heights.
ground_floor = inside_; walk_main, walk_up = part_with(ground_floor, START), part_with(upper, AT["up"]); walk_down = part_with(cellar, AT["down"])
deck_plan = dm.difference(nook_plan).buffer(-RADIUS, join_style=2).difference(unary_union(blockers).buffer(RADIUS + 0.01)); walk_deck = max(getattr(deck_plan, "geoms", [deck_plan]), key=lambda g: g.area)
for n, g in (("the start", walk_main), ("the upper hall", walk_up), ("the basement hall", walk_down)): assert g, n + " is blocked"
for p in (AT["foyer"], AT["patio"]): assert walk_main.buffer(0.05).contains(Point(p)), f"{p} cannot be reached from the start"
bad = []; level_of = lambda r: ROOMS[r]["level"] if r in ROOMS else "main"; walk_of = lambda r: walk_deck if r == "deck" else {"upper": walk_up, "basement": walk_down}.get(level_of(r), walk_main)
for r in ROOMS:
    if r == "stairs" or r.startswith("closet") or r in ("pantry", "shower"): continue
    here = walk_of(r).intersection(shape(r)); all_free = {"upper": upper, "basement": cellar}.get(level_of(r), ground_floor).intersection(shape(r))
    if here.area < 0.05: bad.append(f"{r} cannot be reached on foot")
    elif all_free.area - here.area > 0.15: print(f"note  {r}: {all_free.area - here.area:.1f} square meters of floor are closed in")

if "--map" in sys.argv:                       # a picture of where people can walk, for finding out what blocks them
    for name, g, walk, lv in (("low", ground_floor, walk_main, levels_low), ("down", cellar, walk_down, ["basement"]), ("up", upper, walk_up, ["upper"])):
        rooms = [r for r in ROOMS if ROOMS[r]["level"] in lv]
        d = lambda s, style: "".join(f'<path d="{"".join("M" + "L".join(f"{x:.3f} {-y:.3f}" for x, y in ring.coords) + "Z" for ring in (p.exterior, *p.interiors))}" style="fill-rule:evenodd;{style}"/>' for p in getattr(s, "geoms", [s]) if p.geom_type == "Polygon")
        (OUT / f"walk-{name}.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-15 -16 30 22" width="1500" height="1100"><rect x="-15" y="-16" width="30" height="22" fill="#fff"/>' + "".join(d(shape(r), "fill:#ddd") for r in rooms) + d(g, "fill:#f99") + d(walk, "fill:#9d9") + "".join(d(footprint(i), "fill:#5577cc88") for i in items if i["solid"] and (i["room"] in rooms or (name == "low" and i["room"] not in ROOMS))) + "</svg>")
# Goes on with what is wrong, so that one unfinished room does not stop all others. The end of the script says it again and fails.

# ---------------------------------------------------------------- seats
def spin(v, deg): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])
def in_front(i, p, ahead, turn, parts, k):
    """Where somebody stands after getting up from something that does not slide back: where its asset says, or else as near to that as possible in front of it or beside it. Never behind it and never across other furniture. A bench against a wall is used from the other side."""
    f = ROOT / "assets" / i["asset"] / "asset.json"; own = json.loads(f.read_text()).get("seats", []) if f.exists() else []; stand = own[k].get("stand") if k < len(own) else None
    floor = unary_union(parts).buffer(0.01); shapely.prepare(floor); others = unary_union([footprint(j) for j in items if j is not i and j["solid"] and j["room"] == i["room"]]).buffer(-0.02); x, y = p; around = [Point(x + a * 0.05, y + b * 0.05) for a in range(-24, 25) for b in range(-24, 25)]
    clear = lambda n: floor.contains(n) and not LineString([p, n.coords[0]]).intersects(others)
    def spot(ahead, want, least, far): return min((n for n in [Point(want), *around] if (np.array(n.coords[0]) - p) @ ahead >= least and n.distance(Point(p)) <= far and clear(n)), key=lambda n: n.distance(Point(want)), default=None)
    want = np.array(i["at"][:2]) + spin(stand, turn) if stand else p + ahead * 0.75
    if clear(Point(want)): return Point(want), ahead
    if n := spot(ahead, want, 0.3, 0.7 if "bench" in i["asset"] else 0.95): return n, ahead
    if "bench" in i["asset"] and (n := spot(-ahead, p - ahead * 0.6, 0.3, 0.95)): return n, -ahead
    return spot(ahead, want, -0.15, 1.2), ahead
seats = 0
for i in items:
    i["pull"] = None
    if not i["seats"]: continue
    f, at, turn = i["f"], np.array(i["at"][:2]), i["turn"]; levels = [level_of(i["room"])] if level_of(i["room"]) in ("upper", "basement") else ["main", "garage"]
    tucked = not re.search("massage|lounge|bean", i["asset"]) and any(re.search("table|desk|piano-upright|bar-base|bar-top", t) for t in f.get("touches", [])) or re.search("stool-saddle|piano-bench|dining-chair", i["asset"]); own = footprint(i)
    if tucked and i["room"] in ROOMS and re.search("chair|stool|bench", i["asset"]):
        out = spin((0, -1 if "piano-bench" in i["asset"] else 1), turn); others = unary_union([footprint(j) for j in items if j is not i and j["solid"] and j["room"] == i["room"]]); room = shape(i["room"]); best = (0, out)
        for lean in (0, 20, -20, 40, -40, 60, -60):              # straight back first, then at an angle if something is behind it
            way = spin(out, lean); far = 0
            for k in range(1, 10):
                moved = translate(own, *(way * k * 0.05))
                if moved.intersection(others).area > own.intersection(others).area + 0.002 or moved.difference(room).area > 0.01: break
                far = k * 0.05
            if far > best[0] + 0.12: best = (far, way)
        i["pull"] = r3([*(best[1] * min(best[0], 0.5)), 0])
        if best[0] < 0.1: bad.append(f"{i['id']} can only slide out {best[0] * 100:.0f} cm")
    shift = np.array(i["pull"][:2]) if i["pull"] else np.zeros(2); g = walk_of(i["room"]).difference(translate(own, *shift).buffer(RADIUS)).difference(own.buffer(RADIUS)); g = g.intersection(shape(i["room"]).buffer(0.05)) if i["room"] in ROOMS else g; parts = [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 0.08]; out = []
    for q in i["seats"]:
        way = turn + (180 if q[3] == "back" else 0); p = at + spin(q[:2], turn) + shift; ahead = spin((0, -1), way); stand = min((shapely.ops.nearest_points(k, Point(p))[0] for k in parts), key=lambda n: n.distance(Point(p) if q[3] is True else Point(p + ahead * 0.4))); stand = shapely.ops.nearest_points(unary_union(parts), Point(np.array(stand.coords[0]) + 0.0))[0]
        if not i["pull"] and q[3] is not True: better, ahead = in_front(i, p, ahead, turn, parts, len(out)); stand = better or stand
        far = stand.distance(Point(p))
        if far > 1.7: bad.append(f"{i['id']}: the nearest place to stand is {far:.1f} m away")
        lift = Z[ROOMS[i["room"]]["level"]] if i["room"] in ROOMS else surface(stand.x, stand.y); out.append(dict(eye=r3([*p, i["at"][2] + q[2]]), way=r3(ahead), lying=q[3] is True, stand=r3([stand.x, stand.y, lift]))); seats += 1
    i["seats"] = out

# ---------------------------------------------------------------- everything that opens
movers = []
def mover(id, label, room, at, turn, parts, start=0, axis=None, angle=0, slide=None, solid=True, item=None): movers.append(dict(id=id, label=label, room=room, at=r3(at), turn=round(turn, 2), parts=[[*r3(p[:6]), p[6]] for p in parts], start=start, axis=axis, angle=angle, slide=r3(slide) if slide is not None else None, solid=solid, **({"item": item} if item else {})))
NAME = {"front-door": "front door", "deck-door": "deck door", "rec-slider": "sliding door", "pantry-door": "pantry", "entry-garage-door": "garage door"}
closed = lambda o: "outside" in o["rooms"] or any(r.startswith("closet") or r in ("pantry", "shower") for r in o["rooms"]) or o["id"] == "entry-garage-door"
for o in OPENINGS:
    if o.get("opens") == "no" and "door" in o["kind"]: side = o["wall"] in ("left", "right"); boxes.append(("door", *o["center"], Z[o["level"]] + o["bottom"], *((0.05, o["width"]) if side else (o["width"], 0.05)), o["top"] - o["bottom"], 0, True))      # it never opens, but nobody gets through either
    if o.get("opens") != "yes": continue
    z, h, w = Z[o["level"]] + o["bottom"], o["top"] - o["bottom"], o["width"]; what = NAME.get(o["id"], "closet" if "closet" in o["id"] else "door"); start = 0 if closed(o) else 1
    if o.get("swing"):
        for k, s in enumerate(o["swing"]):
            way = 1 if s["to"] > s["from"] else -1; L, t = s["width"] - 0.006, 0.036; y = -way * t / 2; glass = o["kind"] in ("glass-door", "french-doors"); tone = "dark" if o["id"] == "front-door" else "door"
            leaf = [(L / 2 + 0.003, y, 0.008, L, t, h - 0.014, tone)] if not glass else [(L / 2 + 0.003, y, 0.008, L, t, 0.66, tone), (L / 2 + 0.003, y, 1.88, L, t, h - 1.886, tone), (0.063, y, 0.668, 0.12, t, 1.212, tone), (L - 0.057, y, 0.668, 0.12, t, 1.212, tone), (L / 2, y, 0.668, L - 0.24, 0.01, 1.212, "glass")]
            leaf += [(L - 0.06, y + q * (t / 2 + 0.03), 0.93, 0.05, 0.06, 0.05, "iron") for q in (-1, 1)]
            mover(f"{o['id']}-{k}" if len(o["swing"]) > 1 else o["id"], what, o["rooms"][0], (*s["hinge"], z), s["from"], leaf, start, "z", s["to"] - s["from"])
    else:
        if "door" in o: z, h = Z[o["level"]] + o["door"]["bottom"], o["door"]["top"] - o["door"]["bottom"]      # the shower door stands on a curb, with open space above
        turn = 90 if o["wall"] in ("left", "right") else 0; tone = "mirror" if o.get("mirrored") else "glass" if o["id"] in ("rec-slider", "shower-door") else "door"; half = w / 2 + 0.02; along = spin((1, 0), turn)
        for k, s in enumerate((-1, 1)):
            across = spin((0, s * 0.022), turn); c = np.array(o["center"]) + along * s * (w / 2 - half / 2) + across; edge_tone = "iron" if o["id"] == "shower-door" else "trim"
            panel = [(0, 0, 0.004, half, 0.02 if tone != "glass" else 0.01, h - 0.008, tone)] + ([(x, 0, 0.004, 0.05, 0.034, h - 0.008, edge_tone) for x in (-half / 2 + 0.025, half / 2 - 0.025)] + [(0, 0, q, half, 0.034, 0.06, edge_tone) for q in (0.004, h - 0.064)] if tone != "door" else [])
            if o["id"] == "rec-slider" and k: boxes += [(q[6], c[0] + q[0], c[1] + q[1], z + q[2], *q[3:6], 0, True) for q in panel]; continue       # only the left panel slides
            mover(f"{o['id']}-{k}", what, o["rooms"][0], (*c, z), turn, panel, 0, slide=along * -s * (w - half + 0.0))
for i in items:
    for q in i["opens"]:
        at = q.get("hinge") or q["at"]; p = np.array(i["at"][:2]) + spin(at[:2], i["turn"]); slide = [*spin(q["slide"][:2], i["turn"]), 0] if q.get("slide") else None
        mover(f"{i['id']}-{q.get('part', q['name']).replace(' ', '-')}", q["name"], i["room"], (*p, i["at"][2] + at[2]), i["turn"], q["boxes"], 0, q.get("axis"), q.get("turn", 0), [*slide] if slide else None, item=i["id"])

# ---------------------------------------------------------------- places to jump to, and a walk through every room
class Map:
    """Shortest walks on one level."""
    def __init__(self, area, step=0.05):
        self.area, self.step = area, step; x0, y0, x1, y1 = area.bounds; self.x, self.y = np.arange(x0, x1, step), np.arange(y0, y1, step); mx, my = np.meshgrid(self.x, self.y); shapely.prepare(area); self.ok = shapely.contains_xy(area, mx, my); self.soft = shapely.contains_xy(area.buffer(-0.08), mx, my)
    def near(self, p):
        j, i = np.nonzero(self.ok); k = np.argmin((self.x[i] - p[0]) ** 2 + (self.y[j] - p[1]) ** 2); return j[k], i[k]
    def path(self, a, b):
        if not hasattr(self, "graph"):        # every free point, tied to its eight neighbors
            ok, soft, w = self.ok, self.soft, self.ok.shape[1]; rows, cols, cost = [], [], []; n = np.arange(ok.size).reshape(ok.shape)
            for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
                f = (slice(0, ok.shape[0] - dj), slice(max(0, -di), w - max(0, di))); t = (slice(dj, None), slice(max(0, di), w + min(0, di)))
                k = ok[f] & ok[t]
                for u, v in ((f, t), (t, f)): rows.append(n[u][k]); cols.append(n[v][k]); cost.append(math.hypot(dj, di) * np.where(soft[v][k], 1, 2.5))
            self.graph = scipy.sparse.csr_matrix((np.concatenate(cost), (np.concatenate(rows), np.concatenate(cols))), (ok.size, ok.size)); self.wide = self.area.buffer(0.01); shapely.prepare(self.wide)
        w = self.ok.shape[1]; a, b = self.near(a), self.near(b); _, come = scipy.sparse.csgraph.dijkstra(self.graph, indices=int(a[0] * w + a[1]), return_predecessors=True); n = int(b[0] * w + b[1])
        if a != b and come[n] < 0: return None
        out = [b]
        while out[-1] != a: n = int(come[out[-1][0] * w + out[-1][1]]); out.append((n // w, n % w))
        p = [(float(self.x[i]), float(self.y[j])) for j, i in reversed(out)]; keep = [p[0]]; k = 0
        while k < len(p) - 1:                 # keep only the corners
            n = len(p) - 1
            while n > k + 1 and not self.wide.contains(LineString([p[k], p[n]])): n -= 1
            keep.append(p[n]); k = n
        return keep


maps = {"low": Map(walk_main.intersection(box(-16, -16, 15, 31))), "up": Map(walk_up), "down": Map(walk_down), "deck": Map(walk_deck)}; places, tour = [], []
order = ["front", "foyer", "great-room", "study", "dining", "kitchen", "deck", "entry", "laundry", "half-bath", "garage", "hall", "bedroom-2", "hall-bath", "bedroom-3", "primary-bedroom", "primary-bath", "basement-hall", "storage", "basement-bath", "rec-room", "guest-room", "patio", "pool", "backyard"]
OUTSIDE = {"front": "Front", "deck": "Deck", "patio": "Patio", "pool": "Pool", "backyard": "Back yard"}
VIEW = {"front": ((1.6, -12.5), (-1.2, 0, 2.0)), "deck": ((-1.6, 8.6), (1.8, 20, -2.5)), "patio": ((5.0, 11.6), (0.0, 9.0, -1.6)), "pool": ((7.0, 14.3), (-3.0, 18.5, -2.4)), "backyard": ((-3.5, 27.2), (0, 12, 0.3)), "garage": ((-11.4, -2.6), (-7.5, 3.0, 0.6)), "foyer": ((-1.3, 0.75), (1.4, 5.0, 1.5)), "great-room": ((2.4, 1.6), (4.6, 7.0, 1.3)), "rec-room": ((-2.9, 6.6), (3.5, 5.4, -1.5))}
def best_view(room, area):
    """Where to stand and look to see the most of a room at once."""
    x0, y0, x1, y1 = room.bounds; q = np.array([(x, y) for x in np.arange(x0 + 0.1, x1, 0.3) for y in np.arange(y0 + 0.1, y1, 0.3)]); q = q[shapely.contains_xy(room, q)]
    s = np.array([(x, y) for x in np.arange(x0 + 0.1, x1, 0.2) for y in np.arange(y0 + 0.1, y1, 0.2)]); s = s[shapely.contains_xy(area.buffer(0.001), s)]; best = (-1, None, None); wide = room.buffer(0.01); shapely.prepare(wide)
    for e in s:
        d = q - e; far = np.hypot(*d.T); seen = shapely.contains(wide, shapely.linestrings([[e, k] for k in q])); way = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
        for a in range(0, 360, 15):
            n = np.abs((way - a + 180) % 360 - 180) < 40; score = (seen & n & (far > 0.6)).sum() / len(q) + 0.02 * min(far[seen & n].max(initial=0), 5)
            if score > best[0]: best = (score, e, e + np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 2.5)
    return tuple(best[1]), tuple(best[2])


for r in order:
    if r in VIEW and r in ROOMS: p, look = VIEW[r]; name = ROOMS[r]["name"]; level = {"upper": "Upstairs", "basement": "Basement"}.get(level_of(r), "Main floor"); area = walk_of(r).intersection(shape(r))
    elif r in VIEW: p, look = VIEW[r]; name = OUTSIDE[r]; level = "Outside"; area = walk_of(r)
    else:
        s = shape(r); area = walk_of(r).intersection(s); name = ROOMS[r]["name"]; level = {"upper": "Upstairs", "basement": "Basement"}.get(level_of(r), "Main floor")
        p, look = best_view(s, area); look = (*look, Z[ROOMS[r]["level"]] + (1.15 if s.area > 7 else 0.75))
    p = shapely.ops.nearest_points(area, Point(p))[0]; z = Z[ROOMS[r]["level"]] if r in ROOMS else surface(p.x, p.y); places.append(dict(id=r, name=name, floor=level, at=r3((p.x, p.y, z)), look=r3(look)))
at = {p["id"]: p["at"] for p in places}; tr = lambda k, i: tuple(np.mean(Polygon(H["stairs"][k]["treads"][i]).exterior.coords[:-1], 0))
stair_up = [(tr(0, 0)[0], tr(0, 0)[1] - 0.6), tr(0, 0), tr(0, 5), tr(0, -1), (tr(0, -1)[0] - 0.55, tr(0, -1)[1])]; stair_down = [(tr(1, -1)[0] - 0.55, tr(1, -1)[1]), tr(1, -1), tr(1, 5), tr(1, 0), (tr(1, 0)[0], tr(1, 0)[1] - 0.6)]
def go(m, a, b, into):
    p = maps[m].path(a, b)
    if p is None: bad.append(f"no way from {a} to {b}"); return
    into += [[*r3(q), m] for q in p]
def over(way, into): into += [[*r3(q), "stairs"] for q in way[1:]]; return way[-1]
door_in, door_out = (X_ := next(o for o in OPENINGS if o["id"] == "deck-door")["center"])[0], X_[1]; sill = [(door_in, door_out - 0.5), (door_in, door_out + 0.55)]
slide = next(o for o in OPENINGS if o["id"] == "rec-slider")["center"]; out_low = [(slide[0] - 0.45, slide[1] - 0.5), (slide[0] - 0.45, slide[1] + 0.7), (slide[0] - 0.45, 12.6)]      # straight on below the deck, which the map leaves out
now, m = START, "low"
for r in order[1:]:
    leg = []; want = "deck" if r == "deck" else {"upper": "up", "basement": "down"}.get(level_of(r), "low") if r in ROOMS else "low"; outdoors = r not in ROOMS
    if m == "low" and want == "deck": go("low", now, sill[0], leg); now = over(sill, leg)
    elif m == "deck" and want == "low": go("deck", now, sill[1], leg); now = over(sill[::-1], leg)
    elif m == "low" and want == "up": go("low", now, stair_up[0], leg); now = over(stair_up, leg)
    elif m == "up" and want == "down": go("up", now, stair_up[-1], leg); q = over(stair_up[::-1], leg); go("low", q, stair_down[0], leg); now = over(stair_down, leg)
    elif m == "down" and want == "low": go("down", now, out_low[0], leg); now = over(out_low, leg)
    m = want; go(m, now, at[r], leg); tour.append(dict(to=r, path=leg)); now = at[r]

# ---------------------------------------------------------------- write
flat, table_ = [], []; at_ = 0
for kind, room, a in meshes:
    if not len(a): continue
    a = np.asarray(a, np.float32).reshape(-1, 3); table_.append(dict(kind=kind, room=room, first=at_, count=len(a))); flat.append(a); at_ += len(a)
(OUT / "shell.bin").write_bytes(np.concatenate(flat).astype("<f4").tobytes())
doors = [dict(id=o["id"], center=r3([*o["center"], Z[o["level"]]]), turn=90 if o["wall"] in ("left", "right") else o.get("angle", 0), width=o["width"], rooms=o["rooms"], movers=[m["id"] for m in movers if re.fullmatch(re.escape(o["id"]) + r"(-\d)?", m["id"])]) for o in OPENINGS if o.get("opens") == "yes"]
def yielding(bed):
    """What the mower must stay out of. Its wheels may roll over the rim of a bed, up to 0.4 m, less where the bed is narrow, so that something is left of every bed (owner: forgiving)."""
    core = Polygon(); near = Polygon()
    for r in (0.4, 0.25, 0.1): inner = bed.buffer(-r); core = core.union(inner.difference(near).buffer(-0.02).buffer(0.02)); near = near.union(inner.buffer(r + 0.1))
    core = core.buffer(0.05).buffer(-0.05).simplify(0.06); return [g for g in getattr(core, "geoms", [core]) if g.area > 0.03] or [bed]
data = dict(meshes=table_, doors=doors, boxes=[[b[0], *r3(b[1:8]), int(b[8])] for b in boxes], trees=trees, labels=labels, edge=[r3(p) for p in edge.exterior.coords], beds=[[r3(p) for p in q.exterior.simplify(0.03).coords[:-1]] for g in getattr(bed_plan, 'geoms', [bed_plan]) if g.area > 0.1 for q in yielding(g)], places=places, tour=tour, movers=movers, switches=switches, fans=fans, rooms=[dict(id=r, name=ROOMS[r].get("name") or {"stairs": "Stairs"}.get(r, r), size=ROOMS[r].get("printed"), z=Z[ROOMS[r]["level"]], floor=[r3(p) for p in ROOMS[r]["floor"]]) for r in ROOMS],      # the timbers of the play area would trap the mower, so it is one more bed for it
            items=[dict(id=i["id"], label=i["label"], room=i["room"], at=r3(i["at"]), turn=i["turn"], size=r3(i["size"]), parts=[[*r3(p[:6]), p[6]] for p in i["parts"]], solid=i["solid"], seats=i["seats"], pull=i["pull"], **({"on": i["f"]["on"]} if "on" in i["f"] else {}), **({"darts": True} if i["asset"].startswith("dart-cabinet") else {})) for i in items])
(OUT / "blockout.json").write_text(json.dumps(data, separators=(",", ":")))
print("\n".join("WRONG " + b for b in bad)); print(f"{at_ // 3} triangles, {len(boxes)} boxes, {len(items)} items, {seats} seats, {len(movers)} things that open, {len(places)} places, {len(bad)} problems"); sys.exit(bool(bad))
