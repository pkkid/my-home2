"""A dart board in a flat dark wood cabinet. The two doors turn 175 degrees and lie against the cloth board beside it.
y = 0.0425 is the back. `d` counts forward from the back."""
from garagekit import *

WOOD, IRON, WIRE = "wood-chestnut-dark", "metal-black-powder", "metal-chrome-brushed"
ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
CZ, FACE, INNER, FRONT, PIN = 0.28, 0.041, 0.071, 0.083, 0.2475
Y = lambda d: 0.0425 - d
arc = lambda cx, cy, r, a, b, n, q=1.0: [(cx + r * math.cos(math.radians(a + (b - a) * i / n)), cy + q * r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
DIGIT = {      # one bent wire each, in a box 0.6 wide and 1 high, middle at 0, 0
    "0": [arc(0, 0, 0.29, 90, 450, 16, 1.72)], "1": [[(-0.14, 0.30), (0.05, 0.5), (0.05, -0.5)]], "2": [arc(0, 0.22, 0.27, 165, -35, 9) + [(-0.28, -0.5), (0.29, -0.5)]],
    "3": [arc(-0.02, 0.245, 0.245, 140, -80, 9) + arc(-0.02, -0.235, 0.27, 80, -145, 9)], "4": [[(0.12, -0.5), (0.12, 0.5), (-0.30, -0.20), (0.30, -0.20)]], "5": [[(0.24, 0.5), (-0.20, 0.5), (-0.24, 0.06)] + arc(-0.01, -0.19, 0.29, 125, -145, 11)],
    "6": [[(0.17, 0.5), (-0.10, 0.20)] + arc(0, -0.21, 0.28, 160, 520, 14)], "7": [[(-0.27, 0.5), (0.28, 0.5), (-0.06, -0.5)]], "8": [arc(0, 0.255, 0.235, -90, 270, 14) + arc(0, -0.235, 0.27, 90, -270, 15)], "9": [[(-0.17, -0.5), (0.10, -0.20)] + arc(0, 0.21, 0.28, -20, 340, 14)]}


def board():
    r = 0.2255; back = Y(0.005); f = Y(FACE); seg = 72
    side = turned([(0, 0), (r - 0.002, 0), (r - 0.002, FACE - 0.005 - 0.0012), (r, FACE - 0.005 - 0.004), (r, 0.006)][1:4], (0, back, CZ), (0, -1, 0), "rubber-black", seg)
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); rings = [[bm.verts.new((q * math.sin(2 * math.pi * i / seg), f + dy, CZ + q * math.cos(2 * math.pi * i / seg))) for i in range(seg)] for q, dy in ((r - 0.002, 0.0012), (r - 0.0035, 0), (0.10, 0))]; c = bm.verts.new((0, f, CZ)); fs = []
    for a, b in zip(rings, rings[1:]): fs += [bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])) for i in range(seg)]
    fs += [bm.faces.new((rings[-1][i], rings[-1][(i + 1) % seg], c)) for i in range(seg)]
    for q in fs:
        for l in q.loops: l[lay].uv = (l.vert.co.x / 0.451 + 0.5, (l.vert.co.z - CZ) / 0.451 + 0.5)
    bm.normal_update()
    if fs[-1].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=fs)
    me = bpy.data.meshes.new("face"); bm.to_mesh(me); bm.free(); face = add("face", me, "dartboard-bristle"); smooth(face, 60)
    at = lambda q, a, d=0.0: V((q * math.sin(a), f - d, CZ + q * math.cos(a))); wires = []
    for q, w, n in ((0.00635, 0.0006, 20), (0.0159, 0.0006, 28), (0.099, 0.00065, 52), (0.107, 0.00065, 52), (0.162, 0.00065, 68), (0.170, 0.00075, 68)): wires.append(pipe([at(q, 2 * math.pi * i / n, 0.0002) for i in range(n)], w, WIRE, bend=0, segments=5, closed=True, role="dynamic"))
    for k in range(20): a = (k + 0.5) * math.pi / 10; wires.append(pipe([at(0.0159, a, 0.0003), at(0.176, a, 0.0003)], 0.00062, WIRE, bend=0, segments=5, role="dynamic"))
    n = 64; wires.append(pipe([at(0.2135, 2 * math.pi * i / n, 0.0014) for i in range(n)], 0.0011, WIRE, bend=0, segments=6, closed=True, role="dynamic")); high = 0.0235
    for k, num in enumerate(ORDER):
        a = k * math.pi / 10; mid = at(0.1985, a, 0.0022); flip = math.cos(a) < -0.01; b = a + math.pi if flip else a; ux, uy = V((math.cos(b), 0, -math.sin(b))), V((math.sin(b), 0, math.cos(b))); t = str(num); wide = [0.30 if c == "1" else 0.66 for c in t]; gap = 0.20; x = -(sum(wide) + gap * (len(t) - 1)) / 2
        for c, w in zip(t, wide):
            for line in DIGIT[c]: closed = c == "0"; pts = [mid + (ux * (x + w / 2 + p[0]) + uy * p[1]) * high for p in (line[:-1] if closed else line)]; wires.append(pipe(pts, 0.00095, WIRE, bend=0.0022, steps=2 if len(pts) > 9 else 4, segments=5, closed=closed, role="dynamic"))
            x += w + gap
    for k in (2.5, 7.5, 12.5, 17.5): a = k * math.pi / 10; wires.append(box("clip", at(0.219, a, 0.0028) - V((0.004, 0, 0.004)), at(0.219, a, 0) + V((0.004, 0, 0.004)), WIRE, bevel=0.0006, role="dynamic"))
    fuse("board", [side, face], "shell"); fuse("wires", wires, "dynamic")


