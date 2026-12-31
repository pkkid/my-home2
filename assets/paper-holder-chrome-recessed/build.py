"""Chrome paper holder that sits in the wall: a beveled square frame, a shallow polished box, and a roll that is half sunk. Wall at y=0.025, the roll reaches 5 cm out of it."""
from bl.common import *
from bathkit import *

from bars import roll
C = "metal-chrome-polished"; W = 0.165; B = 0.025


def build():
    prof = [(0.0, 0.0), (0.0, 0.0035), (0.0010, 0.0062), (0.0080, 0.0120), (0.0100, 0.0128), (0.0115, 0.0122), (0.0125, 0.0104), (0.0150, 0.0030), (0.0180, 0.0012)]; o = loft("frame", [[(x, B - d, W / 2 + z) for x, z in rrect(W - 2 * i, W - 2 * i, max(0.006 - i * 0.2, 0.002), 4)] for i, d in prof], C, last=True, role="dynamic", angle=30)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    smooth(o, 30); z = 0.088; parts = [o, turned("roller", [(0.0085, -0.0640), (0.0085, 0.0640)], C, segments=18, at=(0, 0.014, z - 0.0115), toward=(1, 0, 0))]
    for s in (-1, 1): parts += [box("ear", (s * 0.0560, 0.004, z - 0.024), (s * 0.0610, B - 0.001, z + 0.001), C, bevel=0.0015), turned("screw", [(0.0034, 0), (0.0030, 0.0010), (0, 0.0016)], C, segments=12, at=(0, B - 0.0112, W / 2 + s * (W / 2 - 0.0085)), toward=(0, -1, 0))]
    fuse("holder", parts, "dynamic"); roll(z, y=0.018, r=0.044, length=0.104, drop=0.0115)
    for q in bpy.context.scene.objects:                    # what lies behind the wall is cut off
        if q.name.startswith("roll"): bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, B - 0.0012, 0), plane_no=(0, 1, 0), clear_outer=True); bm.to_mesh(q.data); bm.free()
