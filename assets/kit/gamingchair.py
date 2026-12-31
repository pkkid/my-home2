"""The racing style chair of both kids' rooms. Same chair, once with blue and once with red trim. Front at -Y, floor at z=0.
The back is a padded shell drawn as a flat pattern (x across, s up along the back) with two slots, then leaned back and curved."""
import pathlib, sys
from kidkit import *
import kidsoft as soft
from mathutils.geometry import delaunay_2d_cdt

V = "vinyl-black"
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))


def panel(ring, holes, step, near=(0.003, 0.009, 0.017)):
    """Even triangles inside an outline with holes, with extra rows of points close to every edge. Returns points, triangles, distance to the edge, and the runs of edge points."""
    pts, dist, runs = [], [], []
    for r in [ring] + holes: runs.append(list(range(len(pts), len(pts) + len(r)))); pts += [Vector(p) for p in r]; dist += [0.0] * len(r)
    loops = [ring] + holes; edge = lambda p: min(soft.edge_distance(p, r) for r in loops); ok = lambda p: soft._inside(p.x, p.y, ring) and not any(soft._inside(p.x, p.y, h) for h in holes)
    for k, r in enumerate(loops):
        n = len(r); sign = -1 if k else 1
        for q in near:
            for i in range(n):
                t = (r[(i + 1) % n] - r[i - 1]).normalized(); p = r[i] + Vector((-t.y, t.x)) * q * sign
                if ok(p) and edge(p) > q * 0.93: pts.append(p); dist.append(q)
    xs, ys, h, top = [p.x for p in ring], [p.y for p in ring], step * math.sqrt(3) / 2, near[-1] + step * 0.6
    for j in range(int((max(ys) - min(ys)) / h) + 2):
        for i in range(int((max(xs) - min(xs)) / step) + 2):
            p = Vector((min(xs) + (i + 0.5 * (j % 2)) * step, min(ys) + j * h))
            if ok(p):
                d = edge(p)
                if d > top: pts.append(p); dist.append(d)
    co, _, faces, *_ = delaunay_2d_cdt(pts, [], runs[:1] + [r[::-1] for r in runs[1:]], 1, 1e-7); assert len(co) == len(pts)
    tris = [tuple(f) for f in faces if ok((pts[f[0]] + pts[f[1]] + pts[f[2]]) / 3)]; return pts, tris, dist, runs


def padded(name, ring, holes, point, mat, step=0.014, tris=5000, uv=lambda p, s: (p.x, p.y)):
    """An upholstered shell. point(x, y, d, side): side 1 is the front, -1 the back, d the distance to the nearest edge."""
    pts, tri, dist, runs = panel(ring, holes, step); m = len(pts); rim = sum(len(r) for r in runs); back = {i: (i if i < rim else m + i - rim) for i in range(m)}; tri = [t if (pts[t[1]] - pts[t[0]]).cross(pts[t[2]] - pts[t[0]]) > 0 else t[::-1] for t in tri]
    verts = [point(p.x, p.y, d, 1) for p, d in zip(pts, dist)] + [point(p.x, p.y, d, -1) for p, d in zip(pts[rim:], dist[rim:])]; faces = tri + [tuple(back[i] for i in t[::-1]) for t in tri]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); lay = me.uv_layers.new(name="UVMap"); su, sv = material_spec(mat)["size_m"]
    for k, f in enumerate(me.polygons):
        t = tri[k] if k < len(tri) else tri[k - len(tri)][::-1]; s = 1 if k < len(tri) else -1
        for li, i in zip(f.loop_indices, t): a, b = uv(pts[i], s); lay.data[li].uv = (s * a / su, b / sv)
    o = add(name, me, mat); soft.shade(o); soft.reduce(o, tris); return o, [[Vector(verts[i]) for i in r] for r in runs]


