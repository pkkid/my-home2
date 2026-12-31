"""Armless chaise. The side comes from the owner's drawing: one slab of even thickness, bent twice, on four short legs. The cover comes
from the owner's photo: beige microsuede, pulled in at rows of 3 and 4 points that are joined by stitched folds into tall diamonds, and a
raised seam around the edge. The foot end faces the front. The cover settles as cloth over its filling."""
import math
import numpy as np
from bl.common import *
from mathutils import Vector, noise
import cushionkit as soft
from cushionkit import wobble

CLOTH, W, R, R2 = "suede-beige", 0.396, 0.038, 0.012                                    # W: half the width. R, R2: how round the upper and lower edges are
TOP = [(-.768, .338, 0), (-.230, .458, .14), (.305, .348, .016), (.628, .828, 0)]        # upper line from foot to head: y, z, how softly it bends there
UNDER = [(-.762, .152, 0), (-.230, .284, .11), (.386, .150, .03), (.770, .736, 0)]


def bent(corners):
    """Points along a line with rounded corners, evenly spaced between one corner and the next, so both lines can be matched."""
    P = [np.array(c[:2]) for c in corners]; fine = [P[0]]
    for a, b, c, r in zip(P, P[1:], P[2:], [c[2] for c in corners[1:]]):
        p, q = b + (a - b) / np.linalg.norm(a - b) * r, b + (c - b) / np.linalg.norm(c - b) * r
        fine += [p * (1 - t) ** 2 + 2 * b * t * (1 - t) + q * t * t for t in np.linspace(0, 1, 25)]
    fine = np.array(fine + [P[-1]]); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    return run, fine, [0] + [run[1 + 25 * i + 12] for i in range(len(P) - 2)] + [run[-1]]


S, LINE, STOPS = bent(TOP); LENGTH = S[-1]; US, UL, USTOPS = bent(UNDER); CREASE = STOPS[2]
at = lambda s: np.array([np.interp(s, S, LINE[:, 0]), np.interp(s, S, LINE[:, 1])])
def below(s): u = np.interp(s, STOPS, USTOPS); return np.array([np.interp(u, US, UL[:, 0]), np.interp(u, US, UL[:, 1])])
def up(s): d = at(min(LENGTH, s + .012)) - at(max(0, s - .012)); d /= np.linalg.norm(d); return np.array([-d[1], d[0]])


# ---- where the cover is sewn down: rows along the length, 3 and 4 points in turn, measured in the photo
STEP = 2 * W * .243; row = lambda r: [(i - 1) * STEP for i in range(3)] if r % 2 == 0 else [(i - 1.5) * STEP for i in range(4)]
ALONG = [.123 + .1425 * r for r in range(7)] + [CREASE] + [LENGTH - .428, LENGTH - .288, LENGTH - .146]
TUFTS = [(x, s) for r, s in enumerate(ALONG) if r != 7 for x in row(r)]
FOLDS = [((a, ALONG[r]), (b, ALONG[r + 1])) for r in range(len(ALONG) - 1) for a in row(r) for b in row(r + 1) if abs(a - b) < STEP * .6]
FOLDS += [((x, 0), (x, ALONG[0])) for x in row(0)] + [((x, ALONG[-1]), (x, LENGTH)) for x in row(0)]
FOLDS += [((x, s), (math.copysign(W, x), s - .012)) for r, s in enumerate(ALONG) if r % 2 == 1 and r != 7 for x in (row(1)[0], row(1)[-1])]
A, B = np.array([f[0] for f in FOLDS]), np.array([f[1] for f in FOLDS]); T = np.array(TUFTS); TURN = np.random.default_rng(3).uniform(0, 6.28, len(T))


def fold_distance(x, s):
    p = np.array((x, s)); v = B - A; t = np.clip(((p - A) * v).sum(1) / (v * v).sum(1), 0, 1); return np.linalg.norm(p - A - v * t[:, None], axis=1).min()


