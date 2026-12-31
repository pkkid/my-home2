"""The back lower cabinets: drawers and doors, sink base, room for the dishwasher and the beverage fridge, granite counter with a sink cutout, and tile.
x and y here are house coordinates minus the position in the layout.
Left of the dishwasher, the pair of doors (pots and pans) opens, right of the sink the top drawer (silverware), and under the sink the right door (waste basket)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cabinetry import *
CX, CY = 3.665, 5.885; X = lambda x: x - CX; FACE = 5.586 - CY; FRAME = FACE + T; WALL = 6.18 - CY; TOP = 0.914; UNDER = 0.874


def sink_outline(grow=0.0):
    """Cutout for the sink, in house coordinates minus the sink's own position: straight at the back, bowed toward the room."""
    p = []; hw, back, frontc, bow, r, s = 0.332 + grow, 0.172 + grow, -0.118 - grow, 0.052, 0.085, 7
    for i in range(s + 1): a = math.radians(90 * i / s); p.append((hw - r + r * math.cos(a), back - r + r * math.sin(a)))
    for i in range(s + 1): a = math.radians(90 + 90 * i / s); p.append((-hw + r + r * math.cos(a), back - r + r * math.sin(a)))
    q = lambda t: (t * hw, frontc - bow * (1 - t * t)); n = 18; rf = 0.075
    for i in range(s + 1): a = math.radians(180 + 68 * i / s); p.append((-hw + rf + rf * math.cos(a), frontc + 0.055 + rf * math.sin(a)))
    p += [q(-0.86 + 1.72 * i / n) for i in range(1, n)]
    for i in range(s + 1): a = math.radians(292 + 68 * i / s); p.append((hw - rf + rf * math.cos(a), frontc + 0.055 + rf * math.sin(a)))
    return p


def pots(a, b, side, H):
    """One of the two doors in front of the pots and pans."""
    z0, z1, s = 0.100, 0.660, -1 if side == "left" else 1; hinged(f"door-pots-{side}", [leaf(X(a), X(b), z0, z1, FACE, 50 + s), pull(X(b - 0.029 if s < 0 else a + 0.029), z1 - 0.105, FACE, True)], (X(a - 0.0036 if s < 0 else b + 0.0036), FRAME - 0.004, (z0 + z1) / 2)); H.extend(hinges(X(a if s < 0 else b), z0, z1, FRAME, s))


def under_sink(P, H):
    """The right door under the sink, and the room behind it, which goes on behind the left one: the coated underside of the sink, its drain, and two valves."""
    z0, z1, f, back = 0.100, 0.660, FRAME + T, WALL - 0.005; n = len(P); q = lambda lo, hi, m=PAINT, bevel=0: P.append(board(lo, hi, m, bevel=bevel, seed=80 + len(P) - n))
    hinged("door-sink-right", [leaf(X(3.626), X(3.982), z0, z1, FACE, 52), pull(X(3.655), z1 - 0.105, FACE, True)], (X(3.9856), FRAME - 0.004, (z0 + z1) / 2)); H.extend(hinges(X(3.982), z0, z1, FRAME, 1))
    q((X(3.236), f, 0.082), (X(3.997), back, 0.101)); q((X(3.997), f, 0.082), (X(4.012), back, UNDER - 0.0005)); q((X(3.236), back, 0.082), (X(4.012), WALL, UNDER - 0.0005))
    # The coated outside of the bowl, open at the top. It must stay outside the sink's own steel, or it fills the bowl.
    a, b, c, d, w, low, top = X(3.272), X(3.988), f + 0.004, 6.040 - CY, 0.005, 0.682, UNDER - 0.0005; coat = "plastic-shade-gray"
    q((a, c, low), (b, d, 0.684), coat); q((a, c, 0.684), (b, c + w, top), coat); q((a, d - w, 0.684), (b, d, top), coat); q((a, c + w, 0.684), (a + w, d - w, top), coat); q((b - w, c + w, 0.684), (b, d - w, top), coat)
    line_ = lambda name, points, r, m: tube(name, [Vector(p) for p in points], [r] * len(points), m, 14)
    pvc, x, y = "plastic-white", X(3.63), 5.835 - CY; bend = [(x, y, 0.690), (x, y, 0.560), (x, y, 0.500)] + [(x, y + 0.045 - 0.045 * math.cos(a), 0.470 - 0.045 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))] + [(x, y + 0.090, 0.500), (x, y + 0.092, 0.520), (x, y + 0.105, 0.535), (x, y + 0.125, 0.540), (x, back - 0.019, 0.540)]
    pipes = [line_("trap", bend, 0.0195, pvc)] + [lathe("nut", [(0.0, -0.014), (0.0275, -0.014), (0.0285, -0.012), (0.0285, 0.012), (0.0275, 0.014), (0.0, 0.014)], pvc, segments=12) for _ in range(3)] + [lathe("plate", [(0.0, 0.0), (0.040, 0.0), (0.038, 0.004), (0.026, 0.009), (0.0, 0.009)], NICKEL, segments=28)]
    for o, at, a in zip(pipes[1:], ((x, y, 0.655), (x, y, 0.490), (x, y + 0.090, 0.490), (x, back + 0.0005, 0.540)), (0, 0, 0, math.pi / 2)): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(a, 4, "X"))
    for vx, colour in ((3.500, "plastic-red-gloss"), (3.560, "plastic-blue-royal")):          # hot and cold, and their hoses up to the faucet
        v = X(vx); pipes += [line_("stub", [(v, back - 0.007, 0.300), (v, back - 0.050, 0.300)], 0.0080, NICKEL), line_("hose", [(v, back - 0.045, 0.300), (v, back - 0.045, 0.360), (v + 0.012, back - 0.050, 0.500), (v + 0.10, back - 0.035, 0.640), (v + 0.16, back - 0.030, 0.760), (v + 0.17, back - 0.030, 0.872)], 0.0050, "metal-chrome-brushed"), box("knob", (v - 0.016, back - 0.066, 0.293), (v + 0.016, back - 0.052, 0.307), colour, bevel=0.004)]
    for o in pipes:
        if not o.data.uv_layers: world_uv(o)
    H.extend(pipes)


