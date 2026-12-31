"""Mirror cabinet: a white painted box with a wide frame, three frameless mirror doors in one plane, and small steel clips at their corners. Back at y=0.04, underside at z=0."""
from bl.common import *
from bathkit import *

P = "paint-cabinet-white"; W, D, H = 0.94, 0.080, 0.815; X0, X1, Z0, Z1 = -0.415, 0.410, 0.055, 0.765; SEAMS = (-0.140, 0.135); Y = -0.0695        # Y: plane of the mirrors


def frame():
    """Four flat boards, mitred, with a rounded outer edge and a small lip around the opening."""
    prof = [(0, 0.0), (0, 0.0745), (0.0010, 0.0775), (0.0040, 0.0795), (0.0065, 0.0800)]; cx, cz = (X0 + X1) / 2, (Z0 + Z1) / 2; rings = [[(x, -o, z + H / 2) for x, z in rrect(W - 2 * i, H - 2 * i, 0.002, 1)] for i, o in prof]
    inner = [[(cx + x, -o, cz + z) for x, z in rrect(X1 - X0 + 2 * g, Z1 - Z0 + 2 * g, 0.001, 1)] for g, o in ((0.0045, 0.0800), (0.0025, 0.0793), (0.0015, 0.0775), (0.0015, 0.0600))]
    o = loft("frame", rings + inner, P)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    harden(o, 40); world_uv(o); return o


def clip(x, z, dx):
    """Folded steel clip over the edge of a mirror. dx: which way its long side runs from the seam."""
    a, b = sorted((x, x + dx * 0.0300)); up = 1 if z > 0.4 else -1; z0, z1 = sorted((z + up * 0.0030, z - up * 0.0125)); return [box("clip", (a, Y - 0.0030, z0), (b, Y + 0.0060, z1), "metal-nickel", bevel=0.0009), box("clip", (a + 0.004, Y - 0.0036, (z0 + z1) / 2 - 0.0035), (b - 0.004, Y - 0.0028, (z0 + z1) / 2 + 0.0035), "metal-nickel", bevel=0.0003)]


def build():
    back = box("back", (X0 - 0.002, -0.058, Z0 - 0.002), (X1 + 0.002, -0.050, Z1 + 0.002), "rubber-black", bevel=0); fuse("cabinet", [frame(), back], "shell")
    g = 0.0011; doors = [(X0 + 0.001, SEAMS[0] - g), (SEAMS[0] + g, SEAMS[1] - g), (SEAMS[1] + g, X1 - 0.001)]; panes, edges = [], []
    for a, b in doors:                                     # polished edges, and in front of them one flat mirror
        me = bpy.data.meshes.new("m"); me.from_pydata([(a + 0.0008, Y, Z0 + 0.0022), (b - 0.0008, Y, Z0 + 0.0022), (b - 0.0008, Y, Z1 - 0.0022), (a + 0.0008, Y, Z1 - 0.0022)], [], [(0, 1, 2, 3)]); panes.append(add("pane", me, "mirror-silver", role="mirror")); edges.append(box("edge", (a, Y + 0.0002, Z0 + 0.0014), (b, Y + 0.0050, Z1 - 0.0014), "metal-aluminum-satin", bevel=0.0006))
    fuse("mirror", panes, "mirror"); clips = []
    for s in SEAMS:
        for z in (Z0, Z1): clips += clip(s - 0.002, z, -1) + clip(s + 0.002, z, 1)
    for x, d in ((X0, 1), (X1, -1)): clips += clip(x, Z0, d)
    fuse("clips", edges + clips, "dynamic")
    shift(y=0.040)
