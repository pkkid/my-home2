"""The closet of the office: two flat white panels that pass each other behind a plain header board."""
from openkit import *

W, TOP, T, PW = 1.12, 2.0, 0.030, 0.580                  # PW: width of a panel


def cup(x, z, y):
    """A round black finger pull, let into the panel."""
    return [spun([(0, -0.0075), (0.0185, -0.0075), (0.0205, -0.006), (0.0215, 0.0008), (0.0235, 0.0022), (0.0265, 0.0016), (0.0275, 0)], x, y, z, -1, "metal-black", 36)]


def slab(name, x0, x1, y, z0, z1, pull):
    """A flat panel with a real hole where the pull sits."""
    bm = bmesh.new(); hole = lambda i: [(pull + 0.0225 * math.cos(k * math.pi / 16), 0.94 + 0.0225 * math.sin(k * math.pi / 16)) for k in range(32)]; loops = [[bm.verts.new((x, yy, z)) for x, z in rect(x0, z0, x1, z1)(i)] for i, yy in ((0, T - 0.0015), (0, 0.0015), (0.0004, 0.0004), (0.0015, 0))]
    for a, b in zip(loops, loops[1:]):
        for k in range(4): j = (k + 1) % 4; bm.faces.new((a[k], a[j], b[j], b[k]))
    h = [bm.verts.new((x, 0, z)) for x, z in hole(0)]; flat = loops[-1] + h
    for t in tessellate_polygon([[v.co for v in loops[-1]], [v.co for v in h]]):
        f = bm.faces.new([flat[i] for i in t]); f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    bm.faces.new([bm.verts.new((x, T, z)) for x, z in rect(x0, z0, x1, z1)(0.0015)][::-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, DOOR, role="dynamic"); harden(o, 40)
    join(f"{name}-pull", cup(pull, 0.94, 0)).parent = o; o.location = (0, y, 0); return o


def build():
    a = W / 2 - 0.003; z1 = TOP - 0.020; slab("panel-left", -a, -a + PW, -0.050, 0.014, z1, -a + 0.055); slab("panel-right", a - PW, a, -0.014, 0.014, z1, a - 0.055)
    box("header", (-W / 2 - 0.022, -THIN - 0.018, TOP - 0.052), (W / 2 + 0.022, -THIN, TOP + 0.028), TRIM, bevel=0.003)
    box("track", (-W / 2 + 0.001, -0.052, TOP - 0.016), (W / 2 - 0.001, 0.020, TOP - 0.002), "metal-aluminum-satin", bevel=0.001)
    join("guide", [box("g", (-0.022, -0.0525, 0), (0.022, 0.0185, 0.004), "plastic-white", bevel=0.001, role="dynamic"), box("g", (-0.020, -0.0185, 0.003), (0.020, -0.0155, 0.026), "plastic-white", bevel=0.001, role="dynamic"), box("g", (-0.020, 0.0168, 0.003), (0.020, 0.0195, 0.026), "plastic-white", bevel=0.001, role="dynamic")]); finish()
