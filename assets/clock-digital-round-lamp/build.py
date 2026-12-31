"""Round bedside clock: a light gray drum with a glowing white disk on top. The time shows on its curved front, its own object 'display', uv 0 to 1."""
from kidkit import *


def build():
    k = "plastic-clock-gray"; R = 0.050; parts = [turned("drum", [(0, 0), (0.0465, 0), (0.0480, 0.0010), (0.0484, 0.0110), (0.0478, 0.0122), (0.0490, 0.0130), (R, 0.0145), (R, 0.0165), (R, 0.0600), (R, 0.0625), (0.0494, 0.0650), (0.0480, 0.0664), (0.0452, 0.0668), (0.0452, 0.0650), (0, 0.0650)], k, 64, role="shell")]
    parts.append(turned("shade", [(0.0450, 0.0655), (0.0452, 0.0690), (0.0440, 0.0735), (0.0405, 0.0768), (0.0330, 0.0788), (0.0180, 0.0798), (0, 0.0800), (0, 0.0784), (0.0180, 0.0782), (0.0325, 0.0772), (0.0392, 0.0754), (0.0424, 0.0725), (0.0434, 0.0690), (0.0432, 0.0655)], "glass-frosted-white", 48, role="shell")); parts.append(turned("foot", [(0.0480, 0.0008), (0.0486, 0.0012), (0.0488, 0.0098), (0.0482, 0.0104)], "plastic-white", 56, role="shell"))
    parts.append(rod("cable", bend([(0.0, 0.045, 0.006), (0.004, 0.058, 0.0040), (0.018, 0.070, 0.0020)], 5), 0.0016, "plastic-white", 7)); fuse("clock", parts); n = 12; a = np.linspace(-1, 1, n + 1) * 12 * math.pi / 64; z0, z1 = 0.0275, 0.0505; q = R + 0.00012; me = bpy.data.meshes.new("display"); me.from_pydata([(q * math.sin(t), -q * math.cos(t), z) for z in (z0, z1) for t in a], [], [(i, i + 1, n + i + 2, n + i + 1) for i in range(n)]); o = add("display", me, "display-clock-gray", role="dynamic"); smooth(o, 180); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: i = l.vertex_index; uv.data[l.index].uv = ((i % (n + 1)) / n, i // (n + 1))
