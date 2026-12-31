"""Pegboard and the small tools that hang on it."""
from famkit import *

C = "metal-chrome-brushed"


def pegboard(W, H, D):
    T = 0.0055; o = box("board", (-W / 2, -D, -H / 2), (W / 2, -D + T, H / 2), "pegboard-white-holes", bevel=0.0010); me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); s = 0.0254
    for p in me.polygons:                                      # whole holes only on the face; the rims show plain board
        front = p.normal.y < -0.9
        for l in p.loop_indices: v = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (v.x / s, v.z / s) if front else ((v.x if abs(p.normal.z) > 0.5 else v.z) / s, 0.02 + (v.y + D) / s)
    parts = [o]; q = 0.018; back = -D + T + 0.0002
    for lo, hi in (((-W / 2 + 0.006, back, H / 2 - 0.006 - q), (W / 2 - 0.006, 0, H / 2 - 0.006)), ((-W / 2 + 0.006, back, -H / 2 + 0.006), (W / 2 - 0.006, 0, -H / 2 + 0.006 + q)), ((-W / 2 + 0.006, back, -H / 2 + 0.006 + q), (-W / 2 + 0.006 + q, 0, H / 2 - 0.006 - q)), ((W / 2 - 0.006 - q, back, -H / 2 + 0.006 + q), (W / 2 - 0.006, 0, H / 2 - 0.006 - q))): parts.append(box("frame", lo, hi, "paint-trim-white", bevel=0.0008))
    for x in (-W / 2 + 0.0127, W / 2 - 0.0127):
        for z in (-H / 2 + 0.014, H / 2 - 0.014): parts.append(place(turned("screw", [(0, 0.0016), (0.0030, 0.0015), (0.0050, 0.0008), (0.0055, 0)], C, segments=14, role="dynamic"), (x, -D, z), (0, -1, 0)))
    fuse("pegboard", parts)


def hook(x=0.0, reach=0.045, r=0.0021):
    """A bent wire: out of the board, along, and up at the end. Its top is at z 0."""
    parts = [rod("hook", round_corners([(x, 0.004, 0.0254 - r), (x, -0.004, 0.0254 - r), (x, -0.004, -r), (x, -reach, -r), (x, -reach - 0.004, 0.013)], 0.006, 3), r, C, segments=8, role="dynamic")]; return parts


def tape(mat, width):
    ri, ro, rc = 0.0385, 0.0525, 0.0365; y0 = -0.010 - width; z = -rc; parts = hook(reach=0.052)
    roll = turned("tape", [(ri, 0), (ro - 0.0006, 0), (ro, 0.0006), (ro, width - 0.0006), (ro - 0.0006, width), (ri, width)], mat, segments=52, angle=30, role="dynamic"); core = turned("core", [(ri + 0.0002, 0.0004), (rc, 0.0004), (rc, width - 0.0004), (ri + 0.0002, width - 0.0004)], "cardboard-gray", segments=52, angle=30, role="dynamic"); core.data.flip_normals() if False else None
    parts += [place(o, (0, y0 + width, z), (0, -1, 0)) for o in (roll, core)]; e = bar("tape-end", [Vector((math.sin(a) * (ro + 0.0004), y0 + width / 2, z + math.cos(a) * (ro + 0.0004))) for a in (0.55 + 0.05 * k for k in range(5))], width - 0.0008, 0.0006, mat, across=(0, 1, 0), r=0.0002, corner=1, ease=0, role="dynamic"); parts.append(e); fuse("tape", parts)