def snap(x, s, reach=.0052):
    """Points of the mesh next to a fold move onto it, so the fold is a crisp line."""
    p = np.array((x, s)); v = B - A; t = np.clip(((p - A) * v).sum(1) / (v * v).sum(1), 0, 1); q = A + v * t[:, None]; e = np.linalg.norm(p - q, axis=1); i = int(e.argmin()); return tuple(q[i]) if e[i] < reach else (x, s)


def relief(x, s):
    """How far the cover stands out from its base: plump between the folds, pulled in along them and deep at the points, with small creases around those."""
    e = fold_distance(x, s); v = T - (x, s); r = np.linalg.norm(v, axis=1); i = int(r.argmin()); near = r[i]; turn = math.atan2(v[i, 1], v[i, 0])
    puff = .017 * (1 - math.exp(-e / .026)); pull = .029 * math.exp(-(near / .025) ** 1.0)
    crease = .0034 * math.sin(9 * turn + TURN[i] + 2 * math.sin(2 * turn + TURN[i])) * min(1, near / .018) * math.exp(-(near / .050) ** 2)
    return puff - pull + crease


def place(x, s, k, d):
    """k: 0 is the upper panel, 1 the underside, between them the sides. d: distance to the edge."""
    top, low = at(s), below(s); thick = np.linalg.norm(top - low); way = (top - low) / thick
    fall = lambda r: r * (1 - math.sqrt(max(0, 1 - (1 - min(1, d / r)) ** 2)))
    if k == 0:
        if .02 < d: x, s = snap(x, s); top, low = at(s), below(s)
        crown = .008 * (1 - math.exp(-d / .08)); valley = .016 * math.exp(-(abs(s - CREASE) / .014) ** 1.5)
        n = up(s); y, z = top + n * (crown - valley + relief(x, s) * min(1, d / .045) + .0016 * noise.noise(Vector((x * 2.2, s * 34, 1.7))) * math.exp(-d / .11) + wobble((x, s, 0), .22, .003, 2)) - way * fall(R); return x, y, z
    if k == 1: y, z = low + way * fall(R2); return x, y, z
    y, z = top - way * (R + (thick - R - R2) * k); return x, y, z


def sew(o):
    """The sewn lines themselves: fine dark ribbons lying in the folds."""
    from mathutils.bvhtree import BVHTree
    me = o.data; tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(f.vertices) for f in me.polygons]); V, F = [], []
    for a, b in FOLDS:
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); n = max(3, round(L / .010)); side = np.array([-(b - a)[1], (b - a)[0]]) / L; run = []
        for i in range(n + 1):
            x, s = a + (b - a) * i / n
            if min(W - abs(x), s, LENGTH - s) < .004 or abs(s - CREASE) < .010: continue
            y, z = at(s); u = up(s); hit, nor, _, _ = tree.ray_cast(Vector((x, y + u[0] * .06, z + u[1] * .06)), Vector((0, -u[0], -u[1])), .14)
            if not hit: continue
            across = Vector((side[0], *(side[1] * np.array([u[1], -u[0]])))) * .0010; near = [tree.ray_cast(hit + across * k + nor * .02, -nor, .04)[0] for k in (-1, 1)]
            run.append((hit + nor * max([0] + [(q - hit).dot(nor) for q in near if q]), nor, s))
        for _ in range(4): run = run[:1] + [((a[0] + 2 * b[0] + c[0]) / 4, b[1], b[2]) for a, b, c in zip(run, run[1:], run[2:])] + run[-1:]      # thread is stiffer than cloth
        lift = [max([0] + [(q - p).dot(m) for q in (tree.ray_cast(p + w * k + m * .02, -m, .04)[0] for k in (-1, 0, 1) for w in [Vector((side[0], 0, 0)) * .0012 + Vector((0, *(up(s)[::-1] * (1, -1) * side[1]))) * .0012]) if q]) for p, m, s in run]
        lift = np.convolve(np.pad([max(lift[max(0, i - 1):i + 2]) for i in range(len(lift))], 1, "edge"), (.25, .5, .25), "valid") if run else []; run = [(p + m * float(l), m, s) for (p, m, s), l in zip(run, lift)]
        for (p, m, s) in run:
            d = at(min(LENGTH, s + .001)) - at(max(0, s - .001)); d /= np.linalg.norm(d); w = Vector((side[0], *(side[1] * d))) * .00075; V += [p + m * .0008 - w, p + m * .0008 + w]
        k = len(V) - 2 * len(run); F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(len(run) - 1)]
    me = bpy.data.meshes.new("stitches"); me.from_pydata([tuple(v) for v in V], [], F); q = add("chaise-stitches", me, "suede-beige-stitch", role="dynamic"); bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces:
        s = f.calc_center_median(); _, nor, _, _ = tree.find_nearest(s)
        if f.normal.dot(nor) < 0: f.normal_flip()
    bm.to_mesh(me); bm.free(); world_uv(q); soft.shade(q)


