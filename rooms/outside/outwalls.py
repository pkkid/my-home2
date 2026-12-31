"""The walls of the house from outside: vinyl siding, brick below at the front, corner boards, casings, shutters, foundation, and the chimney."""
from outkit import *
from bl.house import HOUSE, OPENINGS, Z, faces

SIDING, BRICKS, BRICK2, TRIM, CONCRETE, SHUTTER = "siding-vinyl-white", "brick-red-mixed", "brick-fireplace", "vinyl-trim-white", "concrete-slab-gray", "paint-black-wood"
LAP = dict(pitch=0.102, bottom=-0.216, deep=0.014); BOARD = 0.026      # how far trim stands out of the measured wall
LOW, CAP = -0.012, 1.17                                                  # where siding starts, and the top of the brick
OUT = dict(atlas="outside")


def board(s, F, a0, a1, u0, u1, out=BOARD, base=0.0, c=0.003, skip="z", size=(0.512, 0.512)):
    """A flat trim board on a wall."""
    s.block((a0, u0, base), (a1, u1, out), lambda p: F(p.x, p.y, p.z), chamfer=c, skip=skip, size=size)


def casing(s, F, a0, a1, u0, u1, w=0.09, sill=True, head=0.0, foot=True):
    """Flat boards around an opening, the bottom one a sloped sill that stands out a little."""
    board(s, F, a0 - w, a0, u0, u1); board(s, F, a1, a1 + w, u0, u1); board(s, F, a0 - w, a1 + w, u1, u1 + w)
    if head: board(s, F, a0 - w - 0.02, a1 + w + 0.02, u1 + w, u1 + w + head, out=0.045)      # a small crown over it that throws the rain off
    if foot: board(s, F, a0 - w, a1 + w, u0 - w * 0.8, u0, out=BOARD if not sill else 0.030)
    if sill: board(s, F, a0 - w, a1 + w, u0 - 0.024, u0 + 0.002, out=0.052, c=0.005)


def corner(s, x, y, sx, sy, z0, z1, w=0.09):
    """Two boards that meet on an outside corner of the house. sx, sy: the way out."""
    t = BOARD; q = lambda a, b: (min(a, b), max(a, b)); X, Y = q(x - sx * w, x + sx * t), q(y, y + sy * t); s.block((X[0], Y[0], z0), (X[1], Y[1], z1), chamfer=0.004, size=(0.512, 0.512))
    X, Y = q(x, x + sx * t), q(y - sy * w, y); s.block((X[0], Y[0], z0), (X[1], Y[1], z1), chamfer=0.004, skip="Y" if sy > 0 else "y", size=(0.512, 0.512))


