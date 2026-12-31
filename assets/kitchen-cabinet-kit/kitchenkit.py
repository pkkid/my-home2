"""The white kitchen cabinets: frames, doors with a flat field and an arch (wall units) or straight (base units), slab drawer fronts, black bar pulls, crown, quartz tops.
Fronts face -Y. y = 0 is the face of the frame. See plan.py for the units."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bl.common import *
import bathkit
from cabinetry import mesh, shift
from plan import *
WHITE, BLUE, PULL, STONE, BOX = "paint-cabinet-kitchen", "paint-cabinet-blue-sea", "metal-black-powder", "quartz-white-veined", "wood-maple"
LOOK = {"paint": WHITE}


def board(lo, hi, mat=None, bevel=0.0010, seed=0):
    o = box("board", lo, hi, mat or LOOK["paint"], bevel=bevel); world_uv(o); shift(o, seed) if seed else None; return o


def outline(x0, x1, z0, z1, i, rise=0.0, n=0):
    """A rectangle moved inward by i, counterclockwise from the lower left. With n it has n + 1 points along the top, which can be an arch between two small shoulders."""
    a, b = x0 + i, x1 - i
    if not n: return [(a, z0 + i), (b, z0 + i), (b, z1 - i), (a, z1 - i)]
    out = [(a, z0 + i), (b, z0 + i)]
    for k in range(n + 1): u = 1 - 2 * k / n; out.append(((a + b) / 2 + u * (b - a) / 2, z1 - i - rise * min(1, abs(u) / 0.90) ** 2))
    return out


def rings(name, loops, mat, caps=True, closed=False, seed=0):
    v = [p for l in loops for p in l]; n = len(loops[0]); f = []
    for k in range(len(loops) if closed else len(loops) - 1): a, b = k * n, (k + 1) % len(loops) * n; f += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
    if caps and not closed: f += [tuple(range(n)), tuple(range(len(v) - n, len(v)))]
    o = mesh(name, v, f, mat, angle=30); world_uv(o); shift(o, seed); return o


EDGE_IN = [(0.0010, T), (0, T - 0.0010), (0, 0.0045), (0.0010, 0.0018), (0.0034, 0.0002), (0.0044, 0)]
def door(x0, x1, z0, z1, arch=False, seed=0, stile=0.056, pane=False):
    """A framed door with a flat field that lies 7 mm back. pane: an open frame for glass."""
    y = -T; n = 16 if arch else 0; r = 0.052 if arch and x1 - x0 > 0.25 else 0.036 if arch else 0; s = stile; out = lambda i, d: [(x, y + d, z) for x, z in outline(x0, x1, z0, z1, i, 0, n)]; ins = lambda i, d: [(x, y + d, z) for x, z in outline(x0, x1, z0, z1, i, r, n)]
    L = [out(i, d) for i, d in EDGE_IN] + [ins(s, 0), ins(s + 0.0008, 0.0008), ins(s + 0.0022, 0.0040), ins(s + 0.0050, 0.0056), ins(s + 0.0110, 0.0062)]
    if pane: return rings("door", L[1:] + [ins(s + 0.0110, T), out(0, T)], LOOK["paint"], closed=True, seed=seed)
    return rings("door", L + [ins(s + 0.0116, 0.0074)], LOOK["paint"], seed=seed)


def slab_front(x0, x1, z0, z1, seed=0):
    """A drawer front: one flat board with a stepped, rounded edge."""
    P = [(0.0010, T), (0, T - 0.0010), (0, 0.0078), (0.0012, 0.0062), (0.0040, 0.0056), (0.0056, 0.0050), (0.0070, 0.0028), (0.0096, 0.0010), (0.0130, 0.0002), (0.0145, 0)]
    return rings("front", [[(x, d - T, z) for x, z in outline(x0, x1, z0, z1, i)] for i, d in P], LOOK["paint"], seed=seed)


def pull(x, z, upright=False, length=0.152):
    """A black bar on two posts, bowed out a little. It sits on the face of a front."""
    n = 8; f = -T; h = length / 2; P = []
    for k in range(n + 1): t = -1 + 2 * k / n; P.append((t * h, f - 0.0285 - 0.0035 * (1 - t * t)))
    w, d = 0.0052, 0.0040; loops = []
    for k, (a, y) in enumerate(P): e = 0.8 if k in (0, n) else 1; loops.append([(a, y + dy * e, dz * e) for dy, dz in ((-d, -w + 0.0014), (-d, w - 0.0014), (-d + 0.0014, w), (d - 0.0014, w), (d, w - 0.0014), (d, -w + 0.0014), (d - 0.0014, -w), (-d + 0.0014, -w))])
    parts = [rings("bar", loops, PULL)] + [box("post", (s * 0.056 - 0.0050, f - 0.0300, -0.0050), (s * 0.056 + 0.0050, f + 0.0003, 0.0050), PULL, bevel=0.0012) for s in (-1, 1)]
    for p in parts[1:]: world_uv(p)
    o = join("pull", parts); o.data.transform(Matrix.Translation((x, 0, z)) @ (Matrix.Rotation(math.radians(90), 4, "Y") if upright else Matrix())); return o


def pivoted(name, parts, at, role="dynamic"):
    for p in parts:
        if not p.data.uv_layers: world_uv(p)
    o = join(name, parts); at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.location = at; o["role"] = role; return o


def cup_hinges(edge, side, z0, z1):
    """The hidden hinges behind a door: a plate on the inside of the frame."""
    out = []
    for z in (z0 + 0.09, z1 - 0.09): out.append(box("hinge", (min(edge, edge - side * 0.030), T + 0.0005, z - 0.024), (max(edge, edge - side * 0.030), T + 0.0065, z + 0.024), "metal-nickel-brushed", bevel=0.0012)); world_uv(out[-1])
    return out


def drawer_box(a, b, z0, z1, deep=0.47):
    """Thin maple boards, open at the top, behind a drawer front."""
    a, b, y0, y1, lo, hi, w = a + 0.030, b - 0.030, 0.0005, deep, z0 + 0.018, z1 - 0.022, 0.012; q = lambda p, r, e=0.0010, s=0: board(p, r, BOX, e, s)
    return [q((a, y0, lo), (a + w, y1, hi), s=3), q((b - w, y0, lo), (b, y1, hi), s=5), q((a + w - .0002, y0, lo), (b - w + .0002, y0 + w, hi), s=7), q((a + w - .0002, y1 - w, lo), (b - w + .0002, y1, hi), s=9), q((a + w - .0005, y0 + w - .0005, lo + 0.004), (b - w + .0005, y1 - w + .0005, lo + 0.011), 0, 11)]


def frame(x0, x1, z0, z1, holes, y0=0.0, y1=T):
    """The face frame as boards that only touch, around rectangular holes."""
    xs = sorted({x0, x1, *(h[0] for h in holes), *(h[1] for h in holes)}); out = []
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        mid = (a + b) / 2; low = z0; mine = sorted((h[2], h[3]) for h in holes if h[0] < mid < h[1])
        for c, d in mine + [(z1, z1)]:
            if c - low > 1e-4: out.append(board((a, y0, low), (b, y1, c), bevel=0, seed=k))
            low = d
    return out


def run(units, z0, z1, deep, base, arch=False, shelves=(), ends=(True, True), glass=None, shelf_deep=None):
    """All cabinets of a run. Returns (parts that stay, hardware). Units that open are hollow and lined, a sink unit has no shelf and no top, the others are closed boxes behind their fronts."""
    P, H, holes = [], [], []; F = fronts(units, z0, z1, base); o = 0.012
    for k, (t, name, a, b, c, d, side, u, opens) in enumerate(F):
        if t == "panel": P.append(slab_front(a, b, c, d, k + 1)); continue
        if t == "drawer":
            fr = [slab_front(a, b, c, d, k + 1), pull((a + b) / 2, (c + d) / 2)]
            if opens: pivoted(name, fr + drawer_box(a, b, c, d), ((a + b) / 2, 0, c)); holes.append((a + o, b - o, c + o, d - o))
            else: P.append(fr[0]); H.append(fr[1])
            continue
        x = b - 0.030 if side < 0 else a + 0.030; z = d - 0.115 if base else c + 0.115; short = d - c < 0.4; z = c + 0.095 if short else z
        fr = [door(a, b, c, d, arch, k + 1), pull(x, z, True)]
        if opens: pivoted(name, fr, (a if side < 0 else b, -0.003, (c + d) / 2)); holes.append((a + o, b - o, c + o, d - o)); H += cup_hinges(a + o if side < 0 else b - o, side, c, d)
        else: P.append(fr[0]); H.append(fr[1])
    x0, x1 = units[0][0], units[-1][1]; P += frame(x0, x1, z0, z1, holes); f = T
    for k, (a, b, kind, opens) in enumerate(units):
        for x, s in ((a, 1), (b, -1)):
            outer = x in (x0, x1)
            if opens or outer: P.append(board((min(x, x + s * T), f, z0), (max(x, x + s * T), deep, z1), bevel=0, seed=20 + k))
        i0, i1 = (a + T, b - T)
        P.append(board((i0, f, z0), (i1, deep, z0 + T), bevel=0, seed=30 + k)); sink = kind[0] == "F"; P += [] if sink else [board((i0, f, z1 - T), (i1, deep, z1), bevel=0, seed=33 + k)]; P.append(board((i0, deep - 0.005, z0 + T), (i1, deep, z1 - (0 if sink else T)), bevel=0, seed=36 + k))
        if opens and not sink:
            sd = shelf_deep or (0.40 if base else deep - 0.045)
            for z in shelves: P.append(board((i0 + 0.001, deep - 0.0055 - sd, z - 0.018), (i1 - 0.001, deep - 0.0055, z), bevel=0.0012, seed=40 + k))
    if base: P.append(board((x0, 0.070, 0), (x1, 0.082, z0 + 0.0005), bevel=0, seed=50)); P += [board((min(x, x + s * T), 0.082, 0), (max(x, x + s * T), deep, z0 + 0.0005), bevel=0, seed=51) for x, s in ((x0, 1), (x1, -1))]
    return P, H


CROWN = [(0, 0), (0.0070, 0), (0.0085, 0.0020), (0.0085, 0.0100), (0.0150, 0.0140), (0.0170, 0.0260), (0.0240, 0.0390), (0.0360, 0.0490), (0.0430, 0.0530), (0.0430, 0.0590), (0.0510, 0.0620), (0.0540, 0.0660), (0.0540, 0.0760), (0, 0.0760)]
def crown(path, z, before=None, after=None):
    """The molding on top of the wall cabinets, along (x, y) points from left to right, outside on the right hand. before, after: which way it comes from and goes on next door, for a clean miter."""
    P = [Vector(p) for p in path]; n = len(P); L = []; nor = lambda d: Vector((d.y, -d.x))
    for i, p in enumerate(P):
        a = (p - P[i - 1]).normalized() if i else Vector(before).normalized() if before else (P[1] - p).normalized(); b = (P[i + 1] - p).normalized() if i < n - 1 else Vector(after).normalized() if after else a
        m = (nor(a) + nor(b)).normalized(); m = m / m.dot(nor(a)); L.append([(p.x + m.x * u, p.y + m.y * u, z + v) for u, v in CROWN])
    return rings("crown", L, LOOK["paint"], seed=4)


def top(name, outer, holes=(), z=TOP, thick=0.030, ease=0.0022): return bathkit.slab(name, outer, list(holes), z, z + thick, STONE, ease=ease)


def splash(lo, hi):
    o = box("splash", lo, hi, STONE, bevel=0.0018); world_uv(o); return o


def finish(name, parts, role="shell"):
    for p in parts:
        if not p.data.uv_layers: world_uv(p)
    o = join(name, parts); o["role"] = role; return o


def move_all(dx, dy, dz=0.0):
    """Moves the finished asset so that its origin is the middle of its place."""
    for o in bpy.data.objects:
        if tuple(o.location) != (0, 0, 0): o.location += Vector((dx, dy, dz))
        else: o.data.transform(Matrix.Translation((dx, dy, dz)))
