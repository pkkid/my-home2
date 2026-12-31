"""Small frame with a side in each color."""
from famkit import *


def build():
    o = frame((0.18, 0.13), 0.020, "bright", color="blue", depth=0.012, lean=4.0); me = o.data; S = material_spec(COVERS)["size_m"][0]; uv = me.uv_layers[0]; cu, cv = field("blue", S / 8)
    for p in me.polygons:                                      # left side red, top yellow, the rest blue
        if me.materials[p.material_index].name != COVERS: continue
        x, z = p.center.x / 0.09, (p.center.z / 0.13) * 2 - 1; c = ("yellow" if z > 0 else "blue") if abs(p.center.z - 0.065) / 0.065 > abs(p.center.x) / 0.09 + 0.02 else ("red" if x < 0 else "purple"); a, b = field(c, S / 8)
        for l in p.loop_indices: uv.data[l].uv = (uv.data[l].uv.x + (a - cu) / S, uv.data[l].uv.y + (b - cv) / S)
