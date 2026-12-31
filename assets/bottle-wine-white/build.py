"""A wine bottle with a made-up label and a foil cap. The bottom has a punt."""
from bl.common import *
from tablekit import *


def build():
    body = [(0, 0.022), (0.012, 0.018), (0.024, 0.006), (0.0305, 0.0004), (0.0345, 0.0008), (0.0368, 0.004)] + [(0.0374, 0.012), (0.0375, 0.150), (0.0368, 0.166), (0.0335, 0.184), (0.0275, 0.202), (0.0205, 0.219), (0.0160, 0.2320), (0.0146, 0.2400), (0.0142, 0.2440), (0.0142, 0.2900), (0, 0.2920)]
    turned("bottle", body, "glass-bottle-olive", segments=44, angle=50)
    r = 0.0146; foil = [(r, 0.2350), (r, 0.2700), (0.0150, 0.2790), (0.0156, 0.2802), (0.0157, 0.2830), (0.0152, 0.2842), (0.0150, 0.2965), (0.0145, 0.2990), (0.0128, 0.3000), (0, 0.3000)]
    turned("foil", foil, "foil-gold", segments=32, angle=40)
    n = 18; a = 0.080 / 0.0375; m = bpy.data.meshes.new("label"); R = 0.03755; z0, z1 = 0.045, 0.135; V = [(R * math.sin(a * (i / n - 0.5)), -R * math.cos(a * (i / n - 0.5)), z) for z in (z0, z1) for i in range(n + 1)]
    m.from_pydata(V, [], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]); uv = m.uv_layers.new(name="UVMap")
    for l in m.loops: k = l.vertex_index; uv.data[l.index].uv = ((k % (n + 1)) / n, k // (n + 1))
    smooth(add("label", m, "label-wine-white", role="dynamic"), 60)
    for o in bpy.data.objects: o["role"] = "dynamic"
