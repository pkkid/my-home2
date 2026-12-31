"""A garbage truck that empties bins with an arm on its right side. No particular make, nothing written on it, and a blank plate.
Front to -Y, so its right side is -X. y = 0 is the middle of the arm. The arm hangs from a shaft, slides out with it, and swings over the hopper."""
import sys
import numpy as np
from bl.common import *

WHITE, GREEN, BLACK, SATIN, RUB, STEEL, DARK, GLASS, LENS, RED, ORANGE, RIM = "paint-truck-white", "paint-truck-green", "plastic-black-matte", "plastic-black-satin", "rubber-black", "steel-galvanized", "metal-black", "glass-car-dark", "lens-car-clear", "lens-car-red", "plastic-safety-orange", "paint-rim-silver"
TAU, R = 2 * math.pi, .50
AXLES = (("front", -2.55), ("middle", 2.20), ("rear", 3.42))
CAB = [(-3.46, .52), (-3.58, .66), (-3.60, 1.60), (-3.40, 2.86), (-3.24, 3.02), (-1.50, 3.06), (-1.38, 2.96), (-1.36, .98), (-1.62, .90), (-1.62, .52)]      # the side of the cab, y and z
HALF = [(.98, 1.00), (1.13, 1.12), (1.205, 1.40), (1.225, 2.05), (1.205, 2.70), (1.15, 3.05), (1.02, 3.25), (.80, 3.35), (.40, 3.40), (0, 3.41)]      # half a section of the body, x and z
HALF = [(round(x, 4), round(z, 4)) for a, p, q, c in zip([HALF[0]] + HALF, HALF, HALF[1:], HALF[2:] + [HALF[-1]]) for t in (0, 1 / 3, 2 / 3) for x, z in [[.5 * (2 * p[i] + (q[i] - a[i]) * t + (2 * a[i] - 5 * p[i] + 4 * q[i] - c[i]) * t * t + (3 * p[i] - a[i] - 3 * q[i] + c[i]) * t ** 3) for i in (0, 1)]]] + [HALF[-1]]      # rounder
SHAFT, REACH = (-.90, 1.95), .55                                     # the shaft of the arm at x and z, and how far outside of it the middle of a bin is
D = dict(role="dynamic")
V = lambda *a: Vector(a)


def b(name, lo, hi, mat, bevel=.006): return box(name, lo, hi, mat, bevel=bevel, **D)


def prism(name, outline, mat, place, depth, bevel=.02, angle=40):
    """A flat outline given a thickness. place(a, b, d): where a point of the outline is at this depth."""
    bm = bmesh.new(); A = [bm.verts.new(place(a, c, 0)) for a, c in outline]; B = [bm.verts.new(place(a, c, depth)) for a, c in outline]; n = len(outline)
    bm.faces.new(A); bm.faces.new(B[::-1])
    for i in range(n): bm.faces.new((A[i], B[i], B[(i + 1) % n], A[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .5], offset=bevel, segments=3, profile=.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **D); harden(o, angle); return o


def rounded(w, h, r, n=5):
    return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in ((k + i / n) * math.pi / 2 for i in range(n + 1))]


def pane(name, mid, right, up, w, h, mat, out=.008, r=.06, bevel=.003, skew=None):
    """A plate that lies on a surface: windows, lamps, flaps. skew changes its outline."""
    right, up = right.normalized(), up.normalized(); n = right.cross(up); pts = rounded(w, h, r); pts = [skew(p) for p in pts] if skew else pts
    return prism(name, pts, mat, lambda a, c, d: mid + right * a + up * c + n * (d - .004), out + .004, bevel)


def window(mid, right, up, w, h, skew=None, r=.07):
    big = (lambda p: skew((p[0], p[1]))) if skew else None
    return [pane("gasket", mid, right, up, w + .055, h + .055, RUB, .007, r + .025, .003, big), pane("glass", mid, right, up, w, h, GLASS, .010, r, .002, skew)]


def lines(points, w, mat, n, out=.0015):
    """Flat strips along a line on a flat side: the gaps of doors and flaps."""
    P = []
    for p, q in zip(points, points[1:]):
        d = (q - p).normalized(); s = n.cross(d) * w / 2; me = bpy.data.meshes.new("gap"); c = [p + s, p - s, q - s + d * w / 2, q + s + d * w / 2]; me.from_pydata([v + n * out for v in c], [], [(0, 1, 2, 3)]); me.update()
        if me.polygons[0].normal.dot(n) < 0: me.flip_normals()
        P.append(add("gap", me, mat, **D))
    return P