def door(s):
    """s: -1 the left door with the score panel, 1 the right one with the rack."""
    x0, x1 = sorted((s * 0.0010, s * 0.2455)); z0, z1 = 0.003, 0.543; p = [board_(( x0, Y(FRONT), z0), (x1, Y(INNER), z1), (0.21 if s < 0 else 0.55, 0.13 if s < 0 else 0.62), 0.0022)]; yi = Y(INNER)
    for z in (0.095, 0.448): e = s * 0.2455; p += [box("leaf", (e, Y(FRONT) + 0.0015, z - 0.021), (e + s * 0.0010, yi - 0.0012, z + 0.021), IRON, bevel=0.0004, role="dynamic"), rod((s * PIN, yi, z - 0.007), (s * PIN, yi, z + 0.007), 0.0030, IRON, 12, role="dynamic")]
    p.append(box("magnet", (s * 0.006, yi - 0.0002, 0.508), (s * 0.026, yi + 0.0014, 0.520), "steel-galvanized", bevel=0.0004, role="dynamic"))
    if s < 0:
        a, b, c, d = -0.2205, -0.0265, 0.085, 0.497; w = 0.011; t = 0.0065
        p += [box("slate", (a + 0.004, yi, c + 0.004), (b - 0.004, yi + 0.0035, d - 0.004), "chalkboard-black", bevel=0, role="dynamic")]
        for lo, hi, al in (((a, c), (a + w, d), "z"), ((b - w, c), (b, d), "z"), ((a + w, d - w), (b - w, d), "x"), ((a + w, c), (b - w, c + w), "x")): p.append(board_wood((lo[0], yi, lo[1]), (hi[0], yi + t, hi[1]), al, (0.3 + lo[0], 0.4 + lo[1]), 0.0015))
        mid = (a + b) / 2; chalk = lambda u0, v0, u1, v1: box("line", (u0, yi + 0.0034, v0), (u1, yi + 0.0037, v1), "ceramic-white", bevel=0, role="dynamic"); p += [chalk(mid - 0.0009, c + 0.024, mid + 0.0009, d - 0.024), chalk(a + 0.022, d - 0.058, b - 0.022, d - 0.0562)]
        p += [board_wood((a, yi, c - 0.0085), (b, yi + 0.0195, c - 0.002), "x", (0.7, 0.2), 0.0015), board_wood((a, yi + 0.0165, c - 0.002), (b, yi + 0.0195, c + 0.004), "x", (0.1, 0.9), 0.001)]          # chalk tray
        p += [turned([(0, 0), (0.0042, 0), (0.0048, 0.0006), (0.0046, 0.068), (0.0036, 0.070), (0, 0.070)], (b - 0.020, yi + 0.0088, c + 0.0029), (-1, 0, 0.0), "ceramic-white", 14, role="dynamic"), box("felt", (a + 0.014, yi + 0.0045, c - 0.0018), (a + 0.064, yi + 0.0155, c + 0.0075), "fabric-linen-charcoal", bevel=0.0015, role="dynamic"), board_wood((a + 0.013, yi + 0.0040, c + 0.0075), (a + 0.065, yi + 0.0160, c + 0.0165), "x", (0.4, 0.6), 0.002)]
    else:
        z = 0.2333; xs = [PIN - 0.09 - 0.045 * i for i in range(3)]; yc = yi + 0.0145; h = 0.012                  # rack: a drilled bar on two feet; a dart hangs by the shoulder of its barrel
        bar = plate(rrect(xs[2] - 0.024, yi, xs[0] + 0.024, yi + 0.0245, 0.0045, 4), h, WOOD, 0.0012, "xy", z - h, holes=[circle(x, yc, 0.0027, 16)[::-1] for x in xs], role="dynamic"); grain(bar, "x", (0.62, 0.31)); p.append(bar); p.append(board_wood((xs[2] - 0.024, yi, z - h - 0.020), (xs[0] + 0.024, yi + 0.0065, z - h + 0.001), "x", (0.62, 0.38), 0.0015))
        p += [screw((x, yi + 0.0065, z - h - 0.0105), (0, 1, 0), 0.0034, IRON) for x in (xs[2] - 0.013, xs[0] + 0.013)]
    o = fuse("door-left" if s < 0 else "door-right", p, "dynamic"); hinge_at(o, (s * PIN, yi, z0))


