"""Square wall mirror. The frame steps up from the wall to a rope molding, falls to a wide flat band, and ends in a small lip around beveled glass. Wall at y=0, origin in the middle of the back."""
from bl.common import *
from hallkit import *

HW, HH, WOOD = 0.415, 0.395, "wood-ebony"


def build():
    P = [(0.0, 0.0), (0.0, 0.0165), (0.0012, 0.0190), (0.0036, 0.0202), (0.0068, 0.0204), (0.0080, 0.0225), (0.0088, 0.0290), (0.0112, 0.0312), (0.0150, 0.0318), (0.0245, 0.0318), (0.0278, 0.0305), (0.0290, 0.0278), (0.0302, 0.0262), (0.0330, 0.0258), (0.0720, 0.0170), (0.0745, 0.0176), (0.0762, 0.0196), (0.0790, 0.0212), (0.0830, 0.0214), (0.0866, 0.0200), (0.0890, 0.0170), (0.0915, 0.0135), (0.0950, 0.0118), (0.0980, 0.0085), (0.0980, 0.0)]
    parts = [mitred("frame", P, HW, HH, WOOD, seed=2)]; pitch, at, y = 0.0132, 0.0195, -0.0328; bm = bmesh.new(); r = random.Random(1)
    for side, (half, other) in enumerate(((HW, HH), (HH, HW), (HW, HH), (HH, HW))):      # the rope: slanted beads, one behind the other
        run = 2 * (half - at); n = round(run / pitch); Q = Matrix.Rotation(-side * math.pi / 2, 4, "Y")
        for i in range(n):
            q = bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1); M = Q @ Matrix.Translation((-(half - at) + (i + 0.5) * run / n, y, -(other - at))) @ Matrix.Rotation(math.radians(38), 4, "Y") @ Matrix.Diagonal((0.0090, 0.0052, 0.0050, 1))
            for v in q["verts"]: v.co = M @ v.co
    parts.append(finish("rope", bm, WOOD, "shell", 80, hard=False)); world_uv(parts[-1]); f = fuse("frame", parts)
    b = [(0.0975, 0.0092), (0.1160, 0.0114)]; L = [[(sx * (HW - i), -y, sz * (HH - i)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, y in b]; me = bpy.data.meshes.new("bevel"); me.from_pydata(L[0] + L[1], [], [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]); bevel = add("glass-bevel", me, "metal-chrome-polished", role="dynamic"); world_uv(bevel)
    m = pane("mirror", [(-HW + 0.116, -0.0114, -HH + 0.116), (HW - 0.116, -0.0114, -HH + 0.116), (HW - 0.116, -0.0114, HH - 0.116), (-HW + 0.116, -0.0114, HH - 0.116)], "mirror-silver", "mirror")
    back = box("back", (-HW + 0.06, -0.0060, -HH + 0.06), (HW - 0.06, 0.0, HH - 0.06), "plastic-black-matte", 0)
    k = 0.0398 / 0.0380
    for o in (f, bevel, m, back): o.data.transform(Matrix.Diagonal((1, k, 1, 1)))
