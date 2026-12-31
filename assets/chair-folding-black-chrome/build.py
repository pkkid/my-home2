"""Folding chair: two bent tube frames that cross, a seat in a tube loop, and a curved back rest. Black molded plastic, gray steel."""
from bl.common import *
from famkit import *
STEEL, BLACK, R = "metal-aluminum-satin", "plastic-black-matte", 0.0108


def loop(pts, r=0.045, rad=R, name="tube", closed=False): return rod(name, round_corners(pts, r, 5), rad, STEEL, segments=10, caps=not closed)


def build():
    X, x = 0.214, 0.190; p = []
    # long frame: from the back rest down to the floor in front, joined there by a bar
    top, front = Vector((0, 0.180, 0.720)), Vector((0, -0.205, R)); d = front - top
    p.append(loop([(-x, top.y, top.z), (-x, front.y, front.z), (x, front.y, front.z), (x, top.y, top.z)]))
    # short frame: from the pivot under the back rest down to the floor behind
    k = 0.33; piv = top + d * k; rear = Vector((0, 0.222, R)); up = Vector((0, piv.y + 0.012, piv.z + 0.030)); p.append(loop([(-X, up.y, up.z), (-X, rear.y, rear.z), (X, rear.y, rear.z), (X, up.y, up.z)]))
    for s in (-1, 1): p.append(place(turned("rivet", [(0, 0.0125), (0.004, 0.012), (0.0062, 0.0095), (0.0062, -0.020), (0, -0.020)], STEEL, segments=14), (s * (X + 0.002), piv.y, piv.z), (s, 0, 0)))
    # seat: a tube around the edge with a black board let into it
    zs, sx, y0, y1 = 0.448, 0.176, -0.212, 0.150; out = rounded([(-sx, y0), (sx, y0), (sx, y1), (-sx, y1)], [0.055, 0.055, 0.045, 0.045], 6); tilt = lambda y: zs - 0.030 * (y - y0) / (y1 - y0)
    p.append(rod("seat-tube", [(a, b, tilt(b)) for a, b in out], R * 0.92, STEEL, segments=10, closed=True, caps=False))
    s = slab("seat", [(a * 0.960, (b - (y0 + y1) / 2) * 0.956 + (y0 + y1) / 2) for a, b in out], -0.004, 0.0085, BLACK, edge=0.004, seed=1, steps=3)
    bm = bmesh.new(); bm.from_mesh(s.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if abs(f.normal.z) > 0.9]); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if all(v.co.z > 0.008 for v in e.verts)], cuts=4, use_grid_fill=True)
    for v in bm.verts:
        q = max(0, 1 - (v.co.x / 0.155) ** 2) * max(0, 1 - ((v.co.y + 0.03) / 0.165) ** 2); v.co.z += tilt(v.co.y) - (0.009 * q if v.co.z > 0.004 else 0)
    bm.to_mesh(s.data); bm.free(); smooth(s, 50); world_uv(s); p.append(s)
    for q in (-1, 1): p.append(rod("link", [(q * (sx + 0.006), 0.118, tilt(0.118)), (q * X, 0.1545, tilt(0.12) - 0.004)], 0.0055, STEEL, segments=8)); p.append(rod("pin", [(q * sx, -0.043, tilt(-0.043)), (q * (x + 0.004), -0.043, tilt(-0.043))], 0.0050, STEEL, segments=8))
    # back rest: a wide shallow curve with a rolled edge, slid over the tube ends
    rows = []; H0, H1 = 0.622, 0.780
    for i in range(11):
        t = i / 10; z = H0 + (H1 - H0) * t; row = []
        for j in range(25):
            u = -1 + 2 * j / 24; half = 0.212 - 0.012 * (1 - math.sin(math.pi * min(1, t * 1.15) * 0.5)); e = 0.026 * max(0, abs(u) - 0.86) / 0.14; zz = z + (0.5 - t) * 2 * e * abs(max(0, abs(u) - 0.86) / 0.14) * 1.2 - 0.012 * u * u * (1 - t)
            row.append((u * half, 0.232 - 0.066 * u ** 2 - 0.10 * (0.72 - zz) * 0.6 + 0.010 * math.cos(math.pi * (t - 0.5)) - 0.004, zz))
        rows.append(row)
    b = shell("back", rows, BLACK, thick=0.0115, angle=60); p.append(b)
    for q in (-1, 1): p.append(rod("sleeve", [(q * x, 0.1265, 0.624), (q * x, 0.180, 0.728)], 0.0150, BLACK, segments=12))
    for sx_ in (-1, 1):
        for y in (front.y, rear.y): p.append(rod("foot", [(sx_ * 0.10, y, R + 0.0005), (sx_ * 0.145, y, R + 0.0005)], R + 0.0022, "rubber-black", segments=10))
    for o in p:
        for v in o.data.vertices: v.co.z = max(v.co.z, 0); v.co.y -= 0.008
    fuse("chair", p)
