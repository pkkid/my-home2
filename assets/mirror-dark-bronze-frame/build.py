"""Wall mirror in a wide rounded frame, dark brown with a bronze shine, a stepped inner lip and a beveled glass. Back at y=0.015, z=0 is the lower edge."""
from bl.common import *
from bathkit import *

M = "paint-bronze-satin"; W, HH, T = 0.550, 0.620, 0.030; K = 0.058; BACK = T / 2; G = -0.0010


def build():
    prof = [(0.0, 0.0), (0.0, 0.0120), (0.0012, 0.0165), (0.0045, 0.0215), (0.0100, 0.0258), (0.0170, 0.0285), (0.0240, 0.0290), (0.0310, 0.0272), (0.0370, 0.0235), (0.0405, 0.0205), (0.0412, 0.0180), (0.0425, 0.0178), (0.0450, 0.0200), (0.0480, 0.0208), (0.0510, 0.0198), (0.0535, 0.0176), (0.0545, 0.0172), (0.0570, 0.0172), (K, 0.0164), (K, 0.0120)]
    o = loft("frame", [[(sx * (W / 2 - i), BACK - d, HH / 2 + sz * (HH / 2 - i)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, d in prof], M, angle=35)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    for p in o.data.polygons:                              # brushed along each side of the frame
        c = p.center; along = 0 if abs(c.z - HH / 2) / (HH / 2) > abs(c.x) / (W / 2) else 2
        for li in p.loop_indices: v = o.data.vertices[o.data.loops[li].vertex_index].co; q = min(W / 2 - abs(v.x), HH / 2 - abs(v.z - HH / 2)); o.data.uv_layers[0].data[li].uv = ((q * 1.3 + (0.17 if along else 0)) / 0.4, v[along] / 0.4)
    back = box("back", (-W / 2 + 0.01, BACK - 0.004, 0.01), (W / 2 - 0.01, BACK, HH - 0.01), "rubber-black", bevel=0); fuse("frame", [o, back]); pts = lambda i, y: [(s * (W / 2 - i), y, z) for s, z in ((-1, i), (1, i), (1, HH - i), (-1, HH - i))]; b = K + 0.0190
    me = bpy.data.meshes.new("m"); me.from_pydata(pts(b, G), [], [(0, 1, 2, 3)]); add("mirror", me, "mirror-silver", role="mirror"); me = bpy.data.meshes.new("b"); me.from_pydata(pts(b, G) + pts(K - 0.002, G + 0.0024), [], [(k, 4 + k, 4 + (k + 1) % 4, (k + 1) % 4) for k in range(4)]); v = add("bevel", me, "metal-mirror-bevel", role="dynamic")
    if sum(p.normal.y for p in v.data.polygons) > 0: v.data.flip_normals()
    world_uv(v)
