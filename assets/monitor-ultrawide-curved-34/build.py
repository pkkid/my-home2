"""A black curved 34 inch ultrawide monitor on a flat black foot, screen off. The panel is an arc of 1.8 m radius, open toward the viewer."""
from bl.common import *
from famkit import *

R, HALF, Z0, H, YC = 1.8, 0.4035, 0.091, 0.357, -0.064          # radius, half width, lower edge, height, where the glass is in the middle


def at(s, d, z):
    """A point of the panel: s along the arc from the middle, d behind the glass, height z."""
    a = s / R; r = R + d; return (r * math.sin(a), YC - R + r * math.cos(a), z)


def build():
    M, G = "plastic-black-satin", "plastic-black-matte"; L = math.asin(HALF / R) * R; n = 26; parts = []; rings = []
    S = [-L + 0.0012, -L] + [-L + 0.004 + (2 * L - 0.008) * i / n for i in range(n + 1)] + [L, L - 0.0012]
    for i, s in enumerate(S):
        e = 0.0012 if i in (0, len(S) - 1) else 0.0; u = min(1, abs(s) / L); b = 0.026 * (1 - min(1, max(0, (u - 0.30) / 0.42))) ** 0.8 if u < 0.72 else 0.0; z0, z1 = Z0 + e, Z0 + H - e; t = 0.011
        sec = [(0.0008 + e, z0 + 0.0008), (0.0008 + e, z1 - 0.0008), (0.0018, z1), (t - 0.003, z1), (t, z1 - 0.004), (t + b * 0.0, z1 - 0.045), (t + b * 0.7, z1 - 0.070), (t + b, z1 - 0.090), (t + b, z0 + 0.075), (t + b * 0.7, z0 + 0.055), (t, z0 + 0.034), (t, z0 + 0.004), (t - 0.003, z0), (0.0018, z0)]
        rings.append([at(s, d, z) for d, z in sec])
    body = loft("body", rings, M, angle=28); world_uv(body); parts.append(body)
    def strip(s0, s1, z0, z1, d0, d1, mat, k):
        o = loft("strip", [[at(s0 + (s1 - s0) * i / k, d, z) for d, z in ((d0, z0), (d0, z1), (d1, z1), (d1, z0))] for i in range(k + 1)], mat, angle=30); world_uv(o); return o
    side, top, low = 0.0075, 0.0075, 0.0165
    parts += [strip(-L + 0.0006, L - 0.0006, Z0 + 0.0006, Z0 + low, -0.0016, 0.001, G, n), strip(-L + 0.0006, L - 0.0006, Z0 + H - top, Z0 + H - 0.0006, -0.0016, 0.001, G, n), strip(-L + 0.0006, -L + side, Z0 + low, Z0 + H - top, -0.0016, 0.001, G, 1), strip(L - side, L - 0.0006, Z0 + low, Z0 + H - top, -0.0016, 0.001, G, 1)]
    for i in range(5): parts.append(strip(0.19 + 0.013 * i, 0.198 + 0.013 * i, Z0 - 0.0008, Z0 + 0.0006, 0.004, 0.0075, "plastic-graphite", 1))
    for k in range(26): s = -0.125 + k * 0.010; parts.append(strip(s, s + 0.005, Z0 + H - 0.128, Z0 + H - 0.108, 0.0365, 0.0373, "rubber-black", 1))
    yb = YC + 0.011 + 0.026; zc = Z0 + H * 0.47
    parts.append(box("mount", (-0.055, yb - 0.004, zc - 0.055), (0.055, yb + 0.010, zc + 0.055), G, bevel=0.004))
    parts.append(bar("neck", [(0, 0.052, 0.008), (0, 0.050, 0.09), (0, 0.040, 0.19), (0, 0.030, 0.30)], [0.085, 0.070, 0.062, 0.060], [0.028, 0.024, 0.022, 0.020], M, across=(1, 0, 0), r=0.008, corner=3)); parts.append(box("tilt", (-0.024, yb + 0.004, zc - 0.022), (0.024, 0.036, zc + 0.022), G, bevel=0.004))
    pts = rounded([(-0.125, -0.080), (0.125, -0.080), (0.135, 0.108), (-0.135, 0.108)], 0.022, 6); parts.append(slab("foot", pts, 0.0015, 0.0115, M, edge=0.003, steps=2))
    for x, y in ((-0.105, -0.062), (0.105, -0.062), (-0.112, 0.074), (0.112, 0.074)): parts.append(place(lathe("pad", [(0.009, 0), (0.009, 0.002)], "rubber-black", segments=12), (x, y, 0)))
    fuse("monitor", parts)
    s0, s1, z0, z1 = -L + side, L - side, Z0 + low, Z0 + H - top; k = 28; V = [at(s0 + (s1 - s0) * i / k, -0.0004, z) for i in range(k + 1) for z in (z0, z1)]
    me = bpy.data.meshes.new("screen"); me.from_pydata(V, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(k)]); uv = me.uv_layers.new(name="UVMap"); s = add("screen", me, "screen-black-gloss", role="shell"); smooth(s, 180)
    for p in me.polygons:
        for l in p.loop_indices: v = me.loops[l].vertex_index; uv.data[l].uv = ((v // 2) / k * (s1 - s0) / 0.9, v % 2 * (z1 - z0) / 0.9)
