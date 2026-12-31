"""Old mantel clock of dark walnut with a carved, scrolled outline, a glazed door, a pale dial with a brass rim, and a pendulum behind the glass."""
from shapes import *

M = "wood-walnut-espresso"


def side(P): return [(x, z) for x, z in P] + [(-x, z) for x, z in reversed(P) if x > 0.0005]


def build():
    p = [board("foot", (-0.165, -0.060, 0), (0.165, 0.060, 0.022), M, "x", 0.004, 1), board("step", (-0.150, -0.053, 0.022), (0.150, 0.053, 0.040), M, "x", 0.005, 2), board("case", (-0.108, -0.034, 0.040), (0.108, 0.050, 0.380), M, "z", 0.002, 3)]
    wing = smooth_line([(0.108, 0.040), (0.150, 0.045), (0.140, 0.080), (0.118, 0.105), (0.126, 0.150), (0.150, 0.185), (0.140, 0.215), (0.120, 0.240), (0.128, 0.290), (0.158, 0.325), (0.150, 0.360), (0.126, 0.372), (0.132, 0.400), (0.104, 0.425), (0.080, 0.418), (0.066, 0.446), (0.040, 0.452), (0.026, 0.482), (0.0, 0.498)], 54)
    p.append(grain(extrude("fret", side([(0, 0.040)] + wing), 0.014, M, at=0.020, bevel=0.0025), "z", 4)); arch = smooth_line([(0.100, 0.372), (0.108, 0.392), (0.086, 0.408), (0.060, 0.404), (0.046, 0.430), (0.020, 0.436), (0, 0.458)], 24); p.append(grain(extrude("crest", side([(0, 0.366)] + arch), 0.018, M, at=-0.040, bevel=0.004), "x", 5))
    bm = bmesh.new()                                             # carved leaves on the wings and the crest
    def leafy(x, y, z, L, w, ang):
        q = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1); T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, "Y") @ Matrix.Diagonal((w, 0.0042, L, 1))
        for v in q["verts"]: v.co = T @ v.co
    for s in (-1, 1):
        for x, z, L, w, a in ((0.130, 0.068, .018, .007, .5), (0.119, 0.135, .020, .006, -.3), (0.136, 0.182, .017, .007, .8), (0.121, 0.262, .020, .006, .2), (0.141, 0.325, .022, .008, .7), (0.128, 0.352, .016, .006, -.6)): leafy(s * x, 0.019, z, L, w, s * a)
        for x, z, L, w, a in ((0.084, 0.389, .017, .007, 1.2), (0.056, 0.388, .015, .006, .5), (0.034, 0.408, .017, .006, .8), (0.012, 0.420, .022, .006, .2)): leafy(s * x, -0.041, z, L, w, s * a)
    o = finish("carving", bm, M, hard=False, angle=80); world_uv(o); p.append(o); f = 0.018; y0 = -0.044
    for s in (-1, 1): p.append(board("stile", (s * 0.096, y0, 0.052), (s * (0.096 - f), -0.034, 0.366), M, "z", 0.003, 8 + s)); p += [place(turned("post", [(0, 0), (0.008, 0), (0.008, 0.012), (0.005, 0.018), (0.0075, 0.10), (0.0075, 0.20), (0.005, 0.290), (0.008, 0.298), (0.008, 0.312), (0, 0.314)], M, 16, around=True), (s * 0.106, -0.040, 0.046))]
    p += [board("rail", (-0.096 + f, y0, a), (0.096 - f, -0.034, b), M, "x", 0.003, 14 + i) for i, (a, b) in enumerate(((0.052, 0.070), (0.166, 0.178), (0.348, 0.366)))]; p.append(box("inside", (-0.079, -0.0355, 0.069), (0.079, -0.0345, 0.349), "paint-black-wood", 0)); world_uv(p[-1])
    c = Vector((0, 0, 0.263)); T = Matrix.Translation(c + Vector((0, -0.0355, 0))) @ Matrix.Rotation(math.pi / 2, 4, "X"); d = turned("dial", [(0.068, 0), (0.068, 0.002), (0, 0.002)], "paint-efeee9", 48); r = turned("rim", [(0.067, 0), (0.0735, 0), (0.0735, 0.0045), (0.070, 0.0060), (0.067, 0.0025)], "metal-brass-antique", 48); gong = turned("bob", [(0, 0), (0.021, 0), (0.021, 0.002), (0.016, 0.0035), (0, 0.0045)], "metal-brass-antique", 32)
    for o in (d, r): o.data.transform(T)
    gong.data.transform(Matrix.Translation((0, -0.0355, 0.108)) @ Matrix.Rotation(math.pi / 2, 4, "X")); p += [d, r, gong, box("rod", (-0.001, -0.0372, 0.108), (0.001, -0.0358, 0.19), "metal-brass-antique", 0)]; world_uv(p[-1])
    y = -0.0380
    for k in range(12):                                          # hours: roman numerals, bars around the dial
        a = math.tau * k / 12; n = (3, 1, 2, 3, 3, 2, 3, 3, 4, 3, 2, 3)[k]
        for i in range(n): m = box("mark", (-0.0010, y, 0.046), (0.0010, y + 0.0004, 0.060), "plastic-black-matte", 0); m.data.transform(Matrix.Translation(c) @ Matrix.Rotation(a + (i - (n - 1) / 2) * 0.066, 4, "Y")); world_uv(m); p.append(m)
    for o in p: o["role"] = "dynamic"
    fuse("clock", p)
    for name, L, w, dy in (("hand-hour", 0.036, 0.0030, 0.0010), ("hand-minute", 0.054, 0.0022, 0.0020)):
        h = extrude(name, [(-w * .6, -0.009), (w * .6, -0.009), (w, L * .55), (0, L), (-w, L * .55)], 0.0006, "plastic-black-matte", at=0, role="dynamic"); h.location = (0, y - dy, c.z)
    q = 0.078; pane("glass", [(-q, -0.0425, 0.070), (q, -0.0425, 0.070), (q, -0.0425, 0.348), (-q, -0.0425, 0.348)])
