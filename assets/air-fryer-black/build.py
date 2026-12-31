"""Black basket air fryer: soft-cornered tower, a glossy touch panel with a curved lower edge, and a drawer with an upright gray handle."""
from appliance import *


def build():
    K, G = "plastic-black-matte", GLOSS; w = lambda z: 0.140 - 0.010 * max(0, (z - 0.02) / 0.26) ** 1.5; y0 = lambda z: -0.1015 + 0.016 * max(0, (z - 0.02) / 0.26) ** 1.6; y1 = lambda z: 0.139 - 0.006 * max(0, z / 0.28) ** 2
    r = lambda z, d=0.0, c=0.046: (-w(z) + d, w(z) - d, y0(z) + d, y1(z) - d, c, z); seam = 0.1505
    low = [r(0.0060, 0.012), r(0.0068, 0.005), r(0.0095, 0.0012), r(0.016, 0)] + [r(z) for z in (0.04, 0.07, 0.10, 0.13)] + [r(seam - 0.0035), r(seam - 0.0012, 0.0008), r(seam - 0.0008, 0.003)]
    high = [r(seam + 0.0008, 0.003), r(seam + 0.0012, 0.0008), r(seam + 0.0035)] + [r(z) for z in (0.17, 0.19, 0.21, 0.23, 0.248)] + [r(0.258, 0.0020), r(0.2665, 0.0075), r(0.2735, 0.017), r(0.2775, 0.031), r(0.2795, 0.046, 0.03)]
    lower, face = (loft("lower", low, K, plane="xy", k=10, hard=False, angle=40) for _ in "ab"); cut(lower, (-0.2, -1, -0.1), (0.2, -0.0640, 0.2)); cut(lower, (-0.1115, -0.2, 0.0165), (0.1115, 0.1100, 0.1440)); cut(face, (-0.2, -0.0655, -0.1), (0.2, 1, 0.2))
    b = lambda d, z, c=0.03: (-0.1065 + d, 0.1065 - d, -0.068 + d, 0.1020 - d, c, z); basket = [loft("basket", [b(0.004, 0.0185), b(0.001, 0.022), b(0, 0.120), b(0.0004, 0.1220), b(0.0020, 0.1220), b(0.0024, 0.1200), b(0.0035, 0.034), b(0.010, 0.0315)], "metal-black", plane="xy", k=6)]
    basket += [solid("slot", x - 0.012, x + 0.012, y - 0.0018, y + 0.0018, 0.0310, 0.0320, "rubber-black", r=0.0016, e=0.0002, plane="xy", k=1) for x in (-0.066, -0.022, 0.022, 0.066) for y in (-0.03, -0.01, 0.01, 0.03, 0.05, 0.07)]
    P = [lower, loft("tower", high, K, plane="xy", k=10, hard=False, angle=40)]
    P += [turn("pad", [(0.012, 0), (0.013, 0.0015), (0.012, 0.0062)], "rubber-black", (x, y, 0), segments=12) for x in (-0.09, 0.09) for y in (-0.06, 0.09)]
    # The gloss panel is laid on the tower: flat top edge, lower edge like a shallow bowl
    def front(x, z, out): c = 0.046; m = w(z) - c; q = max(0.0, abs(x) - m); return Vector((x, y0(z) + c - math.sqrt(max(c * c - q * q, 0)) - out, z))
    nx, nz, W = 28, 10, 0.112; bm = bmesh.new(); grid = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1): t = i / nx * 2 - 1; x = t * W; bot = 0.186 + 0.052 * (abs(t) ** 3.2); z = bot + (0.250 - bot) * j / nz; row.append(bm.verts.new(front(x, z, 0.0012 if 0 < i < nx and 0 < j < nz else 0.0001)))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for i in range(nx): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("panel"); bm.to_mesh(me); bm.free(); p = add("panel", me, G); smooth(p, 60)
    if p.data.polygons[140].normal.y > 0: p.data.flip_normals()
    P.append(p); lean = math.atan2(y0(0.235) - y0(0.205), 0.030); c = front(0, 0.219, 0.0016); P.append(marks("air-fryer", 0, c.y, c.z, 0.100, 0.050, lean=lean)); c = front(0, 0.243, 0.0015)
    # handle
    f = y0(0.1); h = lambda d, y: (-0.0155 + d, 0.0155 - d, 0.030 + d, 0.144 - d, 0.007, y); D = [face, *basket]; D.append(solid("neck", -0.0135, 0.0135, 0.104, 0.142, f + 0.004, f - 0.024, K, r=0.005, e=0.002)); D.append(loft("grip", [h(0.002, f - 0.0200), h(0, f - 0.0220), h(0, f - 0.0310), h(0.0015, f - 0.0335)], K, hard=False, angle=40)); g = lambda d, y: (-0.0145 + d, 0.0145 - d, 0.031 + d, 0.143 - d, 0.006, y); D.append(loft("face", [g(0, f - 0.0330), g(0.0002, f - 0.0350), g(0.0015, f - 0.0362)], "plastic-silver-gray"))
    P += [solid("vent", -0.045 + i * 0.013, -0.037 + i * 0.013, 0.20, 0.245, 0.1385, 0.1370 - 0.0025, "rubber-black", r=0.003, e=0.0003, k=2) for i in range(8)]; pivot(together("drawer", D), (0, -0.10, 0.08)); together("air-fryer", P)
