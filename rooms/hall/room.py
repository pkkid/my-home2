"""Foyer, both stairs, and the upstairs hall: oak treads and risers, white skirts and fascia, white turned balusters, stained handrails with ball newels."""
from bl.house import *
from bl.house import shell as plain_shell

HALL = ("foyer", "stairs", "hall"); UP, DOWN = HOUSE["stairs"][:2]; TOP, LOW = Z["upper"], Z["basement"]; A = {"atlas": "hall"}
OAK, RAIL, HONEY, FLOORING = "wood-oak-umber", "wood-oak-rail", "wood-oak-rail-honey", "floor-oak-umber-wide"
TAUPE, TEAL, SAGE = "paint-a99c91", "paint-537a85", "paint-93a38f"
RUN = 0.2286; S1, S2 = UP["rise"] / RUN, DOWN["rise"] / RUN                      # how steep the two stairs are
under = lambda x: 1.0 if x > 0.66 else 1.254 + (0.54 - x) * 0.78                 # underside of the upper flight
nose2 = lambda x: 1.254 + UP["rise"] + (0.661 - x) * S1                          # line over the edges of its treads
nose1 = lambda y: UP["rise"] + (y - 1.271) * S1                                  # the same for the first flight
V = Vector


# ---------------------------------------------------------------- walls

def look(room, kind, c, n):
    """The finish of one piece of wall, floor, or ceiling."""
    if kind == "ceiling": return "paint-efede8"
    if kind == "floor": return TEAL if room == "foyer" and c[2] > 3 else FLOORING      # the shelf in front of the dormer window is painted like the wall
    if room == "foyer": return TEAL if n[1] > 0.5 or c[1] < 0.02 or n[0] < -0.5 and c[0] > 1.8 else TAUPE
    if room == "stairs":
        if c[2] < 0 or abs(n[1]) > 0.5 and c[1] > 3.5 and c[2] < under(c[0]): return SAGE
        if n[0] < -0.5 and c[0] > 1.8: return SAGE if c[2] < 1.02 else TEAL
        if n[1] > 0.5: return SAGE
        if n[0] < -0.5 and abs(c[0] - 0.661) < 0.02 and c[2] < 1.26: return "paint-efede8"      # the edge of the ceiling over the lower landing
        if abs(n[1]) < 0.5 and (abs(c[0] - 0.699) < 0.01 or abs(c[0] - 1.779) < 0.01) or n[2] > 0.3: return TRIM      # inner sides and top of the low walls beside the first flight
    return TAUPE


def walls(room):
    by = {}
    for kind in ("floor", "ceiling", "wall"):
        t = split(faces(kind, room), [(2, 0.0), (2, 3.0), (0, 1.79)] if room != "hall" else [])
        if not len(t): continue
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)
        for q, c, m in zip(t, t.mean(1), n):
            by.setdefault((kind, look(room, kind, c, m)), []).append(q)
    for (kind, m), t in by.items(): mesh_of(f"{room}-{kind}-{m}", np.array(t), m, **A)


# ---------------------------------------------------------------- steps

def steps(name, treads, tops, rise, way, across):
    """One flight. way: the direction it climbs, "y" or "-x". across: from and to, sideways."""
    boards, risers = [], []; a, b = across
    for t, z in zip(treads, tops):
        xs, ys = zip(*t)
        if way == "y": lo, hi = min(ys), max(ys); boards.append(((a, lo - 0.028, z - 0.024), (b, hi, z + 0.002))); risers.append(((a, lo - 0.010, z - rise + 0.001), (b, lo, z - 0.023)))
        else: lo, hi = max(xs), min(xs); boards.append(((hi, a, z - 0.024), (lo + 0.028, b, z + 0.002))); risers.append(((lo, a, z - rise + 0.001), (lo + 0.010, b, z - 0.023)))
    return wood(f"{name}-treads", boards, 0.010), wood(f"{name}-risers", risers, 0.001)


def wood(name, parts, bevel, mat=OAK, seed=0):
    """Boards with the grain along them, each from another piece of oak."""
    out = []
    for k, (lo, hi) in enumerate(parts):
        o = box(name, lo, hi, mat, bevel=bevel, **A); d = [abs(q - p) for p, q in zip(lo, hi)]; world_uv(o, along="x" if d[1] > d[0] and d[0] > d[2] else None)
        for l in o.data.uv_layers["UVMap"].data: l.uv = l.uv + V(((k + seed) * 0.377 % 1, (k + seed) * 0.271 % 1))
        out.append(o)
    return join(name, out)


