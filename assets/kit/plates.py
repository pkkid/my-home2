"""All wall plates of the house, at real US sizes: rockers, toggles, dimmers with a tab, outlets, and what is left of a phone line. Wall at y=0, origin in the middle of the back.
Levers are their own objects: `rocker` is the first from the left, then `rocker-2` and `rocker-3`. At rest they are off. To switch on, each turns by its `travel` about its own x axis, top toward the wall."""
import sys
from bl.common import *
from hallkit import *

WHITE, DARK, GANG, TALL, FACE = "plastic-white", "plastic-black-matte", 0.0460, 0.0572, -0.0054
OPEN = (0.0168, 0.0336)                                     # half of the standard opening
TRAVEL = {"rocker": 6, "toggle": 44, "tab": 11}


def plate(n, openings, mat=WHITE, half=None):
    """A plate for n devices with a soft edge. openings: (x, z, half width, half height)."""
    w = half or (0.0350 + GANG / 2 * (n - 1)); o = prism("plate", [(0, w - 0.0003, TALL - 0.0003, 0.0032), (0.0018, w, TALL, 0.0034), (0.0036, w - 0.0009, TALL - 0.0009, 0.0032), (0.0048, w - 0.0027, TALL - 0.0027, 0.0028), (-FACE, w - 0.0055, TALL - 0.0055, 0.0020)], mat, wall=True, corner=3); return pierce(o, openings)


def pierce(o, openings):
    for x, z, w, h in openings: cut(o, (x - w, -0.03, z - h), (x + w, -0.0006, z + h))
    if o.data.has_custom_normals:
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.mesh.customdata_custom_splitnormals_clear()
    harden(o, 20); world_uv(o); return o


def well(x, z=0.0, w=OPEN[0], h=OPEN[1]): return box("well", (x - w, -0.0014, z - h), (x + w, -0.0007, z + h), DARK, 0)


def plate_screws(x, mat=WHITE, seed=0, z=0.0484):
    r = random.Random(seed + round(x * 1000)); out = []
    for s in (-1, 1): out += screw((x, FACE, s * z), (0, -1, 0), 0.0031, mat, turn=r.uniform(-0.35, 0.35) + math.pi / 2, high=0.0013, role="shell")
    return out


def block(name, x, z, w, h, y0, y1, mat, r=0.0012, edge=0.0006, role="shell", tilt=0.0):
    """A part that fills an opening: face at y1, with soft edges."""
    o = prism(name, [(-y0, w, h, r), (-y1 - edge, w, h, r), (-y1 - edge * 0.3, w - edge * 0.3, h - edge * 0.3, r), (-y1, w - edge, h - edge, r)], mat, wall=True, corner=2, role=role, angle=40, center=(x, z)); return o


def lever(name, x, z, y, rest, parts):
    """Joins the moving part, whose points are measured from its hinge, and turns it to its off position."""
    o = fuse(name, parts); o.data.transform(Matrix.Rotation(math.radians(rest), 4, "X")); o.location = (x, y, z); o["role"] = "dynamic"; return o


def rocker(name, x):
    """Decorator rocker in its thin frame."""
    f = extrude("rim", outline(0.0164, 0.0332, 0.0010, 2), 0.0052, WHITE, "y", -0.0064, 0.0005); f = pierce(f, [(0, 0, 0.0143, 0.0308)]); f.data.transform(Matrix.Translation((x, 0, 0)))
    w, h = 0.0138, 0.0303; side = [(h, -0.0062), (h - 0.0005, -0.0072), (h - 0.0016, -0.0076)] + [(h * k, -0.0056 - 0.0020 * abs(k) ** 1.6) for k in (0.8, 0.6, 0.4, 0.2, 0, -0.2, -0.4, -0.6, -0.8)] + [(-h + 0.0016, -0.0076), (-h + 0.0005, -0.0072), (-h, -0.0062)]; bm = bmesh.new(); L = []
    for sx, inn, back in ((-w, 0, 0.0040), (-w, 0, 0), (-w + 0.0003, 0.0004, 0), (-w + 0.0009, 0.0006, 0), (w - 0.0009, 0.0006, 0), (w - 0.0003, 0.0004, 0), (w, 0, 0), (w, 0, 0.0040)): L.append([bm.verts.new((sx, y - inn + back, z)) for z, y in side])
    for a, b in zip(L, L[1:]):
        for k in range(len(side) - 1): bm.faces.new((a[k + 1], b[k + 1], b[k], a[k]))
    bm.faces.new([r[0] for r in L][::-1]); bm.faces.new([r[-1] for r in L]); p = finish("paddle", bm, WHITE, "dynamic", 30, hard=False, fix=False); p.data.transform(Matrix.Translation((0, 0.0024, 0))); lever(name, x, 0, -0.0024, 3, [p]); return [f, well(x)]


