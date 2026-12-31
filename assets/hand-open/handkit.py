"""Builds the visitor's hand in Blender: poses it, sculpts it, gives it nails and a sleeve, presses it against the thing it holds, and brings it down to few triangles.
All four hands are the same hand. build(name) makes one of them, rest() the unposed one that the skin texture is painted on."""
import json, math
import bmesh, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bl.common import *
from handpose import *

# Nails in millimeters, in the frame of the last bone: middle, cuticle, free edge, half width, and the height of the plate at two places
NAIL = {1: (0.0, 15.8, 29.2, 5.9, (17.0, 2.5), (28.0, 3.5)), 2: (0.1, 12.9, 25.6, 4.9, (13.9, 3.0), (25.0, 3.3)), 3: (0.8, 12.2, 24.5, 4.9, (12.8, 3.1), (23.2, 4.4)), 4: (0.2, 13.8, 26.0, 4.6, (15.3, 3.1), (24.5, 4.3)), 5: (-0.1, 11.3, 19.7, 3.6, (12.5, 2.05), (18.6, 2.3))}
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def subdivide(points, faces, levels, uv=None, weights=None):
    """Catmull-Clark by Blender. Returns points, faces, uv per corner, weights."""
    me = bpy.data.meshes.new("sub"); me.from_pydata(points.tolist(), [], faces.tolist()); o = bpy.data.objects.new("sub", me); bpy.context.scene.collection.objects.link(o)
    if uv is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    if weights is not None:
        for k in range(weights.shape[1]): a = me.attributes.new(f"w{k}", "FLOAT", "POINT"); a.data.foreach_set("value", weights[:, k].astype(np.float32))
    m = o.modifiers.new("s", "SUBSURF"); m.levels = levels; m.uv_smooth = "PRESERVE_BOUNDARIES"; m.use_limit_surface = False; apply(o); me = o.data
    p = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", p); f = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", f); out = [p.reshape(-1, 3).astype(float), f.reshape(-1, 4)]
    if uv is not None: u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); out.append(u.reshape(-1, 4, 2))
    if weights is not None:
        w = np.empty((len(me.vertices), weights.shape[1]), np.float32)
        for k in range(weights.shape[1]): c = np.empty(len(me.vertices), np.float32); me.attributes[f"w{k}"].data.foreach_get("value", c); w[:, k] = c
        out.append(w / w.sum(1, keepdims=True))
    bpy.data.objects.remove(o); return out


def spread(values, faces, times, keep=None):
    """Averages values with their neighbors, over and over."""
    n = len(values); a = np.concatenate([faces.ravel(), np.roll(faces, -1, 1).ravel()]); b = np.concatenate([np.roll(faces, -1, 1).ravel(), faces.ravel()]); count = np.bincount(a, minlength=n)[:, None]; v = np.asarray(values, float).reshape(n, -1); first = v
    for _ in range(times):
        m = np.stack([np.bincount(a, v[b, k], minlength=n) for k in range(v.shape[1])], 1) / count; v = m if keep is None else m * (1 - keep) + first * keep
    return v.reshape(np.shape(values))