def back(height, trim):
    """The back: a tall shell with shoulders, a narrow waist, and two slots under the head."""
    half = [(0.000, 0.215), (0.06, 0.238), (0.20, 0.240), (0.36, 0.250), (0.45, 0.272), (0.505, 0.284), (0.545, 0.276), (0.60, 0.232), (0.67, 0.196), (0.74, 0.178), (0.80, 0.162), (0.83, 0.140), (0.848, 0.100)]; k = height / 0.856
    side = [(w, s * k) for s, w in half]; side = smooth_line(side, 60); right = [Vector((w, s)) for w, s in side]; top = [Vector((0.100 * math.cos(a), 0.848 * k + 0.010 * math.sin(a))) for a in np.linspace(0, math.pi, 12)[1:-1]]; low = [Vector((x, -0.008 * math.cos(x / 0.215 * math.pi / 2))) for x in np.linspace(-0.215, 0.215, 18)[1:-1]]
    ring = right + top + [Vector((-p.x, p.y)) for p in right[::-1]] + low
    slot = lambda s: [Vector((s * x, y * k)) for x, y in soft.outline([(0.040, 0.495, 0.014), (0.128, 0.470, 0.016), (0.112, 0.600, 0.014), (0.045, 0.585, 0.014)], 0.012)]
    holes = [slot(1), slot(-1)[::-1]]; lean = math.radians(11); wide = lambda s: float(np.interp(s, [y for x, y in side], [x for x, y in side]))
    def mid(x, s): u = abs(x); return Vector((x, 0.168 + math.sin(lean) * s + 0.030 * (s / height - 0.42) ** 2 * 0 - 0.022 * math.exp(-((s - 0.17) / 0.13) ** 2) * 0 - 1.05 * max(0, u - 0.10) ** 2, 0.462 + math.cos(lean) * s))
    def point(x, s, d, f):
        w = wide(s); u = abs(x) / w; r = 0.026; e = math.sqrt(max(0, 1 - (1 - min(d / r, 1)) ** 2)); p = mid(x, s); n = Vector((0, -math.cos(lean), math.sin(lean)))
        wing = 0.034 * ss(0.62, 0.86, u) * ss(-0.02, 0.10, s) * (1 - 0.65 * ss(0.62, 0.78, s)); lumbar = 0.016 * math.exp(-((s - 0.18) / 0.10) ** 2) * (1 - ss(0.5, 0.7, u)); seam = 0.0055 * math.exp(-((u - 0.62) / 0.024) ** 2) * ss(0.01, 0.05, d)
        if f > 0:
            quilt = 0.0045 * sum(math.exp(-((s - q) / 0.006) ** 2) for q in (0.09, 0.17, 0.25, 0.33, 0.41)) * (1 - ss(0.58, 0.62, u)); head = 0.012 * math.exp(-((s - 0.735) / 0.07) ** 2) * (1 - ss(0.6, 0.95, u)); return p + n * (e * (0.030 + wing + lumbar + head) - (seam + quilt) * e + 0.0018 * noise.noise(Vector((x * 14, s * 14, 2))) * e)
        plate = 0.0035 * math.exp(-((s - 0.115) / 0.004) ** 2) * (1 - ss(0.80, 0.9, u)); return p - n * (e * 0.032 - plate * e - 0.0030 * math.exp(-((u - 0.88) / 0.02) ** 2) * e + 0.0016 * noise.noise(Vector((x * 9, s * 9, 7))) * e)
    o, runs = padded("back", ring, holes, point, V, tris=5000); parts = [o]; P = runs[0]; c = sum(P, Vector()) / len(P); n = Vector((0, -math.cos(lean), math.sin(lean)))
    lo, hi = int(0.17 * 60), None; path = [p for p, q in zip(P, ring) if q.y > 0.30 * k]; path = P[next(i for i, q in enumerate(ring) if q.y > 0.05):len(right) + len(top) + sum(1 for q in right if q.y > 0.05)]
    out = []
    for i, p in enumerate(path): t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); out.append(t.cross(n))
    out = [q if q.dot(p - c) > 0 else -q for p, q in zip(path, out)]; parts.append(soft.welt("piping", [tuple(p) for p in path], [tuple(q) for q in out], trim, radius=0.0042, closed=False, tolerance=0.0008))
    for r in runs[1:]:                                      # a molded rim in each slot
        m = sum(r, Vector()) / len(r); parts.append(rod("rim", [m + (p - m) * 0.965 for p in r[::2]], 0.0065, "plastic-black-satin", 6, closed=True)); parts[-1].data.transform(Matrix.Translation(n * 0.002))
    for s in (-1, 1):                                        # the colored corners at the bottom of the back
        rows = []
        for t in np.linspace(-0.004, 0.085, 7):
            row = []
            for j in range(8):
                w = wide(max(0.0, t)); inner = 0.155 + 0.030 * max(0, t) / 0.085 * 1.0; x = inner + (w - 0.004 - inner) * j / 7; d = max(0.0008, min(w - x, t + 0.008)); q = point(x * s, max(0.0, t), max(d, 0.004), -1); row.append(tuple(q - n * 0.0022))
            rows.append(row)
        parts.append(sheet("corner", rows if s > 0 else [r[::-1] for r in rows], trim, thick=0.0018))
    return parts


