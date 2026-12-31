"""A small tin of fish food: a cardboard tube with a label all around, rolled metal rims, and a yellow shaker lid with holes. Held like assets/can-citrus-soda."""
from garagekit import *

R, H = 0.0312, 0.062


def build():
    S = "steel-galvanized"; p = [turned([(0, 0.0014), (R - 0.0022, 0.0014), (R - 0.0014, 0.0), (R + 0.0004, 0.0), (R + 0.0009, 0.0010), (R + 0.0007, 0.0024), (R, 0.0032), (R, 0.0050)], (0, 0, 0), (0, 0, 1), S, 40)]
    n = 48; V_, F = [], []
    for k in range(n + 1): a = 2 * math.pi * k / n - math.pi; V_ += [(R * math.sin(a), -R * math.cos(a), z) for z in (0.0045, H - 0.0045)]
    F = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)]; me = bpy.data.meshes.new("label"); me.from_pydata(V_, [], F); uv = me.uv_layers.new(name="UVMap")
    for f in me.polygons:
        for l, v in zip(f.loop_indices, f.vertices): uv.data[l].uv = ((v // 2) / n + 0.25, v % 2)      # the name faces the front and the back
    o = add("label", me, "label-fish-food", role="dynamic"); smooth(o, 60); p.append(o)
    p.append(turned([(R, H - 0.0050), (R, H - 0.0030), (R + 0.0008, H - 0.0024), (R + 0.0008, H - 0.0010), (R - 0.001, H)], (0, 0, 0), (0, 0, 1), S, 40))
    top = [(R + 0.0010, H - 0.0006), (R + 0.0016, H + 0.0002), (R + 0.0016, H + 0.0090), (R + 0.0006, H + 0.0102), (R - 0.0030, H + 0.0106), (R - 0.0042, H + 0.0098), (0, H + 0.0098)]; p.append(turned(top, (0, 0, 0), (0, 0, 1), "plastic-orange", 60))
    for ring, count in ((0.0, 1), (0.0075, 6), (0.0150, 11)):
        for k in range(count): a = 2 * math.pi * k / count; p.append(turned([(0.0016, 0), (0, 0.0001)], (ring * math.cos(a), ring * math.sin(a), H + 0.0099), (0, 0, 1), "backing-black", 8, role="dynamic"))
    fuse("tin", p, "dynamic")
