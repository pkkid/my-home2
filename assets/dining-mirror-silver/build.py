"""Wall mirror in a wide antique silver frame: an outer bead, a hollow band with stamped scrolls, and a rope lip around beveled glass."""
from shapes import *

HW, HH, M = 0.530, 0.420, "metal-pewter-brushed"


def build():
    P = [(0, 0), (0, 0.020), (0.003, 0.0245), (0.008, 0.026), (0.013, 0.0245), (0.016, 0.021), (0.020, 0.0195), (0.030, 0.0165), (0.043, 0.0160), (0.055, 0.0185), (0.062, 0.0225), (0.066, 0.0275), (0.071, 0.0295), (0.076, 0.0275), (0.079, 0.021), (0.081, 0.0125), (0.081, 0)]
    parts = [mitred("frame", P, HW, HH, M, seed=1)]; world_uv(parts[0]); bm = bmesh.new()
    for side, (half, other) in enumerate(((HW, HH), (HH, HW), (HW, HH), (HH, HW))):
        Q = Matrix.Rotation(-side * math.pi / 2, 4, "Y")
        for at, pitch, size, y, lean in ((0.071, 0.0125, (0.0072, 0.0036, 0.0036), -0.0285, 40), (0.0365, 0.030, (0.0135, 0.0030, 0.0062), -0.0165, 32), (0.0475, 0.030, (0.0090, 0.0030, 0.0042), -0.0170, -38), (0.0265, 0.030, (0.0085, 0.0028, 0.0040), -0.0180, -30)):
            run = 2 * (half - at); n = round(run / pitch)
            for i in range(n):
                q = bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1); T = Q @ Matrix.Translation((-(half - at) + (i + 0.5) * run / n, y, -(other - at))) @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Diagonal((*size, 1))
                for v in q["verts"]: v.co = T @ v.co
    o = finish("scrolls", bm, M, "shell", 80, hard=False); world_uv(o); fuse("frame", parts + [o]); i0, i1, y0, y1 = 0.0805, 0.0995, 0.0100, 0.0122
    L = [[(sx * (HW - i), -y, sz * (HH - i)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, y in ((i0, y0), (i1, y1))]; me = bpy.data.meshes.new("bevel"); me.from_pydata(L[0] + L[1], [], [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]); world_uv(add("glass-bevel", me, "metal-chrome-polished", role="dynamic"))
    pane("mirror", [(sx * (HW - i1), -y1, sz * (HH - i1)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "mirror-silver", "mirror"); box("back", (-HW + 0.05, -0.008, -HH + 0.05), (HW - 0.05, 0, HH - 0.05), "plastic-black-matte", 0)
