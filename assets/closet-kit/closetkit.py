"""Clothes on hangers, folded things, and small helpers for everything inside the closets and the pantry. Not an asset itself.

A garment is cut as a pattern in meters (x across, z up, 0 at the neck point), sewn into a body with set-in sleeves, put on a hanger, and dropped by
drop.py. x is along the shoulders, the front faces -Y, and the origin is the inside top of the hook's bend, which rests on the rod.
Simulated cloth is kept in build/closets/cache, because the same shirt is also part of a row. Deleting it only costs time.
"""
import hashlib, json, math, os, pathlib, random, subprocess, tempfile
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector as V, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, delaunay_2d_cdt
from bl.common import ROOT, add, apply, box, harden, join, lathe, material, material_spec, smooth, world_uv

CACHE = ROOT / "build/closets/cache"
NECK = -0.088                                              # height of the hanger's neck under the rod


# ---------------------------------------------------------------- small helpers

def mesh(name, verts, faces, mat, uvs=None, role="dynamic", angle=60):
    """uvs: one (meters, meters) for every corner."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); o = add(name, me, mat, role=role); smooth(o, angle)
    if uvs is not None:
        su, sv = material_spec(mat).get("size_m", [1, 1]); lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", (np.array(uvs, float) / (su, sv)).ravel())
    return o


def loft(rings, mat, name="loft", closed=True, caps=True, role="dynamic", angle=50, uv=None, shift=(0, 0)):
    """Skin over rings of equally many points. The texture runs around in u and along in v, both in meters."""
    n = len(rings[0]); R = [[V(p) for p in r] for r in rings]; verts = [p for r in R for p in r]; F, U = [], []; run = [0.0]
    for a, b in zip(R, R[1:]): run.append(run[-1] + sum((p - q).length for p, q in zip(a, b)) / n)
    k0 = max(range(len(R)), key=lambda k: sum((R[k][i] - R[k][i - 1]).length for i in range(n))); arc = [0.0]
    for i in range(n): arc.append(arc[-1] + (R[k0][(i + 1) % n] - R[k0][i]).length)
    for k in range(len(R) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n; F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i)); a, b = arc[i] + shift[0], arc[i + 1] + shift[0]; U += [(a, run[k] + shift[1]), (b, run[k] + shift[1]), (b, run[k + 1] + shift[1]), (a, run[k + 1] + shift[1])]
    if caps and closed:
        for k, f in ((0, list(range(n))[::-1]), (len(R) - 1, [(len(R) - 1) * n + i for i in range(n)])):
            c = sum(R[k], V()) / n; d = max(R[k], key=lambda p: (p - c).length) - c; nn = (R[k][1] - R[k][0]).cross(R[k][n // 3] - R[k][0]); x = d.normalized() if d.length else V((1, 0, 0)); y = nn.cross(x).normalized() if nn.length else V((0, 1, 0)); F.append(tuple(f)); U += [((verts[i] - c).dot(x), (verts[i] - c).dot(y)) for i in f]
    o = mesh(name, verts, F, mat, U, role, angle); return o


def outward(o):
    """Turns every closed piece so that its faces look out."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); smooth_keep(o); return o


def smooth_keep(o): o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.update()


def pipe(points, r, mat, seg=8, name="pipe", role="dynamic", caps=True, flat=1.0, up=None):
    """A bar along points, with a frame that does not twist. r: one radius or one for each point."""
    P = [V(p) for p in points]; rs = r if hasattr(r, "__len__") else [r] * len(P); d = (P[1] - P[0]).normalized(); x = (V(up) if up else (V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0)))); x = (x - d * x.dot(d)).normalized(); rings = []
    for k, p in enumerate(P):
        d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized(); x = (x - d * x.dot(d)).normalized(); y = d.cross(x); rings.append([p + (x * math.cos(a) * flat + y * math.sin(a)) * rs[k] for a in (i * 2 * math.pi / seg for i in range(seg))])
    return outward(loft(rings, mat, name, caps=caps, role=role, angle=60))


def curve(points, step, closed=False):
    """Even points along a smooth line through a few."""
    P = [np.array(p, float) for p in points]; out = []; n = len(P)
    for k in range(n if closed else n - 1):
        g = lambda i: P[i % n] if closed else P[min(max(i, 0), n - 1)]
        a, b, c, d = g(k - 1), g(k), g(k + 1), g(k + 2)
        out += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.arange(24) / 24]
    out.append(P[0] if closed else P[-1]); out = np.array(out); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]); m = max(2, round(s[-1] / step)); q = np.linspace(0, s[-1], m + 1)
    r = np.stack([np.interp(q, s, out[:, i]) for i in range(out.shape[1])], 1); return r[:-1] if closed else r


def rrect(w, h, r, n=3):
    """A rounded rectangle around 0, 0, counterclockwise."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); return [(cx + r * math.cos(a), cy + r * math.sin(a)) for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)) for a in (math.radians(a0 + 90 * k / n) for k in range(n + 1))]


def put(o, at=(0, 0, 0), turn=(0, 0, 0)):
    """Moves and turns (degrees x, y, z) an object for good."""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X"); o.data.transform(m); o.data.update(); return o


def ready(o):
    """Everything gets texture coordinates under one name, so that joining keeps them."""
    if not o.data.uv_layers: world_uv(o)
    o.data.uv_layers[0].name = "UVMap"; return o


def together(name, objs, role="shell"):
    o = join(name, [ready(q) for q in objs]); o["role"] = role; return o


def count(objs): return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def bump(p, size, height, seed=0): return noise.noise(V((p[0] / size + seed * 7.1, p[1] / size - seed * 3.3, p[2] / size + seed * 1.7))) * height


# ---------------------------------------------------------------- hangers

def hook(mat="metal-chrome-polished", neck=NECK, r=0.0016, R=0.0195):
    """A round hook whose inside touches the top of the rod at 0, 0, 0."""
    c = R - r * 0; P = [V((0, 0, neck + 0.002)), V((0, 0, neck + 0.018)), V((0.0, 0, -0.056)), V((0.004, 0, -0.047)), V((0.0125, 0, -0.0385 + 0.0025))]
    P += [V((math.cos(a) * R, 0, -R + r + math.sin(a) * R)) for a in (math.radians(d) for d in range(-30, 211, 24))]; P = [V(p) for p in P]
    return pipe(P, r, mat, seg=5, name="hook")


def arm_line(half, drop, k):
    """The top of a hanger's arm: x, z under the neck."""
    return k * half, NECK - drop * (0.10 * k + 0.90 * k ** 1.25)


def hanger(half=0.215, drop=0.062, kind="wood", bar=False):
    """Wood: flat maple with rounded edges. Plastic: white tube."""
    if kind == "wood":
        rings = []; K = 6
        for i in range(-K, K + 1):
            k = abs(i) / K; x, z = arm_line(half, drop, k); x = min(x, (half - 0.009) * k); h = 0.033 - 0.012 * k; t = 0.0105; end = 0.6 if abs(i) == K else 1
            rings.append([V((math.copysign(x, i) if i else 0, -a * end, z - 0.0022 - h / 2 + b * end)) for a, b in rrect(t, h, 0.0048, 2 if i == 99 else 1)])
        o = loft(rings, "wood-maple", "hanger", angle=50); outward(o); smooth(o, 50); w = [o]
        lay = o.data.uv_layers[0]
        for l in lay.data: l.uv = (l.uv.y, l.uv.x)
        if bar:
            z = NECK - drop - 0.040; w.append(pipe([(-half + 0.012, 0, z), (half - 0.012, 0, z)], 0.0055, "wood-maple", 8)); w += [pipe([(s * (half - 0.012), 0, z - 0.004), (s * (half - 0.012), 0, NECK - drop - 0.012)], 0.0045, "wood-maple", 8) for s in (-1, 1)]
        return w + [hook()]
    r = 0.0045; half -= 0.010; P = [(-half + 0.006, 0, NECK - drop - 0.022)] + [(-x, 0, z - r) for x, z in (arm_line(half, drop, k) for k in (1, 0.8, 0.6, 0.4, 0.2))] + [(0, 0, NECK - r + 0.003)] + [(x, 0, z - r) for x, z in (arm_line(half, drop, k) for k in (0.2, 0.4, 0.6, 0.8, 1))] + [(half - 0.006, 0, NECK - drop - 0.022)]
    return [pipe(P + [(half - 0.02, 0, NECK - drop - 0.030), (-half + 0.02, 0, NECK - drop - 0.030), P[0]], r, "plastic-white", 6, caps=False), hook("plastic-white", r=0.0027, R=0.0205)]


def blocker(half, drop, thick):
    """What the cloth lies on: the hanger, a little simpler."""
    rings = []
    for i in range(-9, 10):
        k = abs(i) / 9; x, z = arm_line(half, drop, k); h = 0.034 - 0.012 * k; rings.append([V((math.copysign(x, i) if i else 0, -a, z - h / 2 + b)) for a, b in rrect(thick, h, 0.0055, 2)])
    return outward(loft(rings, "plastic-white", "blocker"))