def normals(p, f):
    n = np.zeros_like(p); c = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]])
    for k in range(4): n += np.stack([np.bincount(f[:, k], c[:, j], minlength=len(p)) for j in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def plate(i, x, s):
    """Height of a nail over the frame of its bone, in mm. Outside its sides it goes on falling."""
    xc, s0, s1, hw, (sa, za), (sb, zb) = NAIL[i]; t = (s - sa) / (sb - sa); R = hw * 1.28; u = np.abs(x - xc); inside = np.minimum(u, hw * 1.05); arch = R - np.sqrt(R * R - inside * inside); arch = arch + (u - inside) * 1.0
    return za + (zb - za) * t + 1.0 * (0.25 - (t - 0.5) ** 2) - arch * 0.95 + 0.45


def outline(i, x, s):
    """Signed distance in mm to where the skin meets the nail: negative on the nail."""
    xc, s0, s1, hw, *_ = NAIL[i]; u = np.abs(x - xc) / hw; cut = s0 + 3.6 * np.clip(u, 0, 1.3) ** 3.0; a, b = np.abs(x - xc) - hw, (cut - s) * 0.85
    return np.logaddexp(a * 3, b * 3) / 3


def local(i, p):
    d, n, c = FRAME[i]; q = (p - JOINT[B[f"f{i}c"]][0]) * 1000; return q @ c, q @ d, q @ n


def line(points, p, fade=0.0):
    """Distance in mm from points to a polyline given in mm on x and y, and how far along it they are, 0 to 1."""
    P = np.array(points, float); q = p[:, :2] * 1000; best, at = np.full(len(p), 1e9), np.zeros(len(p)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for k in range(len(P) - 1):
        e = P[k + 1] - P[k]; t = np.clip((q - P[k]) @ e / (e @ e), 0, 1); d = np.linalg.norm(q - P[k] - t[:, None] * e, axis=1); m = d < best; best[m] = d[m]; at[m] = (L[k] + t[m] * (L[k + 1] - L[k])) / L[-1]
    return best, at


def curve(points, n=8):
    P = np.array(points, float); out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
        for t in np.arange(n) / n: out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


VEINS = [curve(v) for v in ([(-15, 12), (-10, 34), (-13, 52), (-12, 70), (-15, 88)], [(14, 8), (12, 30), (17, 46), (11, 62), (9, 80), (10, 95)], [(30, 14), (27, 38), (30, 56), (28, 74), (29, 90)], [(-10, 34), (1, 45), (17, 46)], [(17, 46), (24, 50), (30, 56)], [(-6, -70), (-12, -40), (-14, -14), (-15, 12)], [(16, -66), (18, -36), (15, -12), (14, 8)])]
TENDONS = {1: [(-18, 2), (-25, 18), (-34, 36), (-44, 49), (-52, 58)], 2: [(-2, 22), (-10, 50), (-20, 78), (-26.5, 100)], 3: [(3, 20), (2, 50), (0.5, 78), (-0.5, 100)], 4: [(8, 20), (12, 48), (17, 75), (19, 94)], 5: [(13, 20), (22, 46), (32, 70), (38, 84)]}


def sculpt(P, F, W):
    """What the plain body mesh lacks, as an offset for every point at rest."""
    N = normals(P, F); out = np.zeros_like(P); back = step(0.15, 0.6, N[:, 2]); f = {i: sum(W[:, B[f"f{i}{x}"]] for x in "abc") for i in range(1, 6)}; body = 1 - sum(f.values()); mm = 0.001; h = np.zeros(len(P))
    for i, pts in TENDONS.items(): d, t = line(curve(pts), P); h += 0.85 * np.exp(-(d / 2.0) ** 2) * step(0, 0.3, t) * (1 - 0.6 * step(0.75, 1, t)) * (step(0.15, 0.6, N[:, 2]) * (1.25 if i == 1 else 1))
    for k, pts in enumerate(VEINS): d, t = line(pts, P); h += (0.34 if k < 3 else 0.26) * np.exp(-(d / 1.35) ** 2) * step(0, 0.12, t) * (1 - step(0.85, 1, t)) * back
    J = {i: JOINT[B[f"f{i}a"]][0] * 1000 for i in (2, 3, 4, 5)}; q = P * 1000
    for i in J: r = np.hypot((q[:, 0] - J[i][0]) / 6.5, (q[:, 1] - J[i][1] + 1) / 8.0); h += 1.5 * np.exp(-r ** 2) * back                       # the four knuckles, and the hollows between them
    for a, b in ((2, 3), (3, 4), (4, 5)): m = (J[a] + J[b]) / 2; r = np.hypot((q[:, 0] - m[0]) / 3.2, (q[:, 1] - m[1] - 3) / 11); h -= 1.3 * np.exp(-r ** 2) * back
    r = np.hypot((q[:, 0] - 21) / 8, (q[:, 1] + 16) / 9); h += 1.3 * np.exp(-r ** 2) * back                                                       # the end of the ulna
    for i in range(1, 6):                                                                                                                         # middle joints: bony on top, slimmer bones between them
        d, n, c = FRAME[i]; top = step(0.2, 0.8, N @ n) * f[i]
        for x, amp in ((("b", 0.35), ("c", 0.22)) if i > 1 else (("b", 0.5), ("c", 0.35))): e = (P - JOINT[B[f"f{i}{x}"]][0]) * 1000; h += amp * np.exp(-((e @ d) / 4.5) ** 2 - ((e @ c) / 6.0) ** 2) * top
    out += N * (h * mm)[:, None]
    soft = spread(P, F, 40)                                                                                                                       # the mesh's own coarse groove around the nails goes first
    for i in range(1, 6):
        d, n, c = FRAME[i]; x, s, z = local(i, P); own = (W[:, B[f"f{i}c"]] > 0.85) & (z > -5.5); xc, s0, s1, hw, *_ = NAIL[i]; sd = outline(i, x, s); m = own & (sd < 6) & (N @ n > -0.35); w = np.where(m, 1 - step(1.8, 5.0, sd), 0)
        move = (soft - P) @ n * w; z0 = z + move * 1000; top = plate(i, np.clip(x, xc - hw - 2.5, xc + hw + 2.5), s)
        side = step(s1 - 3.5, s1 - 0.5, s); lip = 0.42 * (1 - side) * np.exp(-((sd - 0.95) / 0.85) ** 2)                                      # the fold of skin that runs around the nail, and fades toward the free edge
        past = np.clip(s - s1 + 1.8 + 1.2 * np.clip(np.abs(x - xc) / hw, 0, 1) ** 2.4, 0, 3); want = np.where(sd < 0, top - 0.42, top - 0.42 * (1 - step(0.0, 0.55, sd)) + lip) - 0.16 * past ** 2; b = np.where(m, 1 - step(1.0, 3.4, sd), 0) * (1 - step(s1 - 2.0, s1 + 1.2, s))
        z1 = z0 + (want - z0) * b; z1 = np.where((sd < 0.2) & m, np.minimum(z1, top - 0.12), z1); out += n * ((z1 - z) * mm)[:, None]
        loose = np.where(own, step(s1 - 5.0, s1 - 3.0, s) * (1 - step(3, 6, sd)), 0)[:, None]      # around the free edge the skin comes to rest without creases, but stays below the nail
        for _ in range(3):
            q = spread(P + out, F, 6, keep=1 - loose); x2, s2, z2 = local(i, q); top = plate(i, x2, s2) - 0.16; q -= n * (np.where((loose[:, 0] > 0) & (np.abs(x2 - xc) < hw + 0.5) & (s2 < s1 + 0.6), np.maximum(0, z2 - top), 0) * mm)[:, None]; out = q - P
    return out


def nail(i, across=8, along=7):
    """One nail: a thin arched plate with a rounded free edge that sticks out a little, points at rest. Returns points, faces, uv."""
    d, n, c = FRAME[i]; o = JOINT[B[f"f{i}c"]][0]; xc, s0, s1, hw, *_ = NAIL[i]; p, uv, f = [], [], []; rows = []
    def put(x, s, z, u, v): p.append(o + (c * x + d * s + n * z) * 0.001); uv.append((u, v)); return len(p) - 1
    for r in range(along + 3):
        row = []
        for j in range(-1, across + 2):                                                     # the first and last column fold down into the skin, so nobody looks in under the nail
            k = min(max(j, 0), across); a = math.sin((k / across - 0.5) * math.pi * 0.92) / math.sin(0.46 * math.pi); x = xc + a * (hw + 0.35); near, far = s0 - 1.0 + 3.6 * abs(a) ** 3, s1 + 0.4 - 3.4 * abs(a) ** 2.4; t = min(r / along, 1); s = near + (far - near) * t; z = float(plate(i, np.array(x), np.array(s)))
            if r == along + 1: s -= 0.02; z -= 0.40                                         # rounded edge, then the underside back to the skin
            if r == along + 2: s -= 2.8; z = float(plate(i, np.array(x), np.array(s))) - 0.62
            if r == along: z -= 0.05
            if j != k: x -= math.copysign(0.45, a); z -= 0.2 if r > along else 1.5 * math.sin(math.pi * min(1, 0.12 + r / along * 0.8)) ** 0.5
            row.append(put(x, s, z, k / across, (s - s0 + 1) / (s1 - s0 + 1.6) if r <= along else 0.99))
        rows.append(row)
    for a, b in zip(rows, rows[1:]): f += [(a[k], a[k + 1], b[k + 1], b[k]) for k in range(across + 2)]
    p = np.array(p); q = np.array(f); nn = np.cross(p[q[0, 2]] - p[q[0, 0]], p[q[0, 3]] - p[q[0, 1]])
    if nn @ n < 0: q = q[:, ::-1]
    return p, q, np.array(uv)


def mush(rest, posed, faces, rounds):
    """Spreads the bending over a wider stretch of skin and gives the lost volume back: smooths the pose, then puts the shape on again in each point's own directions."""
    a, b = spread(rest, faces, rounds), spread(posed, faces, rounds); edge = np.zeros(len(rest), int); edge[faces.ravel()] = np.roll(faces, -1, 1).ravel()
    def frames(p): n = normals(p, faces); t = p[edge] - p; t -= n * (t * n).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True); return np.stack([t, np.cross(n, t), n], 1)
    A, C = frames(a), frames(b); return b + np.einsum("nij,ni->nj", C, np.einsum("nij,nj->ni", A, rest - a))


def press(p, faces, thing, gap):
    """Pushes the skin out of the thing, the shortest way, or for something as thin as a dart back into the finger it belongs to. Where it touches, the pad goes flat, and the skin around it gives way a little."""
    thin = thing is THINGS["dart"]; n = -spread(normals(p, faces), faces, 60); n /= np.linalg.norm(n, axis=1, keepdims=True)
    def out(q):
        q = q.copy()
        for _ in range(40):
            d = thing(q); hit = d < gap
            if not hit.any(): break
            if thin: q[hit] += n[hit] * np.clip(gap - d[hit], 0.00001, 0.0006)[:, None]; continue
            g = np.stack([thing(q[hit] + np.eye(3)[k] * 1e-5) - thing(q[hit] - np.eye(3)[k] * 1e-5) for k in range(3)], 1); q[hit] += g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9) * (gap + 1e-6 - d[hit])[:, None]
        return q
    q = out(p); move = q - p; print(f"  pressed flat by up to {np.linalg.norm(move, axis=1).max() * 1000:.2f} mm")
    return out(p + spread(move, faces, 14, keep=(np.linalg.norm(move, axis=1) > 1e-6).astype(float)[:, None]))


def high(pose, thing=None, levels=3):
    """The full hand with every fold. Returns points, faces, uv, and the soft normals that the skin's normal map is drawn against."""
    p1, f1, u1, w1 = subdivide(BASE["points"].astype(float), BASE["faces"], 1, BASE["uv"], BASE["weights"]); rest3, f, uv, w = subdivide(p1, f1, levels - 1, u1, w1); off = sculpt(rest3, f, w)
    if pose is None: p = rest3 + off
    else:
        M = bones(pose); q1 = mush(p1, skin(M, p1, w1), f1, 10); q3 = subdivide(q1, f1, levels - 1)[0]; p = q3 + skin(M, rest3, w, off)[1]
        if thing: p = press(p, f, thing, 0.00012)
    return p, f, uv, w, spread(normals(p, f), f, 14), rest3


def rest(path):
    """Writes the unposed hand for materials/skin-hand/make.py."""
    p, f, uv, w, soft, _ = high(None); n = normals(p, f); np.savez(path, p=p.astype(np.float32), f=f, uv=uv, w=w, n=n.astype(np.float32), soft=(soft / np.linalg.norm(soft, axis=1, keepdims=True)).astype(np.float32), size=BASE["size_m"])


SLEEVE, RIBS = "knit-sleeve-gray", 20                     # the knit repeats after this many ribs


def sleeve(M, r, start=0.064, end=0.260, long=0.560):
    """A knit sleeve, pushed up a little: ribbed cuff with a real edge, then loose folds. It follows the forearm, which is one bone. r is the arm at rest; start and end count from the wrist."""
    axis = unit(JOINT[B["forearm"]][0]); side = unit(np.cross(axis, (0, 0, 1))); up = np.cross(side, axis); q = np.stack([r @ side, r @ axis, r @ up], 1); q = q[(q[:, 1] > 0.035) & (q[:, 1] < 0.112)]; mid = (q[:, [0, 2]].min(0) + q[:, [0, 2]].max(0)) / 2
    waves = lambda t: np.stack([np.ones_like(t)] + [g(k * t) for k in (1, 2, 3, 4) for g in (np.cos, np.sin)], 1); x, z = q[:, 0] - mid[0], q[:, 2] - mid[1]; w = waves(np.arctan2(z, x)); fit = np.linalg.lstsq(np.concatenate([w, w * (q[:, 1:2] - 0.07)], 1), np.hypot(x, z), rcond=None)[0]; n = w.shape[1]
    A = 32; an = np.arange(A) * math.tau / A; wa = waves(an); arm = lambda y: wa @ fit[:n] + (wa @ fit[n:]) * (min(y, 0.115) - 0.07) + 0.06 * max(0, y - 0.115)
    # along the arm in mm from the edge, and how far off the skin: the edge is rolled in, the cuff hugs, the rest hangs loose
    rows = [(6, 0.7), (1.6, 0.9), (0.3, 1.5), (0, 2.3), (0.5, 3.0), (2.2, 3.4), (12, 3.5), (28, 3.6), (38, 3.9), (42, 4.6), (45.5, 6.0)]; d = 45.5
    while start * 1000 + d < end * 1000: d += 8.3; rows.append((d, 7.2))
    while start * 1000 + d < long * 1000: d += 21; rows.append((d, 7.2))      # only seen when the hand reaches far out, over a fire or a glass
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); rings = []; size = material_spec(SLEEVE)["size_m"]; run = 0; vs = []
    for k, (d, off) in enumerate(rows):
        if k: run += math.hypot(d - rows[k - 1][0], off - rows[k - 1][1]) * 0.001
        vs.append(run); deep = float(step(42, 62, d)); y = start + d * 0.001
        phase = d + 5 * np.sin(an + 0.8) + 3.2 * np.sin(2 * an + d * 0.05); ripple = 2.3 * np.sin(phase * math.tau / 27) * (0.62 + 0.38 * np.sin(an * 2 + 1.7 + d * 0.03)) + 1.2 * np.sin(phase * math.tau / 61 + 2 * an) + 0.5 * np.sin(3 * an + d * 0.11)
        R = arm(y) + (off + deep * ripple + (1 - deep) * 0.25 * np.sin(2 * an + 1)) * 0.001; along = y + (1 - deep) * (0.0016 * np.sin(an + 2) + 0.0008 * np.sin(3 * an))
        rings.append([bm.verts.new(axis * a_ + side * (mid[0] + r_ * math.cos(t)) + up * (mid[1] + r_ * math.sin(t))) for t, r_, a_ in zip(an, R, along)])
    turns = max(1, round(0.20 / size[0] * RIBS)) / RIBS
    for k in range(len(rings) - 1):
        for a in range(A):
            b = (a + 1) % A; fc = bm.faces.new((rings[k][a], rings[k][b], rings[k + 1][b], rings[k + 1][a]))
            for l, (u, v) in zip(fc.loops, ((a, k), (a + 1, k), (a + 1, k + 1), (a, k + 1))): l[uvl].uv = (u / A * turns, vs[v] / size[1])
    lid = bm.faces.new(rings[-1])
    for l in lid.loops: l[uvl].uv = (l.vert.co.x / size[0], l.vert.co.z / size[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.triangulate(bm, faces=[lid]); me = bpy.data.meshes.new("sleeve"); bm.to_mesh(me); bm.free(); me.transform(Matrix(M[B["forearm"]].tolist())); o = add("sleeve", me, SLEEVE, role="dynamic"); smooth(o, 80); return o


def low(p, f, uv, soft, budget, hide):
    """Brings the full hand down to few triangles, keeps its texture coordinates, and gives it the soft normals of the full one."""
    keep = ~hide[f].all(1); g = f[keep]; me = bpy.data.meshes.new("skin"); me.from_pydata(p.tolist(), [], g.tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[keep].astype(np.float32).ravel())
    bm = bmesh.new(); bm.from_mesh(me); L = bm.loops.layers.uv.active; bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for e in bm.edges:
        if len(e.link_loops) == 2: a, b = e.link_loops; e.seam = (a[L].uv - b.link_loop_next[L].uv).length > 1e-5 or (a.link_loop_next[L].uv - b[L].uv).length > 1e-5
    bm.to_mesh(me); bm.free(); o = add("skin", me, "skin-hand", role="dynamic"); m = o.modifiers.new("d", "DECIMATE"); m.ratio = budget / (len(g) * 2); m.use_collapse_triangulate = True; apply(o); me = o.data; print(f"  skin {len(me.polygons)} triangles")
    return o


def unfold(q, t, want, rounds=60):
    """Triangles that fold over at the corners of the nails would be holes in a browser. Their points move toward their neighbors until they face the way the skin does."""
    a, b = np.concatenate([t.ravel(), np.roll(t, -1, 1).ravel()]), np.concatenate([np.roll(t, -1, 1).ravel(), t.ravel()]); n = np.maximum(np.bincount(a, minlength=len(q)), 1)[:, None]
    for _ in range(rounds):
        g = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-20); bad = (g * want[t].mean(1)).sum(1) < 0.15
        if not bad.any(): break
        m = np.zeros(len(q), bool); m[t[bad]] = True; mean = np.stack([np.bincount(a, q[b, k], minlength=len(q)) for k in range(3)], 1) / n; q = np.where(m[:, None], q * 0.5 + mean * 0.5, q)
    print(f"  folded triangles left: {bad.sum()}"); return q


def finish(o, p, f, soft, thing):
    """Out of the thing once more, now that the triangles are larger, then the soft normals."""
    tree = BVHTree.FromPolygons(p.tolist(), f.tolist()); me = o.data; q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", q); q = q.reshape(-1, 3).astype(float)
    t = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", t); t = t.reshape(-1, 3); into = -np.array([soft[f[tree.find_nearest(Vector(v))[2]]].mean(0) for v in q]); into /= np.linalg.norm(into, axis=1, keepdims=True); q = unfold(q, t, -into); me.vertices.foreach_set("co", q.astype(np.float32).ravel()); me.update()
    if thing:
        into /= np.linalg.norm(into, axis=1, keepdims=True); grid = [(a / 4, b / 4, 1 - (a + b) / 4) for a in range(5) for b in range(5 - a)]
        for _ in range(25):
            worst = 0
            for w in grid:
                s = w[0] * q[t[:, 0]] + w[1] * q[t[:, 1]] + w[2] * q[t[:, 2]]; d = thing(s); hit = np.where(d < 0.00005)[0]
                if not len(hit): continue
                worst = min(worst, d[hit].min()); g = into[t[hit]].mean(1); push = g / np.linalg.norm(g, axis=1, keepdims=True) * np.minimum(0.00008 - d[hit], 0.0003)[:, None]
                for k in range(3):
                    order = np.argsort(np.linalg.norm(push, axis=1)); mv = np.zeros_like(q); mv[t[hit[order], k]] = push[order]; q += mv
            if worst > -2e-5: break
        print(f"  skin to thing: closest {min(thing(w[0] * q[t[:, 0]] + w[1] * q[t[:, 1]] + w[2] * q[t[:, 2]]).min() for w in grid) * 1000:.3f} mm")
        me.vertices.foreach_set("co", q.astype(np.float32).ravel()); me.update()
    out = []
    for v in q:
        at, _, k, _ = tree.find_nearest(Vector(v)); c = f[k]; w = 1 / (np.linalg.norm(p[c] - np.array(at), axis=1) + 1e-6); n = (soft[c] * w[:, None]).sum(0); out.append(n / np.linalg.norm(n))
    smooth(o, 180); me.normals_split_custom_set_from_vertices(out)


def build(name, budget=6150):
    pose = json.loads((HERE / "poses.json").read_text())[name]; thing = THINGS.get(name); M = bones(pose); p, f, uv, w, soft, r = high(pose, thing)
    hide = r[:, 1] < -0.092                                 # under the sleeve
    for i in range(1, 6): x, s, z = local(i, r); hide |= (w[:, B[f"f{i}c"]] > 0.85) & (z > -1) & (outline(i, x, s) < -2.3) & (s < NAIL[i][2] - 8)      # under the nails
    o = low(p, f, uv, soft, budget, hide); finish(o, p, f, soft, thing); parts = []
    for i in range(1, 6):
        q, g, u = nail(i); m = M[B[f"f{i}c"]]; q = q @ m[:3, :3].T + m[:3, 3]; me = bpy.data.meshes.new("nail"); me.from_pydata(q.tolist(), [], g.tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", u[g].astype(np.float32).ravel()); print(f"  nail {i} to thing: {thing(q).min() * 1000:.2f} mm") if thing else None; k = add("nail", me, "nail-hand", role="dynamic"); smooth(k, 50); parts.append(k)
    join("nails", parts); sleeve(M, r)
