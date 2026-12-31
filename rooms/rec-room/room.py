"""Rec room in the basement: knotty pine wainscot with a cap along the dark green back wall, deep pine boxes around the window and the sliding door, pine casings and baseboards,
open joists painted dark brown with ducts and pipes under them, a tile pad at the sliding door, and the green closet door beside the sofa."""
import random
from bl.house import *
from shapes import rod

R = "rec-room"; F = Z[R] if R in Z else Z["basement"]; DECK = F + ROOMS[R]["ceiling"]; UNDER = DECK - 0.235      # UNDER: underside of the 2x10 joists
PINE, DARK, DECKING, SAGE = "wood-pine-knotty-amber", "paint-463d3b", "paint-372f2e", "paint-9fb3a0"
X0, X1, Y0, Y1, JOG = -3.454, 6.315, 3.277, 7.544, 3.691
CAP = 1.07                                                # top of the wainscot
RND = random.Random(12)


def wood(lo, hi, atlas=None, mat=PINE, bevel=0.002, along=None, **kw):
    """A pine board with its grain along its longest side. It shows one board of the texture, enlarged when it is wider than that one."""
    lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]; kw.update(dict(atlas=atlas) if atlas else dict(role="dynamic")); o = box("w", lo, hi, mat, bevel=bevel, **kw); me = o.data; d = [b - a for a, b in zip(lo, hi)]
    ax = d.index(max(d)) if along is None else along; cross = [i for i in range(3) if i != ax]; wide = max(d[i] for i in cross); k = min(1.6, max(0.62, wide / 0.088)); u0, row = RND.random(), RND.randrange(9); uv = me.uv_layers.new(name="UVMap"); flip = RND.choice((-1, 1))
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); a = ax if n != ax else cross[0]; b = next(i for i in range(3) if i not in (a, n))
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (flip * c[a] / 1.05 / k + u0, 1 - (row * 0.0929 + 0.058) - min(0.088, (c[b] - lo[b]) / k + 0.001) / 1.05)
    return o


def boards(name, axis, at, thick, a, b, z0, z1, atlas, step=0.138):
    """Vertical tongue and groove boards with a V between them. axis: 0 along x, 1 along y. They stand on the plane "at" and reach "thick" from it."""
    n = max(1, round((b - a) / step)); s = (b - a) / n; out = []
    for i in range(n):
        p, q = a + i * s, a + (i + 1) * s; lo, hi = ((p, at, z0), (q, at + thick, z1)) if axis == 0 else ((at, p, z0), (at + thick, q, z1)); out.append(wood(lo, hi, atlas, bevel=0.0045, along=2))
    return join(name, out)


def lining(name, o, atlas, seat=False):
    """The deep box around an opening in the back or right wall, planked with pine."""
    x, y = o["center"]; w = o["width"] / 2; z0, z1 = F + o["bottom"], F + o["top"]; t = 0.012; out = []
    if o["wall"] == "back":
        d0, d1 = Y1 - 0.002, Y1 + 0.300; n = 2; e = (d1 - d0) / n
        for s in (-1, 1):
            for i in range(n): out.append(wood((x + s * w, d0 + i * e, z0), (x + s * (w - t), d0 + (i + 1) * e, z1), atlas, bevel=0.003, along=2))
        for i in range(3): e3 = (d1 - d0) / 3; out.append(wood((x - w + t, d0 + i * e3, z1 - t), (x + w - t, d0 + (i + 1) * e3, z1), atlas, bevel=0.003, along=0))
        if seat:
            for i in range(2): out.append(wood((x - w + t, d0 - (0.028 if i == 0 else 0) + i * e, z0), (x + w - t, d0 + (i + 1) * e, z0 + 0.018), atlas, bevel=0.003, along=0))
    else:
        d0, d1 = X1 - 0.002, X1 + 0.300; n = 6; e = 2 * w / n
        for s in (-1, 1): out.append(wood((d0, y + s * w, z0), (d1, y + s * (w - t), z1), atlas, along=0))
        for i in range(n):
            for z in (z0, z1 - t): out.append(wood((d0, y - w + i * e, z), (d1, y - w + (i + 1) * e, z + t), atlas, bevel=0.003, along=0))
    return join(name, out)


def frame(name, axis, at, out_, a, b, z0, z1, atlas, w=0.105, sill=False, t=0.019):
    """Flat pine casing around an opening. at: the wall. out_: +1 or -1, the way into the room."""
    P = lambda u, v, d: (u, at + out_ * d, v) if axis == 0 else (at + out_ * d, u, v); g = []
    g += [wood(P(a - w, z0, 0), P(a, z1, t), atlas, along=2), wood(P(b, z0, 0), P(b + w, z1, t), atlas, along=2), wood(P(a - w - 0.006, z1, 0), P(b + w + 0.006, z1 + w + 0.008, t + 0.004), atlas, along=axis)]
    if sill: g.append(wood(P(a - w, z0 - w * 0.9, 0), P(b + w, z0, t), atlas, along=axis))
    return join(name, g)