# ---------------------------------------------------------------- cutting and dropping

CUT = dict(step=0.0105, neck=0.078, front=0.075, back=0.018, shoulder=0.225, slope=0.050, arm=0.235, chest=0.265, waist=0.258, hem=0.265, length=0.74, tail=0.0, sleeve=0.60, wide=0.185, cuff=0.105, stand=0.0,
           half=0.215, drop=0.062, thick=0.014, squeeze=0.050, room=0.262, frames=170, sub=16, give=1e-9, limp=2e-4, layer=0.0062, grip=1.6, damp=0.8, press=0.0, seed=1, shrink=(), stiffen=(), hood=0.0, forward=0.045, extra=0.0, strap=False)


def pattern(P):
    """Points of the sewn garment: flat place, part, and start position, and its triangles. Parts: 0 front, 1 back, 2 right sleeve, 3 left sleeve, 4 hood."""
    st = P["step"]; N, S, U, H = (P["neck"], 0.0), (P["shoulder"], -P["slope"]), (P["chest"], -P["slope"] - P["arm"]), (P["hem"], -P["length"])
    mid = (P["waist"], (U[1] + H[1]) / 2); seam_sh = curve([N, S], st); seam_arm = curve([S, (S[0] - 0.012, S[1] - P["arm"] * 0.33), (S[0] - 0.004, S[1] - P["arm"] * 0.66), (U[0] - 0.022, U[1] + 0.012), U] if P["sleeve"] or not P["strap"] else [S, U], st)
    side = curve([U, mid, H], st); flat, part, F, ids = [], [], [], {}
    def point(q, p, key=None):
        if key is not None and key in ids: return ids[key]
        flat.append((float(q[0]), float(q[1]))); part.append(p)
        if key is not None: ids[key] = len(flat) - 1
        return len(flat) - 1
    loops = {}
    for p, drop in ((0, P["front"]), (1, P["back"])):
        neck = curve([(-N[0], 0), (-N[0] * 0.93, -drop * 0.45), (-N[0] * 0.55, -drop * 0.90), (0, -drop), (N[0] * 0.55, -drop * 0.90), (N[0] * 0.93, -drop * 0.45), N], st); ring = []
        h = P["hem"]; tail = P["tail"]; hem = curve([(h, -P["length"]), (h * 0.62, -P["length"] - tail * 0.8), (0, -P["length"] - tail), (-h * 0.62, -P["length"] - tail * 0.8), (-h, -P["length"])], st)
        for k, q in enumerate(neck): ring.append(point(q, p, ("n", -1, 0) if k == 0 else ("n", 1, 0) if k == len(neck) - 1 else None))
        loops["neck", p] = list(ring)
        def run(c, name, s, back=False):
            idx = [point((q[0] * s, q[1]), p, {("sh", 0): ("n", s, 0), ("sh", len(c) - 1): ("S", s), ("ar", 0): ("S", s), ("ar", len(c) - 1): ("U", s), ("si", 0): ("U", s), ("si", len(c) - 1): ("H", s)}.get((name, k), (name, s, k, p) if name == "ar" and P["sleeve"] else (name, s, k))) for k, q in enumerate(c)]; loops[name, s, p] = idx; return idx[::-1] if back else idx
        ring += run(seam_sh, "sh", 1)[1:] + run(seam_arm, "ar", 1)[1:] + run(side, "si", 1)[1:]; hm = [point(q, p) for q in hem[1:-1]]; loops["hem", p] = hm; ring += hm
        ring += run(side, "si", -1, True) + run(seam_arm, "ar", -1, True)[1:] + run(seam_sh, "sh", -1, True)[1:-1]
        poly = [V(flat[i]) for i in ring]; A = np.array(poly); B = np.roll(A, -1, 0); D = B - A; L2 = (D ** 2).sum(1)
        def far(q): t = np.clip(((q - A) * D).sum(1) / L2, 0, 1); return np.sqrt(((A + D * t[:, None] - q) ** 2).sum(1)).min()
        def within(q): c = ((A[:, 1] > q[1]) != (B[:, 1] > q[1])) & (q[0] < (B[:, 0] - A[:, 0]) * (q[1] - A[:, 1]) / np.where(D[:, 1] == 0, 1e-9, D[:, 1]) + A[:, 0]); return c.sum() % 2 == 1
        inner = []; hh = st * math.sqrt(3) / 2; lo, hi = A.min(0), A.max(0)
        for j in range(int((hi[1] - lo[1]) / hh) + 2):
            for i in range(-int(hi[0] / st) - 1, int(hi[0] / st) + 2):
                q = np.array(((i + 0.5 * (j % 2)) * st, hi[1] - j * hh))
                if within(q) and far(q) > st * 0.6: inner.append(point(q, p))
        every = ring + inner; _, _, T, *_ = delaunay_2d_cdt([V(flat[i]) for i in every], [], [list(range(len(ring)))], 1, 1e-8); T = [[every[i] for i in t] for t in T]
        for t in T:
            a, b, c = (V(flat[i]) for i in t); up = (b - a).cross(c - a) > 0                # seen from outside: the front looks to -Y, where x runs right and z up
            t = t if up else t[::-1]; F.append((tuple(t if p == 0 else t[::-1]), p))
        loops["poly", p] = (A, far)
    # where the body starts: front and back stand apart, more with distance from the seams
    n0 = len(flat); start, rest = [None] * n0, [None] * n0; seams = np.array([flat[i] for (k, i) in ids.items() if k[0] in ("n", "sh", "S", "ar", "U", "si", "H")]); G = P["thick"] / 2 + 0.008
    hole = {i: k[2] / (len(seam_arm) - 1) for k, i in ids.items() if k[0] == "ar"} if P["sleeve"] else {}; lift = NECK + 0.007; slope = lambda x: arm_line(P["half"], P["drop"], min(1, abs(x) / P["half"]))[1] - NECK
    for i, (x, z) in enumerate(flat):
        d = math.sqrt(((seams - (x, z)) ** 2).sum(1).min()); y = 0 if (i in ids.values() and i not in hole) else 0.013 * math.sin(math.pi * hole[i]) if i in hole else G * min(1, d / 0.022) + 0.010 * min(1, d / 0.1); start[i] = (x, y * (-1 if part[i] == 0 else 1), z + lift); rest[i] = (x, 0.0, z + lift)
    pin = []                                               # the shoulder seams lie on the hanger from the beginning
    for (k, i) in ids.items():
        if k[0] in ("n", "sh"):
            x = flat[i][0]; a = abs(x) / P["half"]
            if a < 0.93: start[i] = (x, 0.0, arm_line(P["half"], P["drop"], a)[1] + 0.0036); pin.append(i)
    flatuv = {}
    if P["sleeve"]:
        for s, p in ((1, 2), (-1, 3)):
            loop = loops["ar", s, 0] + loops["ar", s, 1][-2:0:-1]; m = len(loop); half_n = len(loops["ar", s, 0]) - 1; Ls = P["sleeve"]; rows = max(4, round((Ls - 0.05) / st)); O = curve([(S[0], S[1]), (S[0] + 0.045, S[1] - 0.030), (S[0] + 0.070, S[1] - 0.10), (S[0] + 0.070 + 0.10 * (Ls - 0.13), S[1] - Ls + 0.02)] if Ls > 0.3 else [(S[0], S[1]), (S[0] + 0.045, S[1] - 0.030), (S[0] + 0.072, S[1] - Ls + 0.02)], 0.004); w = lambda t: P["wide"] + (P["cuff"] - P["wide"]) * min(1, t * 1.05)
            r = lambda t: w(t) * 0.445; e = np.array(O[-1]) - np.array(O[-4]); e /= np.linalg.norm(e); In = O[-1] + np.array((e[1], -e[0])) * 2 * r(1); prev = list(loop); allrows = [list(loop)]
            for k in range(1, rows + 1):
                t = k / rows; o = O[min(len(O) - 1, round(t * (len(O) - 1)))]; q = np.array(U) + (In - np.array(U)) * t; c = (o + q) / 2; ax = (o - q) / 2; b = 0.020 + 0.010 * math.sin(math.pi * min(1, t * 1.3)); blend = min(1, t * Ls / 0.09); now = []
                for j in range(m):
                    phi = math.pi * j / half_n; a0 = np.array((abs(flat[loop[j]][0]), flat[loop[j]][1])); e2 = c + ax * math.cos(phi); xz = e2 * blend + (1 - blend) * (a0 + (e2 - (np.array(S) + np.array(U)) / 2 - (np.array(S) - np.array(U)) / 2 * math.cos(phi)))
                    y = -math.sin(phi) * b; fwd = -P["forward"] * min(1, max(0, t * Ls - 0.10) / 0.18); i = len(flat); flat.append((phi / (2 * math.pi) * 2 * (w(t) * 0.35 + P["wide"] * 0.65), t * Ls)); part.append(p); now.append(i); start.append((s * xz[0], y + fwd, xz[1] + lift)); rest.append((s * xz[0], y, xz[1] + lift + (P["extra"] * -t)))
                for j in range(m):
                    a, b_, c_, d_ = prev[j], prev[(j + 1) % m], now[(j + 1) % m], now[j]; u0 = j / m * 2 * P["wide"]; quad = [(a, 0, -1), (b_, 1, -1), (c_, 1, 0), (d_, 0, 0)]
                    for tri in ((0, 1, 2), (0, 2, 3)) if (j + k) % 2 else ((0, 1, 3), (1, 2, 3)):
                        f = [quad[x] for x in tri]; f = f[::-1] if s < 0 else f; F.append((tuple(x[0] for x in f), p)); flatuv[len(F) - 1] = [((j + x[1]) / m * 2 * (P["wide"] * 0.75 + P["cuff"] * 0.25) * s, (k + x[2]) / rows * Ls) for x in f]
                prev = now; allrows.append(now)
            loops["rows", s] = allrows; loops["cuff", s] = prev; loops["cuffrow", s] = [q for q in range(len(flat) - m * max(1, round(0.055 / st)), len(flat))]
    else:
        for s in (1, -1): loops["cuff", s] = loops["ar", s, 0] + loops["ar", s, 1][-2:0:-1]
    if P["hood"]:                                          # a hood that falls back: rises from the neck, closed over the top, open at the face
        front, back = loops["neck", 0], loops["neck", 1]; c0 = min(range(len(front)), key=lambda k: abs(flat[front[k]][0])); right = front[c0:]; left = front[:c0 + 1][::-1]; path = left[::-1][:0] + front[:c0][::-1][:0]; line = right + back[1:-1][::-1] + left[::-1][:-1]; m = len(line); rows = round(P["hood"] / st); prev = line; C = m // 2
        for k in range(1, rows + 1):
            t = k / rows; now = []
            for j in range(m):
                if k == rows and j > (m - 1) / 2: now.append(now[m - 1 - j]); continue           # sewn over the top
                x0, y0, z0 = start[line[j]]; a = abs(j - (m - 1) / 2) / ((m - 1) / 2)                     # 0 at the nape, 1 at the chin
                up = P["hood"] * t; narrow = math.sqrt(max(0, 1 - max(0, t - 0.55) ** 2 / 0.2025)) if t > 0.55 else 1; now.append(len(flat)); wide = x0 * narrow * (1 + 0.35 * math.sin(math.pi * min(t, 0.5)))
                flat.append((j / m * 0.60, up)); part.append(4); start.append((wide, 0.022 + up * 0.55 + (1 - a) * 0.040 * math.sin(math.pi * t) - 0.018 * a, z0 + up * 0.70 + 0.004)); rest.append((x0 * narrow * 1.15, (0.10 * math.cos(a * math.pi / 2) - 0.075 * a) * (1 if t < 0.9 else 1), z0 * (1 - t) + lift * t + up))
            for j in range(m - 1):
                q = [(prev[j], j, k - 1), (prev[j + 1], j + 1, k - 1), (now[j + 1], j + 1, k), (now[j], j, k)]
                for tri in ((0, 1, 2), (0, 2, 3)):
                    f = [q[x] for x in tri]
                    if len({x[0] for x in f}) == 3: F.append((tuple(x[0] for x in f), 4)); flatuv[len(F) - 1] = [(x[1] / m * 0.60, x[2] * st) for x in f]
            prev = now
        loops["crown"] = prev; loops["face"] = True
    uv = []
    for k, (f, p) in enumerate(F): uv.append(flatuv[k] if k in flatuv else [(flat[i][0] * (1 if p == 0 else -1) + (0.0 if p == 0 else 0.37), flat[i][1]) for i in f])
    return dict(flat=flat, part=part, start=start, rest=rest, faces=[f for f, _ in F], face_part=[p for _, p in F], uv=uv, loops=loops, pin=pin, seam=[i for k, i in ids.items() if k[0] in ("sh", "S", "ar", "U", "si", "H", "n")])


