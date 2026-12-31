"""A desk lamp on a round wood base with a clear pear-shaped bulb. The light comes from four straight filaments around a glass post."""
from bl.common import *
from stem import *


def build():
    parts, at, d = stand(0.412, 24); parts.append(cord((0, 0.073), 0.014)); prof = [(0.0128, 0.0), (0.0136, 0.008), (0.0165, 0.022), (0.0212, 0.040), (0.0262, 0.058), (0.0301, 0.076), (0.0319, 0.090), (0.0312, 0.103), (0.0272, 0.115), (0.0200, 0.1240), (0.0105, 0.1285), (0, 0.1295)]
    prof = smooth_line(prof, 22); prof[-1] = (0.0, 0.1295); me = bmesh.new(); n = 36; rows = [[me.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)] if r > 1e-5 else [me.verts.new((0, 0, z))] for r, z in prof]
    for a, b in zip(rows, rows[1:]):
        for k in range(n): q = (k + 1) % n; me.faces.new([a[k], a[q], b[q], b[k]] if len(b) > 1 else [a[k], a[q], b[0]])
    m = bpy.data.meshes.new("glass"); me.to_mesh(m); me.free(); g = add("glass", m, "glass-clear", role="glass"); smooth(g, 180); world_uv(g); place(g, at, d)
    post = turned("post", [(0.0100, -0.004), (0.0088, 0.006), (0.0042, 0.016), (0.0030, 0.030), (0.0030, 0.038), (0, 0.039)], "glass-edge-clear", segments=14); place(post, at, d); parts.append(post); fil = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; c, s = math.cos(a), math.sin(a); f = rod("filament", [(0.0060 * c, 0.0060 * s, 0.044), (0.0118 * c, 0.0118 * s, 0.096)], 0.0011, "bulb-warm", segments=8, role="light"); place(f, at, d); fil.append(f)
        for line in ([(0.0024 * c, 0.0024 * s, 0.034), (0.0060 * c, 0.0060 * s, 0.0445)], [(0.0118 * c, 0.0118 * s, 0.0955), (0.0104 * c, 0.0104 * s, 0.099), (0.0, 0.0, 0.1005)]): w = rod("wire", line, 0.00035, "metal-aluminum-satin", segments=5); place(w, at, d); parts.append(w)
    fuse("bulb", fil); fuse("lamp", parts); middle()
