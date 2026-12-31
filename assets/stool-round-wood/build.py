"""Backless stool: a turned round seat, four turned legs that lean outward, and two levels of rungs."""
from bl.common import *
from famkit import *
WOOD = "wood-russet-varnished"


def build():
    seat = slab("seat", [(0.160 * math.cos(a), 0.160 * math.sin(a)) for a in (2 * math.pi * i / 48 for i in range(48))], 0.566, 0.592, WOOD, edge=0.010, strips=[-0.05, 0.045], seed=2, steps=5, angle=60)
    bm = bmesh.new(); bm.from_mesh(seat.data)                # a slight dome on top
    f = max(bm.faces, key=lambda f: f.calc_center_median().z * 10 + f.calc_area()); bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if g.normal.z > 0.9]); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if all(v.co.z > 0.5915 for v in e.verts)], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > 0.5915: v.co.z += 0.008 * (1 - min(1, (v.co.xy.length / 0.150)) ** 2)
    bm.to_mesh(seat.data); bm.free(); smooth(seat, 50); parts = [seat]; tops, feet = {}, {}
    prof = [(0.0125, 0), (0.0140, 0.004), (0.0150, 0.10), (0.0170, 0.16), (0.0172, 0.20), (0.0150, 0.225), (0.0172, 0.232), (0.0172, 0.246), (0.0150, 0.253), (0.0168, 0.30), (0.0162, 0.40), (0.0138, 0.48), (0.0118, 0.575)]
    line = {}
    for i in range(4):
        a = math.radians(45 + 90 * i); f, t = Vector((0.142 * math.cos(a), 0.142 * math.sin(a), 0)), Vector((0.092 * math.cos(a), 0.092 * math.sin(a), 0.570)); d = (t - f); L = d.length; d.normalize(); line[i] = (f, d)
        o = turned("leg", [(0, 0)] + [(r, z * L / 0.575) for r, z in prof] + [(0, L)], WOOD, segments=14, around=True); parts.append(ground(place(o, f, d)))
    for i in range(4):
        j = (i + 1) % 4
        for z in ((0.165, 0.345) if i % 2 else (0.215, 0.395)):
            p, q = (line[k][0] + line[k][1] * (z / line[k][1].z) for k in (i, j)); u = (q - p).normalized(); L = (q - p).length
            parts.append(place(turned("rung", [(0.0062, 0.004), (0.0075, L * 0.18), (0.0092, L * 0.5), (0.0075, L * 0.82), (0.0062, L - 0.004)], WOOD, segments=9, around=True), p, u))
    fuse("stool", parts)
