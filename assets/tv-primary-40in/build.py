"""Wall TV of about 2010: a picture behind a wide rim of black gloss that is rounded at the edge, a deep back, and a flat bracket. Origin: middle of the lower edge, on the wall."""
from bl.common import *
from bathkit import rrect, loft, fuse
W, H, PW, PH, LOW, F = .94, .57, .8854, .4980, .0420, -.105


def build():
    me = bpy.data.meshes.new("screen"); a, y = PW / 2, F + .0045; me.from_pydata([(-a, y, LOW), (a, y, LOW), (a, y, LOW + PH), (-a, y, LOW + PH)], [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): l.data[i].uv = c
    add("screen", me, "screen-black-gloss", role="dynamic"); z0, z1 = LOW, LOW + PH; rows = []
    for i, d, r in ((.004, .040, .016), (0, .034, .018), (0, .010, .018), (.0015, .004, .017), (.005, 0, .014), (.016, 0, .006)): rows.append([(x, F + d, H / 2 + z) for x, z in rrect(W - 2 * i, H - 2 * i, r, 5)])
    n = len(rows[0]); inner = []
    for x, _, z in rows[-1]: inner.append((max(-a, min(a, x * 1.2)), max(z0, min(z1, H / 2 + (z - H / 2) * 1.2))))
    rows += [[(x, F, z) for x, z in inner], [(x, y + .0004, z) for x, z in inner]]; rim = loft("rim", rows, "plastic-black-gloss", angle=30)
    if sum(p.normal.y * p.area for p in rim.data.polygons if p.center.y < F + .0005) > 0: rim.data.flip_normals()
    B = "plastic-black-satin"; parts = [box("shell", (-W / 2 + .006, F + .038, .006), (W / 2 - .006, F + .044, H - .006), B, .002), box("bulge", (-.36, F + .042, .05), (.36, F + .070, .47), B, .012), box("arm", (-.09, F + .068, .20), (.09, -.012, .40), "metal-black", .002), box("plate", (-.22, -.012, .19), (.22, 0, .41), "metal-black", .001)]
    fuse("tv-rim", [rim]); fuse("tv-back", parts)
