"""The windows and doors of this house, made to the size of their opening in house/house.json. Needs openkit.py, whose axes it shares: seen from the room, x to the right, outdoors at y > 0.

z = 0 is the floor of the level and y = 0 the middle of the wall, as pipeline/bl/room.py places them."""
import json
from openkit import *
from bl.common import ROOT

HOUSE = json.loads((ROOT / "house/house.json").read_text()); NICKEL, BROWN, PINE = "metal-nickel", "paint-brown-black", "wood-pine-knotty-amber"
CASE = [(0, 0), (0.0095, 0), (0.0115, 0.003), (0.0125, 0.026), (0.0150, 0.031), (0.0150, 0.036), (0.0185, 0.044), (0.0185, 0.060), (0.0165, 0.0635), (0, 0.065)]      # out from the wall, away from the opening: thin at the opening, thick outside
PROUD = 0.012                                           # how far a frame stands out of the wall on the outside


class Hole:
    """One opening of the house."""
    def __init__(self, id):
        o = next(o for o in HOUSE["openings"] if o["id"] == id); self.w, self.x0, self.x1, self.z0, self.z1, self.half = o["width"], -o["width"] / 2, o["width"] / 2, o["bottom"], o["top"], o["depth"] / 2; self.o = o


def picture_frame(h, width=0.072, name="casing-frame"):
    """White trim on all four sides of a window, mitered like a picture frame."""
    return casing(name, rect(h.x0, h.z0, h.x1, h.z1), wall=h.half, profile=CASE, width=width, closed=True)


def mullion(P, x0, x1, z0, z1, h, y):
    """The post between two windows in one opening."""
    P.put("frame-in", box("p", (x0, y - 0.014, z0), (x1, y + 0.030, z1), VINYL, bevel=0.002)); P.put("frame-out", box("p", (x0, y + 0.030, z0), (x1, h.half + PROUD, z1), VINYL, bevel=0.002))


def hung_window(id, bars=None, y=-0.006, post=0.045, trim=True):
    """One double-hung window, or two beside each other, with a fixed pane on top if the opening has one."""
    h = Hole(id); P = Parts(y); n = h.o.get("units", 1); w = (h.w - post * (n - 1)) / n; back = h.half + PROUD; top = h.z1
    if h.o.get("transom"):
        t = h.z1 - h.o["transom"]; frame(P, rect(h.x0, t, h.x1, h.z1), 0.030, back=back); sash(P, rect(h.x0 + 0.030, t + 0.030, h.x1 - 0.030, h.z1 - 0.030), 0.020, 0.006, name="pane-top"); top = t - 0.022
        P.put("frame-in", box("p", (h.x0, y - 0.014, top), (h.x1, y + 0.030, t), VINYL, bevel=0.002)); P.put("frame-out", box("p", (h.x0, y + 0.030, top), (h.x1, back, t), VINYL, bevel=0.002))
    for k in range(n):
        a = h.x0 + (w + post) * k; double_hung(P, a, h.z0, a + w, top, bars, back=back, locks=2 if w > 0.75 else 1)
        if k: mullion(P, a - post, a, h.z0, h.z1, h, y)
    if trim: picture_frame(h)
    P.done(); return h


def fixed_window(id, bars, y=-0.006):
    h = Hole(id); P = Parts(y); frame(P, rect(h.x0, h.z0, h.x1, h.z1), 0.032, back=h.half + PROUD); sash(P, rect(h.x0 + 0.032, h.z0 + 0.032, h.x1 - 0.032, h.z1 - 0.032), 0.036, 0.004, bars=bars); picture_frame(h); P.done(); return h


def crank(P, x, y, z):
    """The folded crank of a casement on its cover."""
    P.put("crank", ledge("c", x - 0.040, x + 0.040, y, [(0.018, z), (0.020, z + 0.002), (0.017, z + 0.012), (0.009, z + 0.020), (0, z + 0.022)], VINYL, caps=False, role="dynamic"))
    P.put("crank", tube("c", [Vector((x + a, y - b, z + c)) for a, b, c in ((-0.030, 0.021, 0.013), (-0.012, 0.024, 0.017), (0.018, 0.024, 0.016), (0.040, 0.022, 0.012))], [0.0065, 0.0052, 0.0046, 0.0040], VINYL, segments=10, role="dynamic"))
    P.put("crank", tube("c", [Vector((x + a, y - b, z + c)) for a, b, c in ((0.040, 0.022, 0.012), (0.041, 0.030, 0.013), (0.042, 0.042, 0.014))], [0.0045, 0.0062, 0.0058], VINYL, segments=10, role="dynamic"))


