"""Arched mirror that stands on the dresser: a wide molded frame in dark cherry with rounded shoulders, and beveled glass.
The glass is one flat face. It lies just behind the front of the frame."""
from cherry import *

W, D, H, SHOULDER, WIDE = 1.275, .05, 1.095, .905, .1025


def shape(inset):
    """The outline, counterclockwise from the lower left corner, moved inward. Always the same number of points."""
    hw = W / 2; r = .105; rise = H - SHOULDER; reach = hw - .030; R = (reach ** 2 + rise ** 2) / (2 * rise) + .0; cz = H - R         # the big arc runs into a small round shoulder
    # the shoulder circle touches the side of the frame and the big arc from inside
    cx = hw - r; dz = math.sqrt((R - r) ** 2 - cx ** 2); sz = cz + dz; a1 = math.atan2(dz, cx); pts = [(-hw + inset, inset), (hw - inset, inset)]; n = 9
    pts += [(hw - inset, inset + (sz - inset) * k / 4) for k in range(1, 4)]
    pts += [(cx + (r - inset) * math.cos(a1 * k / n), sz + (r - inset) * math.sin(a1 * k / n)) for k in range(n + 1)]
    pts += [((R - inset) * math.cos(a), cz + (R - inset) * math.sin(a)) for a in (a1 + (math.pi - 2 * a1) * k / 40 for k in range(1, 40))]
    if inset > r:                                           # farther in than the round shoulder: the side simply meets the big arc in a corner
        x1 = hw - inset; z1 = cz + math.sqrt((R - inset) ** 2 - x1 ** 2); pts = pts[:2] + [(x, inset + (z1 - inset) * k / 4) for k, (x, _) in enumerate(pts[2:5], 1)] + [(x1, z1)] * (n + 1) + [p if abs(p[0]) < x1 - .002 else (math.copysign(x1, p[0]), z1) for p in pts[5 + n + 1:]]
    pts += [(-x, z) for x, z in pts[2:5 + n + 1][::-1]]; return pts


def build():
    F = -D / 2; prof = [(.0000, D / 2), (.0000, F + .0185), (.0010, F + .0125), (.0035, F + .0070), (.0075, F + .0030), (.0130, F + .0012), (.0190, F + .0020), (.0235, F + .0045), (.0262, F + .0080), (.0272, F + .0110), (.0300, F + .0112), (.0345, F + .0098), (.0480, F + .0072), (.0620, F + .0066), (.0760, F + .0078), (.0830, F + .0095), (.0850, F + .0098), (.0862, F + .0080), (.0890, F + .0062), (.0930, F + .0062), (.0965, F + .0082), (.0985, F + .0115), (.1005, F + .0135), (WIDE, F + .0140), (WIDE, F + .0215)]
    rings = [shape(i) for i, _ in prof]; n = len(rings[0]); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = [[bm.verts.new((x, y, z)) for x, z in ring] for ring, (_, y) in zip(rings, prof)]; run = [0.0]; mid = rings[12]; S = material_spec(DARK)["size_m"]
    for a, b in zip(mid, mid[1:] + mid[:1]): run.append(run[-1] + math.dist(a, b))
    across = run_length(prof); joint = {0: 0, 1: 1}                                                                     # mitered lower corners: the grain starts anew on each side
    for j, (a, b) in enumerate(zip(L, L[1:])):
        for i in range(n):
            k = (i + 1) % n; f = bm.faces.new((a[i], a[k], b[k], b[i])); shift = 0 if i == 0 else .43
            for l, (u, v) in zip(f.loops, ((run[i], across[j]), (run[i + 1], across[j]), (run[i + 1], across[j + 1]), (run[i], across[j + 1]))): l[uv].uv = (u / S[0] + shift, v / S[1] + shift)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("frame"); bm.to_mesh(me); bm.free(); o = add("frame", me, DARK); smooth(o, 38)
    if sum(p.normal.y * p.area for p in o.data.polygons if abs(p.normal.y) > .8) > 0: o.data.flip_normals()
    def plate(name, inset, y, mat, role):
        ring = shape(inset); ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-6]; m = len(ring); bm = bmesh.new(); V = [bm.verts.new((x, y, z)) for x, z in ring]; front = role != "shell"           # flat strips from side to side: one long face would be cut into slivers
        for k in range(1, (m + 1) // 2):
            q = list(dict.fromkeys([V[k], V[k + 1], V[(m - k) % m], V[(m - k + 1) % m]])); f = bm.faces.new(q); f.normal_update()
            if (f.normal.y > 0) == front: f.normal_flip()
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, mat, role=role)
    G = F + .0160; e = .021; plate("mirror", WIDE + e, G, "mirror-silver", "mirror"); a, b = shape(WIDE - .002), shape(WIDE + e); m = len(a)
    me = bpy.data.meshes.new("bevel"); me.from_pydata([(x, G + .0024, z) for x, z in a] + [(x, G, z) for x, z in b], [], [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bm.to_mesh(me); bm.free(); v = add("bevel", me, "metal-mirror-bevel", role="dynamic"); smooth(v, 20); world_uv(v)
    back = plate("back", .002, D / 2 - .0005, "wood-pine-walnut", "shell"); world_uv(back); join("frame", [o, back])