def tubes(points, r, mat=DARK, n=12):
    """A pipe with round corners."""
    P = [Vector(p) for p in points]; path = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        q = min(r * 2.4, (b - a).length * 0.4, (c - b).length * 0.4); s, e = b + (a - b).normalized() * q, b + (c - b).normalized() * q; path += [s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t for t in (0, 0.25, 0.5, 0.75, 1)]
    return rod("pipe", path + [P[-1]], r, mat, segments=n)


def shell(C):
    a = C.atlas(R); f = finish(R); mesh_of("rec-room-floor", faces("floor", R), f["floor"], atlas=a); mesh_of("rec-room-deck", faces("ceiling", R), DECKING, atlas=a)
    painted(R, a, [], lambda c, n: None)
    # ---- wainscot at the back wall, around the door and under the window
    d, w = OPENINGS["rec-slider"], OPENINGS["rec-window"]; dx0, dx1 = d["center"][0] - d["width"] / 2 - 0.105, d["center"][0] + d["width"] / 2 + 0.105; wx0, wx1 = w["center"][0] - w["width"] / 2, w["center"][0] + w["width"] / 2; seat = F + w["bottom"]; run = []
    for k, (p, q, top) in enumerate(((X0, dx0, F + CAP), (dx1, wx0 - 0.105, F + CAP), (wx0, wx1, seat - 0.001), (wx1 + 0.105, X1, F + CAP))):
        run.append(boards("b", 0, Y1, -0.014, p, q, F + 0.006, top - (0.02 if top > seat else 0), a))
        if top > seat: run += [wood((p, Y1 - 0.043, top - 0.020), (q, Y1, top), a, along=0), wood((p, Y1 - 0.027, top - 0.058), (q, Y1 - 0.013, top - 0.020), a, along=0)]
        run.append(wood((p, Y1 - 0.026, F), (q, Y1 - 0.012, F + 0.085), a, along=0))
    run += [wood((x, Y1 - 0.0195, F), (x + 0.105, Y1, seat + 0.001), a, along=2) for x in (wx0 - 0.105, wx1)]      # the casing goes on down to the floor beside the seat
    join("rec-room-wainscot", run)
    # ---- baseboards on the green walls, in lengths between doors
    b = []; H, T = 0.135, 0.017; hall = OPENINGS["rec-hall-door"]; g = OPENINGS["guest-doors"]; hx0, hx1 = hall["center"][0] - hall["width"] / 2 - 0.105, hall["center"][0] + hall["width"] / 2 + 0.105; gy0, gy1 = g["center"][1] - g["width"] / 2 - 0.105, g["center"][1] + g["width"] / 2 + 0.105
    put = lambda p, q, **k: b.append(wood((*p, F), (*q, F + H), a, bevel=0.004, **k))
    put((X0, JOG), (hx0, JOG + T)); put((hx1, JOG), (1.971, JOG + T)); put((1.971 - T, JOG + T), (1.971, 4.161 + T)); put((1.971, 4.161), (3.251 + T, 4.161 + T)); put((3.251, Y0), (X1, Y0 + T)); put((X1 - T, Y0 + T), (X1, Y1 - 0.03)); put((X0, JOG + T), (X0 + T, gy0)); put((X0, gy1), (X0 + T, Y1 - 0.03))
    join("rec-room-baseboard", b)
    ceiling(a); return [R]


