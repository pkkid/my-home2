"""A plain aluminum extension ladder: two sections of channel rails with round ribbed rungs, guides, rung locks, a pull rope, and swivel shoes with rubber pads.
Front to -Y, where the climber is. The upper section (ladder-fly) runs in front of the lower one and slides up by whole rungs, so that the rungs of both always line up."""
from bl.common import *


def pipe(name, points, radii, mat, **kw): return tube(name, [Vector(p) for p in points], radii, mat, **kw)

ALU, STEEL, BLACK, RUB, ROPE, RED = "metal-aluminum-mill", "steel-galvanized", "plastic-black-satin", "rubber-black", "rope-jute", "vinyl-red"
FIRST, APART, COUNT, R = 0.29, 0.305, 8, 0.016; LONG = 2.70; LEAN = math.radians(14.5)


def extrude(name, pts, z0, z1, mat, m=Matrix(), **kw):
    """A profile (counterclockwise in x and y) pulled up from z0 to z1."""
    n = len(pts); V = [m @ Vector((x, y, z)) for z in (z0, z1) for x, y in pts]; F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = add(name, me, mat, **kw); outward(o); smooth(o, 30); world_uv(o); return o


def channel(side, x, y, deep, wide, z0, z1):
    """One rail: a channel that is open to the outside, with thicker rounded lips. x: the face the rungs are fixed to."""
    h, t, f, r = deep / 2, 0.0032, 0.0052, 0.0016
    p = [(0, -h + r), (r, -h), (wide - r, -h), (wide, -h + r), (wide, -h + f + 0.002 - r), (wide - r, -h + f + 0.002), (wide - 0.007, -h + f), (t + 0.003, -h + f), (t, -h + f + 0.003)]; p += [(a, -b) for a, b in reversed(p)]
    return extrude("rail", [(side * (x + a), y + b) for a, b in p], z0, z1, ALU)


def rung(x, y, z):
    """Round, with fine ribs along it for the grip, and flared where it is pressed into the rails."""
    n = 30; V, F = [], []; cols = [(-x - 0.006, 1.2), (-x - 0.0035, 1.2), (-x + 0.0025, 1.13), (-x + 0.007, 1.0)]; cols += [(-a, k) for a, k in reversed(cols)]
    for a, k in cols:
        for i in range(n): c = i / n * 2 * math.pi; r = R * k * (1 if k > 1 or i % 2 else 0.97); V.append((a, y + r * math.cos(c), z + r * math.sin(c)))
    for j in range(len(cols) - 1): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    F += [tuple(range(n)), tuple(range((len(cols) - 1) * n, len(cols) * n))[::-1]]; me = bpy.data.meshes.new("rung"); me.from_pydata(V, [], F); o = add("rung", me, ALU); outward(o); smooth(o, 30); world_uv(o); return o


def rivet(p, side): o = lathe("rivet", [(0, 0.0026), (0.0026, 0.0021), (0.0042, 0.0004), (0.0044, 0)], ALU, segments=10); move_to(o, Matrix.Translation(p) @ Matrix.Rotation(side * math.pi / 2, 4, "Y")); return o
def move_to(o, m): o.data.transform(m); return o


def section(x, y, deep, wide, z0):
    P = [channel(s, x, y, deep, wide, z0, LONG - 0.012) for s in (-1, 1)]; P += [rung(x, y, FIRST + k * APART) for k in range(COUNT)]
    for s in (-1, 1):                                           # the ends of the rails have plastic caps
        P.append(box("cap", (min(s * (x - 0.002), s * (x + wide + 0.002)), y - deep / 2 - 0.002, LONG - 0.026), (max(s * (x - 0.002), s * (x + wide + 0.002)), y + deep / 2 + 0.002, LONG), BLACK, bevel=0.004))
    return P


def shoe(s):
    """Steel cheeks on a bolt, and a pad that lies flat on the ground while the ladder leans."""
    m = Matrix.Translation((s * 0.203, 0, 0)) @ Matrix.Rotation(LEAN, 4, "X"); P = []; at = lambda o: move_to(o, m)
    P.append(at(box("pad", (-0.034, -0.058, 0.0), (0.034, 0.058, 0.012), RUB, bevel=0.003))); P.append(at(box("sole", (-0.032, -0.056, 0.012), (0.032, 0.056, 0.016), STEEL, bevel=0.0012)))
    for k in range(7): P.append(at(box("groove", (-0.0345, -0.0535 + k * 0.0165, -0.0025), (0.0345, -0.0455 + k * 0.0165, 0.003), RUB, bevel=0.0012)))
    for e in (-1, 1): P.append(at(box("cheek", (e * 0.0225 - 0.0015, -0.027, 0.014), (e * 0.0225 + 0.0015, 0.027, 0.082), STEEL, bevel=0.0012)))
    bolt = pipe("bolt", [(s * 0.203 - 0.030, -0.017, 0.062), (s * 0.203 + 0.030, -0.017, 0.062)], [0.005, 0.005], STEEL, segments=10); P.append(bolt)
    for e in (-1, 1): P.append(pipe("nut", [(s * 0.203 + e * 0.0245, -0.017, 0.062), (s * 0.203 + e * 0.031, -0.017, 0.062)], [0.0088, 0.0088], STEEL, segments=6))
    return P


