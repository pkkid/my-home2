"""Round white wall clock. The lower part of its face is a slice of pale wood. Thin black hands."""
from bl.common import *
from tablekit import *
R = 0.150


def face(name, pts, y, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([(x, y, z) for x, z in pts], [], [tuple(range(len(pts)))]); o = add(name, me, mat)
    if me.polygons[0].normal.y > 0: me.flip_normals()
    world_uv(o); return o


def hand(name, low, high, w, y):
    o = box("h", (-w / 2, y - 0.0008, low), (w / 2, y, high), "metal-black-powder"); hub = place(lathe("hub", [(0.005, 0), (0.005, 0.0012), (0, 0.0014)], "metal-black-powder", segments=20), (0, y, 0), (0, -1, 0)); o = fuse(name, [o, hub]); o["role"] = "dynamic"


def build():
    rim = place(lathe("rim", [(0, 0.0005), (R - 0.004, 0.0005), (R - 0.001, 0.003), (R, 0.010), (R, 0.030), (R - 0.002, 0.034), (R - 0.006, 0.035), (R - 0.010, 0.034), (R - 0.011, 0.030), (R - 0.011, 0.020)], "plastic-white", segments=80), (0, 0, 0), (0, -1, 0)); r = R - 0.0108; cut_ = -0.045; a = math.asin(cut_ / r)
    up = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(a, math.pi - a, 60)]; low = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(math.pi - a, 2 * math.pi + a, 40)]
    P = [rim, face("dial", up, -0.0202, "plastic-white"), face("wood", low, -0.0204, "wood-maple")]
    for k in range(12):
        t = math.tau * k / 12; x, z = 0.118 * math.sin(t), 0.118 * math.cos(t); long_ = 0.016 if k % 3 == 0 else 0.009; o = box("mark", (-0.0011, -0.0212, -long_ / 2), (0.0011, -0.0203, long_ / 2), "metal-black-powder"); o.data.transform(Matrix.Translation((x, 0, z)) @ Matrix.Rotation(t, 4, "Y")); P.append(o)
    fuse("clock", P); hand("hand-hour", -0.012, 0.066, 0.0050, -0.0225); hand("hand-minute", -0.014, 0.100, 0.0036, -0.0248); hand("hand-second", -0.026, 0.108, 0.0012, -0.0270)
    g = place(lathe("glass", [(0, 0.0312), (R - 0.0105, 0.0308)], "glass-clear", segments=48, role="glass"), (0, 0, 0), (0, -1, 0)); g.visible_shadow = False
