"""Upholstery for the great room: loose cushions that settle as cloth, rolled and padded arms, and turned out bases. Built on cushionkit.py."""
import math
import numpy as np
from bl.common import *
from mathutils import Matrix, Vector
import cushionkit as soft
from cushionkit import wobble


def _order(ids, co, nr):
    ids = list(ids); cut_ = max(range(len(ids)), key=lambda i: np.linalg.norm(co[ids[i]] - co[ids[i - 1]])); ids = ids[cut_:] + ids[:cut_]; return co[ids], nr[ids]


def seat(x0, x1, y0, y1, z0, z1, mat, tri=2400, crown=.03, seed=1, slack=.03, welt=0.0, front_bow=.008, frames=40, step=.013, hidden=.10, r=.035, wrinkle=.004):
    """A seat cushion lying on its frame. y0 is the front, hidden: how much of its back lies under the back cushion."""
    ring = soft.outline([(x0, y0, r), (x1, y0, r), (x1, y1, .02), (x0, y1, .02)], step, lambda p: (p.x, p.y - (front_bow * max(0, math.cos((p.x - (x0 + x1) / 2) / (x1 - x0) * math.pi)) if p.y < y0 + .06 else 0))); mid = Vector(((x0 + x1) / 2, (y0 + y1) / 2))
    def place(x, y, k, d):
        q = Vector(((x - mid.x) / (x1 - x0) * 2, (y - mid.y) / (y1 - y0) * 2)).length; top = z1 - crown + wobble((x, y, 0), .25, .005, 3 + seed); c = crown * (.55 * (1 - math.exp(-d / .035)) + .45 * max(0, 1 - q * q / 1.6))
        return (x, y, top + c + wobble((x, y, 1), .16, wrinkle, seed)) if k == 0 else (x, y, z0) if k == 1 else (x, y, top + (z0 - top) * k)
    o, up, low, dist = soft.cushion("seat", ring, place, mat, step=step, band=8, uv_shift=(.17 * seed, .05), bulge=.012); n = len(ring); m = len(dist); co = soft.points(o); h = np.full(len(co), .16); h[up] = .30; h[m:2 * m] = 1; h[low] = 1; h[2 * m:] = .22; h[co[:, 1] > y1 - hidden] = 1
    z = np.ones(len(co)); z[up] = 0; z[low] = 0
    soft.settle(o, frames, quality=6, hold=h, hold_strength=6, slack=z, slack_amount=slack, pressure=.35, gravity=.3, tension=25, bend=.12, self_hit=.004); soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o); parts = [o]
    if welt: ids = [i for i in up if co[i][1] < y1 - hidden]; parts.append(soft.welt("w", *_order(ids, co, nr), mat, closed=False, radius=welt))
    soft.reduce(o, tri, hide=lambda c, n_: n_.z < -.7 and c.z < z0 + .02 or c.y > y1 - .006); return parts


def back(cx, w, h, t, base, lean, mat, tri=2600, seed=1, puff=.08, slack=.07, welt=0.0, frames=45, step=.013, r=.05, sag=.016, wall=None, turn=0.0, pinch=0.0):
    """A loose back cushion. w: half its width. base: (y, z) of the middle of its lower edge. wall: it cannot lie further back than this. turn: degrees around the vertical."""
    a = math.radians(lean); B = Vector((cx, *base)); up_, front_ = Vector((0, math.sin(a), math.cos(a))), Vector((0, -math.cos(a), math.sin(a))); ring = soft.outline([(-w, 0, r), (w, 0, r), (w, h, r), (-w, h, r)], step)
    def place(x, v, k, d):
        p, q = x / w, v / h; dome = max(0, 1 - abs(p) ** 3.2) * max(0, 1 - abs(2 * q - 1) ** 2.2); belly = .72 + .42 * math.exp(-((q - .40) / .34) ** 2); crown = .028 * (1 - math.exp(-d / .03)) + puff * dome * belly
        dip = sag * math.exp(-((p - .1 * math.sin(seed * 2.3)) / .5) ** 2) * q ** 2 + wobble((x, v, 5 + seed), .19, .014, seed) * q; half = t / 2 * (1 - .12 * q) * (1 - pinch * abs(p) ** 3); off = {0: half + crown, 1: -half - crown * .5}.get(k, half * (1 - 2 * k))
        z = B + Vector((x, 0, 0)) + up_ * (v - dip + (.012 * math.sin(math.pi * k) * q if 0 < k < 1 else 0)) + front_ * (off + .012 * abs(p) ** 6 * q + wobble((x, v, 9 * seed), .15, .005, 4))
        if wall is not None: z.y = min(z.y, wall)
        return z
    o, fr, re, dist = soft.cushion("back", ring, place, mat, step=step, band=9, uv_shift=(.23 * seed + .1, .11), bulge=.022); co = soft.points(o); m = len(dist); e = np.array(dist); H = np.full(len(co), .13); H[:m] = .10 + .05 * (e < .03); H[fr] = .17; H[re] = .4; H[m:2 * m] = np.where(e < .02, .3, .6); H[co[:, 2] < base[1] + .015] = .5
    z = np.ones(len(co)); z[fr] = 0; z[re] = 0; z[2 * m:] = .8; soft.settle(o, frames, quality=6, hold=H, hold_strength=6, slack=z, slack_amount=slack, pressure=.26, gravity=1.0, tension=25, bend=.10, self_hit=.004); soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o); parts = [o]
    if welt: parts += [soft.welt("w", *_order([i for i in fr if co[i][2] > base[1] + .01], co, nr), mat, closed=False, radius=welt), soft.welt("w", *_order([i for i in re if co[i][2] > base[1] + .12], co, nr), mat, closed=False, longest=.07, radius=welt)]
    soft.reduce(o, tri, hide=lambda c, n_: n_.z < -.75 and c.z < base[1] + .012)
    if turn:
        for q in parts: q.data.transform(Matrix.Translation(B) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation(-B))
    return parts