def ceiling(a):
    # ---- joists from front to back, with bridging
    js = []; k = 0; x = X0 + 0.10
    while x < X1 - 0.04:
        y = JOG if x < 1.96 else 4.161 if x < 3.25 else Y0; js.append(box("j", (x, y, UNDER), (x + 0.038, Y1, DECK + 0.002), DARK, bevel=0.002, atlas=a))
        if x + 0.406 < X1: js.append(box("j", (x + 0.038, 5.48 + 0.04 * (k % 2), UNDER + 0.012), (x + 0.406, 5.518 + 0.04 * (k % 2), DECK), DARK, bevel=0.002, atlas=a))
        x += 0.406; k += 1
    js += [box("j", (X0, Y1 - 0.038, UNDER), (X1, Y1, DECK), DARK, bevel=0.002, atlas=a), box("j", (X0, JOG, UNDER), (1.971, JOG + 0.038, DECK), DARK, bevel=0.002, atlas=a), box("j", (3.251, Y0, UNDER), (X1, Y0 + 0.038, DECK), DARK, bevel=0.002, atlas=a)]
    join("rec-room-joists", js)
    # ---- boxed beam over the sofa, two ducts along the front with seams, and the register
    U = UNDER - 0.001; b = [box("b", (3.251, Y0, U - 0.165), (X1, Y0 + 0.215, U), DARK, bevel=0.004, atlas=a)]
    b += [box("b", (-2.45, JOG + 0.10, U - 0.195), (1.965, JOG + 0.66, U), DARK, bevel=0.005, atlas=a), box("b", (-2.10, JOG + 0.75, U - 0.175), (3.15, JOG + 1.07, U), DARK, bevel=0.005, atlas=a)]
    for x in (-1.2, 0.05, 1.3): b.append(box("b", (x, JOG + 0.096, U - 0.199), (x + 0.028, JOG + 0.664, U), DARK, bevel=0.002, atlas=a))
    for x in (-0.85, 0.40, 1.65, 2.6): b.append(box("b", (x, JOG + 0.746, U - 0.179), (x + 0.028, JOG + 1.074, U), DARK, bevel=0.002, atlas=a))
    join("rec-room-ducts", b)
    v = [wood((0.62, JOG + 0.20, U - 0.204), (0.95, JOG + 0.215, U - 0.194)), wood((0.62, JOG + 0.345, U - 0.204), (0.95, JOG + 0.36, U - 0.194)), wood((0.62, JOG + 0.215, U - 0.204), (0.635, JOG + 0.345, U - 0.194)), wood((0.935, JOG + 0.215, U - 0.204), (0.95, JOG + 0.345, U - 0.194))]
    v += [wood((0.635, JOG + 0.222 + 0.0205 * i, U - 0.202), (0.935, JOG + 0.234 + 0.0205 * i, U - 0.194)) for i in range(6)]; join("rec-room-register", v)
    # ---- drain along the front and the right wall, gas lines, the round duct near the window, and a cable
    z = UNDER - 0.062; p = [tubes([(3.42, 3.60, z + 0.012), (6.215, 3.60, z), (6.215, 5.55, z - 0.012), (6.215, 5.55, DECK - 0.04)], 0.055), tubes([(3.30, 3.76, z + 0.03), (6.05, 3.76, z + 0.03), (6.05, 4.7, z + 0.02), (6.05, 4.7, DECK - 0.04)], 0.030)]
    for x in (4.1, 5.0, 5.9): p.append(tubes([(x, 3.545, UNDER + 0.03), (x, 3.545, z - 0.03), (x, 3.60, z - 0.058), (x, 3.655, z - 0.03), (x, 3.655, UNDER + 0.03)], 0.004, n=6))
    p += [tubes([(6.215, 3.60 + s, z), (6.215, 3.60 + s + 0.05, z)], 0.063) for s in (0.16, 1.1)] + [tubes([(4.6, 3.60, z + 0.007), (4.66, 3.60, z + 0.007)], 0.063)]
    p += [tubes([(-1.9, 5.36, UNDER - 0.013), (5.65, 5.36, UNDER - 0.013), (5.65, 7.3, UNDER - 0.013)], 0.0125, n=8), tubes([(-1.9, 5.25, UNDER - 0.017), (4.75, 5.25, UNDER - 0.017), (4.75, 6.7, UNDER - 0.017), (4.75, 6.7, DECK - 0.03)], 0.016, n=8)]
    p += [tubes([(2.05, 7.33, DECK - 0.05), (2.05, 7.33, UNDER - 0.080), (4.86, 7.33, UNDER - 0.080), (4.86, 7.33, DECK - 0.05)], 0.076, n=24)] + [tubes([(x, 7.33, UNDER - 0.080), (x + 0.03, 7.33, UNDER - 0.080)], 0.079, n=24) for x in (2.6, 3.8)]
    pts = [(-3.2, 7.47, UNDER - 0.006)]; r = random.Random(3)
    for i in range(1, 24): pts.append((-3.2 + 0.406 * i * 0.99, 7.47 + r.uniform(-0.01, 0.01), UNDER - (0.006 if i % 2 else r.uniform(0.012, 0.03))))
    p.append(tubes(pts, 0.0045, n=6)); join("rec-room-pipes", p)