def seat(trim):
    """The bucket seat: a flat middle between two raised sides, rounded at the front."""
    T = 0.470
    def shape(p, n):
        u = abs(p.x) / 0.262; y = p.y; f = ss(-0.10, -0.27, y); side = ss(0.62, 0.86, u); d = Vector((0, 0, 0))
        if p.z > 0.41:
            d.z += 0.045 * side * (1 - 0.55 * f) * (1 - ss(0.96, 1.0, u) * 0.2) - 0.006 * math.exp(-((u - 0.62) / 0.03) ** 2) - 0.012 * (1 - side) * math.exp(-((y - 0.05) / 0.16) ** 2) - 0.012 * f - 0.004 * sum(math.exp(-((y - q) / 0.007) ** 2) for q in (-0.17, -0.09, -0.01, 0.07, 0.15)) * (1 - ss(0.56, 0.62, u))
        d.x -= math.copysign(0.030 * f + 0.028 * ss(0.05, 0.24, y), p.x) * u; d.y += 0.020 * (u ** 2) * f; return d + n * 0.0016 * noise.noise(p * 11)
    ax = lambda a, b, k: list(np.linspace(a, b, k)); xs = [-0.262, -0.256, -0.246, -0.232] + ax(-0.214, -0.172, 4) + [-0.166, -0.162, -0.158, -0.150] + ax(-0.12, 0.12, 6) + [0.150, 0.158, 0.162, 0.166] + ax(0.172, 0.214, 4) + [0.232, 0.246, 0.256, 0.262]
    ys = [-0.270, -0.262, -0.250, -0.235, -0.21]; ys += sorted({round(q + e, 4) for q in (-0.17, -0.09, -0.01, 0.07, 0.15) for e in (-0.034, -0.009, 0, 0.009, 0.034)}) + [0.205, 0.22, 0.232, 0.240]; zs = [0.365, 0.372, 0.385, 0.405, 0.425, 0.440, 0.452, 0.462, 0.470]; o = cushion_box("seat", xs, ys, zs, 0.034, V, shape); o.data.materials.append(material(trim))
    for f in o.data.polygons:                               # the raised sides are colored, with a black band along their crest
        c = f.center; w = 0.262 - 0.030 * ss(-0.10, -0.27, c.y) - 0.028 * ss(0.05, 0.24, c.y); u = abs(c.x) / w
        if c.z > 0.385 and (0.655 < u < 0.80 or u > 0.93) and -0.225 < c.y < 0.22: f.material_index = 1
    return o, T


