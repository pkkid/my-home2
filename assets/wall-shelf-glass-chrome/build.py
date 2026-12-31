"""Clear glass shelf with rounded front corners on two chrome wall posts, clamped by a pin at each end. Wall at y=0.065."""
from bl.common import *
from bathkit import *

C = "metal-chrome-polished"; W, D, B = 0.590, 0.130, 0.065; Z = 0.0180; T = 0.006


def build():
    x = W / 2; r = 0.045; F = -B; arc = lambda cx, a0: [(cx + r * math.cos(math.radians(a)), F + r + r * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 90, 9)]; y1 = B - 0.012; out = arc(-x + r, 180) + arc(x - r, 270) + [(x, y1), (-x, y1)]
    e = 0.0008; edge = loft("edge", [lay(inset(out, i), z) for i, z in ((e, Z), (0, Z + e), (0, Z + T - e), (e, Z + T))], "glass-edge-aqua", role="dynamic", angle=50)
    if sum((p.center.x * p.normal.x + p.center.y * p.normal.y) * p.area for p in edge.data.polygons) < 0: edge.data.flip_normals()
    faces = []
    for z, up in ((Z + T, True), (Z, False)):
        q = inset(out, e); me = bpy.data.meshes.new("g"); me.from_pydata(lay(q, z), [], [tuple(range(len(q))) if up else tuple(range(len(q)))[::-1]]); faces.append(add("g", me, "glass-clear", role="glass"))
    g = fuse("glass", faces, "glass"); parts = []
    for s in (-1, 1):
        px = s * (x - 0.030); py = 0.004; parts.append(turned("post", [(0.0205, 0), (0.0210, 0.0018), (0.0208, 0.0050), (0.0190, 0.0066), (0.0184, 0.0090), (0.0168, 0.0140), (0.0128, 0.0270), (0.0092, 0.0420), (0.0076, 0.0530), (0.0072, 0.0600)], C, segments=32, at=(px, B, Z - 0.0040), toward=(0, -1, 0)))
        parts += [turned("pin", [(0, -0.0180), (0.0060, -0.0178), (0.0074, -0.0165), (0.0074, -0.0004), (0.0084, 0.0)], C, segments=24, at=(px, py, Z)), turned("cap", [(0.0082, 0.0), (0.0086, 0.0008), (0.0082, 0.0060), (0.0062, 0.0090), (0.0066, 0.0110), (0.0060, 0.0134), (0.0030, 0.0148), (0, 0.0150)], C, segments=24, at=(px, py, Z + T))]
    fuse("posts", parts, "dynamic"); shift(z=0.0070)