def build():
    base = section(0.190, 0.0, 0.074, 0.026, 0.030); fly = section(0.164, -0.072, 0.064, 0.024, 0.120); F0 = -0.072
    for s in (-1, 1):
        base += shoe(s)
        # Guides: at the top of the lower section around the front of the upper one, and at the bottom of the upper section behind the lower rail.
        a, b = sorted((s * 0.190, s * 0.2185)); base.append(box("guide", (a, -0.113, 2.56), (b, -0.0385, 2.565), STEEL, bevel=0.0012)); base.append(box("guide", (a, -0.113, 2.65), (b, -0.0385, 2.655), STEEL, bevel=0.0012))
        a, b = sorted((s * 0.1905, s * 0.1945)); base.append(box("guide", (a, -0.113, 2.56), (b, 0.030, 2.655), STEEL, bevel=0.0012)); a, b = sorted((s * 0.160, s * 0.1945)); base.append(box("guide", (a, -0.113, 2.56), (b, -0.1095, 2.655), STEEL, bevel=0.0012))
        for z in (2.585, 2.63): base.append(rivet((s * 0.1945 * 1.0, 0.012, z), s))
        # The locks that hook over a rung of the lower section.
        z = FIRST; a, b = sorted((s * 0.146, s * 0.1625))
        fly.append(box("lock", (a, F0 - 0.022, z - 0.085), (b, F0 + 0.020, z + 0.062), STEEL, bevel=0.004)); fly.append(box("hook", (a + 0.002, F0 + 0.018, z + 0.0175), (b - 0.002, 0.020, z + 0.036), STEEL, bevel=0.003)); fly.append(box("hook", (a + 0.002, F0 + 0.018, z - 0.050), (b - 0.002, -0.020, z - 0.020), STEEL, bevel=0.003))
        c, d = sorted((s * 0.190, s * 0.1905)); fly.append(box("pivot", (min(a, s * 0.166), F0 - 0.006, z - 0.066), (max(b, s * 0.166), F0 + 0.006, z - 0.054), STEEL, bevel=0.002))
        for q in (0, COUNT - 1): base.append(rivet((s * 0.1935, 0.028, FIRST + q * APART), s))
    label = box("label", (0.1935, -0.026, 1.12), (0.1955, 0.026, 1.38), RED, bevel=0.0001); base.append(label)
    # The rope: over a pulley on the top rung, down between the sections, and tied to the lowest rung.
    top = FIRST + (COUNT - 1) * APART; y = -0.028; base.append(lathe("wheel", [(0, 0.007), (0.021, 0.007), (0.022, 0.006), (0.016, 0.002), (0.016, -0.002), (0.022, -0.006), (0.021, -0.007), (0, -0.007)], BLACK, segments=22)); move_to(base[-1], Matrix.Translation((0.0, y, top - 0.052)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    for e in (-1, 1): base.append(box("strap", (-0.009, y + e * 0.0095 - 0.001, top - 0.066), (0.009, y + e * 0.0095 + 0.001, top - 0.004), STEEL, bevel=0.0008))
    arc = [(0.0185 * math.cos(a), y, top - 0.052 + 0.0185 * math.sin(a)) for a in (i / 12 * math.pi for i in range(13))]; low = FIRST + 0.03
    base.append(pipe("rope", [(0.0185, y + 0.001, low), (0.0190, y, 1.2), (0.0186, y, top - 0.09), (0.0185, y, top - 0.062)] + arc[::2] + [(-0.0185, y, top - 0.062), (-0.0186, y, top - 0.09), (-0.0190, y, 1.3), (-0.0185, y - 0.0005, low)], [0.0042] * 15, ROPE, segments=8))
    coil = [(-0.024 + 0.052 * i / 30, (R + 0.0042) * math.cos(i / 30 * 5 * 2 * math.pi + math.pi), FIRST + (R + 0.0042) * math.sin(i / 30 * 5 * 2 * math.pi + math.pi)) for i in range(31)]; base.append(pipe("knot", coil, [0.0042] * 31, ROPE, segments=7))
    for o in base + fly:
        if not o.data.uv_layers: world_uv(o)
    a, b = join("ladder-base", base), join("ladder-fly", fly)
    for o in (a, b): o["role"] = "dynamic"; outward(o)