def casements(id, post=0.075, y=-0.006):
    """Two casements with a flat post between them, no grids. They hinge on the outer sides, so the locks are at the post."""
    h = Hole(id); P = Parts(y); w = (h.w - post) / 2
    for k in (0, 1):
        a = h.x0 + (w + post) * k; b = a + w; frame(P, rect(a, h.z0, b, h.z1), 0.030, back=h.half + PROUD); sash(P, rect(a + 0.030, h.z0 + 0.030, b - 0.030, h.z1 - 0.030), 0.046, 0.002); crank(P, (a + b) / 2, y - 0.012, h.z0 + 0.012)
        s = a + 0.016 if k else b - 0.016; P.put("lock", box("l", (s - 0.010, y - 0.0165, h.z0 + 0.20), (s + 0.010, y - 0.0085, h.z0 + 0.275), VINYL, bevel=0.0025, role="dynamic")); P.put("lock", tube("l", [Vector((s, y - 0.018, h.z0 + 0.24)), Vector((s, y - 0.028, h.z0 + 0.252)), Vector((s, y - 0.027, h.z0 + 0.295))], [0.0065, 0.0058, 0.0045], VINYL, segments=10, role="dynamic"))
    mullion(P, -post / 2, post / 2, h.z0, h.z1, h, y); picture_frame(h); P.done(); return h


# ---------------------------------------------------------------- boards

def board(name, lo, hi, grain="x", seed=0, mat=PINE, bevel=0.0025, **kw):
    """A pine board whose grain runs along one axis. seed: which part of the wood it is cut from."""
    o = box(name, lo, hi, mat, bevel=bevel, **kw); uv = o.data.uv_layers.new(name="UVMap"); g = "xyz".index(grain); s = 1.05; du, dv = seed * 0.377 % 1, seed * 0.619 % 1
    for p in o.data.polygons:
        ax = max(range(3), key=lambda i: abs(p.normal[i])); rest = [i for i in range(3) if i not in (ax, g)] or [ax]; u = g if ax != g else rest[0]; v = next((i for i in range(3) if i not in (ax, u)), rest[0])
        for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv.data[l].uv = (c[u] / s + du, c[v] / s + dv)
    return o


def pine_casing(h, width=0.098, foot=False, seed=0, thick=0.019):
    """Flat pine boards around an opening, the top one lying on the legs. foot: also one below."""
    y0, y1 = -h.half - thick, -h.half; floor = h.z0 if h.o["kind"] == "window" else 0; low = h.z0 - (width if foot else 0); q = [board("c", (h.x0 - width, y0, floor), (h.x0, y1, h.z1), "z", seed + 1), board("c", (h.x1, y0, floor), (h.x1 + width, y1, h.z1), "z", seed + 2), board("c", (h.x0 - width - 0.004, y0 - 0.002, h.z1), (h.x1 + width + 0.004, y1, h.z1 + width), "x", seed + 3)]
    if foot: q.append(board("c", (h.x0 - width - 0.004, y0 - 0.002, low), (h.x1 + width + 0.004, y1, h.z0), "x", seed + 4))
    return join("casing-pine", q)


def pine_lining(h, to, thick=0.012, seed=0, sides=0.0, bottom=True, planks=0.0):
    """Boards on the inside of a deep opening, from the room to y = to. planks: width of short boards that run from front to back at the top and bottom, or 0 for long ones."""
    a, b = -h.half - 0.0005, to; t = thick; q = [board("l", (h.x0 - 0.0, a, h.z0), (h.x0 + t, b, h.z1), "z", seed + 5), board("l", (h.x1 - t, a, h.z0), (h.x1, b, h.z1), "z", seed + 6)]
    for k, (z0, z1) in enumerate([(h.z1 - t, h.z1), (h.z0, h.z0 + t)][: 2 if bottom else 1]):
        n = max(1, round((h.w - 2 * t) / planks)) if planks else 1; w = (h.w - 2 * t) / n
        for i in range(n): q.append(board("l", (h.x0 + t + w * i + 0.0004, a, z0), (h.x0 + t + w * (i + 1) - 0.0004, b, z1), "y" if planks else "x", seed + 7 + k * 11 + i))
    return join("lining-pine", q)


def glass_blocks(id, cols=4, rows=3, y=0.0, joint=0.010):
    """A small basement window of glass blocks in white mortar. y: the middle of the blocks."""
    h = Hole(id); W, H = h.w, h.z1 - h.z0; w, t = (W - joint * (cols + 1)) / cols, (H - joint * (rows + 1)) / rows; deep = 0.040; blocks = []; m = "mortar-white"; bars = []
    for i in range(cols + 1): x = h.x0 + (w + joint) * i; bars.append(box("m", (x, y - deep + 0.005, h.z0), (x + joint, y + deep - 0.005, h.z1), m, bevel=0.001))
    for j in range(rows + 1): z = h.z0 + (t + joint) * j; bars.append(box("m", (h.x0, y - deep + 0.0052, z), (h.x1, y + deep - 0.0052, z + joint), m, bevel=0.001))
    join("mortar", bars)
    for i in range(cols):
        for j in range(rows):
            x, z = h.x0 + joint + (w + joint) * i, h.z0 + joint + (t + joint) * j
            for s in (-1, 1):                               # a pressed face: rounded rim, a flat ring, and a middle with slow waves
                n = 12; bm = bmesh.new(); g = {}
                for u in range(n + 1):
                    for v in range(n + 1):
                        a, b = u / n, v / n; e = min(a * w, b * t, (1 - a) * w, (1 - b) * t); rim = min(1, e / 0.012); d = deep - 0.012 * (1 - rim) ** 2; f = max(0, min(1, (e - 0.012) / 0.012)); d -= f * (0.0035 + 0.0022 * math.sin(a * 9 + i * 1.7 + j + s) * math.sin(b * 7 + j * 2.1 + i + a * 3)); g[u, v] = bm.verts.new((x + a * w, y + s * d, z + b * t))
                for u in range(n):
                    for v in range(n): q = (g[u, v], g[u + 1, v], g[u + 1, v + 1], g[u, v + 1]); bm.faces.new(q if s < 0 else q[::-1])
                me = bpy.data.meshes.new("b"); bm.to_mesh(me); bm.free(); o = add("b", me, "glass-block"); smooth(o, 70); blocks.append(o)
    join("blocks", blocks); return h


