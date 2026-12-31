"""One family of dark cherry bedroom furniture: molded tops, corner posts, inset drawer fronts with a shadow line, ringed bronze knobs, bun feet or bracket feet.
Used by the dresser, its mirror, the chest, and both nightstands."""
import math, random
from bl.common import *

DARK, FRONT, METAL, LINER = "wood-cherry-dark", "wood-cherry-umber", "metal-bronze-dark", "wood-cherry-dark"
GAP = .0022                                                 # the shadow line around a drawer


def grain(o, along, seed):
    """Lays the wood along one axis of a part, from a different place in the texture for each seed."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); S = material_spec(me.materials[0].name)["size_m"]; a = "xyz".index(along); r = random.Random(seed); du, dv = r.random(), r.random()
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); others = [i for i in range(3) if i != n]; i, j = (a, [k for k in others if k != a][0]) if n != a else others
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c[i] / S[0] + du, c[j] / S[1] + dv + .13 * n)
    return o


def part(lo, hi, along, seed, mat=DARK, bevel=.0014): return grain(box("part", lo, hi, mat, bevel=bevel), along, seed)


def molded(x, y0, y1, profile, seed, mat=DARK, back=False):
    """A slab with a molded edge on the front and both sides. profile: (out, z) from bottom to top. The back stays straight, so it can stand at a wall."""
    bm = bmesh.new(); rings = [[bm.verts.new(p) for p in ((-x - o, y0 - o, z), (x + o, y0 - o, z), (x + o, y1, z), (-x - o, y1, z))] for o, z in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); me = bpy.data.meshes.new("molded"); bm.to_mesh(me); bm.free(); o = add("molded", me, mat); harden(o, 40); grain(o, "x", seed)
    S = material_spec(mat)["size_m"]; uv = me.uv_layers["UVMap"]                                         # around the ends the wood follows the edge
    for p in me.polygons:
        if abs(p.normal.x) > abs(p.normal.y) and abs(p.normal.z) < .95 and abs(p.center.x) > x - .001:
            for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c.y / S[0] + .37, (c.z + abs(c.x)) / S[1] + .11)
    return o


def top(W, D, H, thick=.028):
    """The top: a rounded nose, a small step, and a cove under it. W, D outside. Returns the parts and the height of the underside of the cove."""
    x, y0, y1 = W / 2, -D / 2, D / 2; r = .0065; t = thick; nose = [(-.012, H - t), (-.0035, H - t), (-.0010, H - t + .0010), (0, H - t + .0035), (0, H - r - .0035), (-.0007, H - r - .0012), (-.0030, H - r), (-.0036, H - r + .0008), (-.0040, H - .0024), (-.0050, H - .0008), (-.0070, H)]
    cove = [(-.040, H - t - .020), (-.0330, H - t - .020), (-.0325, H - t - .0165)] + [(-.0325 + .0150 * (1 - math.cos(math.radians(a))), H - t - .0165 + .0125 * math.sin(math.radians(a))) for a in (22, 45, 67, 90)] + [(-.0165, H - t - .0036), (-.0165, H - t + .0002)]
    return [molded(x, y0, y1, nose, 3), molded(x, y0, y1, cove, 4)], H - t - .020


def knob(x, y, z):
    """A small ball on a stem in a ringed plate."""
    r = [(0, 0), (.0135, 0), (.0140, .0008), (.0136, .0020), (.0112, .0028), (.0096, .0024), (.0080, .0030), (.0056, .0044), (.0050, .0085), (.0062, .0110), (.0100, .0128), (.0128, .0160), (.0134, .0192), (.0122, .0222), (.0090, .0245), (.0045, .0257), (0, .0260)]
    o = lathe("knob", [(a, b) for a, b in r], METAL, 20, role="dynamic"); o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(90), 4, "X")); smooth(o, 42); world_uv(o); return o


def drawer(x0, x1, z0, z1, y, seed, knobs=2, inset=.0015):
    """A closed drawer: the front with an eased edge, set a hair behind the frame. y: the face of the frame. Returns the front, and its knobs."""
    o = part((x0 + GAP, y + inset, z0 + GAP), (x1 - GAP, y + inset + .020, z1 - GAP), "x", seed, FRONT, bevel=.0026); m, h = (x0 + x1) / 2, (x1 - x0) / 2
    xs = [m] if knobs == 1 else [m - h * .60, m + h * .60]; return o, [knob(a, y + inset, (z0 + z1) / 2 + .002) for a in xs]


def bun(x, y, h=.075, r=.046):
    p = [(0, 0), (.45, 0), (.60, .02), (.78, .10), (.93, .24), (1, .40), (.97, .56), (.86, .69), (.68, .78), (.60, .82), (.60, .85), (.74, .88), (.78, .92), (.76, .97), (.70, 1.0), (0, 1.0)]
    o = lathe("bun", [(a * r, b * h) for a, b in p], DARK, 28); o.data.transform(Matrix.Translation((x, y, 0))); smooth(o, 45); return grain(o, "z", int(x * 100 + y * 10))


def base(X, y0, y1, z0, z1, out=.013):
    """The base molding: a plinth with a rounded shoulder that steps in to the body."""
    h = z1 - z0; return molded(X, y0, y1, [(out - .002, z0), (out, z0 + .002), (out, z0 + h * .52), (out - .0012, z0 + h * .60), (out - .0045, z0 + h * .68), (out - .0070, z0 + h * .76), (out - .0072, z0 + h * .84), (out - .0095, z0 + h * .95), (.0002, z1), (-.020, z1)], 6)


def bracket(X, y0, y1, z1, out=.013, foot=.085, depth=.021, skip_back=False):
    """Bracket feet: a skirt cut away between the corners in a soft curve."""
    parts = []
    def board(L, seed):                                    # a board from -L to L, seen from the front, with its lower edge cut out
        c = lambda s: 0 if s > L - foot else (z1 * .60 * (1 - max(0, (s - (L - foot - .055)) / .055) ** 2) ** .5 if s > L - foot - .055 else z1 * .60)
        xs = sorted({round(s * q, 5) for q in (L, L - foot, L - foot + .0001, *(L - foot - .055 * k / 7 for k in range(1, 8)), 0) for s in (-1, 1)}); bm = bmesh.new(); g = [[bm.verts.new((x, y, z)) for x in xs for z in (c(abs(x)), z1)] for y in (0, depth)]; n = len(xs)
        for i in range(n - 1):
            a, b = i * 2, i * 2 + 2; bm.faces.new((g[0][a], g[0][b], g[0][b + 1], g[0][a + 1])); bm.faces.new((g[1][b], g[1][a], g[1][a + 1], g[1][b + 1])); bm.faces.new((g[0][b], g[0][a], g[1][a], g[1][b])); bm.faces.new((g[0][a + 1], g[0][b + 1], g[1][b + 1], g[1][a + 1]))
        bm.faces.new((g[0][0], g[0][1], g[1][1], g[1][0])); bm.faces.new((g[0][-1], g[0][-2], g[1][-2], g[1][-1])); e = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6]; bmesh.ops.bevel(bm, geom=e, offset=.0016, segments=2, affect="EDGES", profile=.5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new("skirt"); bm.to_mesh(me); bm.free(); o = add("skirt", me, DARK); harden(o, 40); return grain(o, "x", seed)
    f = board(X + out, 61); f.location = (0, y0 - out, 0); parts.append(apply_transform(f)); L = (y1 - y0 + out - depth) / 2
    for s in (-1, 1): o = board(L, 63 + s); o.rotation_euler = (0, 0, math.radians(90 * s)); o.location = (s * (X + out), y1 - L, 0); parts.append(apply_transform(o))
    return parts


def carcass(X, y0, y1, z0, z1, post=.050, back=True):
    """Corner posts and sunk side panels. X: half the width of the body, y0 its face, y1 its back."""
    parts = []; t = .024
    for s in (-1, 1):
        a, b = sorted((s * X, s * (X - post))); parts.append(part((a, y0, z0), (b, y0 + t, z1), "z", 11 + s)); a, b = sorted((s * X, s * (X - t)))
        parts.append(part((a, y0 + t + .0002, z0), (b, y0 + t + .030, z1), "z", 21 + s)); parts.append(part((a, y1 - .045, z0), (b, y1, z1), "z", 31 + s))
        a, b = sorted((s * (X - .0050), s * (X - .018))); parts.append(part((a, y0 + t + .030, z0), (b, y1 - .045, z1), "z", 41 + s, bevel=0))
        for lo, hi in ((z0, z0 + .055), (z1 - .055, z1)): a, b = sorted((s * (X - .0004), s * (X - t))); parts.append(part((a, y0 + t + .0302, lo), (b, y1 - .0452, hi), "y", 51 + s))
    if back: parts.append(part((-X + t, y1 - .012, z0), (X - t, y1 - .004, z1), "x", 71, bevel=0))
    return parts


def rail(x0, x1, z0, z1, y, seed, along="x"): return part((x0, y, z0), (x1, y + .022, z1), along, seed, bevel=.0012)


def finish(body, knobs, name="body"):
    join(name, body)["role"] = "shell"
    if knobs: join("knobs", knobs)["role"] = "dynamic"
