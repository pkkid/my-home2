"""Lays a folded throw over the back of sofa-charcoal-3seat and lets it hang as cloth. The sofa's own back is built for that and removed again."""
import importlib.util, math
import numpy as np
from bl.common import *
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import cushionkit as soft
from cushionkit import wobble


def drape(mat, at, width, rear, front, yaw, thick, triangles, seed=1, bend=.5, uv_turn=False, step=.0135):
    s = importlib.util.spec_from_file_location("sofa", ROOT / "assets/sofa-charcoal-3seat/build.py"); sofa = importlib.util.module_from_spec(s); s.loader.exec_module(sofa); body = join("body", sofa.back(-1 if at < 0 else 1)); body2 = body
    if abs(at) < width: body2 = join("body", [body] + sofa.back(1 if at < 0 else -1))
    bm = bmesh.new(); bm.from_mesh(body2.data); tree = BVHTree.FromBMesh(bm); bm.free(); G = .010
    # the way over the back at this place, found by feeling for the surface from all sides
    path = []
    for z in np.arange(.40, .84, .012): h = tree.ray_cast(Vector((at, 1.2, z)), Vector((0, -1, 0)))[0]; path.append((h.y + G, z))
    for a in range(20, 165, 12): d = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a)))); h = tree.ray_cast(Vector((at, .345, .72)) + d, -d)[0]; p = h + d * G; path.append((p.y, p.z)) if p.z > .82 else None
    for z in np.arange(.835, .40, -.012): h = tree.ray_cast(Vector((at, -.8, z)), Vector((0, 1, 0)))[0]; path.append((h.y - G, z))
    pts = sorted(map(tuple, path), reverse=True); hull = []                               # cloth bridges every hollow: rear bottom, over the top, front bottom
    for q in pts:
        while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (q[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0]) <= 0: hull.pop()
        hull.append(q)
    low = min(path[:30], key=lambda q: q[1]); end = min(path[-30:], key=lambda q: q[1]); hull = [low] + [q for q in hull if q[1] > .43] + [end]; P = np.array(hull); print("path", P.round(2).tolist())
    fine = np.linspace(0, 1, 90); d_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); P = np.stack([np.interp(fine * d_[-1], d_, P[:, c]) for c in (0, 1)], 1)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); top = run[P[:, 1].argmax()]; L = rear + front; ny, nx = round(L / step), round(width / step)
    verts, uvs, faces = [], [], []; ya = math.tan(math.radians(yaw)); su, sv = material_spec(mat).get("size_m", [1, 1])
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, l = (i / nx - .5) * width, j / ny * L - rear; g = top + l + x * ya; y, z = np.interp(g, run, P[:, 0]), np.interp(g, run, P[:, 1]); out = abs(l) / L
            verts.append((at + x - l * ya * .8 + wobble((x, l, 0), .2, .004, seed), y + (1 if l < 0 else -1) * (.004 + .010 * out * (1 + math.sin(x * 26 + seed + (2 if l < 0 else 0)))), z + .003)); uvs.append((l / su, x / sv) if uv_turn else (x / su, l / sv))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; faces.append((a, a + nx + 1, a + nx + 2, a + 1))
    me = bpy.data.meshes.new("throw"); me.from_pydata(verts, [], faces); uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    o = add("throw", me, mat, role="dynamic"); soft.shade(o); soft.collider(body2, .006, 60)
    soft.settle(o, 45, gravity=1, tension=18, bend=bend, mass=.45, quality=7, colliders=True, self_hit=.004, damping=2.5); bpy.data.objects.remove(body2); soft.relax(o, 2); co, nr = soft.points(o), soft.normals(o); grid = co.reshape(ny + 1, nx + 1, 3); gn = nr.reshape(ny + 1, nx + 1, 3)
    if np.median(gn[ny // 2, :, 2]) < 0: gn = -gn
    bpy.data.objects.remove(o)
    def sheet(off, cut_, pull, name):                      # one layer of the folded cloth with rounded rims
        a, b = cut_; Q, N = grid[a:ny + 1 - b, pull:nx + 1 - pull], gn[a:ny + 1 - b, pull:nx + 1 - pull]; r, c = Q.shape[:2]; V, F, U = [], [], []; UV = np.array(uvs).reshape(ny + 1, nx + 1, 2)[a:ny + 1 - b, pull:nx + 1 - pull]
        rim = np.minimum.outer(np.arange(r), np.arange(c)); rim = np.minimum(np.minimum(np.arange(r), r - 1 - np.arange(r))[:, None], np.minimum(np.arange(c), c - 1 - np.arange(c))[None, :]); h = np.where(rim == 0, .30, 1.0) * thick / 2
        for sgn in (1, -1):
            for j in range(r):
                for i in range(c): V.append(Q[j, i] + N[j, i] * (off + sgn * h[j, i] + (wobble((j * .1, i * .1, seed), 1.1, thick * .2, seed) if sgn > 0 else 0)))
        n = r * c; id_ = lambda j, i, k: k * n + j * c + i
        for j in range(r - 1):
            for i in range(c - 1):
                for k in (0, 1):
                    f = [id_(j, i, k), id_(j, i + 1, k), id_(j + 1, i + 1, k), id_(j + 1, i, k)]; f = f if k == 0 else f[::-1]; F.append(f); U += [UV[(q % n) // c, (q % n) % c] for q in f]
        edge = [(0, i) for i in range(c)] + [(j, c - 1) for j in range(1, r)] + [(r - 1, i) for i in range(c - 2, -1, -1)] + [(j, 0) for j in range(r - 2, 0, -1)]
        for p, q in zip(edge, edge[1:] + edge[:1]): f = [id_(*p, 0), id_(*p, 1), id_(*q, 1), id_(*q, 0)]; F.append(f); U += [UV[p], UV[p] + .004 / su, UV[q] + .004 / su, UV[q]]
        m = bpy.data.meshes.new(name); m.from_pydata([tuple(v) for v in V], [], F); l = m.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.array(U).ravel()); x = add(name, m, mat, role="dynamic"); bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(m); bm.free(); soft.shade(x); return x
    up, low = sheet(thick * .55, (0, 0), 0, "throw"), sheet(-thick * .42, (1, 1), 0, "under"); low.data.transform(Matrix.Translation((.006, 0, -.004)))
    soft.reduce(up, int(triangles * .68)); soft.reduce(low, int(triangles * .30)); o = join("throw", [up, low]); o["role"] = "dynamic"; co = soft.points(o); lo, hi = co.min(0), co.max(0); mid = (lo + hi) / 2; print("FITS sofa at", mid[:2].round(3).tolist(), "underside", lo[2].round(3), "size", (hi - lo).round(3).tolist()); o.data.transform(Matrix.Translation((-mid[0], -mid[1], -lo[2])))
