"""Bar base. Front (-Y, toward the stools): vertical V-groove boards. End (+X, toward the window): flat boards with a trim strip at each corner. The wall
end (-X) stays plain. Back (+Y): open shelves in a dark wooden frame. Three triangular brackets carry the overhang of the top; they reach 0.14 past the
front, so the body itself, which is 0.40 deep, is centered on the origin and the brackets are not."""
from bl.common import *
from tablekit import *

NAVY, DARK = "paint-navy-board", "paint-black-wood"
W, D, H = 1.56, 0.40, 1.045


def groove(name, x0, x1, y, z0, z1, n, seed):              # boards side by side in one strip, facing -Y, with a V between them
    v, d = 0.0045, 0.0042; bw = (x1 - x0) / n; prof = [(x0, y)]
    for i in range(1, n): x = x0 + bw * i; prof += [(x - v, y), (x - 0.0007, y + d), (x + 0.0007, y + d), (x + v, y)]
    prof.append((x1, y)); P = [[(x, yy, z) for x, yy in prof] for z in (z0, z1)]; bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in P]; uv = bm.loops.layers.uv.new("UVMap"); r = random.Random(seed); off = [(r.random(), r.random()) for _ in range(n + 1)]
    for i in range(len(prof) - 1):
        f = bm.faces.new((V[0][i], V[0][i + 1], V[1][i + 1], V[1][i])); k = min(n - 1, int((f.calc_center_median().x - x0) / bw))
        for l in f.loops: l[uv].uv = (l.vert.co.z / 0.6 + off[k][0], l.vert.co.x / 0.6 + off[k][1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, NAVY); smooth(o, 20); return o


def build():
    w, d = W / 2, D / 2; t = 0.018; body = []
    body.append(groove("boards", -w, w - 0.004, -d, 0.0, H, 13, 3))
    body.append(board("front-back", (-w, -d + 0.0045, 0), (w - 0.004, -d + t, H), NAVY, "z", 2, 0.0))
    # window end: three flat boards that nearly close, a strip at each corner, a rail under the top
    for i in range(3): a, b = -d + 0.022 + i * (D - 0.044) / 3, -d + 0.022 + (i + 1) * (D - 0.044) / 3; body.append(board("end", (w - t - 0.004, a + 0.0003, 0), (w - 0.006, b - 0.0003, H), NAVY, "z", 6 + i, 0.0012))
    body.append(board("strip", (w - 0.040, -d - 0.0095, 0), (w, -d + 0.0002, H), NAVY, "z", 12, 0.0022)); body.append(board("strip", (w - 0.0075, -d - 0.0094, 0), (w, -d + 0.032, H), NAVY, "z", 13, 0.0018)); body.append(board("strip", (w - 0.030, d - 0.042, 0), (w, d, H), NAVY, "z", 14, 0.0022))
    body.append(board("wall-end", (-w, -d + t, 0), (-w + t, d, H), NAVY, "z", 15, 0.0015))
    # triangular brackets under the overhang
    for x in (w - 0.050, -0.02, -w + 0.075):
        a, b = 0.135, 0.150; pts = [(-d - 0.0002, H), (-d - a, H), (-d - a, H - 0.018), (-d - 0.020, H - b), (-d - 0.0002, H - b)]; k = 0.0016
        def lay(x, e): c = Vector((sum(p[0] for p in pts) / 5, sum(p[1] for p in pts) / 5)); return [(x, p[0] + (c.x - p[0]) * e, p[1] + (c.y - p[1]) * e) for p in pts]
        body.append(loft("bracket", [lay(x - 0.019, 0.022), lay(x - 0.019 + k, 0), lay(x + 0.019 - k, 0), lay(x + 0.019, 0.022)], NAVY, seed=20, angle=30))
    fuse("bar-body", body)
    # the open side: dark frame, two shelves and a floor, a plain dark back
    x0, x1 = -w + t, w - t - 0.004; f = []
    for a, b in ((x0, x0 + 0.045), (x1 - 0.045, x1), (-0.0225, 0.0225)): f.append(board("post", (a, d - 0.020, 0), (b, d - 0.001, H), DARK, "z", 31, 0.002))
    f.append(board("rail", (x0 + 0.045, d - 0.0195, H - 0.060), (-0.0225, d - 0.0015, H), DARK, "x", 32, 0.002)); f.append(board("rail", (0.0225, d - 0.0195, H - 0.060), (x1 - 0.045, d - 0.0015, H), DARK, "x", 33, 0.002)); f.append(board("kick", (x0 + 0.045, d - 0.0195, 0), (-0.0225, d - 0.0015, 0.095), DARK, "x", 34, 0.002)); f.append(board("kick", (0.0225, d - 0.0195, 0), (x1 - 0.045, d - 0.0015, 0.095), DARK, "x", 35, 0.002))
    for z in (0.115, 0.550): f.append(board("shelf", (x0, -d + t, z - 0.020), (x1, d - 0.0205, z), DARK, "x", int(z * 100), 0.0015))
    f.append(board("lining", (x0, -d + t + 0.0002, 0.115), (x1, -d + t + 0.004, H), DARK, "z", 41, 0.0)); f.append(board("lining", (x0, -d + t + 0.004, 0.115), (x0 + 0.004, d - 0.0205, H), DARK, "z", 42, 0.0)); f.append(board("lining", (x1 - 0.004, -d + t + 0.004, 0.115), (x1, d - 0.0205, H), DARK, "z", 43, 0.0))
    f.append(board("divider", (-0.009, -d + t + 0.004, 0.115), (0.009, d - 0.0205, H - 0.001), DARK, "z", 44, 0.001))
    fuse("bar-shelves", f)