def shutter(s, F, a, u0, u1, w):
    """Two raised panels in a frame, 28 mm thick, with a screw near each corner."""
    size = (0.5, 0.5); jit = (a * 3.1 % 0.5, u0 * 1.7 % 0.5); a0, a1 = a - w / 2, a + w / 2; mid, st, rail = u0 + (u1 - u0) * 0.52, 0.055, 0.075; top = 0.046; low = 0.034
    s.block((a0, u0, 0.018), (a1, u1, 0.020), lambda p: F(*p), size=size, at=jit, skip="Z", turn=True)
    def ring(r0, e0, r1, e1):                                       # a frame of four faces between two rectangles
        P = lambda r, e: [F(r[0], r[1], e), F(r[2], r[1], e), F(r[2], r[3], e), F(r[0], r[3], e)]; Q = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]; A, B, qa, qb = P(r0, e0), P(r1, e1), Q(r0), Q(r1)
        for i in range(4): j = (i + 1) % 4; s.face([A[i], A[j], B[j], B[i]], [((q[1] + jit[0]) / 0.5, (q[0] + jit[1]) / 0.5) for q in (qa[i], qa[j], qb[j], qb[i])])
        return B, qb
    full = (a0, u0, a1, u1); ring(full, 0.020, full, top - 0.003); cut = (a0 + 0.003, u0 + 0.003, a1 - 0.003, u1 - 0.003); ring(full, top - 0.003, cut, top)
    P1, P2 = (a0 + st, u0 + rail, a1 - st, mid - rail / 2), (a0 + st, mid + rail / 2, a1 - st, u1 - rail); flat = lambda pts: s.face([F(x, u, top) for x, u in pts], [((u + jit[0]) / 0.5, (x + jit[1]) / 0.5) for x, u in pts])
    flat([(cut[0], cut[1]), (cut[2], cut[1]), (cut[2], P1[1]), (cut[0], P1[1])]); flat([(cut[0], P1[3]), (cut[2], P1[3]), (cut[2], P2[1]), (cut[0], P2[1])]); flat([(cut[0], P2[3]), (cut[2], P2[3]), (cut[2], cut[3]), (cut[0], cut[3])])
    for P in (P1, P2):
        flat([(cut[0], P[1]), (P[0], P[1]), (P[0], P[3]), (cut[0], P[3])]); flat([(P[2], P[1]), (cut[2], P[1]), (cut[2], P[3]), (P[2], P[3])]); g = lambda r, d: (r[0] + d, r[1] + d, r[2] - d, r[3] - d)
        ring(P, top, g(P, 0.006), low); ring(g(P, 0.006), low, g(P, 0.013), low); B, q = ring(g(P, 0.013), low, g(P, 0.048), top - 0.002); s.face(B, [((v[1] + jit[0]) / 0.5, (v[0] + jit[1]) / 0.5) for v in q])
    for x in (a0 + 0.028, a1 - 0.028):
        for u in (u0 + 0.045, u1 - 0.045): s.block((x - 0.006, u - 0.006, top), (x + 0.006, u + 0.006, top + 0.003), lambda p: F(*p), chamfer=0.0025, skip="z", size=size)


def rowlock(s, mortar, F, a0, a1, top, rnd, ends="", deep=0.018, proud=0.052, size=(2.04, 2.01)):
    """The course of bricks on edge that closes the brick at the top. They lean a little, so water runs off."""
    n = max(1, round((a1 - a0) / 0.067)); step = (a1 - a0) / n; W, H = BRICK
    mortar.block((a0 + 0.002, top - 0.094, 0.0), (a1 - 0.002, top - 0.007, proud - 0.007), lambda p: F(p.x, p.y, p.z), size=(2, 2), skip="z")
    for i in range(n):
        x0, x1 = a0 + i * step + 0.0045, a0 + (i + 1) * step - 0.0045; r = rnd.randrange(30); c = rnd.randrange(10); u, v = (c + (0 if r % 2 else 0.5)) * W + rnd.uniform(0.022, 0.05), r * H + 0.0115; j = rnd.uniform(-0.0012, 0.0012)
        s.block((x0, 0, -0.03), (x1, 0.092, proud + j), lambda p, j=j: F(p.x, top - 0.092 + p.y - max(p.z, 0) * 0.12 + 0.002, p.z), chamfer=0.0035, skip="z", size=(size[0], size[1] * 1.3), turn=True, at=(u + 0.018, v * 1.3 - x0))


def brick_part(s, F, tris, a0, a1, u0, u1, proud, size, move, bond=0.0, more=()):
    if u1 - u0 < 0.02 or a1 - a0 < 0.02: return
    far = 9; bricks(s, Region(tris, F, more=more, without=[[(-30, -far), (a0, -far), (a0, far), (-30, far)], [(a1, -far), (30, -far), (30, far), (a1, far)]]), u0, u1, proud, size, move, bond)