def silver(H):
    """The top drawer right of the sink: its front, and a box of thin boards that is open at the top. Steel runners stay in the cabinet."""
    a, b, y0, y1, z0, z1 = X(4.044), X(4.451), FRAME - 0.0005, FRAME + 0.470, 0.708, 0.800; w = 0.012; W = "wood-maple"
    P = [slab_front(X(4.019), X(4.476), 0.690, 0.832, FACE, 61), pull(X(4.2475), 0.761, FACE)]
    q = lambda lo, hi, bevel=0.0010: P.append(board(lo, hi, W, bevel=bevel, seed=62 + len(P)))
    q((a, y0, z0), (a + w, y1, z1)); q((b - w, y0, z0), (b, y1, z1)); q((a + w - 0.0002, y0, z0), (b - w + 0.0002, y0 + w, z1)); q((a + w - 0.0002, y1 - w, z0), (b - w + 0.0002, y1, z1)); q((a + w - 0.0005, y0 + w - 0.0005, z0 + 0.004), (b - w + 0.0005, y1 - w + 0.0005, z0 + 0.010), 0)
    hinged("drawer-silver", P, (X(4.2475), FRAME, 0.708))
    for x in (X(4.0355), X(4.4520)): H.append(box("runner", (x, FRAME + 0.004, 0.735), (x + 0.0075, FRAME + 0.45, 0.760), NICKEL, bevel=0.0008))