def board(name, outline, axis, at, thick, mat=TRIM, bevel=0.003):
    """A flat board of any outline standing against a wall. outline: [(along, up)], axis: 0 for a face across x, 1 for one across y. at: where its back is, thick: how far it stands out, with its sign."""
    bm = bmesh.new(); P = lambda u, z, d: (at + d, u, z) if axis == 0 else (u, at + d, z)
    a = [bm.verts.new(P(u, z, 0)) for u, z in outline]; b = [bm.verts.new(P(u, z, thick)) for u, z in outline]; bm.faces.new(a); bm.faces.new(b[::-1]); n = len(a)
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v in b for v in e.verts)], offset=bevel, segments=2, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **A); harden(o, 40); return o


def along(name, profile, path, side, mat, grain=0.0, **kw):
    """Runs a closed profile [(sideways, up)] along a path that stays in one upright plane. side: the horizontal direction across it. The profile turns with the slope."""
    P = [V(p) for p in path]; side = V(side); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); su, sv = material_spec(mat).get("size_m", [1, 1]); rings = []; run = [0.0]; round_ = run_length([*profile, profile[0]]); n = len(profile)
    for p, q in zip(P, P[1:]): run.append(run[-1] + (q - p).length)
    for i, p in enumerate(P):
        a = (P[i] - P[i - 1]).normalized() if i else (P[1] - P[0]).normalized(); b = (P[i + 1] - P[i]).normalized() if i < len(P) - 1 else a; na, nb = side.cross(a), side.cross(b); m = (na + nb).normalized(); m /= max(m.dot(na), 0.5)
        if m.z < -0.2: m = -m
        rings.append([bm.verts.new(p + side * u + m * v) for u, v in profile])
    for k, (A_, B_) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new((A_[i], B_[i], B_[j], A_[j]))
            for l, (u, v) in zip(f.loops, ((run[k], round_[i]), (run[k + 1], round_[i]), (run[k + 1], round_[i + 1]), (run[k], round_[i + 1]))): l[uv].uv = (u / su + grain, v / sv + grain * 1.7)
    for r in (rings[0], rings[-1]): bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); harden(o, 40); return o


# ---------------------------------------------------------------- railings

HALF = [(0.0, 0.0), (0.019, 0.0), (0.021, 0.004), (0.021, 0.014), (0.026, 0.020), (0.0305, 0.030), (0.031, 0.040), (0.0275, 0.050), (0.019, 0.0575), (0.009, 0.0605), (0.0, 0.061)]
GRIP = HALF + [(-u, v) for u, v in HALF[-2:0:-1]]; H = 0.061                      # a common handrail: narrow foot, rounded grip. The path is its underside
CAPS = [(-0.041, 0.0), (0.041, 0.0), (0.041, 0.006), (0.038, 0.012), (0.036, 0.018), (0.033, 0.022), (-0.033, 0.022), (-0.036, 0.018), (-0.038, 0.012), (-0.041, 0.006)]      # the molded board the balusters stand on
GROW = 0.0855; SIDE, END = 3.607, -0.300                                      # the short railing beside the last steps: its middle, and the wall it ends at


def rail(path, side, mat=RAIL, grain=0.0): return along("rail", GRIP, path, side, mat, grain, role="dynamic")


def baluster(x, y, z0, z1, lean=(0, 0)):
    """Square below, turned above. lean: how the board under it rises along x and y; the square end is cut to it and hides in the board."""
    h = z1 - z0; q = 0.0155; foot = box("baluster", (x - q, y - q, z0 - 0.02), (x + q, y + q, z0 + 0.175), TRIM, bevel=0.002, role="dynamic")
    prof = [(0.0, 0.170), (0.0150, 0.174), (0.0125, 0.182), (0.0095, 0.186), (0.0140, 0.192), (0.0150, 0.199), (0.0140, 0.206), (0.0098, 0.212), (0.0092, 0.220), (0.0128, 0.227), (0.0140, 0.236), (0.0146, 0.290), (0.0135, 0.42), (0.0108, h - 0.10), (0.0095, h + 0.004)]
    t = lathe("baluster", prof, TRIM, segments=12, role="dynamic"); t.data.transform(Matrix.Translation((x, y, z0))); return join("baluster", [foot, t])