# ---------------------------------------------------------------- doors

def six(x0, x1, z0=0.0, h=2.028, stile=0.112, mid=0.105):
    """The panels of the six-panel doors of this house: two small ones on top, four tall ones."""
    k = min(1, (x1 - x0) / 0.70); s, m = stile * k, mid * k; c = (x0 + x1) / 2; v = h / 2.028; rows = [(0.235, 0.845), (1.030, 1.590), (1.690, 1.915)]
    return [(a, z0 + p * v, b, z0 + q * v) for a, b in ((x0 + s, c - m / 2), (c + m / 2, x1 - s)) for p, q in rows]


def lever(x, y, z, out, way, mat, parts):
    """A curved lever on a round rose. way: which way it points along x."""
    parts.append(spun([(0, 0.012), (0.020, 0.012), (0.029, 0.009), (0.0335, 0.003), (0.0335, 0)], x, y, z, out, mat)); parts.append(spun([(0, 0.050), (0.0085, 0.050), (0.0105, 0.046), (0.0105, 0.010)], x, y, z, out, mat, 20))
    pts = ((-0.006, 0, 0), (0.018, 0.004, 0.001), (0.044, 0.008, 0.002), (0.070, 0.002, 0.001), (0.094, -0.010, -0.002), (0.112, -0.011, -0.005), (0.121, -0.002, -0.006)); parts.append(tube("lever", [Vector((x + way * u, y + out * (0.044 + b), z + v)) for u, v, b in pts], [0.0095, 0.0095, 0.0085, 0.0075, 0.0068, 0.0060, 0.0045], mat, segments=14, role="dynamic"))


def hardware(d, x, thick, mat=NICKEL, lock=True, levers=False, way=1, z=0.93):
    """Knobs or levers on both sides of a leaf, with a bolt above them."""
    for side, y, out in (("in", 0.0, -1), ("out", thick, 1)):
        parts = []; lever(x, y, z, out, way, mat, parts) if levers else knob(x, y, z, out, mat, parts)
        if lock: bolt(x, y, z + 0.145, out, mat, parts, turn=out < 0)
        join(f"handle-{side}", parts).parent = d


def threshold(h, mat="metal-aluminum-satin", out=0.030, high=0.0055):
    """A sill of metal, in two halves that meet under the door."""
    for name, q in (("threshold-in", [(-h.half - 0.004, 0), (-h.half + 0.008, high * 0.7), (-0.020, high)]), ("threshold-out", [(-0.020, high), (h.half + out - 0.012, high * 0.7), (h.half + out, -0.012)])):
        bm = bmesh.new(); r = [[bm.verts.new((x, y, z)) for y, z in q] for x in (h.x0 + 0.0005, h.x1 - 0.0005)]
        for k in range(2): bm.faces.new((r[0][k], r[1][k], r[1][k + 1], r[0][k + 1]))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth(add(name, me, mat), 30)


def outside_door(id, right, make, thick=0.044, strip="rubber-black", hang_it=True, hinge="metal-nickel-brushed", sill=True, out=None):
    """The frame of a door in an outside wall with its leaf, which opens into the room. right: the hinges are on the right. make(x0, x1, z0, z1) builds the leaf and says which one it is, from its hinge line at x = 0."""
    h = Hole(id); door_frame(h.x0, h.x1, h.z1, h.half, thick, out=h.half + PROUD if out is None else out, strip=strip); w = h.w - 0.029; s = -1 if right else 1; X = -s * (h.w / 2 - 0.0145); d = make(*sorted((s * 0.0015, s * w)), 0.014, h.z1 - 0.0155)
    e = s * w; box("latch", (e - 0.0012, thick * 0.24, 0.90), (e + 0.0004, thick * 0.76, 0.96), hinge, bevel=0.0005, role="dynamic").parent = d
    box("sweep", (min(s * 0.004, e - s * 0.002), 0.006, 0.0045), (max(s * 0.004, e - s * 0.002), thick - 0.006, 0.016), "rubber-black", bevel=0.002, role="dynamic").parent = d
    hinges("hinge", d, 0.0, s, (0.25, 1.03, 1.80), hinge, thick, at=(X, -h.half, 0)); hang(d, X, -h.half)
    if sill: threshold(h)
    return h, d