def build():
    P, H = [], []; n = 0
    # Boards behind the doors, one for each cabinet, with their open ends at the dishwasher and the fridge closed off.
    for a, b in ((1.843, 2.592), (3.217, 4.988), (5.367, 5.45)):
        if 3 < a < 4:                                           # the frame around the silverware drawer, and boards around the room behind it
            (l, r), (lo, hi), f, end = (X(4.035), X(4.460)), (0.704, 0.818), FRAME + T, FRAME + 0.500
            sl, sr, s0, s1 = X(3.642), X(3.966), 0.116, 0.646        # what the right door under the sink covers
            for x0, x1, z0, z1 in ((X(a), sl, 0.082, UNDER - 0.0005), (sr, l, 0.082, UNDER - 0.0005), (sl, sr, 0.082, s0), (sl, sr, s1, UNDER - 0.0005), (r, X(b), 0.082, UNDER - 0.0005), (l, r, 0.082, lo), (l, r, hi, UNDER - 0.0005)): P.append(board((x0, FRAME, z0), (x1, f, z1), bevel=0, seed=n))
            for p, q in (((l - T, f, 0.676), (l, end, 0.860)), ((r, f, 0.676), (r + T, end, 0.860)), ((l - T, f, 0.664), (r + T, end, 0.676)), ((l - T, f, 0.860), (r + T, end, 0.872)), ((l - T, end, 0.664), (r + T, end + 0.006, 0.872))): P.append(board(p, q, bevel=0, seed=n))
        elif a > 2: P.append(board((X(a), FRAME, 0.082), (X(b), FRAME + T, UNDER - 0.0005), seed=n))
        n += 1
        for x in ([b - T] if a < 2 else [a] if b > 5.3 else [a, b - T]):
            if a > 2: P.append(board((X(x), FRAME + 0.0185, 0.082), (X(x) + T, WALL, UNDER - 0.0005), bevel=0, seed=n))
            P.append(board((X(x), FRAME + (0.0185 if b > 5.3 else 0.066), 0.0), (X(x) + T, WALL, 0.0825), bevel=0, seed=n)); n += 1
        P.append(board((X(a), FRAME + 0.065, 0.0), (X(b) - (0.02 if b < 5.4 else 0), FRAME + 0.077, 0.0835), KICK, bevel=0))
    top_, low_ = (0.704, 0.818), (0.116, 0.646); L, M, R = X(1.905), X(2.199), X(2.540); m = X(2.2235)
    P += carcass(X(1.843), X(2.592), 0.082, UNDER - 0.0005, FRAME, WALL, [(L, M, [low_, top_]), (X(2.248), R, [low_, top_])], seed=40, decks=[(X(1.862), X(2.573), 0.676)], walls=[(m, 0.676, UNDER - 0.0195)], shelves=[(X(1.862), X(2.573), 0.385, 0.330)])
    P.append(board((X(5.431), FRAME + 0.0185, 0), (X(5.45), WALL, UNDER - 0.0005), bevel=0.001, seed=9)); P.append(board((X(5.367), FRAME + 0.0002, 0.0), (X(5.45), FRAME + T, 0.0835), bevel=0.001, seed=10))
    def dr(a, b, z0, z1): nonlocal n; n += 1; P.append(drawer(X(a), X(b), z0, z1, FACE, n)); H.append(pull(X((a + b) / 2), (z0 + z1) / 2, FACE))
    def do(a, b, z0, z1, hinge_at):
        nonlocal n; n += 1; P.append(door(X(a), X(b), z0, z1, FACE, n)); s = -1 if hinge_at == "left" else 1; H.append(pull(X(b - 0.029 if s < 0 else a + 0.029), z1 - 0.105, FACE, True)); H.extend(hinges(X(a if s < 0 else b), z0, z1, FRAME, s))
    silver(H); dr(1.884, 2.21, 0.690, 0.832); dr(2.235, 2.563, 0.690, 0.832); pots(1.892, 2.208, "left", H); pots(2.236, 2.552, "right", H)
    P.append(drawer(X(3.25), X(3.996), 0.690, 0.832, FACE, 31)); do(3.250, 3.606, 0.100, 0.660, "left"); under_sink(P, H)
    do(4.024, 4.476, 0.100, 0.660, "left"); dr(4.51, 4.96, 0.690, 0.832); dr(4.51, 4.96, 0.386, 0.660); dr(4.51, 4.96, 0.100, 0.356)
    finish("cabinets", P); finish("hardware", H)
    hole = [(X(3.63) + x, 5.835 - CY + y) for x, y in sink_outline()]
    top = slab("counter", X(1.8415), X(5.593), 5.570 - CY, WALL, TOP, ends=(False, True), radius=(0, 0.035), hole=hole)
    back = board((X(1.8415), WALL - 0.020, TOP - 0.0004), (X(5.56), WALL, TOP + 0.100), GRANITE, bevel=0.0025, seed=3); left = board((X(1.8415), 5.606 - CY, TOP - 0.0004), (X(1.8615), WALL - 0.0195, TOP + 0.100), GRANITE, bevel=0.0025, seed=4)
    finish("counter", [top, back, left])
    y = WALL - 0.008; z0 = TOP + 0.0985; opening = (X(3.345), X(4.015), 1.235, 1.615)
    main = tiles(X(1.8415), X(5.492), z0, 1.365, y, TOP + 0.1, [(opening[0], opening[1], 1.235, 1.365)]); over = tiles(X(3.19), X(4.10), 1.365, 1.650, y, TOP + 0.1, [(opening[0], opening[1], 1.365, 1.615)])
    edge = tiles(X(5.4945), X(5.532), z0, 1.365, y, TOP + 0.1)                      # the narrow column that ends the tile
    for l in edge.data.loops: d = edge.data.uv_layers[0].data[l.index]; d.uv = ((edge.data.vertices[l.vertex_index].co.x - X(5.4945) + 0.003) / 1.236 , d.uv[1])
    finish("backsplash", [main, over, edge])
