"""A cloth-bound hardcover lying flat, without a title: two boards, a rounded spine with gilt lines, a block of pages set back from the edge, head bands."""
import math
from bl.common import *


def lying(name, W, D, T, cloth, lines=((.10,), (.90,)), gilt="metal-brass-satin", seed=0):
    """W along the spine (x), D from spine (front, -y) to fore edge, T thick. The underside is at z=0."""
    B, r = .0028, .0030; P = []; y0, y1 = -D / 2, D / 2
    for z in (0, T - B):
        o = box("board", (-W / 2, y0 + .0085, z), (W / 2, y1, z + B), cloth, .0009); P.append(o)
    # the spine: a rounded shell from one board to the other with a groove at each joint
    n = 12; arc = [(y0 + .0040 - .0040 * math.sin(math.pi * i / n) - .0, B * .5 + (T - B) * (.5 - .5 * math.cos(math.pi * i / n))) for i in range(n + 1)]; out = [(y0 + .0095, .0004), (y0 + .0070, .0002), (y0 + .0052, .0004)] + [(y0 + .0045 * (1 - math.sin(math.pi * (i + .5) / 9)) ** 1.0, .0010 + (T - .0020) * (i + .5) / 9) for i in range(9)] + [(y0 + .0052, T - .0004), (y0 + .0070, T - .0002), (y0 + .0095, T - .0004)]
    inn = [(min(y + .0016, y0 + .0095), min(max(z, .0018), T - .0018)) for y, z in out]; bm = bmesh.new(); L = [[bm.verts.new((x, y, z)) for y, z in out + inn[::-1]] for x in (-W / 2, W / 2)]; m = len(L[0])
    for k in range(m): bm.faces.new((L[0][k], L[0][(k + 1) % m], L[1][(k + 1) % m], L[1][k]))
    q = len(out)
    for side in L:
        for k in range(q - 1): bm.faces.new((side[k], side[k + 1], side[m - 2 - k], side[m - 1 - k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("spine"); bm.to_mesh(me); bm.free(); o = add("spine", me, cloth, role="dynamic"); smooth(o, 40); P.append(o)
    e = .0035; pages = box("pages", (-W / 2 + e, y0 + .0068, B - .0002), (W / 2 - e, y1 - e, T - B + .0002), "paper-pages", 0, role="dynamic"); me = pages.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm, edges=[g for g in bm.edges if abs((g.verts[0].co - g.verts[1].co).z) > .001], cuts=6); 
    for v in bm.verts:
        if v.co.y > 0: v.co.y -= .0030 * math.sin(math.pi * min(1, max(0, (v.co.z - B) / (T - 2 * B)))) ** .8            # the hollow fore edge
    bm.to_mesh(me); bm.free(); smooth(pages, 40); P.append(pages)
    for s in (-1, 1): P.append(rod("headband", [(s * (W / 2 - e + .0002), y0 + .0052, B + .0006), (s * (W / 2 - e + .0002), y0 + .0038, T / 2), (s * (W / 2 - e + .0002), y0 + .0052, T - B - .0006)], .0011, "cloth-bound-cream"))
    for group in lines:                                     # gilt lines across the spine
        for f in group:
            x = -W / 2 + W * f; row = [(y, z) for y, z in out[3:-3]]; bm = bmesh.new(); C = [[bm.verts.new((x + dx, y - .00012, z)) for y, z in row] for dx in (-.0005, .0005)]
            for k in range(len(row) - 1): bm.faces.new((C[0][k], C[1][k], C[1][k + 1], C[0][k + 1]))
            bm.normal_update()
            if sum(g.normal.y for g in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            me = bpy.data.meshes.new("line"); bm.to_mesh(me); bm.free(); o = add("line", me, gilt, role="dynamic"); smooth(o, 60); P.append(o)
    for i, o in enumerate(P):
        o["role"] = "dynamic"; world_uv(o)
        for l in o.data.uv_layers.active.data: l.uv.x += .31 * i + .17 * seed; l.uv.y += .13 * i
    return join(name, P)


def rod(name, pts, r, mat):
    return tube(name, [Vector(p) for p in pts], [r] * len(pts), mat, 6, role="dynamic")