def build():
    ring = soft.outline([(-W, 0, .072), (W, 0, .072), (W, LENGTH, .066), (-W, LENGTH, .066)], .0095)
    o, top, low, dist = soft.cushion("chaise", ring, place, CLOTH, step=.0095, band=12, bulge=.005); n, m = len(ring), len(dist)
    co = soft.points(o); me = o.data; su, sv = material_spec(CLOTH)["size_m"]; uv = me.uv_layers[0].data; flat = np.array([(v.co.x, v.co.y) for v in me.vertices][:m])
    for poly in me.polygons:                               # sides and ends are cut flat, so their weave runs straight
        ids = list(poly.vertices)
        if max(ids) >= 2 * m:
            c = np.mean([co[i] for i in ids], axis=0); side = abs(poly.normal.x) > .7
            for li, i in zip(poly.loop_indices, ids): p = co[i]; uv[li].uv = (((p[1] if c[0] > 0 else -p[1]) if side else (p[0] if c[1] < 0 else -p[0]) + .2) / su, p[2] / sv)
    pts = soft.fill(ring, .0095)[0]; e = np.array([fold_distance(p.x, p.y) for p in pts]); rounding = np.minimum(1, np.array(dist) / R)
    h = np.full(len(co), .55); h[:m] = .60 - .42 * rounding; h[:m] = np.maximum(h[:m], 1.0 * np.exp(-(e / .0065) ** 4)); slack = np.full(len(co), .2); slack[:m] = .15 + .6 * rounding; slack[m:2 * m] = 0; h[m:2 * m] = .8
    s = np.array([p.y for p in pts]); h[:m][np.abs(s - CREASE) < .012] = 1; flat = np.array([(p.x, p.y) for p in pts])
    for t in TUFTS: h[np.argsort(np.linalg.norm(flat - t, axis=1))[:5]] = 1
    soft.settle(o, 40, hold=h, hold_strength=8, slack=slack, slack_amount=.040, pressure=.28, gravity=.4, tension=28, bend=.10, mass=.4, quality=5, damping=2.0)
    soft.relax(o, 1, weight=(h < .9).astype(float)); co, nr = soft.points(o), soft.normals(o); edge = soft.welt("seam", co[:n], nr[:n], CLOTH, radius=.0032, longest=.045)
    soft.reduce(o, 25600); sew(o); join("chaise", [o, edge]); legs = []
    for sx in (-1, 1):
        for y, lean in ((-.690, -.010), (.352, .012)):
            high = below(np.interp(y, UL[:, 0], np.interp(US, USTOPS, STOPS)))[1] + .012
            g = box("leg", (-.0235, -.0235, 0), (.0235, .0235, high), "wood-espresso", bevel=.003)
            for v in g.data.vertices: k = v.co.z / high; f = .62 + .38 * k; v.co.x = v.co.x * f + sx * .008 * (1 - k); v.co.y = v.co.y * f + lean * (1 - k)
            world_uv(g, along="x"); g.location = (sx * .325, y, 0); apply_transform(g); legs.append(g)
    join("chaise-legs", legs)