def rolled_arm(side, mid, r, zc, outer, rail, front, rear, mat, face=.62, dent=.004):
    """An arm with a round roll, seen from the front as a scroll: the front gathered around a flat welted panel. mid: x of the roll, outer: x of the side below it."""
    s = side; out = [(outer - mid, z, (0, z)) for z in np.linspace(rail, zc - r * .75, 12)]; a0 = math.atan2(-r * .70, max(outer - mid - .004, .02)); arc = [a0 + (math.pi + .15 - a0) * i / 90 for i in range(91)]
    out += [(r * math.cos(a), r * math.sin(a) + zc, (0, zc), a) for a in arc]; x = r * math.cos(arc[-1]); out += [(x + .004 * min(1, k), z, (0, z)) for k, z in enumerate(np.linspace(zc - .02, rail, 8))]; prof = [(p + (None,))[:4] for p in out]; run = [0]
    for a, b in zip(prof, prof[1:]): run.append(run[-1] + math.dist(a[:2], b[:2]))
    pleat = lambda ang, d: 0 if ang is None else -d * (1 - abs(math.sin(ang * 7.2 + .5 * math.sin(ang * 3.1 + s)))) ** 2.2; rows, uvs = [], []; edge = .022
    def row(f, u): rows.append([f(*p) for p in prof]); uvs.append([u(i, *p) for i, p in enumerate(prof)])
    def side_point(y, inset=0.0, d=0.0):
        def f(x, z, sp, ang): v = Vector((x - sp[0], z - sp[1])); L = v.length; k = (L - inset + pleat(ang, d) + (wobble((x, y, z), .13, .0025, 5 + s) if ang else 0)) / L; return s * (mid + sp[0] + v.x * k), y, sp[1] + v.y * k
        return f
    def fp(t, y, d=0.0): return lambda x, z, sp, ang: (s * (mid + x * t), y - pleat(ang, d), sp[1] + (z - sp[1]) * t)
    flat = lambda t: (lambda i, x, z, sp, ang: (s * x * t + .4, sp[1] + (z - sp[1]) * t))
    for t, y in ((.0, -.004), (.3, -.0045), (face - .08, -.003), (face - .02, .002), (face, .006)): row(fp(t, front + y), flat(t))
    panel = soft.skin("arm", rows, uvs, mat, flip=s > 0); rows, uvs = [], []
    for t, y, d in ((face, .006, 0), (face + .03, .003, dent), (face + .08, -.002, dent), (.77, -.0045, dent), (.80, -.004, dent)): row(fp(t, front + y, d), lambda i, x, z, sp, ang, t=t: (s * (front - (.80 - t) * r), rail + run[i]))
    for g in (15, 30, 45, 60, 75): g = math.radians(g); row(side_point(front + edge - edge * math.cos(g) - .002, edge - edge * math.sin(g), dent * math.cos(g)), lambda i, x, z, sp, ang, y=front + edge * g / 1.571: (s * y, rail + run[i]))
    for k, y in enumerate([front + edge] + list(np.linspace(front + .04, rear - .012, 34))): row(side_point(y, 0, .002 * max(0, 1 - k / 4)), lambda i, x, z, sp, ang, y=y: (s * y, rail + run[i]))
    for g in (30, 60, 90): g = math.radians(g); row(side_point(rear - .012 + .010 * math.sin(g), .01 * (1 - math.cos(g))), lambda i, x, z, sp, ang, y=rear - .012 + .01 * g: (s * y, rail + run[i]))
    for t in (.5, 0): row(fp(t, rear - .004), flat(t))
    o = join("arm", [soft.skin("arm", rows, uvs, mat, flip=s > 0), panel]); line = [(s * (mid + x * face), front + .004, sp[1] + (z - sp[1]) * face) for x, z, sp, ang in prof]
    return [o, soft.welt("w", line, [(0, -1, 0)] * len(line), mat, closed=False, radius=.0042)]


def pad(name, lo, hi, r, mat, tri=900, soft_=.004, puff=0.0, step=.03, skip=("-z",), seed=1, shape=None):
    """An upholstered block with slightly uneven faces. puff: how far the large faces belly out."""
    lo, hi = Vector(lo), Vector(hi); mid, half = (lo + hi) / 2, (hi - lo) / 2
    def warp(p):
        q = Vector([(p[i] - mid[i]) / half[i] for i in range(3)]); out = Vector([(q[i] * max(0, 1 - q[(i + 1) % 3] ** 4) * max(0, 1 - q[(i + 2) % 3] ** 4)) for i in range(3)]) * puff
        if p.z < lo.z + r: out.z = 0
        w = Vector([wobble((p.x, p.y, p.z + 3 * i), .22, soft_, seed + i) for i in range(3)]) * min(1, max(0, (p.z - lo.z) / .05)); p = p + out + w; return shape(p) if shape else p
    o = soft.block(name, lo, hi, r, mat, step=step, warp=warp, skip=skip); world_uv(o); soft.reduce(o, tri); return o


def settle_origin(o):
    """Moves an object so that its box stands on the floor around the origin."""
    co = soft.points(o); lo, hi = co.min(0), co.max(0); m = (lo + hi) / 2; o.data.transform(Matrix.Translation((-m[0], -m[1], -lo[2]))); print(o.name, "size", (hi - lo).round(3)); return o
