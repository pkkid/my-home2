"""Parts shared by all special windows and doors of the house: mitered frames, sashes, grids, casing, stools, door leaves, hinges.

Everything is seen from the room: x to the right, z up, the room at y < 0 and outdoors at y > 0. y = 0 is the middle of the wall.
Frames come in two objects, `in` and `out`, that meet at the glass, so that light maps never mix indoors with outdoors.

A `shape` is a function: shape(inset) gives the outline moved inward by that much, counterclockwise as seen from the room.
A `walk` is a cross-section [(inset, y), ...], walked from the outer edge over the room side to the opening, then back outdoors."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from bl.common import add, box, harden, join, lathe, run_length, smooth, tube, unroll, world_uv

VINYL, TRIM, DOOR = "vinyl-white", "paint-trim-white", "paint-door-white"
WALL, THIN = 0.165 / 2, 0.114 / 2                       # half the thickness of an outside wall and of one between rooms


# ---------------------------------------------------------------- outlines

def rect(x0, z0, x1, z1): return lambda i: [(x0 + i, z0 + i), (x1 - i, z0 + i), (x1 - i, z1 - i), (x0 + i, z1 - i)]


def legs(x0, z0, x1, z1):
    """Open at the bottom, like the trim around a door."""
    return lambda i: [(x1 - i, z0), (x1 - i, z1 - i), (x0 + i, z1 - i), (x0 + i, z0)]


def uneven(x0, z0, x1, z1, r, left=None, bottom=None, right=None, top=None):
    """A rectangle whose four rails have their own widths. r is the width the walk is written for."""
    l, b, q, t = (r if v is None else v for v in (left, bottom, right, top))
    s = lambda i, w: i if i < r / 2 else w - (r - i)
    return lambda i: [(x0 + s(i, l), z0 + s(i, b)), (x1 - s(i, q), z0 + s(i, b)), (x1 - s(i, q), z1 - s(i, t)), (x0 + s(i, l), z1 - s(i, t))]


def octagon(cx, cz, side):
    """side: from the center to the middle of a side."""
    c = math.cos(math.pi / 8); return lambda i: [(cx + (side - i) / c * math.cos(a), cz + (side - i) / c * math.sin(a)) for a in (math.pi / 8 + k * math.pi / 4 for k in range(8))]


def arch(cx, z0, rx, rz, n=48):
    """Half an ellipse on a straight foot, the shape the wall is cut to."""
    def f(i):
        a, b = rx - i, rz - i; low = z0 + i; out = []           # close to a true offset, because the arch is nearly round
        t0 = math.asin(min(0.9, i / b))
        for k in range(n + 1): t = t0 + (math.pi - 2 * t0) * k / n; out.append((cx + a * math.cos(t), z0 + b * math.sin(t)))
        out[0] = (out[0][0], low); out[-1] = (out[-1][0], low); return out
    return f


def bow(cx, z0, rx, rz, n=48):
    """Only the curve of an arch, open at the foot."""
    return lambda i: [(cx + (rx - i) * math.cos(math.pi * k / n), z0 + (rz - i) * math.sin(math.pi * k / n)) for k in range(n + 1)]


# ---------------------------------------------------------------- solids

def _mesh(name, bm, mat, angle=50, flat=None, **kw):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if flat: unroll(me, flat)
    o = add(name, me, mat, **kw); harden(o, angle); return o


def soft(walk, r=0.002, keep=(), n=2):
    """Rounds the corners of a cross-section. keep: numbers of corners that stay sharp."""
    out = [walk[0]]
    for k in range(1, len(walk) - 1):
        a, b, c = (Vector(walk[k + j]) for j in (-1, 0, 1)); u, v = a - b, c - b; q = min(r, u.length * 0.48, v.length * 0.48)
        if k in keep or q < 1e-5 or abs(u.normalized().dot(v.normalized())) > 0.995: out.append(walk[k]); continue
        p0, p2 = b + u.normalized() * q, b + v.normalized() * q
        out += [tuple(p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p2 * t * t) for t in (j / n for j in range(n + 1))]
    return out + [walk[-1]]


def ring(name, shape, walk, mat, closed=True, angle=50, molding=False, **kw):
    """Runs a cross-section around an outline, mitered at the corners."""
    bm = bmesh.new(); loops = [[bm.verts.new((x, y, z)) for x, z in shape(i)] for i, y in walk]; n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for k in range(n if closed else n - 1): j = (k + 1) % n; bm.faces.new((a[k], a[j], b[j], b[k]))
    flat = None
    if molding: run = run_length(walk); flat = [Vector((x, walk[0][1], z)) for r in run for x, z in shape(walk[-1][0] - (run[-1] - r))]
    return _mesh(name, bm, mat, angle, flat, **kw)


def ledge(name, x0, x1, y, rise, mat, caps=True, **kw):
    """A board or molding on a wall with returned ends: a stool, an apron, a mantel shelf. rise: [(out from the wall, z), ...] from the bottom up."""
    bm = bmesh.new(); loops = [[bm.verts.new(p) for p in ((x0 - d, y, z), (x0 - d, y - d, z), (x1 + d, y - d, z), (x1 + d, y, z))] for d, z in rise]
    for a, b in zip(loops, loops[1:]):
        for k in range(3): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    if caps: bm.faces.new(loops[-1]); bm.faces.new(loops[0][::-1])
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6); return _mesh(name, bm, mat, 50, **kw)


def pane(name, points, y, mat="glass-clear"):
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, z)) for x, z in points]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, mat, role="glass"); world_uv(o); o.visible_shadow = False; return o


def strips(name, runs, y, side, mat, half=0.009, rise=0.008, **kw):
    """Grid bars on one side of a pane. runs: [((x, z), (x, z)), ...]. side -1: toward the room. Bars that cross differ a little in height."""
    bm = bmesh.new()
    for a, b in runs:
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = Vector((-d.y, d.x)); h = rise - (0.0005 if abs(d.x) > 0.5 else 0); c = min(0.0035, half * 0.45)
        sec = [(-half, 0), (-half, h * 0.45), (-half + c, h), (half - c, h), (half, h * 0.45), (half, 0)]
        ra, rb = ([bm.verts.new((p.x + n.x * u, y + side * v, p.y + n.y * u)) for u, v in sec] for p in (a, b))
        for k in range(5):
            f = bm.faces.new((ra[k], ra[k + 1], rb[k + 1], rb[k])); f.normal_update(); m = (sec[k][0] + sec[k + 1][0]) / 2; out = Vector((n.x * m, side * h * 0.6, n.y * m))
            if f.normal.dot(out) < 0: f.normal_flip()
    return _mesh(name, bm, mat, 40, **kw)


def grid(x0, z0, x1, z1, cols, rows): return [((x, z0), (x, z1)) for x in (x0 + (x1 - x0) * k / cols for k in range(1, cols))] + [((x0, z), (x1, z)) for z in (z0 + (z1 - z0) * k / rows for k in range(1, rows))]


# ---------------------------------------------------------------- windows

class Parts:
    """Collects the pieces of a window and joins them into few objects at the end."""
    def __init__(self, y=0.0): self.by, self.y = {}, y            # y: how far the window sits toward outdoors
    def put(self, where, *obs): self.by.setdefault(where, []).extend(obs); return obs[0]
    def done(self, names=None): return {k: join(k, v) for k, v in self.by.items()}


def frame(P, shape, width=0.034, front=-0.012, back=WALL + 0.012, split=0.030, stop=0.007, mat=VINYL):
    """The fixed frame. A small stop on the room side holds the sash."""
    front += P.y; split += P.y; s = P.y - 0.0015
    P.put("frame-in", ring("f", shape, soft([(0, front), (width * 0.42, front), (width * 0.42 + 0.0015, front + 0.0035), (width + stop - 0.003, front + 0.0035), (width + stop, front + 0.0055), (width + stop, s), (width, s), (width, split)], 0.0016), mat))
    P.put("frame-out", ring("f", shape, soft([(width, split), (width, split + 0.034), (width + 0.006, split + 0.034), (width + 0.006, back), (0, back)], 0.0022), mat))


def sash(P, shape, r=0.042, y=0.0, depth=0.030, bars=None, inner=None, glass="glass-clear", mat=VINYL, name="pane", rise=0.008, half=0.009):
    """One sash with its pane: rail width r, stepped bead toward the glass on both sides. inner: (x0, z0, x1, z1) of the visible glass, for the grid."""
    y += P.y; g = y + depth * 0.5; e = r - 0.009
    P.put("frame-in", ring("s", shape, soft([(0, g), (0, y), (e, y), (e + 0.002, y + 0.005), (r, y + 0.0085), (r, g)], 0.0018), mat))
    P.put("frame-out", ring("s", shape, soft([(r, g), (r, y + depth - 0.0085), (e + 0.002, y + depth - 0.005), (e, y + depth), (0, y + depth), (0, g)], 0.0018), mat))
    pane(f"{name}-{len([o for o in bpy.data.objects if o.name.startswith(name)])}", shape(r - 0.003), g, glass)
    if bars:
        q = shape(r); runs = grid(q[0][0], q[0][1], q[2][0], q[2][1], *bars)
        P.put("frame-in", strips("b", runs, g, -1, mat, half, rise)); P.put("frame-out", strips("b", runs, g, 1, mat, half, rise))


def pull(P, x, y, z, tall=0.085, mat=VINYL):
    """A D-shaped handle, upright, on a surface at y."""
    y += P.y; h = tall / 2; pts = [Vector((x, y + a, z + b)) for a, b in ((0.002, -h), (-0.010, -h), (-0.0205, -h + 0.0035), (-0.0225, -h + 0.014), (-0.0225, 0), (-0.0225, h - 0.014), (-0.0205, h - 0.0035), (-0.010, h), (0.002, h))]
    P.put("handles", tube("h", pts, [0.0042] * len(pts), mat, segments=10, role="dynamic"))
    for s in (-1, 1): P.put("handles", box("h", (x - 0.007, y - 0.003, z + s * h - 0.009), (x + 0.007, y + 0.001, z + s * h + 0.009), mat, bevel=0.0015, role="dynamic"))


def slider(P, x0, z0, x1, z1, bars, width=0.030, r=0.045, lap=0.010, handles=True):
    """Two sashes side by side that pass each other, the left one toward the room."""
    frame(P, rect(x0, z0, x1, z1), width); a, b, lo, hi = x0 + width, x1 - width, z0 + width, z1 - width; m = (x0 + x1) / 2
    sash(P, rect(m - lap, lo, b, hi), r, 0.034, bars=bars); sash(P, rect(a, lo, m + lap, hi), r, 0.0, bars=bars); c = (z0 + z1) / 2
    if handles: pull(P, a + r * 0.62, 0.0, c); pull(P, b - r * 0.45, 0.034, c)
    P.put("lock", box("l", (m - 0.018, P.y - 0.011, c - 0.030), (m + 0.004, P.y + 0.001, c + 0.030), VINYL, bevel=0.0035, role="dynamic"))
    P.put("lock", box("l", (m - 0.013, P.y - 0.023, c - 0.006), (m - 0.004, P.y - 0.009, c + 0.022), VINYL, bevel=0.003, role="dynamic"))


def cam_lock(P, x, y, z, mat=VINYL):
    """The turning lock on the meeting rail of a double-hung window, standing on z, and its keeper behind it."""
    y += P.y
    P.put("lock", box("l", (x - 0.028, y + 0.002, z - 0.001), (x + 0.028, y + 0.024, z + 0.007), mat, bevel=0.0025, role="dynamic"))
    c = lathe("l", [(0.0105, 0), (0.0105, 0.010), (0.009, 0.0125), (0, 0.013)], mat, segments=20, role="dynamic"); c.location = (x, y + 0.012, z + 0.004); P.put("lock", c)
    P.put("lock", box("l", (x + 0.004, y + 0.003, z + 0.0105), (x + 0.036, y + 0.0115, z + 0.0165), mat, bevel=0.0025, role="dynamic"))


def double_hung(P, x0, z0, x1, z1, bars, width=0.034, bottom=0.062, locks=1, back=WALL + 0.012):
    """Lower sash on the room side, upper one behind it, passing at the middle."""
    frame(P, rect(x0, z0, x1, z1), width, back=back); a, b, lo, hi = x0 + width, x1 - width, z0 + width, z1 - width; mid = (lo + hi) / 2 + 0.006; r = 0.042
    sash(P, uneven(a, mid - 0.017, b, hi, r, bottom=0.034), r, 0.034, bars=bars); sash(P, uneven(a, lo, b, mid + 0.017, r, bottom=bottom, top=0.034), r, 0.0, bars=bars)
    P.put("frame-in", ledge("lift", a + 0.05, b - 0.05, P.y + 0.0005, soft([(0, lo + 0.028), (0.007, lo + 0.034), (0.010, lo + 0.040), (0.010, lo + 0.043), (0, lo + 0.043)], 0.001), VINYL, caps=False))
    for k in range(locks): cam_lock(P, a + (b - a) * (k + 0.5) / locks, 0.0, mid + 0.017)
    for s in (-1, 1): P.put("lock", box("t", ((a if s < 0 else b) + (0.006 if s < 0 else -0.046), P.y + 0.006, mid + 0.0165), ((a if s < 0 else b) + (0.046 if s < 0 else -0.006), P.y + 0.020, mid + 0.0205), VINYL, bevel=0.0015, role="dynamic"))


# ---------------------------------------------------------------- casing

BAND = [(0, 0), (0.013, 0), (0.015, 0.002), (0.015, 0.012), (0.011, 0.016), (0.011, 0.034), (0.013, 0.037), (0.0175, 0.042), (0.0175, 0.049), (0.0255, 0.052), (0.027, 0.055), (0.027, 0.066), (0.0255, 0.068), (0, 0.068)]      # out from the wall, away from the opening: stepped, with a raised outer band
FLAT = [(0, 0), (0.016, 0), (0.018, 0.002), (0.018, 0.066), (0.016, 0.068), (0, 0.068)]


def casing(name, shape, wall=WALL, profile=BAND, width=0.080, closed=False, angle=40):
    """Trim on the wall around an opening."""
    w = profile[-1][1]; k = width / w
    stretch = lambda a: a * k if profile is not FLAT else a if a < 0.01 else a + width - w
    return ring(name, shape, [(-stretch(a), -wall - out) for out, a in reversed(profile)], TRIM, closed=closed, angle=angle, molding=True)


def stool(x0, x1, z, side, wall=WALL, back=-0.012, out=0.050, horn=0.028, thick=0.024, apron=None):
    """The sill board, sticking out past the casing, with an apron below. z: the bottom of the opening; the board covers it by 10 mm. side: width of the casing."""
    top = z + 0.010; r = 0.007; h = top - thick; a, b = x0 - side - horn, x1 + side + horn; bm = bmesh.new(); f = -wall
    nose = [(out - r, h), (out - r * 0.3, h + r * 0.3), (out, h + r), (out, top - r), (out - r * 0.3, top - r * 0.3), (out - r, top)]
    loops = [[bm.verts.new(p) for p in ((a - 0 + (out - d) * 0.5, f, zz), (a + (out - d) * 0.5, f - d, zz), (b - (out - d) * 0.5, f - d, zz), (b - (out - d) * 0.5, f, zz))] for d, zz in nose]
    for p, q in zip(loops, loops[1:]):
        for k in range(3): bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    bm.faces.new(loops[0][::-1]); t = loops[-1]; i0, i1 = (bm.verts.new((x, f, top)) for x in (x0, x1)); j0, j1 = (bm.verts.new((x, back, top)) for x in (x0, x1))
    bm.faces.new((t[0], t[1], t[2], t[3], i1, j1, j0, i0)); made = [_mesh("casing-stool", bm, TRIM, 50)]
    if apron != False:
        d, u = apron or (0.030, 0.058); n = 7                          # a cove with a fillet above and below, ends returned like a crown
        curve = [(0.007 + (d - 0.007) * (1 - math.cos(t)), h - u + 0.010 + (u - 0.018) * math.sin(t)) for t in (k * math.pi / 2 / n for k in range(n + 1))]
        made.append(ledge("casing-apron", x0 - side + 0.012, x1 + side - 0.012, f, [(0, h - u), (0.004, h - u), (0.007, h - u + 0.003), *curve, (d + 0.003, h - 0.007), (d + 0.003, h - 0.0005)], TRIM, caps=False))
    return made


# ---------------------------------------------------------------- doors

PANEL = [(0, 0), (0.007, -0.0055), (0.012, -0.0055), (0.040, 0.0005), (0.046, 0.0005)]          # inset, height above the face
GLAZED = [(-0.014, 0), (-0.012, 0.005), (-0.004, 0.0065), (0.006, 0.0045), (0.011, 0.0), (0.012, -0.012)]


def leaf(name, x0, x1, z0, z1, thick, panels=(), window=None, bars=None, windows=(), mat=DOOR, both=True, profile=PANEL, edge=None, bead=GLAZED, role="dynamic", bar=0.014, half=0.0125):
    """A door leaf whose room side is at y = 0, with pressed panels, and with a window if wanted. The parts are children of the room side."""
    parent = None; windows = [window] if window else list(windows)
    for part, y, out in ((name, 0.0, -1), (f"{name}-back", thick, 1))[: 2 if both else 1]:
        bm = bmesh.new(); at = lambda p, d: bm.verts.new((p[0], y + out * d, p[1]))
        def tri(vs):
            f = bm.faces.new(vs); f.normal_update()
            if f.normal.y * out < 0: f.normal_flip()
        def relief(shape, prof):
            loops = [[at(p, d) for p in shape(i)] for i, d in prof]
            for a, b in zip(loops, loops[1:]):
                for k in range(len(a)): tri((a[k], a[k - 1], b[k - 1], b[k]))
            return loops[0], loops[-1]
        def fill(*loops):
            flat = [v for l in loops for v in l]
            for a, b, c in tessellate_polygon([[v.co for v in l] for l in loops]): tri((flat[a], flat[b], flat[c]))
        _, rim = relief(rect(x0, z0, x1, z1), [(0, -0.002), (0.0006, -0.0006), (0.002, 0)]); cuts = []
        for p in panels: a, b = relief(rect(*p), profile); fill(b); cuts.append(a)
        for q in windows: a, b = relief(rect(*q), bead); cuts.append(a)
        fill(rim, *cuts); o = _mesh(part, bm, mat, 40, role=role, parent=parent); parent = parent or o
    bm = bmesh.new(); a, b = ([bm.verts.new((x, y, z)) for x, z in rect(x0, z0, x1, z1)(0)] for y in (0.002, thick - 0.002))
    for k in range(4): bm.faces.new((a[k], a[k - 1], b[k - 1], b[k]))
    _mesh(f"{name}-edge", bm, edge or mat, 40, role=role, parent=parent)
    for n, window in enumerate(windows):
        i = bead[-1][0]; q = rect(*window)(i); tag = f"-{n + 1}" if len(windows) > 1 else ""; g = pane(f"{name}-pane{tag}", rect(*window)(i - 0.002), thick / 2); g.parent = parent
        for part, side, d in (("in", -1, thick / 2 + bead[-1][1]), ("out", 1, thick / 2 + bead[-1][1])):
            made = [ring("w", rect(*window), [(i, thick / 2 + side * d), (i, thick / 2)][:: -side], mat, role=role)] if d > 0.001 else []
            if bars: made.append(strips("b", grid(q[0][0], q[0][1], q[2][0], q[2][1], *bars), thick / 2, side, mat, half=half, rise=bar, role=role))
            if made: join(f"{name}-grid-{part}{tag}", made).parent = parent
    return parent


def spun(profile, x, y, z, out, mat, segments=40, **kw):
    """A turned part on a door face. profile: (radius, distance from the face). out -1: toward the room."""
    o = lathe("spun", profile, mat, segments=segments, role="dynamic", **kw); o.rotation_euler = (math.radians(-90 * out), 0, 0); o.location = (x, y, z); return o


def knob(x, y, z, out, mat, parts):
    parts.append(spun([(0, 0.058), (0.010, 0.058), (0.019, 0.055), (0.0255, 0.048), (0.0268, 0.041), (0.0245, 0.034), (0.018, 0.0285), (0.0125, 0.025), (0.0115, 0.018), (0.013, 0.012), (0.025, 0.009), (0.031, 0.005), (0.0325, 0.0015), (0.0325, 0)], x, y, z, out, mat))


def bolt(x, y, z, out, mat, parts, turn=True):
    """Deadbolt: rose with a thumb turn in the room, or a key cylinder outside."""
    if turn:
        parts.append(spun([(0, 0.009), (0.021, 0.009), (0.028, 0.006), (0.0305, 0.002), (0.0305, 0)], x, y, z, out, mat)); parts.append(spun([(0, 0.016), (0.007, 0.016), (0.008, 0.0085)], x, y, z, out, mat, 20))
        parts.append(box("turn", (x - 0.018, y + out * 0.013, z - 0.0055), (x + 0.018, y + out * 0.026, z + 0.0055), mat, bevel=0.003, role="dynamic"))
    else: parts.append(spun([(0, 0.0125), (0.0105, 0.0125), (0.011, 0.014), (0.0245, 0.013), (0.0285, 0.009), (0.0305, 0.002), (0.0305, 0)], x, y, z, out, mat))


def hinges(name, parent, x, side, heights, mat, thick, jamb_name="jamb-hinges", at=None, tall=0.089):
    """Butt hinges on a hinge line at (x, 0) of the leaf. side: which way the leaf lies, 1 right, -1 left. at: where the hinge line is in the asset."""
    moving, fixed = [], []
    for z in heights:
        for k in range(5):                                             # knuckles take turns: three belong to the frame, two to the leaf
            a, b = z - tall / 2 + tall * k / 5 + 0.0004, z - tall / 2 + tall * (k + 1) / 5 - 0.0004
            c = lathe("k", [(0, a), (0.0052, a), (0.0056, a + 0.0004), (0.0056, b - 0.0004), (0.0052, b), (0, b)], mat, segments=16, role="dynamic"); c.location = (x, -0.0052, 0); (moving if k % 2 else fixed).append(c)
        for s, r in ((-1, 0.0038), (1, 0.0038)):
            c = lathe("p", [(0, 0), (r, 0), (r + 0.001, 0.0015), (r, 0.0035), (0, 0.0042)], mat, segments=14, role="dynamic"); c.location = (x, -0.0052, z + s * tall / 2)
            if s < 0: c.rotation_euler = (math.pi, 0, 0)
            fixed.append(c)
        moving.append(box("w", (x + side * 0.0004, -0.004, z - tall / 2), (x + side * 0.0024, thick * 0.72, z + tall / 2), mat, bevel=0.0006, role="dynamic"))
        fixed.append(box("w", (x - side * 0.0034, -0.004, z - tall / 2), (x - side * 0.0010, thick * 0.72, z + tall / 2), mat, bevel=0.0006, role="dynamic"))
    m = join(name, moving); m.parent = parent; f = join(jamb_name, fixed); f.location = at; return m, f


PIN = 0.0052                                            # hinge pins stand this far in front of the leaf


def hang(o, x, y):
    """Puts a finished leaf in place, with its origin on the hinge pin. y: where its room side is."""
    shift = Matrix.Translation((0, PIN, 0)); o.data.transform(shift); o.data.update()
    for c in o.children: c.location.y += PIN
    o.location = (x, y - PIN, 0); return o


def door_frame(x0, x1, top, wall, thick, out=None, strip=None, jamb=0.012, stop=0.011, split=True, mat=TRIM, inset=0.0005):
    """Jambs with a stop behind the leaf. Two objects that meet where the closed leaf does. strip: color of the weatherstripping."""
    s = legs(x0, 0, x1, top); front, back = -wall - inset, (wall + inset if out is None else out); at = -wall + thick + 0.003
    a, b = ([(0, front), (jamb, front), (jamb, at)], [(jamb, at), (jamb + stop, at), (jamb + stop, at + 0.034), (jamb, at + 0.034), (jamb, back), (0, back)])
    if split: made = [ring("jamb-in", s, soft(a, 0.0015), mat, closed=False), ring("jamb-out", s, soft(b, 0.0015), mat, closed=False)]
    else: made = [ring("jamb", s, soft(a + b[1:], 0.0015), mat, closed=False)]
    if strip: made.append(ring("weatherstrip", s, soft([(jamb + 0.0005, at + 0.001), (jamb + 0.0005, at - 0.004), (jamb + 0.0095, at - 0.004), (jamb + 0.0095, at + 0.001)], 0.002), strip, closed=False))
    return made


def run(name, section, path, mat, caps=True, angle=50, **kw):
    """Runs a closed section [(across, up)] along a path of (x, y, z) in a plane of constant x. across is x, up stands square on the path."""
    P = [Vector(p) for p in path]; bm = bmesh.new(); loops = []
    for k, p in enumerate(P):
        a = (p - P[k - 1]).normalized() if k else (P[1] - p).normalized(); b = (P[k + 1] - p).normalized() if k < len(P) - 1 else a; d = (a + b).normalized(); n = Vector((0, -d.z, d.y)) / max(d.dot(a), 0.5)
        loops.append([bm.verts.new(p + Vector((u, 0, 0)) + n * v) for u, v in section])
    n = len(section)
    for a, b in zip(loops, loops[1:]):
        for k in range(n): j = (k + 1) % n; bm.faces.new((a[k], a[j], b[j], b[k]))
    if caps: bm.faces.new(loops[0]); bm.faces.new(loops[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return _mesh(name, bm, mat, angle, **kw)


def plate(name, outline, y, thick, mat, bevel=0.0006, **kw):
    """A flat plate from an outline of (x, z), its back at y, standing toward the room."""
    bm = bmesh.new(); s = lambda q, d: [bm.verts.new((x, d, z)) for x, z in q]; c = sum((Vector(p) for p in outline), Vector((0, 0))) / len(outline); r = max((Vector(p) - c).length for p in outline); small = [tuple(c + (Vector(p) - c) * (1 - bevel / r)) for p in outline]
    a, b, e = s(outline, y), s(outline, y - thick + bevel), s(small, y - thick); n = len(outline)
    for p, q in ((a, b), (b, e)):
        for k in range(n): j = (k + 1) % n; bm.faces.new((p[k], p[j], q[j], q[k]))
    bm.faces.new(e); f = _mesh(name, bm, mat, 40, **kw); return f


def coil(name, x0, x1, y, z, radius, wire, pitch, mat, segments=14, **kw):
    """A tightly wound spring or a chain seen from afar: a ribbed bar along x."""
    n = round((x1 - x0) / pitch); prof = [(0, 0)] + [(radius - (wire if k % 2 else 0), (x1 - x0) * k / (2 * n)) for k in range(2 * n + 1)] + [(0, x1 - x0)]
    o = lathe(name, prof, mat, segments=segments, role="dynamic", **kw); o.rotation_euler = (0, math.radians(90), 0); o.location = (x0, y, z); smooth(o, 80); return o


def place(o, x, y, z=0.0): o.location = (x, y, z); return o


def finish():
    """Texture coordinates in meters for everything, along the length for wood."""
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.uv_layers: world_uv(o)