board_wood = lambda lo, hi, along, shift, bevel=0.002, role="dynamic": board__(lo, hi, WOOD, along, shift, bevel, role)
def board__(lo, hi, mat, along, shift, bevel, role): import garagekit; return garagekit.board(lo, hi, mat, along, shift, bevel, role=role)
board_ = lambda lo, hi, shift, bevel: board__(lo, hi, WOOD, "z", shift, bevel, "dynamic")


def build():
    case = lambda lo, hi, al, sh, bev=0.0018: board__(lo, hi, WOOD, al, sh, bev, "shell"); W = 0.246; f = Y(0.0695); c = []
    c += [case((-W, f, 0), (-W + 0.012, Y(0), 0.546), "z", (0.1, 0.05)), case((W - 0.012, f, 0), (W, Y(0), 0.546), "z", (0.4, 0.45)), case((-W + 0.012, f, 0), (W - 0.012, Y(0), 0.012), "x", (0.2, 0.7)), case((-W + 0.012, f, 0.534), (W - 0.012, Y(0), 0.546), "x", (0.6, 0.2)), case((-0.2525, Y(0.085), 0.546), (0.2525, Y(0), 0.560), "x", (0.33, 0.85), 0.003)]
    back = box("back", (-W + 0.011, Y(0.005), 0.011), (W - 0.011, Y(0.0002), 0.535), WOOD, bevel=0); grain(back, "z", (0.77, 0.12)); c.append(back)
    for s in (-1, 1):
        for z in (0.095, 0.448):                          # hinges on the outside of the case
            c += [box("leaf", (s * W, Y(0.0690), z - 0.021), (s * (W + 0.0010), Y(0.046), z + 0.021), IRON, bevel=0.0004)] + [rod((s * PIN, Y(INNER), z + a), (s * PIN, Y(INNER), z + b), 0.0030, IRON, 12) for a, b in ((-0.021, -0.0073), (0.0073, 0.021))] + [screw((s * (W + 0.0010), Y(0.0575), z + dz), (s, 0, 0), 0.0028, IRON) for dz in (-0.012, 0.012)]
        c.append(box("catch", (s * 0.006, Y(0.0690), 0.516), (s * 0.026, Y(0.052), 0.534), "plastic-black-satin", bevel=0.0008))
    # a strip of light under the top, at the front, that shines back and down onto the board. It comes on with the doors
    strip = [box("track", (-0.225, f + 0.0015, 0.5262), (0.225, f + 0.0115, 0.5342), "metal-aluminum-satin", bevel=0.0006, role="dynamic"), pipe([(0.224, f + 0.007, 0.531), (0.2335, f + 0.012, 0.531), (0.2335, Y(0.007), 0.530)], 0.0012, "plastic-white", bend=0.004, segments=6, role="dynamic")]
    fuse("led-track", strip, "dynamic"); led = plate([(-0.222, f + 0.0030), (0.222, f + 0.0030), (0.222, f + 0.0100), (-0.222, f + 0.0100)], 0.0022, "lens-led-white", 0.0008, "xy", 0.5242, role="light"); fuse("led", [led], "light"); led["lamp"] = "inside"
    fuse("case", c, "shell"); board(); door(-1); door(1)