def spin(name, profile, mat, at, axis="Z", segments=32, angle=35):
    o = lathe(name, profile, mat, segments=segments, **D); m = {"Z": Matrix(), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(-math.pi / 2, 4, "X")}[axis]; o.data.transform(Matrix.Translation(at) @ m); o.data.update(); smooth(o, angle); return o


def rod(a, c, r, mat, seg=14):
    """A straight round bar."""
    a, c = Vector(a), Vector(c); o = lathe("rod", [(0, 0), (r * .82, 0), (r, r * .18), (r, (c - a).length - r * .18), (r * .82, (c - a).length), (0, (c - a).length)], mat, segments=seg, **D); o.data.transform(Matrix.Translation(a) @ V(0, 0, 1).rotation_difference(c - a).to_matrix().to_4x4()); o.data.update(); return o


def arch(o, y, r, x0, x1):
    c = spin("arch", [(0, x0), (r, x0), (r, x1), (0, x1)], BLACK, (0, y, R + .03), "X", 48); q = o.modifiers.new("a", "BOOLEAN"); q.operation, q.solver, q.object = "DIFFERENCE", "EXACT", c; q.material_mode = "TRANSFER"; apply(o); bpy.data.objects.remove(c)


def cab():
    w = 1.18; shell = prism("cab", CAB, WHITE, lambda y, z, d: V(-w + d, y, z), 2 * w, .055)
    for s in (-1, 1): arch(shell, -2.55, .63, s * 1.4, s * .60)
    harden(shell, 32); P = [shell]
    slope = V(0, .20, 1.26).normalized(); X = V(1, 0, 0); zy = lambda z: -3.60 + (z - 1.60) * .20 / 1.26
    P += window(V(0, zy(2.22), 2.22), X, slope, 2.02, 1.02, lambda p: (p[0] * (1 - .02 * (p[1] + .5)), p[1]), .09)
    for x in (-.80, .10):                                                                     # wipers
        P += [rod((x, zy(1.70) - .035, 1.695), (x + .62, zy(1.88) - .032, 1.87), .008, BLACK, 8), rod((x + .02, zy(1.70) - .024, 1.71), (x + .72, zy(1.90) - .024, 1.90), .011, RUB, 8), spin("pivot", [(0, 0), (.022, 0), (.022, .05), (0, .05)], BLACK, (x, zy(1.69) + .005, 1.69), "Y", 14)]
        P[-1].data.transform(Matrix.Translation((0, -.05, 0)))
    P.append(b("visor", (-1.02, -3.62, 2.845), (1.02, -3.34, 2.885), SATIN, .012)); P[-1].data.transform(Matrix.Translation((0, -3.42, 2.86)) @ Matrix.Rotation(.18, 4, "X") @ Matrix.Translation((0, 3.42, -2.86)))
    F = V(0, 0, 1)
    P.append(pane("nose", V(0, -3.598, 1.30), X, F, 1.36, .40, SATIN, .010, .05)); P += [b("slat", (-.62, -3.628, z), (.62, -3.604, z + .035), STEEL, .008) for z in (1.15, 1.225, 1.30, 1.375, 1.45)]
    P.append(b("bumper", (-1.21, -3.72, .50), (1.21, -3.48, .86), SATIN, .045)); P.append(b("bumper-strip", (-1.0, -3.727, .80), (1.0, -3.70, .825), ORANGE, .006)); P.append(pane("plate", V(0, -3.721, .66), X, F, .31, .155, "plastic-white", .005, .012, .001))
    for s in (-1, 1):
        P += [pane("lamp-frame", V(s * .90, -3.598, 1.12), X, F, .38, .26, SATIN, .016, .05), pane("indicator", V(s * 1.115, -3.596, 1.36), X, F, .07, .15, ORANGE, .014, .02), pane("fog", V(s * .80, -3.722, .62), X, F, .20, .10, LENS, .008, .03)]
        for x in (.82, .985): P += [spin("bezel", [(.066, 0), (.074, .012), (.078, .012), (.082, 0)], "metal-chrome-polished", (s * x, -3.612, 1.12), "Y", 32, 60), spin("headlight", [(0, .022), (.030, .020), (.055, .012), (.068, .002)], LENS, (s * x, -3.612, 1.12), "Y", 32, 60)]
        for p in P[-4:]: p.data.transform(Matrix.Translation((0, -3.612, 0)) @ Matrix.Scale(-1, 4, V(0, 1, 0)) @ Matrix.Translation((0, 3.612, 0))); p.data.flip_normals()
    for s in (-1, 1):
        n = V(s, 0, 0); right = V(0, s, 0); x = s * w; y_ = lambda y: s * y
        P += window(V(x, -2.42, 2.28), right, F, 1.42, .92, lambda p, s=s: (p[0] - s * (.13 * (p[1] + .46) if p[0] * s < 0 else 0) * -1, p[1]), .06)
        P += lines([V(x, -1.60, .98), V(x, -1.60, 2.86), V(x, -3.13, 2.86), V(x, -3.26, 1.70), V(x, -3.26, 1.12), V(x, -3.10, .98)], .010, BLACK, n); P += lines([V(x, -3.26, 1.62), V(x, -1.60, 1.62)], .004, BLACK, n)
        P += [b("handle-cup", (x - s * .004, -1.92, 1.46), (x + s * .004, -1.70, 1.54), BLACK, .003), b("handle", (x, -1.90, 1.485), (x + s * .030, -1.72, 1.515), SATIN, .010)]
        for z in (.58, .86): P.append(b("step", (s * 1.0, -1.90, z - .02), (s * 1.215, -1.40, z + .02), STEEL, .008))
        P.append(b("step-side", (s * 1.0, -1.42, .50), (s * 1.19, -1.38, 1.0), SATIN, .006))
        P.append(rod((s * 1.225, -1.49, 1.25), (s * 1.225, -1.49, 2.55), .016, STEEL)); P += [rod((s * 1.17, -1.49, z), (s * 1.225, -1.49, z), .012, STEEL, 10) for z in (1.27, 2.53)]
        fender = [(.655 * math.cos(a), .655 * math.sin(a)) for a in np.linspace(.06, math.pi - .18, 26)] + [(.60 * math.cos(a), .60 * math.sin(a)) for a in np.linspace(math.pi - .18, .06, 26)]
        P.append(prism("fender", fender, SATIN, lambda a, c, d, s=s: V(s * (1.10 + d), -2.55 + a, R + .03 + c), .125, .008))
        # mirrors on their arms, ahead of the doors
        P += [tube("mirror-arm", [V(s * 1.16, -3.30, 2.72), V(s * 1.36, -3.50, 2.70), V(s * 1.40, -3.52, 2.40), V(s * 1.38, -3.50, 1.95), V(s * 1.17, -3.38, 1.86)], [.014] * 5, BLACK, 10, **D), b("mirror", (s * 1.30, -3.545, 2.12), (s * 1.50, -3.455, 2.56), SATIN, .035), b("mirror-low", (s * 1.31, -3.545, 1.90), (s * 1.49, -3.46, 2.08), SATIN, .035)]
        P += [pane("mirror-glass", V(s * 1.40, -3.456, 2.34), V(-1, 0, 0), F, .165, .38, GLASS, .004, .02, .001), pane("mirror-glass", V(s * 1.40, -3.461, 1.99), V(-1, 0, 0), F, .145, .14, GLASS, .004, .02, .001)]
    for x in (-.55, -.28, 0, .28, .55): P.append(b("marker", (x - .045, -3.25, 3.005), (x + .045, -3.17, 3.055), ORANGE, .012))
    for x in (-.78, .78): P += [spin("beacon-foot", [(0, 0), (.085, 0), (.085, .03), (.07, .04), (0, .04)], BLACK, (x, -2.0, 3.04)), spin("beacon", [(.066, .038), (.066, .10), (.055, .14), (.03, .155), (0, .158)], ORANGE, (x, -2.0, 3.04), segments=28, angle=60)]
    P += [b("horn", (-.10, -2.9, 3.035), (.10, -2.5, 3.13), WHITE, .03)]
    return P