def build():
    W = faces("outside", ""); rnd = random.Random(7); side, trim, dark, red, conc = Sheet(), Sheet(), Sheet(), Sheet(), Sheet(); caps, tin = Sheet(), Sheet()
    N = {"x": (1, 0, 0), "y": (0, 1, 0)}
    def region(axis, value, sgn, **kw): F = wall(axis, value, sgn); return Region(coplanar(W, tuple(sgn * v for v in N[axis]), sgn * value), F, **kw)
    def lap(r, u0=LOW, u1=9, **kw): siding(side, r, u0, u1, LAP["pitch"], LAP["bottom"], LAP["deep"], rnd, **kw)
    def base(r, u0, u1):                                         # concrete between the ground and the siding
        for a, b, spans in r.rows(u0, u1):
            for l0, l1, r0, r1 in spans: conc.face([r.F(l0, a, 0.002), r.F(r0, a, 0.002), r.F(r1, b, 0.002), r.F(l1, b, 0.002)], [((q + 0.7) / 2, v / 2) for q, v in ((l0, a), (r0, a), (r1, b), (l1, b))])

    # ------------------------------------------------ front
    up = region("y", -0.665, -1); lap(up); Fu = up.F; low = region("y", -0.085, -1); Ff = low.F; lowT = coplanar(W, (0, -1, 0), 0.085)
    door, dine = OPENINGS["front-doors"], OPENINGS["dining-window"]; d0, d1 = -0.915 - 0.09, 0.915 + 0.09; w0, w1 = 4.28 - 1.53 - 0.09, 4.28 + 1.53 + 0.09; sill = 0.73
    left, right = -8.102 - 0.02, 6.756 + 0.02; G = [(-7.66 - 0.09, -5.22 + 0.09), (-4.94 - 0.09, -2.5 + 0.09)]                    # garage doors with their boards
    HEAD = Z["garage"] + OPENINGS["garage-overhead-left"]["top"]
    box = lambda a0, a1, u0, u1: [(a0, u0), (a1, u0), (a1, u1), (a0, u1)]
    lap(Region(lowT, Ff, without=[box(-9, d0, -1, CAP - 0.004), box(d1, w0, -1, CAP - 0.004), box(w0, w1, -1, 0.76), box(w1, 9, -1, CAP - 0.004), box(G[0][0], G[1][1], -1, HEAD), box(d0, d1, -1, 2.0)]), LOW)
    P, S = 0.020, material_spec(BRICKS)["size_m"]; bottom, crown = -0.54, CAP - 0.092
    ends = lambda a, b: [box(a, b, bottom - 0.1, CAP)]              # the brick reaches a little past the corner of the house
    brick_part(red, Ff, lowT, left, G[0][0], bottom, crown, P, S, (2, 1), bond=-left, more=ends(left, -8.0)); brick_part(red, Ff, lowT, G[1][1], d0, bottom, crown, P, S, (1, 5)); brick_part(red, Ff, lowT, d0, d1, bottom, -0.066, P, S, (4, 9))
    brick_part(red, Ff, lowT, d1, w0, bottom, crown, P, S, (5, 3)); brick_part(red, Ff, lowT, w0, w1, bottom, sill - 0.092, P, S, (9, 3)); brick_part(red, Ff, lowT, w1, right, bottom, crown, P, S, (13, 3), bond=-right, more=ends(6.7, right))
    for a0, a1, top in ((left - 0.02, G[0][0], CAP), (G[1][1], d0, CAP), (d1, w0, CAP), (w0, w1, sill), (w1, right + 0.02, CAP)): rowlock(caps, conc, Ff, a0, a1, top, rnd)
    for x, s_ in ((right, 1), (left, -1)):                         # and turns it by half a brick
        F = wall("x", x, s_); y = (-0.105, 0.0) if s_ > 0 else (0.0, 0.105); q = box(*y, bottom - 0.1, CAP); bricks(red, Region(np.zeros((0, 3, 3)), F, more=[q]), bottom, crown, 0.0, S, (3, 4), bond=0.207 if s_ > 0 else -0.003)
        rowlock(caps, conc, F, *((-0.085, 0.0) if s_ > 0 else (0.0, 0.085)), CAP, rnd, proud=0.018)
    for x in (w0, w1):                                             # where the brick steps down under the dining window
        s_ = 1 if x == w0 else -1; F = wall("x", x, s_); y = (-0.105, -0.085) if s_ > 0 else (0.085, 0.105); red.face([F(y[0], sill - 0.1), F(y[1], sill - 0.1), F(y[1], crown), F(y[0], crown)], [(0.05 + i * 0.01, 0.0065 + 0.0 * j + (k * 0.2)) for i, j, k in ((0, 0, 0), (1, 0, 0), (1, 1, 1), (0, 1, 1))])

    # ------------------------------------------------ the other walls
    gl = region("x", -8.102, -1); lap(Region(coplanar(W, (-1, 0, 0), 8.102), gl.F, without=[box(0.0, 0.2, -1, CAP - 0.004)])); base(gl, -0.8, LOW + 0.004); back = region("y", 6.345, 1); lap(back); base(back, -0.8, LOW + 0.004)
    ll = region("x", -5.575, -1); lap(ll, 0.192); base(ll, -0.8, 0.196)
    lb = region("y", 11.249, 1); lap(lb, 0.6); lo = region("y", 10.93, 1); cellar = [(2.72 - 0.28, 0.12), (2.72 + 0.28, 0.12), (2.72 + 0.28, 0.6), (2.72 - 0.28, 0.6)]; lo2 = region("y", 10.93, 1, without=[cellar]); lap(lo2, 0.09); base(lo, -0.8, 0.094)
    lap(region("x", 0.275, 1)); fam = region("y", 10.548, 1); lap(fam); base(fam, -0.8, LOW + 0.004)
    rg = region("x", 6.756, 1); lap(Region(coplanar(W, (1, 0, 0), 6.756), rg.F, without=[box(-0.2, 0.0, -1, CAP - 0.004)])); base(rg, -0.8, LOW + 0.004)
    nf = region("y", 3.255, -1); lap(nf); base(nf, -0.8, LOW + 0.004); nb = region("y", 7.215, 1); lap(nb); base(nb, -0.8, LOW + 0.004); nr = region("x", 9.41, 1); lap(nr); base(nr, -0.8, LOW + 0.004)
    lap(region("x", 5.355, -1), seams=False); lap(region("y", 7.268, 1), seams=False)

    # ------------------------------------------------ boards
    for x, y, sx, sy, z0, z1 in ((-5.575, -0.665, -1, -1, 2.36, 4.92), (6.756, -0.665, 1, -1, 2.36, 4.92), (6.756, -0.085, 1, -1, CAP - 0.02, 2.39), (-8.102, -0.085, -1, -1, CAP - 0.02, 2.36), (-8.102, 6.345, -1, 1, LOW - 0.01, 2.36), (-5.575, 11.249, -1, 1, 0.585, 3.24), (0.275, 11.249, 1, 1, 0.585, 3.24),
                                (-5.575, 10.93, -1, 1, 0.08, 0.60), (6.756, 10.548, 1, 1, LOW - 0.01, 2.34), (9.41, 3.255, 1, -1, LOW - 0.01, 2.30), (9.41, 7.215, 1, 1, LOW - 0.01, 2.30), (5.355, 7.268, -1, 1, 3.70, 4.64), (6.756, 7.268, 1, 1, 3.62, 4.64), (6.756, 6.345, 1, 1, 4.8, 4.9)): corner(trim, x, y, sx, sy, z0, z1)
    board(trim, Fu, -5.575 - 0.0, 6.756, 2.352, 2.455, base=-0.012)                       # the edge of the overhang
    for F, a0, a1, z in ((lb.F, -0.275, 5.575, 0.585),): board(trim, F, a0, a1, z, z + 0.022, out=0.020)
    # the soft corner where two walls meet
    for x, y, sx, sy, z0, z1 in ((6.756, 3.255, 1, -1, LOW, 2.3), (6.756, 7.215, 1, 1, LOW, 2.3), (-5.575, 6.345, -1, 1, LOW, 2.36), (5.355, 6.345, -1, 1, 3.95, 4.9), (0.275, 10.548, 1, 1, LOW, 2.3)): trim.block((min(x, x + sx * 0.024), min(y, y + sy * 0.024), z0), (max(x, x + sx * 0.024), max(y, y + sy * 0.024), z1), chamfer=0.004, size=(0.512, 0.512))

    # ------------------------------------------------ openings
    def span(o, s_=None): z = Z[o["level"]]; return o["center"], o["width"] / 2, z + o["bottom"], z + o["top"]
    for id in ("bedroom-b-window", "office-window", "primary-window"): c, h, z0, z1 = span(OPENINGS[id]); casing(trim, Fu, c[0] - h, c[0] + h, z0, z1)
    c, h, z0, z1 = span(dine); casing(trim, Ff, c[0] - h, c[0] + h, z0, z1, foot=False); board(trim, Ff, c[0] - h - 0.10, c[0] + h + 0.10, sill - 0.004, z0 - 0.02, out=0.034)
    for id, w, head, F in (("living-window-left", 0.08, 0, lb.F), ("living-window-right", 0.08, 0, lb.F), ("half-bath-window", 0.06, 0, fam.F), ("hall-bath-window", 0.06, 0, back.F), ("family-slider", 0.10, 0.032, fam.F), ("nook-deck-door", 0.05, 0.02, nb.F)):
        c, h, z0, z1 = span(OPENINGS[id]); door_ = "door" in OPENINGS[id]["kind"]; casing(trim, F, -c[0] - h, -c[0] + h, z0, z1, w, sill=not door_, head=head, foot=not door_)
    c, h, z0, z1 = span(OPENINGS["bedroom-a-window"]); casing(trim, ll.F, -c[1] - h, -c[1] + h, z0, z1, 0.065)
    c, h, z0, z1 = span(OPENINGS["nook-casements"]); casing(trim, nr.F, c[1] - h, c[1] + h, z0, z1, 0.09); r = OPENINGS["nook-half-round"]; cy, R, base_ = r["center"][1], r["width"] / 2, r["bottom"]
    def arc(F, ca, cu, R0, R1, a0, a1, n, out=BOARD, c=0.003):      # a flat ring of trim, for the arch and the octagon
        P = lambda R, t, e: F(ca + R * math.cos(t), cu + R * math.sin(t), e); prof = [(R0, -0.002), (R0, out - c), (R0 + c, out), (R1 - c, out), (R1, out - c), (R1, -0.002)]; L = [0]
        for (a, b), (d, e) in zip(prof, prof[1:]): L.append(L[-1] + math.hypot(d - a, e - b))
        for i in range(n):
            t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            for (q, l0), (w, l1) in zip(zip(prof, L), list(zip(prof, L))[1:]): trim.face([P(q[0], t0, q[1]), P(w[0], t0, w[1]), P(w[0], t1, w[1]), P(q[0], t1, q[1])], [(R1 * t0 * 2, l0 * 2), (R1 * t0 * 2, l1 * 2), (R1 * t1 * 2, l1 * 2), (R1 * t1 * 2, l0 * 2)])
    arc(nr.F, cy, base_, R - 0.002, R + 0.10, 0, math.pi, 40); board(trim, nr.F, cy - h - 0.09, cy + h + 0.09, z1 + 0.09, base_ + 0.004, out=0.034)
    o = OPENINGS["loft-octagon"]; k = 1 / math.cos(math.pi / 8); zc = Z["upper"] + (o["bottom"] + o["top"]) / 2; arc(back.F, -o["center"][0], zc, 0.25 * k - 0.002, 0.34 * k, math.pi / 8, math.pi / 8 + 2 * math.pi, 8)
    # garage doors: boards on both sides and above, one wide one between them
    for a0, a1 in ((G[0][0], -7.66), (-5.22, -4.94), (-2.5, G[1][1])): board(trim, Ff, a0, a1, -0.21, HEAD)
    board(trim, Ff, G[0][0], G[1][1], HEAD, HEAD + 0.10); board(trim, Ff, G[0][0] - 0.015, G[1][1] + 0.015, HEAD + 0.10, HEAD + 0.125, out=0.042)
    for a0, a1 in ((-7.66, -5.22), (-4.94, -2.5)): conc.block((a0, -0.098, -0.34), (a1, 0.02, -0.179), chamfer=0.004, skip="z", size=(2, 2))      # the edge of the garage floor
    # front doors: boards, the linings of the opening, slim housings of the pull-out screens, and the sill on its row of brick
    for sx in (-1, 1):
        board(trim, Ff, min(sx * 0.915, sx * 1.005), max(sx * 0.915, sx * 1.005), 0.0, 2.04, out=0.03); q = sorted((sx * 0.896, sx * 0.9155)); trim.block((q[0], -0.085, 0), (q[1], -0.004, 2.04), chamfer=0.002, size=(0.512, 0.512)); q = sorted((sx * 0.905, sx * 0.957)); trim.block((q[0], -0.158, 0.004), (q[1], -0.110, 2.05), chamfer=0.010, size=(0.512, 0.512))
    board(trim, Ff, -1.005, 1.005, 2.04, 2.13, out=0.03); trim.block((-0.915, -0.085, 2.021), (0.915, -0.004, 2.0405), chamfer=0.002, size=(0.512, 0.512)); trim.block((-1.005, -0.125, -0.058), (1.005, 0.012, -0.012), chamfer=0.004, size=(0.512, 0.512))
    # shutters
    for x in (-4.08, -1.94, -0.43, 1.66, 3.23, 5.36): shutter(dark, Fu, x, 3.34, 4.72, 0.42)
    for x in (2.46, 6.13): shutter(dark, Ff, x, 1.2, 2.09, 0.38)
    for x in (-0.785, -4.435): shutter(dark, lb.F, -x, 1.67, 2.81, 0.37)
    # trim around the low window in the wall under the living room. The window itself belongs to the basement
    F = lo.F; a0, a1, u0, u1 = 2.44, 3.0, 0.12, 0.60; casing(trim, F, a0, a1, u0, u1 - 0.02, 0.035, sill=False); board(trim, F, (a0 + a1) / 2 - 0.018, (a0 + a1) / 2 + 0.018, u0, u1 - 0.02, out=0.016)
    # under the living room and at the overhang above the front door
    under = Sheet(); T = 0.512
    for x0, x1, y0, y1, z in ((-5.60, 0.30, 10.93, 11.249, 0.586),): under.face([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], [(x0 / T, y1 / T), (x1 / T, y1 / T), (x1 / T, y0 / T), (x0 / T, y0 / T)])

    # ------------------------------------------------ chimney
    C = HOUSE["chimney"]; stack = Sheet(); size = material_spec(BRICK2)["size_m"]; B = faces("brick", ""); (x0, x1), (y0, y1), top = C["x"], (C["y"][0] - 0.1, C["y"][1]), C["top"]; e = 0.02
    for axis, v, s_, b, mv in (("y", y1, 1, 0.0, (1, 2)), ("x", x1, 1, 0.102, (4, 6)), ("x", x0, -1, 0.102, (7, 1)), ("y", y0, -1, 0.0, (2, 8))):
        F = wall(axis, v, s_); t = coplanar(B, tuple(s_ * q for q in N[axis]), s_ * v); lo_, hi_ = ((x0 - e, x1 + e) if axis == "y" else (y0 - e, y1 + e)); lo_, hi_ = (lo_, hi_) if (s_ > 0) == (axis == "x") else (-hi_, -lo_)
        k = [[F.back(p) for p in q] for q in t]; z0 = min(p[1] for q in k for p in q); r = Region(t, F, more=[box(lo_, lo_ + 0.05, z0, top), box(hi_ - 0.05, hi_, z0, top)]); bricks(stack, r, max(z0, -0.6), top - 0.134, e, size, mv, bond=b - lo_)
        P0, P1 = lo_ - 0.018, hi_ + 0.018; bricks(stack, Region(np.zeros((0, 3, 3)), F, more=[box(P0, P1, top - 0.134, top)]), top - 0.134, top, e + 0.018, size, mv, bond=b - P0); stack.face([F(P0, top - 0.134, 0), F(P1, top - 0.134, 0), F(P1, top - 0.134, e + 0.018), F(P0, top - 0.134, e + 0.018)], [(0, 0.001), (0.1, 0.001), (0.1, 0.002), (0, 0.002)])
    w = [(x0 - 0.045, y0 - 0.045), (x1 + 0.045, y0 - 0.045), (x1 + 0.045, y1 + 0.045), (x0 - 0.045, y1 + 0.045)]; i_ = [(x0 + 0.13, y0 + 0.17), (x1 - 0.13, y0 + 0.17), (x1 - 0.13, y1 - 0.17), (x0 + 0.13, y1 - 0.17)]; uv = lambda *p: [(a / 2, b / 2) for a, b in p]
    for a in range(4): b = (a + 1) % 4; conc.face([(*w[a], top), (*w[b], top), (*w[b], top + 0.045), (*w[a], top + 0.045)], uv((0, 0), (0.6, 0), (0.6, 0.045), (0, 0.045))); conc.face([(*w[a], top + 0.045), (*w[b], top + 0.045), (*i_[b], top + 0.10), (*i_[a], top + 0.10)], uv(w[a], w[b], i_[b], i_[a]))
    conc.face([(*p, top) for p in w[::-1]], uv(*w[::-1]))
    flue = Sheet(); f0, f1 = (x0 + 0.12, y0 + 0.16), (x1 - 0.12, y1 - 0.16)
    for a, b in (((f0[0], f0[1]), (f1[0], f0[1] + 0.022)), ((f0[0], f1[1] - 0.022), (f1[0], f1[1])), ((f0[0], f0[1] + 0.022), (f0[0] + 0.022, f1[1] - 0.022)), ((f1[0] - 0.022, f0[1] + 0.022), (f1[0], f1[1] - 0.022))): flue.block((*a, top + 0.02), (*b, top + 0.24), chamfer=0.004, skip="z", size=(2, 2))
    flue.face([(f0[0], f0[1], top + 0.12), (f1[0], f0[1], top + 0.12), (f1[0], f1[1], top + 0.12), (f0[0], f1[1], top + 0.12)], [(0, 0)] * 4)
    conc.block((x0 - 0.10, y0, -0.8), (x1 + 0.10, y1 + 0.12, -0.10), chamfer=0.012, skip="zy", size=(2, 2))        # the footing it stands on

    side.make("siding", SIDING, flat=True, **OUT); red.make("brick", BRICKS, flat=True, **OUT); tin.block((-0.913, -0.112, -0.012), (0.913, -0.003, 0.0045), chamfer=0.003, size=(0.12, 0.12)); tin.block((-0.913, -0.060, 0.0045), (0.913, -0.046, 0.0055), size=(0.12, 0.12)); tin.make("front-sill", "metal-aluminum-satin", role="dynamic"); stack.make("chimney", BRICK2, flat=True, density=0.7, **OUT); caps.make("brick-cap", BRICK2, **OUT); trim.make("trim-walls", TRIM, **OUT)
    dark.make("shutters", SHUTTER, **OUT); conc.make("foundation", CONCRETE, density=0.8, **OUT); under.make("under-living", TRIM, density=0.6, **OUT); flue.make("flue", "terracotta-brown", role="dynamic")