def extras(C):
    a = C.atlas(R)
    for o in list(bpy.data.objects):                       # white trim that every room gets, replaced by pine here
        if any(o.name.startswith(n) for n in ("rec-slider-casing", "rec-hall-door-casing-rec-room", "guest-doors-casing-rec-room", "rec-window-trim", "rec-side-window-trim", "rec-slider-ceiling", "rec-slider-wall", "rec-window-floor", "rec-window-wall", "rec-window-ceiling", "rec-side-window-floor", "rec-side-window-wall", "rec-side-window-ceiling", "rec-hall-door-wall", "rec-hall-door-ceiling")): bpy.data.objects.remove(o)
    S, W, Q, H, G = (OPENINGS[k] for k in ("rec-slider", "rec-window", "rec-side-window", "rec-hall-door", "guest-doors")); e = lambda o, i: (o["center"][i] - o["width"] / 2, o["center"][i] + o["width"] / 2)
    lining("rec-slider-pine", S, a); lining("rec-window-pine", W, a, seat=True); lining("rec-side-window-pine", Q, a)
    x0, x1 = e(H, 0); join("rec-hall-door-pine", [wood((x0 - 0.001, 3.573, F), (x0 + 0.004, 3.693, F + H["top"]), a, along=2), wood((x1 - 0.004, 3.573, F), (x1 + 0.001, 3.693, F + H["top"]), a, along=2), wood((x0, 3.573, F + H["top"] - 0.004), (x1, 3.693, F + H["top"] + 0.001), a, along=0)])
    frame("rec-slider-frame", 0, Y1, -1, *e(S, 0), F, F + S["top"], a); frame("rec-window-frame", 0, Y1, -1, *e(W, 0), F + W["bottom"], F + W["top"], a); frame("rec-side-window-frame", 1, X1, -1, *e(Q, 1), F + Q["bottom"], F + Q["top"], a, w=0.085, sill=True)
    frame("rec-hall-door-frame", 0, JOG, 1, *e(H, 0), F, F + H["top"], a); frame("rec-guest-doors-frame", 1, X0, 1, *e(G, 1), F, F + G["top"], a)
    wood((x0, 3.555, F - 0.004), (x1, 3.70, F + 0.007), along=0).name = "rec-hall-door-sill"
    # ---- the tile pad in front of the sliding door, with a pine edge
    px0, px1, py = -1.62, 0.44, 6.66; tiles = []; g = 0.004; n, m = 5, 2; tx, ty = (px1 - px0) / n, (Y1 - py) / m
    box("rec-room-tile-bed", (px0, py, F - 0.004), (px1, Y1 - 0.004, F + 0.0035), "paint-a89c8a", bevel=0, atlas=a)
    for i in range(n):
        for j in range(m): tiles.append(box("t", (px0 + i * tx + g / 2, py + j * ty + g / 2, F), (px0 + (i + 1) * tx - g / 2, py + (j + 1) * ty - g / 2 - (0.03 if j == m - 1 else 0), F + 0.006), "paint-b8a184", bevel=0.0015, atlas=a))
    join("rec-room-tiles", tiles); E = 0.045
    join("rec-room-tile-edge", [wood((px0 - E, py - E, F - 0.002), (px1 + E, py, F + 0.010), a, along=0, bevel=0.004), wood((px0 - E, py, F - 0.002), (px0, Y1 - 0.03, F + 0.010), a, along=1, bevel=0.004), wood((px1, py, F - 0.002), (px1 + E, Y1 - 0.03, F + 0.010), a, along=1, bevel=0.004)])
    closet_door(a)


def closet_door(a):
    """A closed door in the side of the closet beside the sofa, painted like the wall."""
    x, y0, y1, h = 3.251, 3.375, 4.075, 2.00; p = [box("d", (x, y0, F + 0.008), (x + 0.010, y1, F + h), SAGE, bevel=0.002, atlas=a)]
    for ya, yb in ((y0 + 0.10, (y0 + y1) / 2 - 0.045), ((y0 + y1) / 2 + 0.045, y1 - 0.10)):
        for za, zb in ((0.22, 0.78), (0.93, 1.55), (1.68, 1.88)): p.append(box("d", (x + 0.004, ya, F + za), (x + 0.016, yb, F + zb), SAGE, bevel=0.006, atlas=a))
    for lo, hi in (((x, y0 - 0.062, F), (x + 0.018, y0 - 0.004, F + h + 0.062)), ((x, y1 + 0.004, F), (x + 0.018, y1 + 0.062, F + h + 0.062)), ((x, y0 - 0.004, F + h + 0.004), (x + 0.018, y1 + 0.004, F + h + 0.062))): p.append(box("d", lo, hi, SAGE, bevel=0.004, atlas=a))
    join("rec-room-closet-door", p)
    k = lathe("k", [(0, 0), (0.030, 0), (0.030, 0.004), (0.012, 0.008), (0.011, 0.030), (0.022, 0.036), (0.027, 0.048), (0.022, 0.060), (0, 0.064)], "metal-nickel-brushed", segments=24, role="dynamic"); smooth(k, 50); k.data.transform(Matrix.Translation((x + 0.010, y1 - 0.065, F + 0.93)) @ Matrix.Rotation(math.pi / 2, 4, "Y")); k.name = "rec-room-closet-knob"
    join("rec-room-closet-hinges", [box("h", (x + 0.008, y0 - 0.010, F + z), (x + 0.021, y0 + 0.006, F + z + 0.09), "metal-brass-antique", bevel=0.004, role="dynamic") for z in (0.2, 1.0, 1.75)])
