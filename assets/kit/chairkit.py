"""Parts of office chairs: star base with twin-wheel casters, gas column, tilt mechanism, and open mesh made of real strands."""
import sys
from bl.common import *
from famkit import *

BLACK, SATIN = "plastic-black-matte", "plastic-black-satin"


def caster(at, turn, tread="plastic-gray-tool"):
    """Twin wheels under a hood, 50 mm across. at: where the stem enters the leg, 78 mm above the floor."""
    p = []; r = 0.0255
    for s in (-1, 1):
        w = lathe("wheel", [(0.012, 0.0118), (0.017, 0.0105), (0.0238, 0.0098), (r, 0.0078), (r, 0.0022), (0.0240, 0.0004), (0.008, 0)], tread if tread else BLACK, segments=16, role="dynamic"); smooth(w, 40); world_uv(w); place(w, (s * 0.0045, 0.016, r), (s, 0, 0)); p.append(w)
        c = lathe("cap", [(0, 0.0128), (0.010, 0.0126), (0.0145, 0.0112)], SATIN, segments=12, role="dynamic"); place(c, (s * 0.0045, 0.016, r), (s, 0, 0)); p.append(c)
    rows = [[(x, 0.016 + (r + 0.0035) * math.cos(a), r + (r + 0.0035) * math.sin(a)) for x in (-0.0172, -0.0165, -0.006, 0.006, 0.0165, 0.0172)] for a in (math.radians(-12 + 128 * i / 7) for i in range(8))]
    for q in rows: q[0] = (q[0][0], 0.016 + (q[0][1] - 0.016) * 0.86, r + (q[0][2] - r) * 0.86); q[-1] = (q[-1][0], 0.016 + (q[-1][1] - 0.016) * 0.86, r + (q[-1][2] - r) * 0.86)
    p.append(shell("hood", rows, SATIN, thick=0.0018, role="dynamic", angle=60)); p.append(turned("stem", [(0.0095, 0.046), (0.0105, 0.049), (0.0105, 0.060), (0.0055, 0.062), (0.0055, 0.082)], SATIN, segments=10, role="dynamic"))
    M = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for o in p: o.data.transform(M); o.data.update()
    return p


def star(R=0.283, start=18, tread="plastic-gray-tool", mat=BLACK, high=0.118, turns=(20, 95, 160, 250, 310), column=0.40):
    p = []
    for i in range(5):
        a = math.radians(start + 72 * i); d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); rings = []
        for t in (0, 0.12, 0.3, 0.55, 0.8, 0.93, 1.0, 1.045, 1.07):
            c = d * (0.030 + (R - 0.030) * t); w = 0.056 - 0.022 * min(1, t * 1.15) - (0.012 * max(0, t - 1) / 0.07 if t > 1 else 0); top = high - (high - 0.092) * t ** 1.35; h = 0.050 - 0.026 * min(1, t) - (0.010 if t > 1.05 else 0); m = Vector((0, 0, top - h / 2))
            rings.append([c + m + s * x + Vector((0, 0, z)) for x, z in rect(w, h, 0.0085, 2)])
        p.append(loft("leg", rings, mat, hard=False, angle=50)); q = d * R; p += caster((q.x, q.y), turns[i], tread)
    p.append(turned("hub", [(0, 0.066), (0.030, 0.066), (0.040, 0.072), (0.0435, 0.100), (0.0415, 0.120), (0.0355, 0.128), (0.0285, 0.131), (0.0285, 0.140)], mat, segments=28)); p.append(turned("column", [(0.0275, 0.128), (0.0275, 0.250), (0.0245, 0.253), (0.0245, 0.330), (0.0142, 0.333), (0.0142, column)], SATIN, segments=22)); return p


def strands(name, S, lines, width, off, mat, steps, depth=0.0009, wave=None):
    """Flat strands on a surface S(u, v) -> point. lines: [((u0, v0), (u1, v1)), ...], each cut into `steps`. width(u, v) in meters, off: how far in front."""
    V, F = [], []; e = 1e-3
    def nor(u, v): a, b = Vector(S(u + e, v)) - Vector(S(u - e, v)), Vector(S(u, v + e)) - Vector(S(u, v - e)); return a.cross(b).normalized()
    for k, ((u0, v0), (u1, v1)) in enumerate(lines):
        base = len(V); p = [Vector(S(u0 + (u1 - u0) * t / steps, v0 + (v1 - v0) * t / steps)) for t in range(steps + 1)]
        for t in range(steps + 1):
            u, v = u0 + (u1 - u0) * t / steps, v0 + (v1 - v0) * t / steps; n = nor(u, v); d = (p[min(t + 1, steps)] - p[max(t - 1, 0)]).normalized(); s = n.cross(d) * width(u, v) / 2; c = p[t] + n * (off + (wave(k, t) if wave else 0)); V += [c - s + n * depth / 2, c + s + n * depth / 2, c - s - n * depth / 2, c + s - n * depth / 2]
        for t in range(steps): a = base + 4 * t; b = a + 4; F += [(b, b + 1, a + 1, a), (b + 3, b + 2, a + 2, a + 3)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); o = add(name, me, mat); world_uv(o); smooth(o, 50) if steps > 1 else None; return o
