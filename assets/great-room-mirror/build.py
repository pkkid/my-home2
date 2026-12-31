"""Large ornate wall mirror: worn silver outer molding, a broad black cove, a silver rope of beads inside, and a beveled glass. Wall at y=0."""
from shapes import *
S, K = "wood-frame-silver-worn", "paint-black-wood"; W, H = 1.24, 1.0


def build():
    hw, hh = W / 2, H / 2; a = [(0, 0), (0, .040), (.004, .047), (.012, .050), (.022, .049), (.030, .044), (.036, .043), (.044, .046), (.050, .044), (.054, .038), (.054, 0)]; b = [(.053, 0), (.053, .040), (.060, .038), (.080, .030), (.100, .026), (.118, .027), (.126, .031), (.130, .030), (.130, 0)]
    c = [(.129, 0), (.129, .026), (.160, .020), (.166, .016), (.166, 0)]; fuse("frame", [mitred("outer", a, hw, hh, S, angle=40, seed=3), mitred("cove", b, hw, hh, K, angle=40, seed=5), mitred("inner", c, hw, hh, S, angle=40, seed=9)])
    beads = []; i = .147; lx, lz = hw - i, hh - i
    def bead(x, z, up):
        o = lathe("bead", [(0, -.0095), (.006, -.0088), (.0105, -.005), (.0115, 0), (.0105, .005), (.006, .0088), (0, .0095)], S, segments=10, role="dynamic"); o.data.transform(Matrix.Translation((x, -.022, z)) @ (Matrix.Identity(4) if up else Matrix.Rotation(math.pi / 2, 4, "Y")) @ Matrix.Diagonal((1.35 if up else 1.0, 1.0, .92 if up else 1.0, 1)) @ (Matrix.Identity(4) if up else Matrix.Diagonal((1.35, 1, .92, 1)))); beads.append(o)
    n = round(2 * lx / .0205)
    for k in range(n + 1):
        for s in (-1, 1): bead(-lx + 2 * lx * k / n, s * lz, False)
    n = round(2 * lz / .0205)
    for k in range(1, n):
        for s in (-1, 1): bead(s * lx, -lz + 2 * lz * k / n, True)
    fuse("beads", beads); gx, gz, e = hw - .164, hh - .164, .024; box("backing", (-hw + .02, -.010, -hh + .02), (hw - .02, -.0008, hh - .02), K, 0)
    me = bpy.data.meshes.new("mirror"); me.from_pydata([(-gx + e, -.0165, -gz + e), (gx - e, -.0165, -gz + e), (gx - e, -.0165, gz - e), (-gx + e, -.0165, gz - e)], [], [(0, 1, 2, 3)]); o = add("mirror", me, "mirror-silver", role="mirror"); world_uv(o)
    o = hoop("bevel", [(0, -.0135), (e, -.0165), (e, -.0125), (0, -.0125)], gx, gz, .0004, "metal-mirror-bevel", corner=1, angle=10); o.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); outward(o)