def simulate(name, **kw):
    """Returns the sewn cloth after it came to rest: points, triangles, texture places in meters, part of each triangle, flat places, loops."""
    P = {**CUT, **kw, "neckz": NECK}; here = pathlib.Path(__file__).parent; code = pathlib.Path(__file__).read_text().split("-" * 64 + " cutting and dropping")[1].split("-" * 64 + " finishing")[0] + (here / "drop.py").read_text(); key = hashlib.md5((json.dumps(P, sort_keys=True) + code).encode()).hexdigest()[:12]; CACHE.mkdir(parents=True, exist_ok=True); store = CACHE / f"{name}-{key}.npy"
    G = pattern(P); G["P"] = P
    if not store.exists():
        n = len(G["flat"]); L, flat, part = G["loops"], G["flat"], G["part"]; shrink, stiff, wind = np.zeros(n), np.zeros(n), np.zeros((n, 2)); body = [i for i in range(n) if part[i] < 2]
        for what, amount in P["shrink"]:                   # ribbed ends and gathered waists pull in
            ids = [i for s in (1, -1) for i in L.get(("cuffrow", s), [])] if what == "cuffs" else [i for i in body if flat[i][1] < -P["length"] + 0.055] if what == "hem" else [i for i in body if abs(flat[i][1] - what) < 0.014]; shrink[ids] = amount
        for (x0, z0, x1, z1), p, a in P["stiffen"]: stiff[[i for i, (x, z) in enumerate(flat) if part[i] == p and x0 <= x <= x1 and z0 <= z <= z1]] = a
        for i in range(n):
            if part[i] in (2, 3): wind[i] = (0, -P["forward"] * 12)
        with tempfile.TemporaryDirectory() as tmp:
            np.savez(f"{tmp}/in.npz", P=json.dumps(P), start=np.array(G["start"]), rest=np.array(G["rest"]), tris=np.array(G["faces"]), seam=np.array(G["seam"]), pin=np.array(G["pin"], np.int64), shrink=shrink, stiff=stiff, wind=wind); env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
            print(" ", name, n, "points,", subprocess.run([str(here / "drop.py"), f"{tmp}/in.npz", f"{tmp}/out.npy"], check=True, env=env, capture_output=True, text=True).stdout.strip()); a = np.load(f"{tmp}/out.npy")
        assert np.isfinite(a).all() and np.abs(a).max() < 2.5, f"{name} flew away"; print(f"    x {a[:, 0].min():.3f} {a[:, 0].max():.3f}, y {a[:, 1].min():.3f} {a[:, 1].max():.3f}, z {a[:, 2].min():.3f} {a[:, 2].max():.3f}"); np.save(store, a)
    G["at"] = np.load(store); return G


# ---------------------------------------------------------------- finishing