def bat(name, x, z, y, mat=WHITE):
    """The little lever of a toggle switch."""
    S = [(-0.004, 0.0045, 0.0046), (0.0020, 0.0046, 0.0046), (0.0070, 0.0043, 0.0038), (0.0130, 0.0041, 0.0033), (0.0148, 0.0038, 0.0030), (0.0155, 0.0030, 0.0022)]
    o = prism("bat", [(d, w, h, min(w, h) * 0.45) for d, w, h in S], mat, wall=True, corner=3, role="dynamic", angle=50); lever(name, x, z, y, TRAVEL["toggle"] / 2, [o])


def toggle(name, x):
    """A toggle in a decorator insert, with a raised bezel and the small dimmer slot beside it."""
    a = block("insert", x, 0, 0.0163, 0.0331, -0.0010, -0.0062, WHITE); a = pierce(a, [(x, -0.0020, 0.0052, 0.0118)]); f = extrude("bezel", outline(0.0080, 0.0150, 0.0014, 3), 0.0012, WHITE, "y", -0.0072, 0.0004); f = pierce(f, [(0, 0, 0.0052, 0.0118)]); f.data.transform(Matrix.Translation((x, 0, -0.0020))); bat(name, x, -0.0020, -0.0030)
    return [a, f, well(x), box("line", (x - 0.0080, -0.00632, 0.0212), (x + 0.0080, -0.0060, 0.0221), DARK, 0), box("throat", (x - 0.0052, -0.0022, -0.0138), (x + 0.0052, -0.0016, 0.0098), WHITE, 0)]


def tab(name, x):
    """A slide dimmer: a wide thumb tab that runs along a slot. Its hinge lies deep in the wall, so that it moves almost straight."""
    a = block("insert", x, 0, 0.0163, 0.0331, -0.0010, -0.0062, WHITE); a = pierce(a, [(x, 0.0010, 0.0016, 0.0205)]); deep = 0.0850
    t = prism("tab", [(0.0, 0.0125, 0.0052, 0.0012), (0.0010, 0.0128, 0.0054, 0.0012), (0.0055, 0.0122, 0.0042, 0.0012), (0.0088, 0.0114, 0.0026, 0.0011), (0.0098, 0.0106, 0.0016, 0.0009)], WHITE, wall=True, corner=2, role="dynamic", angle=50); s = box("stem", (-0.0011, 0.0004, -0.0024), (0.0011, 0.0050, 0.0024), WHITE, 0, role="dynamic"); d = -0.0068 - deep
    for o in (t, s): o.data.transform(Matrix.Translation((0, d, 0)))
    lever(name, x, 0.0010, deep, TRAVEL["tab"] / 2, [t, s]); return [a, well(x), box("mark", (x - 0.0004, -0.00630, -0.0262), (x + 0.0004, -0.0060, -0.0232), DARK, 0)]


def holes(x, z, y, mat=DARK):
    """The three holes of a socket."""
    p = [box("slot", (x - 0.0071, y - 0.00012, z - 0.0002), (x - 0.0056, y + 0.0004, z + 0.0080), mat, 0), box("slot", (x + 0.0057, y - 0.00012, z + 0.0004), (x + 0.0070, y + 0.0004, z + 0.0074), mat, 0)]
    pts = [(0.0024 * math.cos(a), 0.0024 * math.sin(a)) for a in (math.pi * i / 8 for i in range(9))] + [(-0.0024, -0.0022), (0.0024, -0.0022)]; p.append(extrude("ground", [(x + a, z - 0.0066 + b) for a, b in pts], 0.0005, mat, "y", y - 0.00012, 0)); return p