def hopper():
    """An open box behind the cab. On the right it steps back for the arm, and its edge slopes inward there so that nothing falls beside it."""
    P = [b("wall-front", (-1.19, -1.02, 1.0), (1.20, -.96, 2.92), GREEN, .012), b("wall-left", (1.14, -1.0, 1.0), (1.20, 1.10, 2.92), GREEN, .012), b("floor", (-.60, -.97, 1.10), (1.15, 1.10, 1.16), STEEL, .004)]
    P += [b("cheek", (-1.20, y0, .98), (-1.145, y1, 2.46), GREEN, .012) for y0, y1 in ((-1.02, -.62), (.62, 1.12))]
    P += [b("cheek-side", (-1.19, s * .62, .98), (-.60, s * .665, 2.46), GREEN, .010) for s in (-1, 1)]
    P.append(b("recess", (-.62, -.64, .98), (-.575, .64, 2.10), DARK, .006)); P.append(prism("lip", [(-.62, 2.07), (-.575, 2.05), (-.80, 2.46), (-.845, 2.47)], DARK, lambda x, z, d: V(x, -.64 + d, z), 1.28, .004))
    P += [b("rim", (-1.215, y0, 2.44), (-1.13, y1, 2.50), STEEL, .012) for y0, y1 in ((-1.03, -.60), (.60, 1.10))] + [b("rim", (1.125, -1.03, 2.90), (1.215, 1.10, 2.96), GREEN, .014), b("rim", (-1.20, -1.035, 2.90), (1.20, -.945, 2.96), GREEN, .014)]
    P.append(b("blade", (-.56, 1.02, 1.17), (1.12, 1.09, 2.35), STEEL, .012)); P += [b("blade-rib", (x - .03, .97, 1.2), (x + .03, 1.03, 2.3), STEEL, .008) for x in (-.3, .28, .86)]; P.append(b("dark", (-1.12, 1.09, 1.17), (1.12, 1.12, 3.2), BLACK, 0))
    for s in (-1, 1): P.append(b("post", (s * 1.10, -1.045, 1.0), (s * 1.215, -.955, 2.94), GREEN, .012))
    for y in (-.45, .05, .55): P.append(b("rib", (1.195, y - .035, 1.05), (1.235, y + .035, 2.88), GREEN, .010))
    return P