class Garment:
    """The dropped cloth with places on it to sew things to, turned into a light mesh at the end."""
    def __init__(self, name, cloth, sleeves=None, puff=None, soften=3, **kw):
        G = self.G = simulate(name, **kw); self.P = G["P"]; self.cloth, self.sleeves = cloth, sleeves or cloth; self.extra = []; self.F = np.array(G["faces"]); at = G["at"].astype(np.float64); ed = {}
        for f in G["faces"]:
            for a, b in zip(f, f[1:] + f[:1]): e = (min(a, b), max(a, b)); ed[e] = ed.get(e, 0) + 1
        self.rim = {i for e, c in ed.items() if c == 1 for i in e}; E = np.array(list(ed)); one = np.array([ed[tuple(e)] == 1 for e in E]); deg_all = np.zeros(len(at)); free = np.array([i not in self.rim for i in range(len(at))]); hold = np.zeros(len(at), bool); hold[G["pin"]] = True; H_, D_ = self.P["half"], self.P["drop"]; k_ = np.minimum(1, np.abs(at[:, 0]) / H_); hold |= (np.abs(at[:, 0]) < H_ + 0.004) & (at[:, 2] > NECK - D_ * (0.10 * k_ + 0.90 * k_ ** 1.25) - 0.020)
        for r in range(soften):                            # irons out the triangles of the simulation. Open edges only follow their own line
            S = np.zeros_like(at); C = np.zeros(len(at))
            for a, b in ((0, 1), (1, 0)): use = free[E[:, a]] | one; np.add.at(S, E[use, a], at[E[use, b]]); np.add.at(C, E[use, a], 1)
            at = at + 0.5 * (S / np.maximum(C, 1)[:, None] - at) * ((C > 0) & ~hold)[:, None]
        self.at = at; self.normals()
        if puff: self.at = at + self.N * np.array([puff(i, G["flat"][i], G["part"][i], at[i]) for i in range(len(at))])[:, None]; self.normals()
        self.trees = {}

    def normals(self):
        a, b, c = (self.at[self.F[:, k]] for k in range(3)); n = np.cross(b - a, c - a); N = np.zeros_like(self.at)
        for k in range(3): np.add.at(N, self.F[:, k], n)
        self.N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]

    def on(self, x, z, part=0):
        """The point of the cloth that was at x, z on the flat pattern of the front (0) or back (1), and the direction out of the cloth."""
        if part not in self.trees:
            T = [f for f, p in zip(self.G["faces"], self.G["face_part"]) if p == part]; fl = self.G["flat"]; self.trees[part] = (BVHTree.FromPolygons([(q[0], q[1], 0) for q in fl], T, all_triangles=True), T)
        tree, T = self.trees[part]; q, _, i, _ = tree.find_nearest((x, z, 0)); t = T[i]; fl = self.G["flat"]; A = [V((*fl[j], 0)) for j in t]; return barycentric_transform(q, *A, *[V(self.at[j]) for j in t]), barycentric_transform(q, *A, *[V(self.N[j]) for j in t]).normalized()

    def strip(self, line, width, mat=None, thick=0.0014, lift=0.0004, part=0, step=0.016, uv0=(0, 0), edge=0.0007):
        """A band sewn on top along a line on the flat pattern. It follows the folds."""
        L = curve(line, step) if len(line) > 1 else line; rows = []; n = len(L)
        for k, q in enumerate(L):
            d = L[min(k + 1, n - 1)] - L[max(k - 1, 0)]; d = d / np.linalg.norm(d); s = np.array((-d[1], d[0])); w = width(k / (n - 1)) if callable(width) else width; sec = []
            for a, up in ((-0.5, -0.0006), (-0.5, thick - edge), (-0.5 + min(0.2, edge / w), thick), (0.5 - min(0.2, edge / w), thick), (0.5, thick - edge), (0.5, -0.0006)): p, nn = self.on(*(q + s * a * w), part); sec.append(p + nn * (lift + up))
            rows.append(sec)
        o = loft(rows, mat or self.cloth, "strip", closed=False, caps=False, angle=60, shift=uv0); self.extra.append(self.face(o, part, L, width)); return o

    def face(self, o, part, L, width):
        k = len(L) // 2; nn = self.on(*L[k], part)[1]; me = o.data
        s = sum((p.normal.dot(nn) * p.area for p in me.polygons), 0.0)
        if s < 0: me.flip_normals(); 
        return o

    def patch(self, outline, mat=None, thick=0.0030, part=0, cell=0.016, print_=None):
        """A pocket, a flap, or a print, cut to an outline on the flat pattern. print_: (x0, z0, x1, z1) that fills the texture from 0 to 1, or that rectangle and a part of the sheet."""
        ring = []
        for a, b in zip(outline, outline[1:] + outline[:1]): a, b = V(a), V(b); m = max(1, round((b - a).length / cell)); ring += [a.lerp(b, k / m) for k in range(m)]
        A = np.array(ring); lo, hi = A.min(0), A.max(0); pts = list(ring); B = np.roll(A, -1, 0); D = B - A
        for i in np.arange(lo[0] + cell / 2, hi[0], cell):
            for j in np.arange(lo[1] + cell / 2, hi[1], cell):
                q = np.array((i, j)); t = np.clip(((q - A) * D).sum(1) / (D ** 2).sum(1), 0, 1); d = np.sqrt(((A + D * t[:, None] - q) ** 2).sum(1)).min(); c = ((A[:, 1] > j) != (B[:, 1] > j)) & (i < (B[:, 0] - A[:, 0]) * (j - A[:, 1]) / np.where(D[:, 1] == 0, 1e-9, D[:, 1]) + A[:, 0])
                if c.sum() % 2 and d > cell * 0.45: pts.append(V((i, j)))
        co, _, T, *_ = delaunay_2d_cdt(pts, [], [list(range(len(ring)))], 1, 1e-8); up = [self.on(*q, part) for q in co]; vs = [p + n * thick for p, n in up]; fs = [tuple(t) if (co[t[1]] - co[t[0]]).cross(co[t[2]] - co[t[0]]) * (1 if part == 0 else -1) > 0 else tuple(t[::-1]) for t in T]; m = len(ring); uv = []
        for f in fs: uv += [tuple(co[i]) for i in f]
        if thick > 0.0008:
            base = len(vs); vs += [up[i][0] - up[i][1] * 0.0005 for i in range(m)]; ccw = sum(A[:, 0] * B[:, 1] - B[:, 0] * A[:, 1]) > 0
            for i in range(m): j = (i + 1) % m; f = (i, base + i, base + j, j); f = f if (ccw == (part == 0)) else f[::-1]; fs.append(f); uv += [tuple(co[q % base if q >= base else q]) for q in f]
        mat = mat or self.cloth
        if print_: (x0, z0, x1, z1), (a, b, c, d) = print_ if isinstance(print_[0], tuple) else (print_, (0, 0, 1, 1)); su, sv = material_spec(mat).get("size_m", [1, 1]); uv = [((a + (x - x0) / (x1 - x0) * (c - a)) * su, (b + (z - z0) / (z1 - z0) * (d - b)) * sv) for x, z in uv]
        elif part: uv = [(-x + 0.37, z) for x, z in uv]
        o = mesh("patch", vs, fs, mat, uv, angle=40); self.extra.append(o); return o

    def button(self, x, z, r=0.0055, mat="plastic-white", part=0, lift=0.0022, thick=0.0022, holes=True, seg=10):
        p, n = self.on(x, z, part); q = lathe("button", [(0, thick * 0.55), (r * 0.62, thick * 0.55), (r * 0.74, thick), (r * 0.92, thick * 0.95), (r, thick * 0.45), (r * 0.95, 0)] if holes else [(0, thick), (r * 0.6, thick * 0.96), (r * 0.9, thick * 0.7), (r, 0)], mat, segments=seg, role="dynamic"); m = V((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4(); m.translation = p + n * lift; q.data.transform(m); self.extra.append(q); return q

    def neckline(self):
        """The points of the neck opening, from the middle of the front around to the right (+X) shoulder and the back."""
        L = self.G["loops"]; f, b = L["neck", 0], L["neck", 1]; c = min(range(len(f)), key=lambda k: abs(self.G["flat"][f[k]][0])); ids = f[c:] + b[1:-1][::-1] + f[:c]; return [V(self.at[i]) for i in ids]

    def ring(self, n, even=6):
        """n even points around the neck, smoothed, with directions away from the neck's middle."""
        P = np.array(self.neckline())
        for _ in range(even): P = P * 0.5 + (np.roll(P, 1, 0) + np.roll(P, -1, 0)) * 0.25
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]); Q = np.vstack([P, P[:1]]); t = np.linspace(0, s[-1], n, endpoint=False); R = np.stack([np.interp(t, s, Q[:, k]) for k in range(3)], 1); out = []
        for k in range(n): d = R[(k + 1) % n] - R[k - 1]; o = np.array((d[1], -d[0], 0.0)); out.append(V(o / max(np.linalg.norm(o), 1e-9)))
        c = R.mean(0); out = [q if q.dot(V(p - c) * V((1, 1, 0)) if False else V((p[0] - c[0], p[1] - c[1], 0))) >= 0 else -q for q, p in zip(out, R)]
        for _ in range(3): out = [(out[k - 1] + out[k] * 2 + out[(k + 1) % n]).normalized() for k in range(n)]
        return [V(p) for p in R], out, s[-1]

    def band(self, mat, width=0.018, thick=0.0035, lean=0.35, n=28, down=0.007):
        """A knitted band around the neck."""
        P, O, _ = self.ring(n, 2); rows = []
        for p, o in zip(P, O): up = (V((0, 0, 1)) * math.cos(lean) - o * math.sin(lean)); a = p - up * down; rows.append([a + o * thick * 0.7, a + up * width * 0.55 + o * thick, a + up * (width - 0.002) + o * thick * 0.55, a + up * width - o * thick * 0.2, a + up * (width - 0.002) - o * thick * 0.7, a + up * width * 0.4 - o * thick * 0.6, a - o * thick * 0.4])
        rows.append(rows[0]); o = outward_open(loft(rows, mat, "band", closed=False, caps=False), sum(P, V()) / len(P)); lay = o.data.uv_layers[0]; su, sv = material_spec(mat).get("size_m", [1, 1])
        for l in lay.data: l.uv = (l.uv.y * sv / su, l.uv.x * su / sv)
        self.extra.append(o); return o

    def collar(self, mat=None, stand=0.030, fall=0.044, point=0.030, gap=0.006, n=26, thick=0.0013, spread=0.012, stiff=0.003, low=0.004, apart=0.0006):
        """A shirt or coat collar: a stand that rises from the neck and a leaf folded down over it, open at the front."""
        mat = mat or self.cloth; P, O, L = self.ring(n); rows, runs = [], []
        for k in list(range(n)) + [n]:
            a = k / n; f = abs(a - 0.5) * 2; p, o = P[k % n].copy(), O[k % n].copy()                             # f: 1 at the middle of the front, 0 at the nape
            if f > 0.985: p += V(((-1 if a > 0.5 else 1) * apart, 0, 0))
            h = stand * (1 - 0.32 * f ** 3); drop = fall + point * max(0, (f - 0.55) / 0.45) ** 1.6; g = gap + 0.004 * (1 - f); lean = -0.20; up = (V((0, 0, 1)) + o * lean).normalized(); top = p + up * h; w = bump(p, 0.05, stiff, 3) * (0.3 + f); down = V((0, 0, -1)); out = o
            if f > 0.8: s = -1 if a > 0.5 else 1; out = (o + V((s * 0.55, 0, 0)) * (f - 0.8) / 0.2).normalized()   # points spread to the sides
            leaf = lambda q, e: top + down * (q * drop) + out * (g + spread * q + w * q + e) + (V(((1 if a <= 0.5 else -1) * spread * 1.1, 0, 0)) * q * max(0, (f - 0.6) / 0.4))
            sec = [p - up * low + o * 0.0014, p + up * h * 0.5 + o * 0.0012, top - up * 0.004 + o * 0.0010, top + up * 0.0002 + o * g * 0.45 - up * 0.001, leaf(0.04, -thick), leaf(0.5, -thick), leaf(1.0, -thick), leaf(1.004, 0), leaf(0.985, thick), leaf(0.5, thick), leaf(0.10, thick), top + up * 0.0030 + o * g * 0.6, top + up * 0.0024 - o * thick * 0.8, p + up * h * 0.5 - o * 0.0012, p - up * low * 1.5 - o * 0.0018]; rows.append(sec)
        o = loft(rows, mat, "collar", closed=False, caps=False, angle=50); me = o.data; c = sum(P, V()) / n; 
        # both ends closed
        m = len(rows[0]); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); lay = bm.loops.layers.uv[0]; su, sv = material_spec(mat).get("size_m", [1, 1])
        for base, k in ((0, 0), (n * m, 1)):
            for i in range(3):                             # stand
                pass
            a = [bm.verts[base + i] for i in range(m)]
            for q in ([a[0], a[1], a[13], a[14]], [a[1], a[2], a[12], a[13]], [a[2], a[3], a[11], a[12]], [a[3], a[4], a[10], a[11]], [a[4], a[5], a[9], a[10]], [a[5], a[6], a[8], a[9]], [a[6], a[7], a[8]]):
                fa = bm.faces.new(q if k else q[::-1])
                for l in fa.loops: l[lay].uv = (l.vert.co.x / su, l.vert.co.z / sv)
        bm.normal_update(); bm.to_mesh(me); bm.free()
        s = sum(f.area * f.normal.dot(O[0]) for f in me.polygons if f.index % (m - 1) == 9 - 1 + 0 and f.index < 10 * (m - 1))
        ref = me.polygons[(n // 2) * (m - 1) + 8]; 
        if ref.normal.dot(O[n // 2]) < 0: me.flip_normals()
        smooth(o, 50); self.extra.append(o); return o

    def finish(self, name, tris=4950, role="shell", inside=None, reach=0.03, thick=0.0016, hang="wood", at_most=5000):
        """Fewer triangles with the normals of the fine cloth, a lined edge around every opening, the sewn-on parts, and the hanger."""
        hang = hanger(self.P["half"], self.P["drop"], hang) if isinstance(hang, str) else hang; room = tris - count(self.extra) - count(hang); ask = room * 0.86
        for _ in range(5):                                 # the lining counts too
            parts = self.light(ask, role, inside, reach, thick); n = count(parts)
            if 0.95 * room < n <= room: break
            [bpy.data.objects.remove(o) for o in parts]; ask *= 0.975 * room / n; parts = None
        parts = parts or self.light(ask * 0.97, role, inside, reach, thick); cloth = count(parts[:1]); self.tuck(parts[0], hang); parts += self.extra + hang; n = count(parts)
        j = together(name, parts, role); print(f"  {name}: {n} triangles, cloth {cloth}")
        if n > at_most: print(f"PROBLEM {name} has more than {at_most} triangles")
        return j

    def tuck(self, cloth, hang, deep=0.0045):
        """Moves what little of the hanger's arms would show through the lighter cloth back under it."""
        me = cloth.data; tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); moved = 0
        for o in hang:
            for v in o.data.vertices:
                if abs(v.co.x) < 0.07 or v.co.z > NECK: continue
                for _ in range(3):
                    q, nn, _, far = tree.find_nearest(v.co)
                    if q is None or far > 0.025 or (v.co - q).dot(nn) < -deep * 0.9: break
                    v.co = q - nn * deep; moved += 1
            o.data.update()
        return moved

    def light(self, tris, role, inside, reach, thick):
        G = self.G; tris = int(tris); me = bpy.data.meshes.new("cloth"); me.from_pydata(self.at.tolist(), [], [tuple(int(i) for i in f) for f in self.F]); mats = [self.cloth] + ([self.sleeves] if self.sleeves != self.cloth else []); o = add("cloth", me, mats, role=role); lay = me.uv_layers.new(name="UVMap"); sz = [material_spec(m).get("size_m", [1, 1]) for m in mats]
        idx = [1 if p in (2, 3, 4) and len(mats) > 1 else 0 for p in G["face_part"]]; me.polygons.foreach_set("material_index", idx); uv = np.array([(u / sz[i][0], v / sz[i][1]) for t, i in zip(G["uv"], idx) for u, v in t]); lay.data.foreach_set("uv", uv.ravel()); smooth_keep(o)
        fine = BVHTree.FromPolygons([V(p) for p in self.at], [tuple(int(i) for i in f) for f in self.F], all_triangles=True); have = len(self.F)
        g = o.vertex_groups.new(name="keep"); sewn = set(G["seam"]); g.add([i for i in range(len(self.at)) if i not in self.rim and i not in sewn], 1.0, "REPLACE"); g.add([i for i in sewn if i not in self.rim], 0.5, "REPLACE"); m = o.modifiers.new("d", "DECIMATE"); m.vertex_group = "keep"; m.vertex_group_factor = 0.4; ask = tris
        for _ in range(4):
            m.ratio = max(0.02, min(1, ask / have)); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); got = len(e.data.polygons)
            if abs(got - tris) < 0.03 * tris: break
            ask = ask * tris / got
        me = bpy.data.meshes.new_from_object(e); o.modifiers.clear(); o.vertex_groups.clear(); o.data = me; smooth_keep(o)
        N = []
        for v in me.vertices:
            c = fine.find_nearest_range(v.co, 0.007) or [fine.find_nearest(v.co)]; q, _, i, _ = min(c, key=lambda h: h[3] + 0.012 * (1 - h[1].dot(v.normal))); f = self.F[i]; N.append(barycentric_transform(q, *[V(self.at[j]) for j in f], *[V(self.N[j]) for j in f]).normalized())
        # the inside near the openings
        ed = {}; 
        for p in me.polygons:
            for e in p.edge_keys: ed[e] = ed.get(e, 0) + 1
        rim = {i for e, c in ed.items() if c == 1 for i in e}; R = [me.vertices[i].co for i in rim]; from mathutils.kdtree import KDTree; kd = KDTree(max(1, len(R))); [kd.insert(q, i) for i, q in enumerate(R)]; kd.balance(); near = [bool(R) and kd.find(v.co)[2] < reach for v in me.vertices]; bm = bmesh.new(); lu = bm.loops.layers.uv.new("UVMap"); vs, rs = {}, {}; lining = inside or self.cloth; su, sv = material_spec(lining).get("size_m", [1, 1]); LN = []; base = me.uv_layers[0]
        for p in me.polygons:
            if all(near[i] for i in p.vertices):
                for i in p.vertices:
                    if i not in vs: vs[i] = bm.verts.new(me.vertices[i].co - N[i] * thick)
                f = bm.faces.new([vs[i] for i in reversed(p.vertices)]); s2 = sz[p.material_index]
                for l, li in zip(f.loops, reversed(p.loop_indices)): u, v = base.data[li].uv; l[lu].uv = (u * s2[0] / su, v * s2[1] / sv)
        for p in me.polygons:                              # the edge itself
            for a, b in zip(p.vertices, list(p.vertices[1:]) + [p.vertices[0]]):
                if ed[(min(a, b), max(a, b))] == 1 and a in vs and b in vs:
                    for i in (a, b):
                        if i not in rs: rs[i] = bm.verts.new(me.vertices[i].co)
                    f = bm.faces.new([rs[b], rs[a], vs[a], vs[b]]); 
                    for l in f.loops: l[lu].uv = (l.vert.co.x / su, l.vert.co.z / sv)
        li = bpy.data.meshes.new("lining"); bm.normal_update(); bm.to_mesh(li); bm.free(); me.normals_split_custom_set_from_vertices(N); parts = [o]
        if len(li.polygons): q = add("lining", li, lining, role=role); smooth(q, 70); parts.append(q)
        return parts


def outward_open(o, c):
    """For a band around c: turns it so that most of it looks out."""
    s = sum(p.area * p.normal.dot((p.center - c).normalized()) * (1 if (p.center - c).length > 0 else 0) for p in o.data.polygons)
    if s < 0: o.data.flip_normals()
    return o


# ---------------------------------------------------------------- the wardrobe

def shirt(name, cloth, buttons="plastic-white", pocket=True, **kw):
    """A long-sleeved button-up shirt."""
    c = {**dict(length=0.74, tail=0.045, limp=4e-4, extra=0.02, squeeze=0.045, press=900), **kw}; L = c["length"]; cuff = lambda i, f, p, q: 0.0022 if (p in (2, 3) and f[1] > c.get("sleeve", 0.60) - 0.058) else 0
    g = Garment(name, cloth, puff=cuff, **c); g.collar(); f = CUT["front"]; g.strip([(0, -f - 0.001), (0, -0.3), (0, -0.5), (0, -L - c["tail"] + 0.002)], 0.033, thick=0.0018, uv0=(0.013, 0.02))
    for k in range(6): g.button(0.0, -f - 0.035 - 0.093 * k, 0.0053, buttons, lift=0.0020)
    p, o, _ = g.ring(26); q = lathe("button", [(0, 0.0012), (0.0035, 0.0022), (0.0050, 0.0018), (0.0053, 0)], buttons, segments=10, role="dynamic"); m = V((0, 0, 1)).rotation_difference(o[0]).to_matrix().to_4x4(); m.translation = p[0] + V((0, 0, 0.012)) + o[0] * 0.0022; q.data.transform(m); g.extra.append(q)
    if pocket: x0, x1, z0, z1 = 0.060, 0.165, -0.190, -0.315; g.patch([(x0, z0), (x0, z1 + 0.014), ((x0 + x1) / 2, z1), (x1, z1 + 0.014), (x1, z0)], thick=0.0030); g.strip([(x0 + 0.001, z0 - 0.012), (x1 - 0.001, z0 - 0.012)], 0.024, thick=0.0040, step=0.012)
    return g.finish(name)


def kid(**kw):
    """The cut of children's tops, for a 33 cm hanger."""
    return {**dict(neck=0.066, front=0.050, back=0.012, shoulder=0.172, slope=0.036, arm=0.175, chest=0.205, waist=0.204, hem=0.204, length=0.50, sleeve=0.43, wide=0.140, cuff=0.080, half=0.165, drop=0.045, thick=0.012, squeeze=0.036, room=0.205), **kw}


def sweater(name, cloth, **kw):
    """A knitted pullover with ribbed ends."""
    c = kid(**{**dict(limp=1.2e-4, layer=0.0066, extra=0.03, shrink=(("cuffs", 0.16), ("hem", 0.08)), squeeze=0.040, press=1800), **kw}); L, S = c["length"], c["sleeve"]
    rib = lambda i, f, p, q: 0.0028 if (p in (2, 3) and f[1] > S - 0.045) or (p < 2 and f[1] < -L + 0.045) else 0
    g = Garment(name, cloth, puff=rib, **c); g.band(cloth, width=0.022, thick=0.0045); return g.finish(name, hang="plastic", thick=0.0028)


def tshirt(name, cloth, print_=None, band=None, **kw):
    """print_: outline on the chest and its place on the sheet print-tshirt-kids."""
    c = kid(**{**dict(sleeve=0.165, cuff=0.125, wide=0.142, length=0.52, limp=2.2e-4, extra=0.0, forward=0.02, squeeze=0.034, press=1000), **kw}); L, S = c["length"], c["sleeve"]; g = Garment(name, cloth, puff=lambda i, f, p, q: 0.0010 if (p in (2, 3) and f[1] > S - 0.018) or (p < 2 and f[1] < -L + 0.018) else 0, **c); g.band(band or cloth, width=0.015, thick=0.0026)
    if print_: outline, rect, cell = print_; g.patch(outline, "print-tshirt-kids", thick=0.0012, print_=(rect, cell), cell=0.018)
    return g.finish(name, 4950, hang="plastic", reach=0.016)


def hoodie(name, cloth, cord="jersey-white", **kw):
    c = kid(**{**dict(limp=1.0e-4, layer=0.0070, extra=0.03, length=0.53, chest=0.215, waist=0.215, hem=0.212, shrink=(("cuffs", 0.18), ("hem", 0.10)), squeeze=0.052, hood=0.27, press=1800, back=0.016, front=0.056), **kw}); L, S = c["length"], c["sleeve"]
    rib = lambda i, f, p, q: 0.0028 if (p in (2, 3) and f[1] > S - 0.05) or (p < 2 and f[1] < -L + 0.05) else 0
    g = Garment(name, cloth, puff=rib, **c); w, z0, z1 = 0.115, -L + 0.215, -L + 0.062; g.patch([(-w * 0.62, z0), (-w, z0 - 0.095), (-w, z1), (w, z1), (w, z0 - 0.095), (w * 0.62, z0)], thick=0.0038)
    for s in (-1, 1): p, n = g.on(s * 0.022, -c["front"] - 0.004); q = [p + n * 0.004]; [q.append(V((p.x + s * 0.003 * math.sin(k), g.on(s * 0.022, -c["front"] - 0.03 * k)[0].y - 0.0062, p.z - 0.03 * k))) for k in range(1, 5)]; g.extra.append(pipe(q, 0.0022, cord, 5)); g.extra.append(pipe([q[-1] + V((0, 0, 0.004)), q[-1] - V((0, 0, 0.010))], 0.0030, "metal-nickel-brushed", 6))
    return g.finish(name, hang="plastic", thick=0.0030, reach=0.05)


def coat_wool(n, cloth="cloth-wool-charcoal", buttons="plastic-black-satin", **kw):
    c = {**dict(length=0.98, shoulder=0.232, chest=0.282, waist=0.275, hem=0.305, arm=0.255, sleeve=0.63, wide=0.205, cuff=0.145, neck=0.085, front=0.095, half=0.222, drop=0.060, thick=0.030, limp=2.2e-5, layer=0.0078, squeeze=0.066, extra=0.01, step=0.0118, room=0.265, press=2200), **kw}
    g = Garment(n, cloth, soften=4, **c); L, f = c["length"], c["front"]; g.collar(stand=0.034, fall=0.066, point=0.030, gap=0.010, thick=0.0030, spread=0.018, n=26)
    g.strip([(0.030, -f - 0.004), (0.036, -0.35), (0.038, -0.65), (0.040, -L + 0.003)], 0.072, thick=0.0046, lift=0.001, edge=0.0016, uv0=(0.05, 0.03))
    for z in (-0.17, -0.30, -0.43, -0.56): g.button(0.022, z, 0.0125, buttons, lift=0.0062, thick=0.0036, seg=14)
    for s in (-1, 1): g.strip([(s * 0.125, -0.57), (s * 0.165, -0.735)], 0.034, thick=0.0050, lift=0.001, step=0.02, edge=0.0014)
    return g.finish(n, thick=0.0036, reach=0.04, inside="fabric-shell-navy")


def coat_rain(n):
    c = dict(length=0.86, shoulder=0.235, chest=0.285, waist=0.28, hem=0.295, arm=0.255, sleeve=0.63, wide=0.20, cuff=0.135, neck=0.088, front=0.080, half=0.218, thick=0.020, limp=1.5e-4, layer=0.0068, squeeze=0.075, hood=0.32, extra=0.03, step=0.0115, room=0.265, press=1800)
    g = Garment(n, "cloth-nylon-olive", soften=6, **c); L, f = c["length"], c["front"]; g.strip([(0, -f + 0.002), (0, -0.4), (0, -L + 0.004)], 0.062, thick=0.0030, lift=0.0008, uv0=(0.03, 0.01))
    for k in range(6): g.button(0.018, -f - 0.035 - 0.125 * k, 0.0075, "metal-black", lift=0.0036, thick=0.0026, holes=False)
    for s in (-1, 1): x = sorted((s * 0.085, s * 0.225)); g.patch([(x[0], -0.50), (x[1], -0.50), (x[1], -0.68), (x[0], -0.68)], thick=0.0034, cell=0.022); g.strip([(x[0] - 0.004, -0.505), (x[1] + 0.004, -0.505)], 0.056, thick=0.0056, step=0.018); g.button((x[0] + x[1]) / 2, -0.522, 0.0075, "metal-black", lift=0.0062, thick=0.0026, holes=False)
    return g.finish(n, thick=0.0020, reach=0.05)


def jacket_denim(n):
    T = "cloth-twill-khaki"; c = dict(length=0.60, shoulder=0.222, chest=0.262, waist=0.250, hem=0.236, sleeve=0.60, wide=0.180, cuff=0.112, neck=0.082, front=0.080, half=0.215, thick=0.018, limp=2.8e-5, layer=0.0070, squeeze=0.058, extra=0.02, step=0.0108, press=2200)
    L, f, S = c["length"], c["front"], c["sleeve"]; g = Garment(n, "cloth-denim-blue", puff=lambda i, q, p, a: 0.0022 if (p in (2, 3) and q[1] > S - 0.05) or (p < 2 and q[1] < -L + 0.042) else 0, **c); g.collar(stand=0.028, fall=0.052, point=0.026, gap=0.008, thick=0.0020, spread=0.016)
    g.strip([(0, -f - 0.001), (0, -0.35), (0, -L + 0.002)], 0.040, thick=0.0034, lift=0.0008, uv0=(0.02, 0))
    for k in range(6): g.button(0, -f - 0.028 - 0.086 * k, 0.0082, "metal-bronze-copper", lift=0.0040, thick=0.0034, holes=False)
    thin = lambda line, step=0.022: g.strip(line, 0.0012, T, thick=0.0010, lift=0.0014, step=step, edge=0.0004)
    for s in (-1, 1):
        x = lambda q: s * q; g.patch([(x(0.055), -0.185), (x(0.180), -0.185), (x(0.180), -0.235), (x(0.1175), -0.252), (x(0.055), -0.235)], thick=0.0036, cell=0.018); g.button(x(0.1175), -0.236, 0.0075, "metal-bronze-copper", lift=0.0040, thick=0.0032, holes=False)
        for a, b in ((0.062, 0.078), (0.173, 0.150)): thin([(x(a), -0.250), (x(b), -L + 0.044)], 0.03)
        thin([(x(0.024), -0.180), (x(0.212), -0.180)], 0.026)
    thin([(-0.24, -L + 0.042), (0, -L + 0.042), (0.24, -L + 0.042)], 0.026); g.strip([(-0.228, -0.180), (0, -0.186), (0.228, -0.180)], 0.0012, T, thick=0.0010, lift=0.0014, part=1, step=0.026, edge=0.0004)
    return g.finish(n, thick=0.0026, reach=0.035)


def jacket_puffer(n):
    c = dict(length=0.66, shoulder=0.225, chest=0.275, waist=0.27, hem=0.25, sleeve=0.61, wide=0.195, cuff=0.115, neck=0.088, front=0.070, half=0.212, thick=0.034, limp=1.0e-4, layer=0.0095, squeeze=0.075, extra=0.01, step=0.0098, frames=150, press=2000, shrink=(("cuffs", 0.12), ("hem", 0.05)))
    L, S = c["length"], c["sleeve"]; gap = 0.088
    def puff(i, f, p, a):                                  # channels of down: round between the seams, pulled into small creases along them
        t = ((-f[1] if p < 2 else f[1]) / gap + (0.35 if p < 2 else 0.1)) % 1; r = abs(math.sin(math.pi * t)) ** 0.55; near = 1 - r; x = f[0] + 0.31 * p; free = min(1, abs(f[0]) / 0.035) if p == 0 else 1
        return free * (0.0140 * r + near * (1 - near) * 4 * 0.0016 * noise.noise(V((x * 95, round(t), p * 3.1))) + 0.0020 * r * noise.noise(V((x * 28, a[2] * 14, p))))
    g = Garment(n, "fabric-shell-navy", puff=puff, soften=2, **c); P, O, _ = g.ring(26); rows = []
    for k in list(range(26)) + [26]:                       # a tall padded collar in two channels
        a = k / 26; p, o = P[k % 26], O[k % 26]; f = abs(a - 0.5) * 2; h = 0.062 - 0.006 * f; sec = []; w = 0.0016 * math.sin(k * 2.7)
        for q, d in ((-0.10, 0.006), (0.10, 0.0125), (0.27, 0.0145), (0.44, 0.0110), (0.50, 0.0060), (0.56, 0.0110), (0.75, 0.0140), (0.92, 0.0105), (1.0, 0.0), (0.90, -0.0075), (0.5, -0.0085), (0.1, -0.0060), (-0.1, -0.004)): sec.append(p + V((0, 0, h * q)) + o * (d + (w if 0.1 < q < 0.95 and d > 0.007 else 0)))
        rows.append(sec)
    q = outward_open(loft(rows, "fabric-shell-navy", "collar", closed=False, caps=False), sum(P, V()) / 26 + V((0, 0, 0.03))); g.extra.append(q); top = P[0] + V((0, 0, 0.052)) + O[0] * 0.008; line = [(0, -CUT["front"] + 0.004), (0, -0.4), (0, -L + 0.004)]
    g.strip(line, 0.030, "fabric-shell-navy", thick=0.0030, lift=0.0012); g.strip(line, 0.0075, "plastic-black-satin", thick=0.0052, lift=0.0014, step=0.022, edge=0.0016); a = g.on(0, -c["front"] + 0.0)[0]; g.extra.append(pipe([a + V((0, -0.006, 0)), (a + top) / 2 + O[0] * 0.008, top + O[0] * 0.004], 0.0040, "plastic-black-satin", 6, flat=1.0)); g.extra.append(box("pull", top + V((-0.0035, -0.013, -0.050)), top + V((0.0035, -0.0095, -0.022)), "metal-black", bevel=0.001, role="dynamic"))
    return g.finish(n, thick=0.0060, reach=0.03)


def blouse(n, cloth="cloth-crepe-rose", **kw):
    c = {**dict(length=0.64, shoulder=0.190, chest=0.242, waist=0.236, hem=0.258, arm=0.215, sleeve=0.50, wide=0.175, cuff=0.115, neck=0.088, front=0.105, back=0.022, half=0.200, drop=0.056, thick=0.012, limp=1.6e-3, squeeze=0.045, extra=0.03, tail=0.02, shrink=(("cuffs", 0.22),), seed=5, room=0.245), **kw}
    g = Garment(n, cloth, puff=lambda i, f, p, q: 0.0016 if p in (2, 3) and f[1] > 0.45 else 0, **c); g.band(cloth, width=0.012, thick=0.0026, lean=0.2); f = c["front"]; g.strip([(0, -f), (0, -0.22), (0, -0.31)], 0.022, thick=0.0026)
    for k in range(4): g.button(0, -f - 0.022 - 0.044 * k, 0.0045, "ceramic-white-satin", lift=0.0030, thick=0.0026, holes=False)
    return g.finish(n)


def dress(n):
    c = dict(length=1.02, shoulder=0.182, slope=0.046, chest=0.226, waist=0.33, hem=0.42, arm=0.205, sleeve=0.16, wide=0.155, cuff=0.150, neck=0.095, front=0.125, back=0.050, half=0.196, drop=0.056, thick=0.012, limp=1.0e-3, squeeze=0.062, extra=0.0, forward=0.01, shrink=((-0.40, 0.30),), seed=6, room=0.245, step=0.0122, frames=190)
    g = Garment(n, "cloth-floral-summer", **c); g.band("cloth-floral-summer", width=0.010, thick=0.0024, lean=0.1); 
    for p in (0, 1): g.strip([(-0.262, -0.40), (0, -0.40), (0.262, -0.40)], 0.020, thick=0.0032, lift=0.0010, part=p, step=0.012)
    return g.finish(n)


def rounded(x0, z0, x1, z1, r, n=4): return [((x0 + x1) / 2 + a, (z0 + z1) / 2 + b) for a, b in rrect(x1 - x0, z1 - z0, r, n)]


def disc(x, z, r, n=40): return [(x + r * math.cos(a), z + r * math.sin(a)) for a in (2 * math.pi * k / n for k in range(n))]


def trousers(name, cloth, hang_=True):
    """Dress trousers folded along the crease and laid over the bar of a hanger: two legs, two layers each."""
    bar = NECK - 0.062 - 0.040; r0 = 0.0062; layer = 0.0040; parts = []; rnd = random.Random(7); Lf, Lb = 0.50, 0.545
    for leg in (0, 1):
        r = r0 + leg * 2.5 * layer; path = []                                                             # (across the rod, z) along the leg, from the hem in front to the waist behind
        path += [(-r - layer * (1 + 0.35 * leg), bar - Lf * t) for t in (1, 0.985, 0.9, 0.78, 0.65, 0.5, 0.36, 0.22, 0.1, 0.03)]; path += [((r + layer) * math.cos(a), bar + (r + layer) * math.sin(a)) for a in (math.radians(d) for d in range(170, 0, -20))]; path += [(r + layer * (1 + 0.35 * leg), bar - Lb * t) for t in (0.03, 0.1, 0.22, 0.36, 0.5, 0.62, 0.72, 0.82, 0.90, 0.985, 1)]
        run = [0]; rings = []
        for a, b in zip(path, path[1:]): run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        T = run[-1]
        for k, (y, z) in enumerate(path):
            t = run[k] / T; w = 0.100 + 0.026 * min(1, t / 0.6) + (0.020 * max(0, (t - 0.72) / 0.28)); a = path[min(k + 1, len(path) - 1)]; b = path[max(k - 1, 0)]; d = V((0, a[0] - b[0], a[1] - b[1])).normalized(); nn = V((0, d.z, -d.y)) * -1; free = min(1, abs(z - bar) / 0.12); pinch = 0.55 if k in (0, len(path) - 1) else 1; sec = []; M = 9
            for side in (-1, 1):
                for j in range(M):
                    q = -1 + 2 * j / (M - 1); q = q if side < 0 else -q; e = math.sqrt(1 - 0.92 * abs(q) ** 7); wob = free * (bump((q * w * 0.7, z, leg), 0.13, 0.0075, 4 if y < 0 else 9) + bump((q * w, z * 1.5, leg + 3), 0.05, 0.0022, 2)); belly = 1 + free * 0.9 * (1 - q * q)
                    sec.append(V((q * w + 0.003 * leg + free * 0.004 * math.sin(z * 9 + leg), y, z)) + nn * (side * layer * 0.80 * e * pinch * belly + wob * 1.0))
            rings.append(sec)
        o = outward(loft(rings, cloth, "leg", angle=70, shift=(0.03 * leg, 0.11 * leg))); parts.append(o)
        if leg:
            for sgn in (-1, 1):                            # waistband on the outer leg, with loops and a button
                sec = rings[-1]; up = rings[-5]; 
            Z = [rings[-1], rings[-2], rings[-3]]; band = []
            for row in (rings[-1], rings[-2], rings[-3]): c = sum(row, V()) / len(row); band.append([c + (p - c) * 1.02 + (p - c).normalized() * 0.0012 for p in row])
            band[0] = [p - V((0, 0, 0.0010)) for p in band[0]]; parts.append(outward(loft(band, cloth, "waistband", angle=60, shift=(0.4, 0.3))))
            for x in (-0.075, 0.02, 0.10):
                cand = [min(row, key=lambda p: abs(p.x - x) - p.y * 4) for row in band]; parts.append(pipe([cand[0] + V((0, 0.0024, 0.001)), cand[1] + V((0, 0.0034, 0)), cand[2] + V((0, 0.0024, 0.004))], 0.0042, cloth, 6, up=(1, 0, 0), flat=1.0))
    parts = [parts[0]] + parts[1:]; tot = hanger(0.215, 0.062, "wood", bar=True); o = together(name, parts + tot, "shell"); print(f"  {name}: {count([o])} triangles"); return o


P1 = (0.0, 0.5, 0.5, 1.0); P2 = (0.5, 0.5, 1.0, 1.0); P3 = (0.0, 0.0, 0.5, 0.5)
WARDROBE = {
    "coat-wool-charcoal": coat_wool, "coat-rain-olive": coat_rain, "jacket-denim": jacket_denim, "jacket-puffer-navy": jacket_puffer,
    "shirt-white": lambda n: shirt(n, "fabric-percale-white", seed=2, pocket=False, sleeve=0.61),
    "shirt-oxford-blue": lambda n: shirt(n, "cloth-oxford-blue", seed=1),
    "shirt-stripe-blue": lambda n: shirt(n, "cloth-stripe-blue", seed=3, pocket=False, length=0.76, extra=0.03),
    "shirt-flannel-check": lambda n: shirt(n, "cloth-flannel-check", "plastic-black-satin", seed=4, limp=1.6e-4, layer=0.0068, length=0.72, squeeze=0.050),
    "blouse-rose": blouse, "dress-summer": dress, "trousers-folded-hanger": lambda n: trousers(n, "cloth-twill-khaki"),
    "sweater-kids-mustard": lambda n: sweater(n, "knit-wool-mustard", seed=1), "sweater-kids-teal": lambda n: sweater(n, "knit-wool-teal", seed=2, extra=0.035), "sweater-kids-navy": lambda n: sweater(n, "knit-wool-navy", seed=3, length=0.48),
    "tshirt-kids-stripes": lambda n: tshirt(n, "jersey-breton", band="jersey-white", seed=1),
    "tshirt-kids-rocket": lambda n: tshirt(n, "jersey-white", (disc(0, -0.215, 0.088), (-0.088, -0.303, 0.088, -0.127), P1), seed=2),
    "tshirt-kids-mountain": lambda n: tshirt(n, "jersey-green", (rounded(-0.095, -0.285, 0.095, -0.135, 0.022), (-0.095, -0.305, 0.095, -0.115), P2), seed=3),
    "tshirt-kids-whale": lambda n: tshirt(n, "jersey-red", (disc(0, -0.215, 0.085), (-0.085, -0.300, 0.085, -0.130), P3), seed=4),
    "hoodie-kids-blue": lambda n: hoodie(n, "fleece-blue", seed=1), "hoodie-kids-gray": lambda n: hoodie(n, "fleece-heather", cord="fabric-speaker-black", seed=2),
}


WARDROBE.update({
    "coat-cotton-tan": lambda n: coat_wool(n, "cloth-twill-khaki", "plastic-brown-dark", length=0.90, limp=6e-5, seed=8, extra=0.02, hem=0.298),
    "trousers-charcoal-hanger": lambda n: trousers(n, "cloth-wool-charcoal"),
    "blouse-blue": lambda n: blouse(n, "fabric-cotton-ice", seed=9, length=0.60, sleeve=0.46),
})


def wear(id):
    """One piece of clothing on its hanger, as a single object."""
    return WARDROBE[id](id)


def row(name, pieces, turn=0, seed=1):
    """Clothes side by side on one rod. pieces: (id, free space in front of it, turned by degrees). The rod runs along y through the origin at its top.
    Each piece slides up to the one before it until the cloth almost touches, plus the free space."""
    out, last, at, C = [], None, 0.0, 0.012; places = []
    for id, gap, yaw in pieces:
        o = wear(id); o.data.transform(Matrix.Rotation(math.radians(yaw), 4, "Z")); me = o.data; me.calc_loop_triangles(); P = np.array([v.co for v in me.vertices]); T = np.array([t.vertices for t in me.loop_triangles]); pts = [P]
        for w in ((1 / 3, 1 / 3, 1 / 3), (0.5, 0.5, 0), (0, 0.5, 0.5), (0.5, 0, 0.5), (0.7, 0.15, 0.15), (0.15, 0.7, 0.15), (0.15, 0.15, 0.7)): pts.append(sum(P[T[:, k]] * w[k] for k in range(3)))
        P = np.vstack(pts); I = np.floor(P[:, 0] / C).astype(int) + 40; K = np.floor(-P[:, 2] / C).astype(int) + 4; lo, hi = np.full((82, 130), 9.0), np.full((82, 130), -9.0); np.minimum.at(lo, (I, K), P[:, 1]); np.maximum.at(hi, (I, K), P[:, 1])
        if last is not None:
            wide = np.max([np.roll(np.roll(last, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0); need = np.max(np.where((lo < 5) & (wide > -5), wide - lo, -9)); at += max(0.022, need + 0.003) + gap
        places.append(at); last = hi; o.data.transform(Matrix.Translation((0, at, 0))); out.append(o)
    for o in out: o.data.transform(Matrix.Translation((0, -at / 2, 0)) if not turn else Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0, -at / 2, 0)))
    j = together(name, out, "shell"); P = np.array([v.co for v in j.data.vertices]); print(f"  {name}: {count([j])} triangles, along the rod from {P[:, 1].min():.3f} to {P[:, 1].max():.3f}, hangers at {[round(p - at / 2, 3) for p in places]}"); return j


ROWS = {
    "clothes-row-foyer-left": [("coat-cotton-tan", 0, 3), ("coat-wool-charcoal", 0.012, -4), ("coat-rain-olive", 0.035, 5)],
    "clothes-row-foyer-right": [("jacket-puffer-navy", 0, -3), ("jacket-denim", 0.020, 5), ("shirt-flannel-check", 0.045, -6)],
    "clothes-row-primary-front": [("shirt-stripe-blue", 0, 4), ("shirt-white", 0.006, -3), ("shirt-oxford-blue", 0.026, 5), ("trousers-folded-hanger", 0.045, -3), ("trousers-charcoal-hanger", 0.014, 4)],
    "clothes-row-primary-back": [("blouse-blue", 0, 4), ("blouse-rose", 0.012, -5), ("dress-summer", 0.040, 3), ("trousers-charcoal-hanger", 0.030, -4)],
    "clothes-row-bedroom-a": [("tshirt-kids-rocket", 0, -5), ("tshirt-kids-stripes", 0.008, 4), ("sweater-kids-teal", 0.022, -3), ("hoodie-kids-gray", 0.012, 5), ("tshirt-kids-mountain", 0.060, -8)],
    "clothes-row-bedroom-b": [("hoodie-kids-blue", 0, 4), ("tshirt-kids-whale", 0.014, -6), ("sweater-kids-mustard", 0.010, 3), ("sweater-kids-navy", 0.040, -4)],
}


def hang(id): return row(id, ROWS[id])
