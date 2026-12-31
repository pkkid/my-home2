"""Black rubber doormat: round cells in staggered rows, each with a raised ring, short links between them, and a beveled border with fine ribs."""
from bl.common import *
from porchkit import *

MAT = "rubber-mat-black"


def build():
    W, D = 0.38, 0.23; p = [box("floor", (-W + 0.028, -D + 0.028, 0.0), (W - 0.028, D - 0.028, 0.0028), MAT, 0)]
    rim = [(0.0, 0.0), (0.0, 0.0012), (0.0060, 0.0042)]
    for k in range(5): a = 0.0068 + k * 0.0044; rim += [(a, 0.0044 + k * 0.0004), (a + 0.0006, 0.0058 + k * 0.0004), (a + 0.0024, 0.0058 + k * 0.0004), (a + 0.0030, 0.0044 + k * 0.0004)]
    rim += [(0.0296, 0.0078), (0.0302, 0.0088), (0.0330, 0.0088), (0.0336, 0.0078), (0.0340, 0.0)]; p.append(hoop("border", rim, W, D, 0.006, MAT, corner=3, angle=25))
    px, py, R = 0.0965, 0.0555, 0.0315; iw, idp = W - 0.0345, D - 0.0345; cells = []
    for j in range(7):
        for i in range(-4, 5):
            x, y = i * px + (px / 2 if j % 2 else 0), (j - 3) * py
            if abs(x) < iw + 0.006 and abs(y) < idp + 0.012: cells.append((x, y))
    def ringat(x, y, r0, r1, z0, z1, n=24):
        o = lathe("cell", [(r1 + 0.0006, z0), (r1, z1 - 0.0008), (r1 - 0.0010, z1), (r0 + 0.0010, z1), (r0, z1 - 0.0008), (r0 - 0.0006, z0)], MAT, segments=n); return place(o, (x, y, 0))
    def clip(o):
        """Keeps what lies inside the border."""
        bm = bmesh.new(); bm.from_mesh(o.data)
        for n, d in (((1, 0, 0), iw + 0.001), ((-1, 0, 0), iw + 0.001), ((0, 1, 0), idp + 0.001), ((0, -1, 0), idp + 0.001)): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(n) * d, plane_no=n, clear_outer=True)
        bm.to_mesh(o.data); bm.free(); return o
    for x, y in cells: p.append(clip(ringat(x, y, R - 0.0062, R, 0.0026, 0.0086)))
    for x, y in cells:
        for sx, sy in ((1, 1), (-1, 1)):
            q = (x + sx * px / 2, y + sy * py); d = Vector((q[0] - x, q[1] - y, 0)); ln = d.length; d.normalize(); n = Vector((-d.y, d.x, 0)); a, b = Vector((x, y, 0)) + d * (R - 0.0010), Vector((x, y, 0)) + d * (ln - R + 0.0010)
            if q[1] > idp + 0.02: b = a + d * 0.03
            for e in (0.0,): o = ribbon("link", [a + n * e + Vector((0, 0, 0.0052)), b + n * e + Vector((0, 0, 0.0052))], 0.0200, 0.0052, MAT, up=n, bevel=0.0008); p.append(clip(o))
    for o in [o for o in p if not len(o.data.polygons)]: p.remove(o); bpy.data.objects.remove(o)
    for o in p: world_uv(o); smooth(o, 32)
    # rows of small nubs in the spaces between the cells
    fuse("mat", p)
