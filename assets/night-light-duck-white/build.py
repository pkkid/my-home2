"""Small round white duck, a soft night light, off. An own design."""
from kidkit import *


from plush import *


def build():
    w = "silicone-white"; b = grow("duck", [((0, 0, 0.056), (0.058, 0.054, 0.049)), ((0, 0.002, 0.038), (0.059, 0.057, 0.040)), ((0, 0.052, 0.050), (0.012, 0.018, 0.010), (-28, 0, 0)), ((-0.056, 0.004, 0.044), (0.010, 0.020, 0.013), (0, 24, 0)), ((0.056, 0.004, 0.044), (0.010, 0.020, 0.013), (0, -24, 0))], w, 5600, voxel=0.0022, soften=14, flat=0.006, role="shell"); o = "plastic-beak-orange"; h, n = on(b, (0, 0, 0.0600), (0, -1, 0.05))
    ball("beak", h + Vector((0, -0.002, 0.0010)), (0.0125, 0.0095, 0.0040), o, (6, 0, 0)); ball("beak-low", h + Vector((0, -0.0005, -0.0026)), (0.0100, 0.0070, 0.0028), o, (2, 0, 0))
    for s in (-1, 1): h, n = on(b, (s * 0.0275, -0.045, 0.0690), (s * 0.35, -1, 0.15)); bead(h - n * 0.0008, n, 0.0052); h, n = on(b, (s * 0.021, 0, 0.0120), (s * 0.2, -1, 0)); ball("foot", (h.x, h.y - 0.004, 0.0055), (0.0125, 0.0175, 0.0055), o, (0, 0, s * 16))
    ground(None); parts = [q for q in bpy.data.objects if q.type == "MESH" and q.name != b.name]; fuse("details", parts)
