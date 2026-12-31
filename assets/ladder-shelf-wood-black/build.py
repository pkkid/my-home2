"""Narrow ladder shelf: straight back posts, front posts that lean toward them, four warm brown shelves that get shallower toward the top, each with low raised ends."""
from bl.common import *
from tablekit import *


TOPS = (0.49, 0.87, 1.25, 1.63)


def build():
    M, WOOD = "metal-black-powder", "wood-walnut-warm"; H = 1.80; yb = 0.164; front = lambda z: -0.164 + 0.170 * z / H; X = 0.299; parts = []
    for s in (-1, 1):
        parts.append(bar("back", [(s * X, yb, 0), (s * X, yb, H)], 0.020, 0.020, M, r=0.002, ease=0.0010)); parts.append(ground(bar("front", [(s * X, front(0), 0), (s * X, front(H), H)], 0.020, 0.020, M, r=0.002, ease=0.0010)))
        for z in TOPS: parts.append(bar("rung", [(s * X, front(z) + 0.008, z - 0.024), (s * X, yb - 0.008, z - 0.024)], 0.014, 0.014, M, r=0.0015, ease=0))
        parts.append(bar("rung", [(s * X, front(0.10) + 0.008, 0.10), (s * X, yb - 0.008, 0.10)], 0.014, 0.014, M, r=0.0015, ease=0)); parts.append(bar("tie", [(s * X, front(H - 0.02) + 0.008, H - 0.02), (s * X, yb - 0.008, H - 0.02)], 0.014, 0.014, M, r=0.0015, ease=0))
        for y in (front(0), yb): parts.append(place(lathe("glide", [(0.0095, 0.004), (0.0095, 0.0), (0, 0.0)][::-1], "rubber-black", segments=12), (s * X, y, 0.0)))
    for z in (0.10, H - 0.02): parts.append(bar("cross", [(-X + 0.008, yb, z), (X - 0.008, yb, z)], 0.014, 0.014, M, across=(0, 1, 0), r=0.0015, ease=0))
    for z in TOPS: parts.append(bar("cross", [(-X + 0.008, yb, z - 0.024), (X - 0.008, yb, z - 0.024)], 0.014, 0.014, M, across=(0, 1, 0), r=0.0015, ease=0))
    fuse("frame", parts); wood = []
    for k, z in enumerate(TOPS):
        a, b = front(z) - 0.010, yb - 0.0115; wood.append(board("shelf", (-0.286, a, z - 0.017), (0.286, b, z), WOOD, "x", 3 + k * 5, bevel=0.0018))
        for s in (-1, 1):                                      # the raised ends taper down toward the front
            P = [(a + 0.004, z), (a + 0.035, z + 0.034), (b, z + 0.034), (b, z)]; bm = bmesh.new(); V = [[bm.verts.new((s * 0.286 + x, y, h)) for y, h in P] for x in ((-0.013, 0) if s > 0 else (0, 0.013))]
            bm.faces.new(V[0]); bm.faces.new(V[1][::-1])
            for i in range(4): bm.faces.new((V[0][i], V[1][i], V[1][(i + 1) % 4], V[0][(i + 1) % 4]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0014, segments=2, affect="EDGES"); me = bpy.data.meshes.new("end"); bm.to_mesh(me); bm.free(); o = add("end", me, WOOD); harden(o); wood.append(grain(o, "y", 40 + k * 2 + s))
        for s in (-1, 1): wood.append(place(lathe("bolt", [(0, 0.0022), (0.0040, 0.0020), (0.0060, 0.0008), (0.0062, 0)], M, segments=12), (s * 0.2995, front(z) - 0.0105, z - 0.022), (0, -1, 0.09)))
    fuse("shelves", wood)
