"""Compact keyboard with cream and brown keycaps in a dark frame. The letters are in the picture print-keys-cream; its shape.json says where every key is."""
from kidkit import *


import json


def build():
    q = json.loads((ROOT / "materials/print-keys-cream/shape.json").read_text()); W, H = q["size"]; ox, oy = -W / 2, -H / 2; tilt = Matrix.Translation((0, 0, 0.0135)) @ Matrix.Rotation(math.radians(4.2), 4, "X"); k = "plastic-graphite"; parts = []; hw, hh = W / 2 + 0.0055, H / 2 + 0.0025
    case = prism("case", [(-0.0062, hw - 0.004, hh - 0.004, 0.006), (-0.0045, hw - 0.0012, hh - 0.0012, 0.007), (0.0035, hw, hh, 0.007), (0.0062, hw - 0.0006, hh - 0.0006, 0.007), (0.0070, hw - 0.0018, hh - 0.0018, 0.006), (0.0068, W / 2 - 0.0022, H / 2 - 0.0022, 0.003), (0.0015, W / 2 - 0.0026, H / 2 - 0.0026, 0.003)], k, 0.006, 4); case.data.transform(tilt); parts.append(case); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); r = random.Random(2)
    for x0, y0, x1, y1, row in q["keys"]:                    # a keycap: narrower at the top, which is a little hollow
        g = 0.0004; x0, x1, y0, y1 = x0 + g, x1 - g, y0 + g, y1 - g; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = (0.0165, 0.0162, 0.0150, 0.0142, 0.0146, 0.0146)[row]; lean = (0.0008, 0.0006, 0.0002, -0.0002, -0.0006, -0.0006)[row]; R = []
        for z, e, c in ((0.0020, 0.0, 0.0012), (h - 0.0010, 0.0024, 0.0020), (h - 0.0002, 0.0030, 0.0019), (h, 0.0037, 0.0015)): R.append([bm.verts.new(tilt @ Vector((ox + cx + u, oy + cy + 0.0004 * (z > 0.01) + v, z + (lean * v / 0.006 if z > 0.01 else 0)))) for u, v in outline((x1 - x0) / 2 - e, (y1 - y0) / 2 - e, c, 2)])
        n = len(R[0]); mid = bm.verts.new(tilt @ Vector((ox + cx, oy + cy, h - 0.0007))); inner = R[-1]; F = []
        for a, b in zip(R, R[1:]):
            for i in range(n): F.append((bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])), False))
        for i in range(n): F.append((bm.faces.new((inner[i], inner[(i + 1) % n], mid)), True))
        inv = tilt.inverted()
        for f, top in F:
            for l in f.loops: p = inv @ l.vert.co; u, v = p.x - ox, p.y - oy; s = 0 if top else 0.0008; u, v = min(max(u, x0 + 0.0012), x1 - 0.0012), min(max(v, y0 + 0.0010), y1 - 0.0010); l[uv].uv = (u / W, v / H)
    me = bpy.data.meshes.new("keys"); bm.to_mesh(me); bm.free(); o = add("keys", me, "print-keys-cream", role="dynamic"); smooth(o, 38); parts.append(o)
    for s in (-1, 1): parts.append(prism("foot", [(0, 0.012, 0.005), (0.0035, 0.012, 0.005)], "rubber-black", 0.002, 3, center=(s * 0.13, -0.045))); parts.append(box("leg", (s * 0.13 - 0.010, 0.036, 0.0), (s * 0.13 + 0.010, 0.050, 0.0128), "plastic-black-matte", 0.0015))
    fuse("keyboard", parts)