def scissors():
    """Closed, points down, hung by one of the handles."""
    parts = hook(reach=0.030); S = "steel-brushed"; y = -0.016
    for s in (-1, 1):
        yy = y + s * 0.0013; pts = [(s * 0.0035, -0.082), (s * 0.0095, -0.088), (s * 0.0088, -0.110), (s * 0.0050, -0.165), (-s * 0.0004, -0.1885), (-s * 0.0036, -0.165), (-s * 0.0050, -0.110), (-s * 0.0048, -0.088)]; o = slab("blade", [(a, -b) for a, b in pts][::-1 if s > 0 else 1], -0.0011, 0.0011, S, edge=0.0005, steps=1, role="dynamic"); o.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, yy), (0, -1, 0, 0), (0, 0, 0, 1)))); world_uv(o); parts.append(o)
        n = 26; big = 1.0 if s < 0 else 0.92; ring = [(-s * (0.0215 + 0.0165 * big * math.cos(q) + 0.0040 * math.sin(q)), -0.0300 + (0.0270 * big) * math.sin(q) - 0.003) for q in (2 * math.pi * k / n for k in range(n))]; parts.append(rod("loop", [(a, yy, b) for a, b in ring], 0.0050, "plastic-blue-satin", segments=10, closed=True, role="dynamic")); parts.append(bar("shank", [(-s * 0.0150, yy, -0.0555), (-s * 0.0080, yy, -0.0690), (s * 0.0010, yy, -0.0830), (s * 0.0040, yy, -0.0960)], [0.0100, 0.0125, 0.0130, 0.0100], [0.0098, 0.0092, 0.0080, 0.0060], "plastic-blue-satin", across=(1, 0, 0), r=0.003, corner=2, role="dynamic"))
    parts.append(rod("pivot", [(0, y - 0.0052, -0.1010), (0, y + 0.0040, -0.1010)], 0.0034, C, segments=16, role="dynamic")); hook_x = 0.0215; fuse("scissors", [shift(p, (-hook_x, 0, 0.0)) if i else p for i, p in enumerate(parts)])


def pliers():
    """Hung by the joint on two hooks, jaws up."""
    parts = hook(-0.0127, 0.030) + hook(0.0127, 0.030); M = "metal-black-powder"; y = -0.017
    for s in (-1, 1):
        o = slab("jaw", [(a, -b) for a, b in ([(s * 0.0004, 0.052), (s * 0.0055, 0.050), (s * 0.0100, 0.030), (s * 0.0135, 0.012), (s * 0.0150, 0.0010), (s * 0.0110, -0.0110), (-s * 0.0060, -0.0130), (-s * 0.0100, -0.0040), (-s * 0.0040, 0.0080), (s * 0.0004, 0.0130)])][:: -1 if s > 0 else 1], -0.0050, 0.0050, "steel-brushed-dark", edge=0.0012, steps=2, role="dynamic"); o.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, y + s * 0.0004), (0, -1, 0, 0), (0, 0, 0, 1)))); world_uv(o); parts.append(o)
        P = [(-s * 0.0060, y, -0.0080), (-s * 0.0135, y, -0.0240), (-s * 0.0205, y, -0.0480), (-s * 0.0235, y, -0.0780), (-s * 0.0210, y, -0.1080), (-s * 0.0190, y, -0.1240)]; parts.append(bar("grip", smooth_line(P, 12), [0.0105, 0.0125, 0.0135, 0.0130, 0.0132, 0.0138, 0.0140, 0.0138, 0.0134, 0.0130, 0.0126, 0.0120, 0.0100], 0.0115, "plastic-red-gloss", across=(1, 0, 0), r=0.0045, corner=3, ease=0.002, role="dynamic"))
        parts.append(bar("inlay", [(x, y - 0.0062, z) for x, _, z in smooth_line(P, 12)[3:12]], 0.0062, 0.0014, "plastic-black-satin", across=(1, 0, 0), r=0.0005, corner=1, role="dynamic"))
    parts.append(place(turned("pivot", [(0, 0.0020), (0.0055, 0.0018), (0.0070, 0.0006), (0.0072, 0)], "steel-brushed-dark", segments=20, role="dynamic"), (0, y - 0.0052, 0.0000), (0, -1, 0))); fuse("pliers", parts)
