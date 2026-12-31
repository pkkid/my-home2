"""A boxed set of fourteen dark books in a printed slipcase, open at the top and front."""
from kidkit import *


def build():
    W, D, H = 0.130, 0.0625, 0.200; m = "print-book-box"; r = random.Random(4); parts = []
    def flat(o, u0, v0, ax="x"):
        uv = o.data.uv_layers.active or o.data.uv_layers.new(name="UVMap")
        for f in o.data.polygons:
            for l in f.loop_indices: v = o.data.vertices[o.data.loops[l].vertex_index].co; a = v.x if abs(f.normal.y) > 0.5 or abs(f.normal.z) > 0.5 else v.y; uv.data[l].uv = (min(0.995, max(0.005, (a + u0) / 0.26)), min(0.995, max(0.005, (v.z + v0) / 0.40)))
        return o
    w = (2 * W - 0.008) / 14
    for i in range(14):                                      # book i shows spine i of the picture
        x = -W + 0.004 + w * i; t = 0.0; y = r.uniform(-0.0012, 0.0008); h = 0.186; b = box("spine", (x + 0.0002, -D + 0.004 + y, 0.004), (x + w - 0.0002, -D + 0.007 + y, 0.004 + h), m, 0.0010); uv = b.data.uv_layers.active or b.data.uv_layers.new(name="UVMap")
        for f in b.data.polygons:
            for l in f.loop_indices: v = b.data.vertices[b.data.loops[l].vertex_index].co; uv.data[l].uv = ((i + 0.04 + 0.92 * (v.x - x) / w) / 14, 0.505 + 0.49 * (v.z - 0.004) / h)
        parts.append(b); parts.append(box("pages", (x + 0.0012, -D + 0.0065 + y, 0.005), (x + w - 0.0012, D - 0.006, 0.0025 + h), "paper-pages", 0.0))
        for s in (0, 1): c = box("cover", (x + 0.0002 + s * (w - 0.0014), -D + 0.0055 + y, 0.004), (x + 0.0012 + s * (w - 0.0014), D - 0.005, 0.004 + h), "paper-cover-black", 0.0003); parts.append(c)
    parts += [flat(box("case", (-W, -D, 0), (W, D, 0.0030), m, 0.0004), 0.13, 0.0), flat(box("case", (-W, D - 0.0030, 0.002), (W, D, H - 0.004), m, 0.0004), 0.13, 0.0), flat(box("case", (-W, -D, 0.002), (W, -D + 0.0028, 0.072), m, 0.0006), 0.13, 0.03)]
    for s in (-1, 1): e = extrude("case", [(-D, 0.002), (D, 0.002), (D, H - 0.004), (-D + 0.045, H - 0.004), (-D, 0.150)], 0.0030, m, "x", W - 0.0030 if s > 0 else -W, 0.0004, segments=1); parts.append(flat(e, 0.10 if s > 0 else 0.16, 0.0))
    fuse("set", parts)