def frame(trim_plastic):
    k, sat, parts = "plastic-black-matte", "plastic-black-satin", []
    parts += [box("plate", (-0.13, -0.10, 0.335), (0.13, 0.14, 0.347), "metal-black-powder", 0.002), box("tray", (-0.075, -0.07, 0.285), (0.075, 0.09, 0.336), "metal-black-powder", 0.008), turned("knob", [(0.0, -0.028), (0.020, -0.028), (0.024, -0.022), (0.024, 0.0), (0.019, 0.008), (0.0, 0.008)], sat, 20)]; parts[-1].data.transform(Matrix.Translation((0, -0.10, 0.305)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    parts += [rod("lever", bend([(0.07, 0.01, 0.318), (0.17, 0.0, 0.322), (0.245, -0.012, 0.330)], 4), 0.0048, "metal-black-powder", 8), bar("paddle", [(0.215, -0.007, 0.327), (0.285, -0.018, 0.333)], 0.020, 0.010, sat, across=(0, 1, 0), r=0.004)]
    parts += [turned("piston", [(0.014, 0.20), (0.014, 0.292)], "metal-chrome-polished", 20), turned("sleeve", [(0.0, 0.070), (0.030, 0.070), (0.030, 0.150), (0.0285, 0.153), (0.0265, 0.153), (0.0265, 0.205), (0.025, 0.208), (0.023, 0.208), (0.023, 0.246), (0.0, 0.248)], sat, 24)]
    parts.append(turned("hub", [(0.0, 0.062), (0.040, 0.062), (0.047, 0.068), (0.050, 0.085), (0.048, 0.118), (0.042, 0.128), (0.032, 0.131), (0.0, 0.131)], k, 30))
    for i in range(5):
        a = math.radians(90 + 72 * i); c, s = math.cos(a), math.sin(a); at = lambda r, z: (c * r, s * r, z); cross = (-s, c, 0)
        parts.append(bar("arm", [at(0.030, 0.099), at(0.10, 0.096), at(0.18, 0.090), at(0.25, 0.083), at(0.287, 0.078)], [0.056, 0.052, 0.046, 0.041, 0.038], [0.058, 0.050, 0.040, 0.032, 0.028], k, across=cross, r=0.010, corner=3, ease=0.006))
        top = lambda r: float(np.interp(r, (0.03, 0.10, 0.18, 0.25, 0.287), (0.128, 0.121, 0.110, 0.099, 0.092))); parts.append(bar("pad", [at(r, top(r) - 0.0005) for r in (0.185, 0.215, 0.245, 0.272)], [0.036, 0.0345, 0.033, 0.031], 0.0055, trim_plastic, across=cross, r=0.0024, corner=2, ease=0.002))
        t = a + 0.9 + 1.7 * i; u, v = math.cos(t), math.sin(t); ax = Vector((u, v, 0)); fw = Vector((-v, u, 0)); m = Vector(at(0.276, 0)) + fw * 0.014                      # each caster turned its own way
        for e in (-1, 1):
            w = turned("wheel", [(0.012, 0.0045), (0.0255, 0.0055), (0.0275, 0.0085), (0.0275, 0.0155), (0.0262, 0.0190), (0.022, 0.0208), (0.0, 0.0212)], "plastic-black-gloss", 18); place(w, m + Vector((0, 0, 0.0275)), ax * e); parts.append(w)
        hood = [(fw * math.cos(b) + Vector((0, 0, 1)) * math.sin(b)) * 0.0310 for b in np.linspace(math.radians(-8), math.radians(205), 10)]; parts.append(bar("hood", [m + Vector((0, 0, 0.0275)) + h for h in hood], 0.040, 0.0035, sat, across=tuple(ax), r=0.0012, corner=1, ease=0)); parts.append(rod("stem", [Vector(at(0.276, 0.052)), Vector(at(0.276, 0.080))], 0.0085, sat, 10))
    for s in (-1, 1):                                        # armrests: a bent steel upright, a sleeve, and a soft pad
        parts.append(bar("under", round_corners([(s * 0.10, 0.045, 0.352), (s * 0.268, 0.045, 0.352), (s * 0.290, 0.045, 0.45), (s * 0.290, 0.045, 0.565)], 0.035, 5), 0.055, 0.010, "metal-black-powder", across=(0, 1, 0), r=0.003)); parts.append(prism("sleeve", [(0.0, 0.0115, 0.034), (0.004, 0.0135, 0.036), (0.130, 0.0150, 0.041), (0.134, 0.0130, 0.039)], k, 0.010)); parts[-1].data.transform(Matrix.Translation((s * 0.290, 0.045, 0.515)))
        parts.append(prism("button", [(0, 0.006, 0.010), (0.004, 0.005, 0.009)], sat, 0.004)); parts[-1].data.transform(Matrix.Translation((s * 0.3045, 0.045, 0.60)) @ Matrix.Rotation(math.radians(90 * s), 4, "Y"))
        parts.append(prism("pad", [(0.645, 0.030, 0.105), (0.650, 0.037, 0.118), (0.662, 0.040, 0.124), (0.672, 0.0385, 0.122), (0.679, 0.033, 0.114), (0.681, 0.024, 0.100)], k, 0.030, 6, center=(s * 0.283, 0.0)))
        # the hinge of the back, with its cover
        parts.append(bar("hinge", [(s * 0.245, 0.10, 0.375), (s * 0.247, 0.172, 0.405), (s * 0.247, 0.197, 0.462), (s * 0.247, 0.206, 0.505)], [0.050, 0.058, 0.056, 0.030], 0.008, "metal-black-powder", across=[(0, -0.4, 0.9), (0, -0.7, 0.7), (0, -0.98, 0.2), (0, -0.98, 0.2)], r=0.003)); parts.append(turned("cover", [(0.0, 0.0), (0.044, 0.0), (0.047, 0.004), (0.046, 0.013), (0.040, 0.018), (0.0, 0.020)], sat, 28)); place(parts[-1], (s * 0.249, 0.185, 0.445), (s, 0, 0))
    parts.append(rod("recline", bend([(0.268, 0.185, 0.445), (0.279, 0.150, 0.452), (0.281, 0.095, 0.470)], 4), [0.007] * 8 + [0.006], sat, 8)); return parts


def chair(height, trim, trim_plastic):
    s, _ = seat(trim); parts = [s] + back((height - 0.470) / math.cos(math.radians(11)) - 0.004, trim); body = join("upholstery", parts); rest = join("frame", frame(trim_plastic)); [o.data.transform(Matrix.Translation((0, -0.0375, 0))) for o in (body, rest)]; return body, rest