def newel(x, y, z0, hand, low=0.22):
    """z0: what it stands on, hand: the middle of the block that the rail runs into. A ball on top."""
    q = 0.0415; b0, b1 = hand - 0.075, hand + 0.070; z = z0 + low; h = b0 - z; out = [box("newel", (x - q, y - q, z0), (x + q, y + q, z), RAIL, bevel=0.004, role="dynamic"), box("newel", (x - q, y - q, b0), (x + q, y + q, b1), RAIL, bevel=0.005, role="dynamic")]
    shaft = [(0.041, z - 0.002), (0.039, z + 0.006), (0.031, z + 0.013), (0.029, z + 0.018), (0.0345, z + 0.024), (0.036, z + 0.031), (0.0335, z + 0.038), (0.0275, z + 0.045), (0.0265, z + 0.060), (0.0305, z + 0.090), (0.0318, z + 0.15), (0.0300, z + h * 0.55), (0.0262, b0 - 0.095), (0.0262, b0 - 0.080), (0.0318, b0 - 0.074), (0.0325, b0 - 0.066), (0.0290, b0 - 0.060), (0.0272, b0 - 0.050), (0.0275, b0 - 0.030), (0.0335, b0 - 0.022), (0.0385, b0 - 0.010), (0.0400, b0 + 0.002)]
    c = b1 + 0.054; R = 0.0375; ball = [(0.039, b1 - 0.003), (0.037, b1 + 0.005), (0.027, b1 + 0.010), (0.0215, b1 + 0.015), (0.0205, b1 + 0.0195)] + [(R * math.cos(math.radians(a)), c + R * math.sin(math.radians(a))) for a in (-52, -38, -24, -10, 4, 18, 32, 46, 60, 74)] + [(0, c + R)]
    for prof in (shaft, ball):
        o = lathe("newel", prof, RAIL, segments=24, role="dynamic"); o.data.transform(Matrix.Translation((x, y, 0))); out.append(o)
    for k, o in enumerate(out):
        world_uv(o, along="x")
        for l in o.data.uv_layers["UVMap"].data: l.uv = l.uv + V((x * 1.3 + k * 0.21, y * 1.7 + k * 0.33))
    return join("newel", out)


def rosette(x, y, z, n, mat=RAIL):
    """The round plate where a rail meets a wall. n: out of the wall."""
    o = lathe("rosette", [(0, 0), (0.054, 0), (0.054, 0.006), (0.050, 0.012), (0.045, 0.014), (0.043, 0.020), (0.038, 0.023), (0, 0.023)], mat, segments=32, role="dynamic"); o.data.transform(Matrix.Translation((x, y, z)) @ V((0, 0, 1)).rotation_difference(V(n)).to_matrix().to_4x4()); world_uv(o); return o


def between(a, b, gap=0.112):
    """Even places between two posts."""
    n = max(1, round(abs(b - a) / gap)); return [a + (b - a) * (i + 1) / (n + 1) for i in range(n)]