def loft(name, rows, mat, angle=30):
    n, m = len(rows), len(rows[0]); bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rows]
    for a, c in zip(vs, vs[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], c[(i + 1) % m], c[i]))
    bm.faces.new(vs[0]); bm.faces.new(vs[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **D); smooth(o, angle); return o


def section(y, k=1.0, drop=0.0, out=0.0):
    h = [(x * k + (out if x else 0), z - drop * (z - 1.0) + (out if z > 1.2 else 0)) for x, z in HALF]; return [V(x, y, z) for x, z in h] + [V(-x, y, z) for x, z in h[::-1][1:]]


def barrel():
    P = [loft("barrel", [section(1.10), section(4.42)], GREEN, 30)]
    for y in (1.14, 2.02, 2.90, 3.78): P.append(loft("hoop", [section(y - .045, out=.004), section(y - .035, out=.030), section(y + .035, out=.030), section(y + .045, out=.004)], GREEN, 30))
    # the tailgate: a bulge with a strong frame, its hinges at the top and its locks at the bottom
    P.append(loft("gate-frame", [section(4.44, out=.012), section(4.45, out=.034), section(4.54, out=.034), section(4.55, out=.012)], GREEN, 30)); P.append(loft("gate", [section(4.54), section(4.72, .985, .02), section(4.86, .95, .055), section(4.94, .90, .10), section(4.97, .82, .16)], GREEN, 40))
    F, Bk = V(0, 0, 1), V(-1, 0, 0)
    for x in (-.55, .55): P += [b("hinge", (x - .06, 4.36, 3.36), (x + .06, 4.70, 3.47), SATIN, .012), rod((x - .09, 4.50, 3.45), (x + .09, 4.50, 3.45), .03, STEEL)]
    for s in (-1, 1):
        P += [rod((s * 1.245, 3.62, 2.78), (s * 1.245, 4.12, 2.90), .040, SATIN), rod((s * 1.245, 4.10, 2.895), (s * 1.245, 4.50, 2.99), .020, "metal-chrome-polished"), b("lug", (s * 1.18, 3.56, 2.70), (s * 1.285, 3.66, 2.84), SATIN, .012), b("lug", (s * 1.18, 4.46, 2.93), (s * 1.285, 4.55, 3.05), SATIN, .012), b("lock", (s * 1.10, 4.42, 1.00), (s * 1.26, 4.60, 1.22), SATIN, .015)]
        P += [b("lamps", (s * .72, 4.80, .74), (s * 1.18, 4.90, .92), SATIN, .015)] + [spin("lamp", [(.07, 0), (.066, .012), (.04, .020), (0, .022)], m, (s * x, 4.898, .83), "Y", 28, 60) for x, m in ((.81, LENS), (.95, ORANGE), (1.09, RED))]
        P.append(b("stripe", (s * 1.2255, 1.20, 1.985), (s * 1.2315, 4.40, 2.065), ORANGE, .002)); P += [spin("side-lamp", [(.034, 0), (.03, .012), (0, .016)], ORANGE, (0, 0, 0), "X", 18, 60)]; P[-1].data.transform((Matrix.Scale(-1, 4, V(1, 0, 0)) if s < 0 else Matrix()) ); P[-1].data.transform(Matrix.Translation((s * 1.196, 1.6, 1.33)))
        P.append(b("reflect", (s * .60, 4.955, 1.30), (s * .95, 4.965, 1.36), RED, .002))
    P += [pane("stripes", V(0, 4.968, 1.75), Bk, F, 1.5, .10, ORANGE, .006, .01, .001), b("beam", (-1.20, 4.72, .66), (1.20, 4.82, .98), SATIN, .02), pane("plate", V(0, 4.821, .83), Bk, F, .31, .155, "plastic-white", .005, .012, .001), b("beacon-bar", (-.30, 4.40, 3.45), (.30, 4.52, 3.50), ORANGE, .018)]
    # a ladder on the left side
    P += [rod((1.30, y, 1.15), (1.30, y, 3.10), .015, STEEL, 10) for y in (1.36, 1.72)] + [rod((1.30, 1.36, z), (1.30, 1.72, z), .013, STEEL, 10) for z in np.arange(1.3, 3.1, .3)] + [rod((1.19, y, z), (1.30, y, z), .012, STEEL, 8) for y in (1.36, 1.72) for z in (1.22, 3.02)]
    return P


def frame():
    P = [b("rail", (s * .37, -3.35, .70), (s * .46, 4.76, .94), DARK, .010) for s in (-1, 1)] + [b("cross", (-.40, y - .05, .74), (.40, y + .05, .90), DARK, .010) for y in (-3.2, -1.2, 1.5, 2.8, 4.5)]
    P.append(b("floor-frame", (-1.10, 1.12, .955), (1.10, 4.42, 1.03), DARK, .008)); P += [b("sub", (-.58, -1.0, .94), (1.16, 1.1, 1.03), DARK, .008)]
    for n, y in AXLES: P.append(rod((-.95, y, R), (.95, y, R), .065, DARK, 16))
    for y in (2.20, 3.42): P.append(spin("differential", [(0, -.17), (.10, -.16), (.17, -.08), (.185, 0), (.17, .08), (.10, .16), (0, .17)], DARK, (0, y, R), "Y", 24, 60))
    for s in (-1, 1):
        for y in (2.20, 3.42): P.append(b("spring", (s * .47, y - .52, .60), (s * .56, y + .52, .66), DARK, .008))
        for y in (1.56, 4.10): P.append(b("flap", (s * .64, y - .008, .24), (s * 1.20, y + .008, .98), RUB, .004))
        P.append(rod((s * .5, 1.56, .97), (s * 1.2, 1.56, .97), .014, DARK, 8))
    # left side: the tank with its steps, and the battery box. Right side: air tanks under the hopper, behind the arm
    P += [spin("tank", [(0, -.52), (.24, -.52), (.27, -.50), (.27, .50), (.24, .52), (0, .52)], STEEL, (.86, -.42, .70), "Y", 36)] + [spin("strap", [(.272, y - .022), (.279, y - .02), (.279, y + .02), (.272, y + .022)], DARK, (.86, -.42, .70), "Y", 36) for y in (-.3, .3)] + [spin("cap", [(0, .27), (.045, .27), (.05, .30), (.045, .32), (0, .322)], BLACK, (.98, -.72, .67))]
    P += [b("batteries", (.60, .28, .46), (1.16, .92, .90), SATIN, .025), b("battery-lid", (.59, .27, .88), (1.175, .93, .925), STEEL, .012)] + [b("latch", (1.16, y - .02, .66), (1.18, y + .02, .80), STEEL, .005) for y in (.44, .76)]
    P += [spin("air-tank", [(0, -.24), (.07, -.23), (.105, -.19), (.105, .19), (.07, .23), (0, .24)], DARK, (-.80, 1.10, .68), "Y", 24, 60)]
    # between the cab and the hopper: exhaust, air intake, hoses
    P += [spin("exhaust", [(0, 0), (.085, 0), (.085, 1.05), (.055, 1.12), (.055, 1.85), (.048, 1.85), (.048, 1.70), (0, 1.70)], "steel-brushed-dark", (.86, -1.20, 1.25), segments=28), b("intake", (-.98, -1.31, 1.05), (-.62, -1.07, 2.55), SATIN, .04)] + [b("intake-slot", (-.94, -1.316, z), (-.66, -1.30, z + .02), BLACK, .003) for z in np.arange(2.2, 2.5, .05)] + [tube("hose", [V(x, -1.36, 1.35), V(x + .02, -1.22, 1.12), V(x, -1.0, 1.30)], [.016] * 3, RUB, 8, **D) for x in (-.15, -.05, .05)]
    P.append(b("cooler", (-.45, -1.30, 1.0), (.55, -1.08, 1.08), DARK, .01))
    # what the arm slides in
    P += [b("guide", (-.60, s * .40 - .085, .40), (.55, s * .40 + .085, .585), DARK, .010) for s in (-1, 1)] + [b("hanger", (x - .03, s * .40 - .05, .57), (x + .03, s * .40 + .05, .96), DARK, .006) for s in (-1, 1) for x in (-.5, .45)]
    return P


def slide():
    """What moves out: two bars, the posts on them, and the shaft with its drive."""
    X, Z = SHAFT; P = [b("bar", (-.78, s * .40 - .055, .435), (.50, s * .40 + .055, .55), STEEL, .010) for s in (-1, 1)] + [b("foot", (-.86, -.49, .42), (-.70, .49, .565), ORANGE, .015)]
    for s in (-1, 1):
        P.append(prism("post", [(-.84, .54), (-.70, .54), (-.70, 1.86), (-.80, 2.06), (-.98, 2.06), (-1.0, 1.86), (-.84, 1.66)], ORANGE, lambda x, z, d, s=s: V(x, s * .40 - .03 + d, z), .06, .008)); P.append(spin("bearing", [(0, -.05), (.075, -.05), (.082, -.042), (.082, .042), (.075, .05), (0, .05)], SATIN, (X, s * .40, Z), "Y", 28))
        P.append(tube("hose", [V(-.72, s * .30, .60), V(-.69, s * .27, 1.10), V(-.70, s * .26, 1.60), V(-.82, s * .24, 1.90)], [.014] * 4, RUB, 8, **D))
    P += [b("brace", (-.78, -.38, 1.16), (-.72, .38, 1.24), ORANGE, .008), spin("drive", [(0, -.21), (.095, -.21), (.10, -.20), (.10, .20), (.095, .21), (0, .21)], DARK, (X, 0, Z), "Y", 32)]
    P += [spin("bolt", [(0, -.008), (.014, -.008), (.014, 0), (0, 0)], STEEL, (X + .055 * math.cos(a), s * .456, Z + .055 * math.sin(a)), "Y", 6) for s in (-1, 1) for a in np.arange(0, TAU, TAU / 6)]
    return P


def arm():
    """Hangs from the shaft. At its lower end the head with the pins of the two fingers."""
    X, Z = SHAFT; P = [prism("beam", [(-1.0, 2.05), (-.93, 2.08), (-.86, 2.05), (-.865, 1.80), (-.885, .60), (-1.02, .60), (-1.05, 1.0), (-1.03, 1.80)], ORANGE, lambda x, z, d, s=s: V(x, s * .285 - .025 + d, z), .05, .008) for s in (-1, 1)]
    P += [b("web", (-.99, -.27, z), (-.90, .27, z + .07), ORANGE, .008) for z in (.95, 1.32, 1.66)] + [b("head", (-1.075, -.44, .43), (-.93, .44, .67), SATIN, .015), b("pad", (-1.105, -.17, .45), (-1.07, .17, .65), RUB, .010)]
    P += [rod((-1.05, s * .385, .40), (-1.05, s * .385, .70), .034, STEEL, 18) for s in (-1, 1)] + [rod((-.93, -.25, .74), (-.93, .25, .74), .032, SATIN), rod((-.93, .20, .74), (-.93, .40, .74), .017, "metal-chrome-polished")]
    P += [b("stripe", (-1.047, s * .285 - .026, z), (-1.02, s * .285 + .026, z + .05), BLACK, .001) for s in (-1, 1) for z in (1.10, 1.22, 1.34, 1.46)]
    return P


def finger(s):
    """Two curved bars around the side of a bin. In its place it is closed."""
    line = [(-.0, 0), (-.10, .035), (-.24, .020), (-.40, -.065), (-.56, -.120), (-.68, -.165), (-.76, -.245)]; P = []
    for z in (.465, .605): P.append(tube("claw", [V(-1.05 + x, s * (.385 + y), z) for x, y in line], [.026, .026, .024, .022, .020, .018, .016], ORANGE, 12, **D))
    for a, c in ((1, 2), (3, 4), (5, 6)): p, q = line[a], line[c]; P.append(prism("plate", [(p[0], p[1]), (q[0], q[1]), (q[0], q[1] - .018), (p[0], p[1] - .018)], RUB if a > 1 else SATIN, lambda x, y, d: V(-1.05 + x, s * (.385 + y), .455 + d), .16, .004))
    P.append(spin("sleeve", [(.036, .42), (.052, .42), (.052, .68), (.036, .68)], ORANGE, (-1.05, s * .385, 0), segments=24)); return P


def wheel(name, y, side):
    """Around X. A tall tire with three grooves and a steel rim with ten bolts. The rear ones are two beside each other."""
    front = name == "front"; W = .28; r = .292; half = [(r - .006, W * .40), (r + .008, W * .47), (r + .05, W * .51), (R - .07, W * .51), (R - .025, W * .47), (R - .006, W * .41), (R, W * .30)]; tire = half + [(q, -z) for q, z in half[::-1]]; P = []
    for off in ((0,) if front else (0, -.33)):
        P.append(lathe("tire", [(q, z + off) for q, z in tire], RUB, segments=56, **D)); smooth(P[-1], 60); P += [lathe("groove", [(R + .0008, z + off - .005), (R + .0008, z + off + .005)], BLACK, segments=56, **D) for z in (-.055, 0, .055)]
    dish = [(r + .002, W * .43), (r - .004, W * .455), (r - .014, W * .43), (r - .022, W * .30), (r - .035, .0 if front else -.02), (.235, .015 if front else -.05), (.20, .055 if front else -.055), (.105, .058 if front else -.055), (.10, .09 if front else .03), (.088, .115 if front else .10), (.05, .125 if front else .115), (0, .127 if front else .117)]
    P.append(lathe("rim", dish, WHITE, segments=48, **D)); face = .057 if front else -.055
    for k in range(10):
        a = k * TAU / 10; n = lathe("nut", [(.014, 0), (.014, .020), (.008, .030), (0, .030)], STEEL, segments=6, **D); n.data.transform(Matrix.Translation((.150 * math.cos(a), .150 * math.sin(a), face))); P.append(n); h = lathe("hole", [(.018, .003), (0, .003)], BLACK, segments=14, **D); h.data.transform(Matrix.Rotation(.5 * TAU / 10 + a, 4, "Z") @ Matrix.Translation((.2175, 0, .035 if front else -.0525)) @ Matrix.Rotation(math.atan2(.04 if front else -.005, .035), 4, "Y")); P.append(h)
    P.append(lathe("behind", [(0, -W * .4), (r - .02, -W * .4)], BLACK, segments=32, **D))
    o = join(f"truck-wheel-{name}-{side}", P); s = 1 if side == "left" else -1; o.data.transform(Matrix.Rotation(math.pi / 2 * s, 4, "Y")); o.data.update(); o.location = (s * (1.055 if front else 1.065), y, R); o["role"] = "dynamic"; world_uv(o); return o


def pivoted(name, parts, at):
    o = join(name, parts); at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.data.update(); o.location = at; o["role"] = "dynamic"; world_uv(o); return o


def build():
    body = join("truck-body", cab() + hopper() + barrel() + frame()); body["role"] = "dynamic"; world_uv(body)
    X, Z = SHAFT; pivoted("truck-slide", slide(), (X, 0, Z)); pivoted("truck-arm", arm(), (X, 0, Z))
    for n, s in (("front", -1), ("back", 1)): pivoted(f"truck-finger-{n}", finger(s), (-1.05, s * .385, .535))
    for n, y in AXLES:
        for side in ("left", "right"): wheel(n, y, side)
