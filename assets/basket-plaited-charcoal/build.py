"""A low basket without a lid, plaited from flat strips in two grays like a checkerboard, with a wrapped rim. Real strips on all four sides, over and under."""
import math
from bl.common import *
W, D, H, SW = .270, .300, .118, .0195                          # outside size and the width of a strip


def strip(name, pts, nrm, up, w, mat, t=.0011, shift=0.):
    """A flat ribbon through points; nrm the way it faces, up its width direction at every point."""
    bm = bmesh.new(); u = bm.loops.layers.uv.new("UVMap"); s = material_spec(mat)["size_m"][0]; L = []; d = 0; run = []
    for i, p in enumerate(pts):
        d += (p - pts[i - 1]).length if i else 0; run.append(d); q = w / 2 - .0004; L.append([bm.verts.new(p + up[i] * a + nrm[i] * b) for a, b in ((-q, 0), (-q * .92, t / 2), (q * .92, t / 2), (q, 0), (q * .92, -t / 2), (-q * .92, -t / 2))])
    for i in range(len(L) - 1):
        for k in range(6):
            f = bm.faces.new((L[i][k], L[i][(k + 1) % 6], L[i + 1][(k + 1) % 6], L[i + 1][k])); kk = (0, .1, .9, 1, .9, .1)
            for l, (a, b) in zip(f.loops, ((i, k), (i, (k + 1) % 6), (i + 1, (k + 1) % 6), (i + 1, k))): l[u].uv = (run[a] / s + shift, (kk[b] * w) / s + shift * .37)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="shell"); smooth(o, 28); return o


def build():
    x1, y1 = W / 2 - .0040, D / 2 - .0040; r = .012; Z = Vector((0, 0, 1)); nx, ny = round(2 * (x1 - r) / SW), round(2 * (y1 - r) / SW); rows = 5; h = (H - .016) / rows; P = []; bulge = .0013
    # the upright strips, given by where they stand: side, position along it
    posts = [(Vector((1, 0, 0)), Vector((0, -1, 0)), -y1, nx, x1), (Vector((0, 1, 0)), Vector((1, 0, 0)), x1, ny, y1), (Vector((-1, 0, 0)), Vector((0, 1, 0)), -y1, nx, x1), (Vector((0, -1, 0)), Vector((-1, 0, 0)), x1, ny, y1)]; count = 0; order = []
    for a, out, off, n, half in posts:
        dist = abs(off); w = 2 * (half - r * .4) / n
        for i in range(n):
            c = a * (-(half - r * .4) + w * (i + .5)); order.append((c, out, dist, w, count)); pts = [c + out * dist * .55 + Z * .0018, c + out * (dist - .006) + Z * .0018]; nr = [-Z, -Z]
            pts += [c + out * (dist - .0012) + Z * .0040]; nr += [(out - Z).normalized()]
            for k in range(rows):
                s = 1 if (k + count) % 2 else -1; z = .006 + h * (k + .5); pts += [c + out * (dist + s * bulge) + Z * (z - h * .28), c + out * (dist + s * bulge) + Z * (z + h * .28)]; nr += [out, out]
            pts.append(c + out * dist + Z * (H - .006)); nr.append(out); P.append(strip("post", pts, nr, [a] * len(pts), w, "strip-gray", shift=.23 * count)); count += 1
    for k in range(rows):                                      # the strips that run around, always on the other side of each post
        z = .006 + h * (k + .5); pts, nr = [], []
        for c, out, dist, w, i in order:
            s = -1 if (k + i) % 2 else 1; a = Vector((-out.y, out.x, 0))
            for e in (-.27, .27): pts.append(c + a * w * e + out * (dist + s * bulge) + Z * z); nr.append(out)
        full, fn = [], []                                      # round the corners
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]; full.append(p); fn.append(nr[i])
            if (nr[i] - nr[(i + 1) % len(pts)]).length > .5:
                n1, n2 = nr[i], nr[(i + 1) % len(pts)]; cor = n1 * abs(p.dot(n1)) + n2 * abs(q.dot(n2))
                for t in (.2, .5, .8): m = (p * (1 - t) ** 2 + cor * 2 * t * (1 - t) + q * t * t); full.append(Vector((m.x, m.y, z))); fn.append((n1 * (1 - t) + n2 * t).normalized())
        full.append(full[0]); fn.append(fn[0]); P.append(strip("row", full, fn, [Z] * len(full), h + .0006, "strip-charcoal", shift=.31 * k + .1))
    edge = []                                                   # rim: a band inside and outside, and a wrapped cord on top
    for q in range(4):
        cx, cy, a0 = ((x1 - r, -y1 + r, -90), (x1 - r, y1 - r, 0), (-x1 + r, y1 - r, 90), (-x1 + r, -y1 + r, 180))[q]
        for i in range(6): a = math.radians(a0 + 18 * i); edge.append((Vector((cx + r * math.cos(a), cy + r * math.sin(a), 0)), Vector((math.cos(a), math.sin(a), 0))))
    edge.append(edge[0])
    for s, zz in ((1, H - .0105), (-1, H - .0105)): P.append(strip("rim", [p + n * s * .0022 + Z * zz for p, n in edge], [n for _, n in edge], [Z] * len(edge), .0165, "strip-charcoal", t=.0014, shift=.4 * s))
    line = []
    for (p, n), (q, m) in zip(edge, edge[1:]):
        k = max(1, round((q - p).length / .012)); line += [p.lerp(q, i / k) for i in range(k)]
    line.append(line[0]); bm = bmesh.new(); u = bm.loops.layers.uv.new("UVMap"); L = []
    for i, p in enumerate(line):
        a, b = line[(i - 1) % (len(line) - 1)], line[(i + 1) % (len(line) - 1)]; t = (b - a).normalized(); y = Vector((t.y, -t.x, 0)); L.append([bm.verts.new(p + y * .0036 * math.cos(g) + Z * (H - .0030 + .0030 * math.sin(g))) for g in (2 * math.pi * j / 8 for j in range(8))])
    for i in range(len(L) - 1):
        for j in range(8):
            f = bm.faces.new((L[i][j], L[i + 1][j], L[i + 1][(j + 1) % 8], L[i][(j + 1) % 8]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[u].uv = (b * .0028 / .08, a * .012 / .08)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("cord"); bm.to_mesh(me); bm.free(); o = add("cord", me, "strip-charcoal"); smooth(o, 60); P.append(o)
    base = box("base", (-x1 + .010, -y1 + .010, .0004), (x1 - .010, y1 - .010, .0030), "strip-charcoal", .0008); world_uv(base); P.append(base); join("basket", P)
    z0 = min(v.co.z for v in bpy.data.objects["basket"].data.vertices)
    for v in bpy.data.objects["basket"].data.vertices: v.co.z -= z0