def railings():
    out = []; XL, XR, Y2, YH = 0.674, 1.804, 2.446, 2.454; cap1 = lambda y: nose1(y) + 0.030 + 0.022; cap2 = lambda x: nose2(x) + 0.045 + 0.022; land = 1.284 + 0.022; hallcap = TOP + 0.045
    r1 = lambda y: 1.012 + (y - 1.234) * S1; level = 2.112                       # undersides of the handrails: first flight, landing
    hall = 3.577; r2 = lambda x: hall - 0.02 - (x + 0.711) * S1
    # First flight, both sides
    for x in (XL, XR):
        out += [newel(x, 1.228, 0.0, r1(1.228) + 0.030)] + [baluster(x, y, cap1(y), r1(y) + 0.006) for y in between(1.27, 2.42)]
    out.append(rail([(XR, 1.262, r1(1.262)), (XR, 2.412, r1(2.412))], (1, 0, 0), grain=0.13))
    # Foyer side: at the landing the rail turns up beside the newel and runs into it
    ye = 2.335; zt = r2(XL) + 0.012; bend = [(XL, 1.262, r1(1.262)), (XL, ye - 0.10, r1(ye - 0.10)), (XL, ye - 0.055, r1(ye - 0.055) + 0.004), (XL, ye - 0.025, r1(ye - 0.025) + 0.016), (XL, ye - 0.008, r1(ye) + 0.040), (XL, ye, r1(ye) + 0.085)]
    bend += [(XL, ye + 0.003, zt - 0.06), (XL, ye + 0.012, zt - 0.028), (XL, ye + 0.032, zt - 0.007), (XL, ye + 0.060, zt), (XL, Y2 - 0.036, zt)]; out.append(rail(bend, (1, 0, 0), grain=0.41))
    # Landing toward the great room
    out += [newel(XR, 2.446, land, level + 0.034), rail([(XR, 2.482, level), (XR, 3.556, level)], (1, 0, 0), grain=0.57), rosette(XR, 3.575, level + 0.030, (0, -1, 0))] + [baluster(XR, y, land, level + 0.006) for y in between(2.488, 3.575)]
    # Upper flight, foyer side
    out += [newel(XL, Y2, land - 0.022, r2(XL) + 0.034), rail([(XL - 0.036, Y2, r2(XL - 0.036)), (-0.672, Y2, r2(-0.672))], (0, 1, 0), grain=0.23)] + [baluster(x, Y2, cap2(x), r2(x) + 0.006) for x in between(XL - 0.04, -0.67)]
    # Upstairs, over the foyer, and the short piece at the top of the stairs
    out += [newel(-0.711, YH, hallcap - 0.03, hall + 0.032), rail([(-0.750, YH, hall), (-1.753, YH, hall)], (0, 1, 0), grain=0.71), rosette(-1.772, YH, hall + 0.030, (1, 0, 0))] + [baluster(x, YH, hallcap, hall + 0.006) for x in between(-0.753, -1.772)]
    out += [newel(-0.711, SIDE, hallcap - 0.03, hall + 0.032), rail([(-0.672, SIDE, hall), (END + 0.002, SIDE, hall)], (0, 1, 0), grain=0.83)] + [baluster(x, SIDE, hallcap, hall + 0.006) for x in between(-0.672, END, 0.095)]
    # Foyer floor, along the opening of the basement stairs
    well = 0.862; out += [rail([(-0.672, 2.402, well), (0.630, 2.402, well)], (0, 1, 0), grain=0.37), rosette(0.649, 2.402, well + 0.030, (-1, 0, 0))] + [baluster(x, 2.402, 0.058, well + 0.006) for x in between(-0.675, 0.649)]
    # Oak rails on the walls of the basement stairs, on nickel brackets
    top, foot = -0.62, 0.62; z = lambda x: 0.855 - (x + 0.772) * S2; q = 3.575 - 0.068; out.append(rail([(top, q, z(top)), (foot, q, z(foot))], (0, 1, 0), HONEY, 0.3))
    zl = LOW + 6 * DOWN["rise"]; w = lambda y: zl + 0.875 + (y - 2.423) * S2; out.append(rail([(0.668, 1.36, w(1.36)), (0.668, 2.40, w(2.40))], (1, 0, 0), HONEY, 0.6))
    for p, n in [((x, 3.575, z(x)), (0, -1, 0)) for x in (-0.45, 0.42)] + [((0.600, y, w(y)), (1, 0, 0)) for y in (1.52, 2.26)]:
        p, n = V(p), V(n); arm = tube("bracket", [p + n * 0.002 - V((0, 0, 0.060)), p + n * 0.040 - V((0, 0, 0.056)), p + n * 0.066 - V((0, 0, 0.030)), p + n * 0.068 + V((0, 0, 0.002))], [0.006] * 4, "metal-nickel-brushed", segments=10, role="dynamic")
        cup = lathe("bracket", [(0, 0), (0.030, 0), (0.030, 0.003), (0.024, 0.006), (0.009, 0.009), (0, 0.010)], "metal-nickel-brushed", segments=24, role="dynamic"); cup.data.transform(Matrix.Translation(p - V((0, 0, 0.060))) @ V((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()); out += [arm, cup]
    o = join("railings", out); o["role"] = "dynamic"; o["zone"] = "hall"


# ---------------------------------------------------------------- white boards

def trim():
    w = 0.014; band = 0.20; y0, y1 = 1.271, 2.414
    # Both sides of the first flight: a sloped band with an upright foot, level along the landing on the great room side
    for at, out, end in ((0.649, -1, 2.423), (1.829, 1, 3.575)):
        t = lambda y: nose1(min(y, y1)) + 0.030; o = [(y0, 0.0), (y0 + band / S1 * 0.55, 0.0), (y1, t(y1) - band * 1.28), (end, t(y1) - band * 1.28), (end, t(y1)), (y1, t(y1)), (y0, t(y0))]
        board("stair-band", o if end > 3 else [p for p in o if p[0] <= y1] , 0, at, out * w)
        lip = [(y0, t(y0) - 0.034), (y0, t(y0) - 0.012), (y1, t(y1) - 0.012)] + ([(end, t(y1) - 0.012), (end, t(y1) - 0.030)] if end > 3 else []) + [(y1, t(y1) - 0.034)]; board("stair-band-lip", lip, 0, at + out * w, out * 0.008, bevel=0.0025)
        x = 0.674 if at < 1 else 1.804; path = [(x, y0 - 0.004, t(y0 - 0.004)), (x, y1, t(y1))] + ([(x, 3.575, t(y1))] if end > 3 else [(x, 2.488, t(y1))]); along("stair-cap", CAPS, path, (1, 0, 0), TRIM, role="shell", **A)
    # Upper flight toward the foyer, and on along the edge of the hall floor
    a, b = 0.661, -0.711; n = nose2; y = 2.423; face = [(a, 1.254 - 0.03), (a, n(a) + 0.045), (b, n(b) + 0.045), (-1.772, TOP + 0.023), (-1.772, TOP - 0.252), (b, TOP - 0.252), (b + 0.02, TOP - 0.252), (a - 0.18, n(a - 0.18) - 0.265)]
    board("stair-fascia", face, 1, y, -w); board("stair-fascia-lip", [(a, n(a) + 0.010), (a, n(a) + 0.034), (b, n(b) + 0.034), (-1.772, TOP + 0.014), (-1.772, TOP - 0.008), (b, n(b) + 0.010)], 1, y - w, -0.008, bevel=0.0025)
    board("stair-curb", [(a, n(a) - 0.12), (a, n(a) + 0.045), (b, n(b) + 0.045), (b, n(b) - 0.12)], 1, y + 0.046, -0.046, bevel=0.001)      # what the treads end at
    along("stair-cap-2", CAPS, [(0.640, 2.446, n(0.640) + 0.045), (b + 0.01, 2.446, n(b + 0.01) + 0.045)], (0, 1, 0), TRIM, role="shell", **A)
    bars("hall-curb", [((-1.772, 2.423, TOP), (-0.672, 2.487, TOP + 0.025)), ((-0.748, 3.575, TOP - 0.004), (END, 3.639, TOP + 0.025))], TRIM, bevel=0.003, **A)
    along("hall-cap", CAPS, [(-1.772, 2.454, TOP + 0.023), (-0.668, 2.454, TOP + 0.023)], (0, 1, 0), TRIM, role="shell", **A); along("hall-cap-2", CAPS, [(-0.755, SIDE, TOP + 0.023), (END, SIDE, TOP + 0.023)], (0, 1, 0), TRIM, role="shell", **A)
    # Skirts on the walls: upper flight, then both flights to the basement
    board("skirt-up", [(0.700, 1.254), (0.700, n(0.700) + 0.055), (END, n(END) + 0.055), (END, TOP + 0.024), (-0.711, TOP + 0.024), (-0.711, n(-0.711) - 0.25), (0.55, 1.254)], 1, 3.575, -w)      # past the end of the wall it covers the edge of the hall floor
    zl = LOW + 6 * DOWN["rise"]; m = lambda x: zl + DOWN["rise"] + (0.600 - x) * S2; k = lambda y: LOW + DOWN["rise"] + (y - 1.280) * S2
    for at, out, x in ((3.575, -1, -0.772), (2.423, 1, -0.690)): board("skirt-down", [(0.640, zl), (0.640, m(0.640) + 0.055), (x, m(x) + 0.055), (x, m(x) - 0.25), (0.50, zl)], 1, at, out * w)
    for at, out in ((1.829, -1), (0.600, 1)): board("skirt-low", [(1.280, LOW), (1.280, LOW + 0.13), (1.31, k(1.31) + 0.060), (2.423, k(2.423) + 0.060), (2.423, k(2.423) - 0.26), (1.40, LOW)], 0, at, out * w)
    prof = [(0, 0), (w, 0), (w, 0.114), (w * 0.75, 0.122), (w * 0.4, 0.127), (0, 0.130)]
    sweep("landing-baseboard", prof, [(0.661, 3.575, 1.254), (1.779, 3.575, 1.254)][::-1], TRIM, **A); sweep("lower-landing-baseboard", prof, [(1.829, 2.423, zl), (1.829, 3.575, zl), (0.600, 3.575, zl)], TRIM, **A)
    # A white curb along the opening in the foyer floor, and the post at its corner, under the end of the hall
    bars("well-curb", [((-0.690, 2.372, 0.0), (0.649, 2.432, 0.036)), ((-0.690, 2.420, -0.24), (0.600, 2.434, 0.004))], TRIM, bevel=0.003, **A); along("well-cap", CAPS, [(-0.690, 2.402, 0.036), (0.649, 2.402, 0.036)], (0, 1, 0), TRIM, role="shell", **A)
    box("post", (-0.790, 2.385, 0.0), (-0.675, 2.500, TOP - 0.25), TAUPE, bevel=0.004, **A); sweep("post-baseboard", prof, [(-0.790, 2.385, 0), (-0.675, 2.385, 0), (-0.675, 2.500, 0), (-0.790, 2.500, 0)][::-1], TRIM, closed=True, **A)


def shell(C):
    for r in HALL: walls(r)
    T, D, k, q = UP["treads"], DOWN["treads"], UP["landing"], DOWN["rise"]; r = UP["rise"]
    steps("up-1", T[:k - 1], [r * (i + 1) for i in range(k - 1)], r, "y", (0.699, 1.779)); steps("up-2", T[k:], [r * (i + 1) for i in range(k, len(T))], r, "-x", (2.468, 3.575))
    steps("down-1", D[:k - 1], [LOW + q * (i + 1) for i in range(k - 1)], q, "y", (0.600, 1.829)); steps("down-2", D[k:], [LOW + q * (i + 1) for i in range(k, len(D))], q, "-x", (2.423, 3.575))
    # The landings are laid with planks. Each has the edge of a tread and a riser under it, and so have the two floors that the stairs end at
    zu, zl = r * k, LOW + q * k; planks = []
    for x0, x1, z in ((0.661, 1.779, zu), (0.600, 1.829, zl)): planks.append(box("landing", (x0, 2.46, z - 0.01), (x1, 3.575, z + 0.002), FLOORING, bevel=0, **A)); world_uv(planks[-1])
    join("landings", planks)
    wood("landing-noses", [((0.699, 2.386, zu - 0.024), (1.779, 2.470, zu + 0.002)), ((0.600, 2.395, zl - 0.024), (1.829, 2.470, zl + 0.002)), ((-0.780, 2.468, TOP - 0.024), (-0.683, 3.575, TOP + 0.002)), ((-0.850, 2.500, -0.024), (-0.744, 3.575, 0.002))], 0.010, seed=20)
    wood("landing-risers", [((0.699, 2.404, zu - r), (1.779, 2.414, zu - 0.023)), ((0.600, 2.413, zl - q), (1.829, 2.423, zl - 0.023)), ((-0.711, 2.468, TOP - r), (-0.701, 3.575, TOP - 0.023)), ((-0.772, 2.423, -q), (-0.762, 3.575, -0.023))], 0.001, seed=30)
    trim(); railings()
    baseboards("foyer", "hall", 0.13, gaps=[(0.640, 1.271, 1.840, 1.271), (0.661, 1.2, 0.661, 2.45), (-0.80, 2.423, 0.70, 2.423), (-0.772, 2.40, -0.772, 3.60), (-0.86, 0.03, 0.86, 0.03)])
    edge = ROOMS["hall"]["floor"]; baseboards("hall", "hall", 0.13, gaps=[(-1.80, 2.423, -0.70, 2.423), (-0.711, 2.42, -0.711, 3.60), (-0.75, 3.575, END, 3.575)])
    return HALL
