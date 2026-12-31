"""Adjustable king base. `frame` is fixed: square steel tube on six round legs, cross bars, and two motors. `deck` is the padded board in black
cloth that bends (see bend.py), with an even ring of points every 3.5 cm along the bed."""
import math
from bl.common import *
from mathutils import noise

STEEL, CLOTH, BLACK = "metal-black-powder", "fabric-ticking-black", "plastic-black-matte"
X, Y, TOP, THICK = .962, 1.012, .330, .070


def deck():
    """One padded mat: rounded edges all around, a welt along the lower edge, and cross seams where the boards inside meet."""
    r = .020; nx, ny = 26, 60; xs = [-X + r + (2 * X - 2 * r) * i / nx for i in range(nx + 1)]; ys = [-Y + r + (2 * Y - 2 * r) * i / ny for i in range(ny + 1)]
    edge = [math.radians(a) for a in (67.5, 45, 22.5, 0)]; bm = bmesh.new(); prof = lambda lo, hi: [(lo + r - r * math.sin(a), 0) for a in edge]
    X_ = [(-X + r - r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (90, 60, 30)] + [(x, 0) for x in xs] + [(X - r + r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (30, 60, 90)]
    Y_ = [(-Y + r - r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (90, 60, 30)] + [(y, 0) for y in ys] + [(Y - r + r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (30, 60, 90)]
    seam = lambda y: sum(math.exp(-((y - s) / .012) ** 2) for s in (.102, -.345, -.10))
    def face(z, up):
        g = []
        for y, dy in Y_:
            row = []
            for x, dx in X_:
                d = min(r, max(dx, dy) if min(dx, dy) == 0 else r - max(0, r - math.hypot(dx, dy)))
                row.append(bm.verts.new((x, y, z - up * (min(r, d) + (.004 * seam(y) if up > 0 else 0) - (.0015 * noise.noise(Vector((x * 6, y * 6, 1))) if d == 0 and up > 0 else 0)))))
            g.append(row)
        for j in range(len(g) - 1):
            for i in range(len(g[0]) - 1): q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]); bm.faces.new(q if up > 0 else q[::-1])
        return g
    a, b = face(TOP, 1), face(TOP - THICK, -1); ring = lambda g: g[0][:-1] + [r_[-1] for r_ in g[:-1]] + g[-1][:0:-1] + [r_[0] for r_ in g[:0:-1]]
    A, B = ring(a), ring(b); n = len(A)
    for i in range(n): bm.faces.new((B[i], B[(i + 1) % n], A[(i + 1) % n], A[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("deck"); bm.to_mesh(me); bm.free(); o = add("deck", me, CLOTH, role="dynamic"); smooth(o, 50); world_uv(o); return o


def tube_box(lo, hi, mat=STEEL, bevel=.004): return box("bar", lo, hi, mat, bevel=bevel)


def build():
    deck(); parts = []; lo, hi, x, y = .205, .252, .915, .955; w = .040
    for s in (-1, 1):
        parts.append(tube_box((s * x, -y, lo), (s * (x - w), y, hi))); parts.append(tube_box((-x + w + .0002, s * y, lo), (x - w - .0002, s * (y - w), hi)))
    for cy in (-.50, -.02, .50): parts.append(tube_box((-x + w + .0002, cy - .02, lo + .003), (x - w - .0002, cy + .02, hi - .003)))
    parts.append(tube_box((-.02, -y + w + .0002, lo + .006), (.02, -.5202, hi - .006))); parts.append(tube_box((-.02, .5202, lo + .006), (.02, y - w - .0002, hi - .006)))
    for sx in (-1, 0, 1):                                  # legs: steel tube, a mounting plate, a rubber foot
        for sy in (-.83, 0, .83):
            if sx == 0 and sy == 0: continue
            cx = sx * (x - w / 2 - .004); leg = lathe("leg", [(0, .0060), (.0215, .0060), (.0235, .0085), (.0235, .1975), (.0225, .1985), (0, .1985)], STEEL, 20); foot = lathe("foot", [(0, 0), (.0250, 0), (.0262, .0014), (.0262, .0150), (.0250, .0170), (.0233, .0172)], "rubber-black", 20)
            plate = box("plate", (-.034, -.034, .1980), (.034, .034, lo + .0004), STEEL, bevel=.0015)
            for o in (leg, foot, plate): o.location = (cx, sy, 0); apply_transform(o); parts.append(o)
    for cy, side in ((.27, 1), (-.27, -1)):                # a motor for the back and one for the legs, each pushing a cross bar
        parts.append(box("motor", (-.065, cy - .10, .110), (.065, cy + .06, .196), BLACK, bevel=.008)); parts.append(box("gear", (.066, cy - .06, .125), (.125, cy + .02, .188), BLACK, bevel=.010))
        rod = lathe("rod", [(0, 0), (.016, 0), (.016, .20), (.012, .204), (.012, .27), (0, .27)], STEEL, 16); rod.rotation_euler = (math.radians(-90 * side), 0, 0); rod.location = (0, cy + (.06 if side > 0 else -.10), .152); apply_transform(rod); parts.append(rod)
        for sx in (-1, 1): parts.append(box("hanger", (sx * .078 - .004, cy - .05, .13), (sx * .078 + .004, cy - .01, lo + .01), STEEL, bevel=.001))
    parts.append(box("control", (.30, -.10, .150), (.46, .02, .200), BLACK, bevel=.006))
    for o in parts: world_uv(o)
    join("frame", parts)["role"] = "shell"