def duplex(x=0.0, mat=WHITE, screw_mat=None, slots=DARK):
    """Two round sockets and the screw between them."""
    out = screw((x, FACE, 0), (0, -1, 0), 0.0031, screw_mat or mat, turn=1.45, high=0.0013, role="shell"); r, flat = 0.0172, 0.0143
    for z in (0.01945, -0.01945):
        for grow, y, m, e in ((0.0004, -0.0055, slots, 0.0001), (0, -0.0068, mat, 0.0006)):
            q = r + grow; a0 = math.asin((flat + grow) / q); arc = [(q * math.cos(a), q * math.sin(a)) for a in (-a0 + 2 * a0 * i / 9 for i in range(10))]; pts = arc + [(-a, -b) for a, b in arc]; bm = bmesh.new(); n = len(pts); L = [[bm.verts.new((x + a * k, yy, z + b * k)) for a, b in pts] for k, yy in ((1, -0.0050), (1, y + e), (1 - e / r, y))]
            for a, b in zip(L, L[1:]):
                for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            bm.faces.new(L[-1]); o = finish("face", bm, m, "shell", 30); world_uv(o); out.append(o)
        out += holes(x, z, -0.0068, slots)
    return out


def gfci(x=0.0, z=0.0, face=-0.0066, buttons=("plastic-red-button", DARK)):
    """A safety outlet: one flat face, two sockets, and the two test buttons between them."""
    out = [block("body", x, z, 0.0163, 0.0331, -0.0010, face, WHITE), well(x, z)]
    for s, m in zip((1, -1), buttons): out += [box("gap", (x - 0.0066, face - 0.0001, z + s * 0.0030 - 0.0026), (x + 0.0066, face + 0.0004, z + s * 0.0030 + 0.0026), DARK if m != DARK else WHITE, 0), block("button", x, z + s * 0.0030, 0.0062, 0.0022, face, face - 0.0011, m, 0.0006, 0.0004)]
    for s in (1, -1): out += holes(x, z + s * 0.0195 + 0.0005, face)
    out.append(box("led", (x + 0.0112, face - 0.0002, z - 0.0006), (x + 0.0122, face + 0.0004, z + 0.0006), "plastic-silver-gray", 0)); return out


def crown(half, openings):
    """A decorative plate with a small molding along its top and its bottom."""
    o = prism("plate", [(0, half, 0.0575, 0.0010), (0.0050, half, 0.0575, 0.0010), (0.0058, half - 0.0010, 0.0565, 0.0010)], WHITE, wall=True, corner=2); out = [pierce(o, openings)]
    for s in (1, -1):                                      # profile: height, distance from the wall
        P = [(0.0, 0.0), (0.0, 0.0062), (0.0018, 0.0064), (0.0030, 0.0072), (0.0040, 0.0088), (0.0052, 0.0098), (0.0066, 0.0100), (0.0072, 0.0094), (0.0072, 0.0)]; ears = half + 0.0036; bm = bmesh.new(); L = []
        for x, k in ((-ears, 1.0), (ears, 1.0)): L.append([bm.verts.new((x if y > 0.0066 or h > 0.004 else math.copysign(half + 0.0004, x), -y, s * (0.0532 + h))) for h, y in P])
        n = len(P)
        for i in range(n): bm.faces.new((L[0][i], L[1][i], L[1][(i + 1) % n], L[0][(i + 1) % n]))
        bm.faces.new(L[0]); bm.faces.new(L[1][::-1]); m = finish("molding", bm, WHITE, "shell", 30, hard=False); world_uv(m); out.append(m); w = half - 0.0085; g = tube("bead", [Vector((-w, -0.0058, s * 0.0478)), Vector((w, -0.0058, s * 0.0478))], [0.0010, 0.0010], WHITE, segments=8); out.append(g)
    return out


def switch(kinds):
    """A white plate with a row of devices, from left to right."""
    n = len(kinds); xs = [(i - (n - 1) / 2) * GANG for i in range(n)]; parts = [plate(n, [(x, 0, *OPEN) for x in xs])]
    for i, (k, x) in enumerate(zip(kinds, xs)): parts += {"rocker": rocker, "toggle": toggle, "tab": tab}[k]("rocker" if i == 0 else f"rocker-{i + 1}", x) + plate_screws(x, seed=i * 5 + n)
    fuse("plate", parts)


def crown_toggles():
    """The primary bath's plate: two plain toggles."""
    parts = crown(0.0560, [(s * GANG / 2, 0, 0.0052, 0.0120) for s in (-1, 1)])
    for i, s in enumerate((-1, 1)): x = s * GANG / 2; bat("rocker" if i == 0 else "rocker-2", x, 0, -0.0030); parts += [box("throat", (x - 0.0052, -0.0024, -0.0120), (x + 0.0052, -0.0016, 0.0120), WHITE, 0)] + plate_screws(x, seed=i, z=0.0302)
    fuse("plate", parts)
