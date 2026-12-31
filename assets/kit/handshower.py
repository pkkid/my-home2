"""A hand shower that rests in a holder on a short wall arm, with a hose that hangs down in one long loop and comes back up."""
from bathkit import *


def handshower(metal, hose, wall, flange, bend, holder, head, face, loop, dark="plastic-charcoal-shell", hose_r=0.0068, spread=0.030, below=0.034, turn=0.0):
    """All points as (y, z). wall: y of the wall. face: direction of the spray. loop: lowest point of the hose."""
    T = lambda n, p, at, d, seg=32, m=metal: turned(n, p, m, segments=seg, at=at, toward=d); V = lambda p, x=0.0: Vector((x, p[0], p[1])); parts = []
    parts.append(T("flange", [(0.0290, 0), (0.0290, 0.0030), (0.0270, 0.0062), (0.0190, 0.0100), (0.0125, 0.0118), (0.0125, 0.0140)], V((wall, flange)), (0, -1, 0)))
    path = spline([(0, wall - 0.004, flange)] + [(0, *b) for b in bend] + [(0, holder[0], holder[1] + 0.022)], 16, closed=False); parts.append(rod("arm", path, 0.0088, metal, 14))
    h, H = V(holder), V(head); up = (H - h).normalized(); f = Vector((0, *face)).normalized(); back = -f; base = H + back * 0.018; d = (Vector(path[-1]) - Vector(path[-2])).normalized()
    parts += [T("nut", [(0.0105, 0), (0.0128, 0.001), (0.0128, 0.013), (0.0105, 0.0145)], Vector(path[-1]) - d * 0.013, d, 8), T("ball", [(0, -0.013), (0.0080, -0.0105), (0.0125, -0.004), (0.0130, 0.0), (0.0125, 0.004), (0.0080, 0.0105), (0, 0.013)], Vector(path[-1]) + d * 0.008, d, 20)]
    # holder: an open ring around the handle and a block that joins it to the ball
    parts.append(T("cup", [(0.0165, -0.014), (0.0182, -0.0125), (0.0195, 0.012), (0.0185, 0.014), (0.0150, 0.014), (0.0135, -0.014), (0.0165, -0.014)], h, up, 24)); parts.append(rod("block", [Vector(path[-1]) + d * 0.010, h * 0.55 + Vector(path[-1]) * 0.45, h - up * 0.002], [0.0095, 0.0098, 0.0100], metal, 12))
    # handle, from below the holder up to the neck of the head
    lo = h - up * below; neck = base - (H - h).normalized() * 0.010; mid = lo * 0.45 + neck * 0.55 + back * 0.004; line = spline([lo, lo * 0.7 + mid * 0.3, mid, neck * 0.75 + mid * 0.25, neck, base + up * 0.022 + f * 0.002], 18, closed=False); L = np.linspace(0, 1, 18)
    parts.append(rod("handle", line, [float(r) for r in np.interp(L, [0, 0.03, 0.1, 0.4, 0.75, 0.9, 1], [0.0085, 0.0112, 0.0118, 0.0135, 0.0128, 0.0140, 0.0110])], metal, 20, angle=60)); parts.append(T("collar", [(0.0095, -0.012), (0.0112, -0.011), (0.0112, 0.0), (0.0100, 0.0015)], lo, -up, 10))
    parts.append(T("cone", [(0.0105, -0.0020), (0.0112, -0.0010), (0.0112, 0.0060), (0.0104, 0.0085), (hose_r + 0.0016, 0.0190), (hose_r + 0.0008, 0.0200), (hose_r - 0.0010, 0.0200)], lo, -up, 24))      # a nut on the handle that holds the hose
    parts.append(T("shell", [(0, -0.0180), (0.0200, -0.0170), (0.0360, -0.0120), (0.0470, -0.0040), (0.0520, 0.0050), (0.0530, 0.0115), (0.0525, 0.0160), (0.0505, 0.0180), (0.0480, 0.0182), (0.0475, 0.0170)], H, f, 48)); parts.append(T("plate", [(0.0476, 0.0168), (0.0340, 0.0176), (0.0330, 0.0170), (0.0315, 0.0176), (0.0180, 0.0180), (0.0170, 0.0174), (0.0155, 0.0180), (0, 0.0182)], H, f, 40, dark))
    noz = []; q = f.to_track_quat("Z", "Y").to_matrix()
    for r, n in ((0.0085, 6), (0.0125, 9), (0.0215, 14), (0.0260, 18), (0.0300, 22), (0.0385, 26), (0.0435, 30)):
        for i in range(n): a = 2 * math.pi * i / n + r * 90; noz.append(q @ Vector((r * math.cos(a), r * math.sin(a), 0.0172)) + H)
    bm = bmesh.new()
    for p in noz:                                           # little rubber nozzles
        x, y = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)); a = [bm.verts.new(p + (x * math.cos(t) + y * math.sin(t)) * 0.00125) for t in (k * math.pi * 2 / 5 for k in range(5))]; b = [bm.verts.new(p + f * 0.0022 + (x * math.cos(t) + y * math.sin(t)) * 0.0008) for t in (k * math.pi * 2 / 5 for k in range(5))]
        for k in range(5): bm.faces.new((a[k], a[(k + 1) % 5], b[(k + 1) % 5], b[k]))
        bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("nozzles"); bm.to_mesh(me); bm.free(); o = add("nozzles", me, "rubber-black" if dark != "rubber-black" else dark, role="dynamic"); smooth(o, 60); parts.append(o)
    # hose: from the handle straight down, around, and up to the arm
    a = lo - up * 0.012; b = Vector(path[-1]) + Vector((0.002, 0.004, -0.004)); low = loop + hose_r; s = spread; y0 = (a.y + b.y) / 2; pts = [a, a - up * 0.03, Vector((-s * 0.10, a.y * 0.6 + y0 * 0.4, a.z - 0.16)), Vector((-s * 0.75, y0 + 0.002, low + 0.34)), Vector((-s * 1.02, y0 + 0.002, low + 0.12)), *[Vector((-s * math.cos(g), y0, low + s - s * math.sin(g))) for g in (math.pi * i / 6 for i in range(7))], Vector((s * 0.98, y0 - 0.002, low + 0.12)), Vector((s * 0.55, y0 - 0.002, low + 0.34)), Vector((s * 0.05, b.y * 0.6 + y0 * 0.4, b.z - 0.20)), Vector((0.012, b.y, b.z - 0.05)), b + Vector((0.004, 0, -0.012))]
    L = spline(pts, 500, closed=False); w = np.cumsum([1 + 7 * (q[2] < low + 0.05) for q in L]); line = [L[int(np.searchsorted(w, k))] for k in np.linspace(w[0], w[-1], 84)]; o = rod("hose", line, hose_r, hose, 10, angle=80); parts.append(o); return fuse("shower", parts, "dynamic")
