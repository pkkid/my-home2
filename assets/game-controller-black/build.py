"""Black wireless game controller, an own design."""
from kidkit import *


from plush import grow


def build():
    k = "plastic-black-matte"; g = "plastic-black-gloss"; grip = [((x * 1.0, y, z), (r, r * 1.05, r * 0.92)) for i in range(15) for t in [i / 14] for x, y, z, r in [(0.046 + 0.0200 * t ** 0.8, 0.012 - 0.052 * t, 0.0265 - 0.0115 * t * t, 0.0205 - 0.0065 * t ** 0.8)]]; b = grow("body", [((0, 0.012, 0.0265), (0.056, 0.032, 0.0160), (0, 0, 0), 4), ((-0.043, 0.014, 0.0265), (0.029, 0.031, 0.0165)), ((0.043, 0.014, 0.0265), (0.029, 0.031, 0.0165))] + grip + [((-p[0], p[1], p[2]), q) for p, q in grip], k, 6400, voxel=0.0013, soften=40); parts = [b]
    from mathutils.bvhtree import BVHTree
    T = BVHTree.FromObject(b, bpy.context.evaluated_depsgraph_get()); top = lambda x, y: T.ray_cast(Vector((x, y, 0.2)), Vector((0, 0, -1)))[:2]
    for x, y in ((-0.040, 0.018), (0.022, -0.008)):
        p, n = top(x, y); n = (n + Vector((0, 0, 2))).normalized(); parts.append(place(turned("well", [(0.0125, -0.003), (0.0128, 0.0010), (0.0115, 0.0016), (0.0100, 0.0002), (0.0, -0.0005)], g, 28), p, n)); parts.append(place(turned("stick", [(0.0045, 0), (0.0040, 0.0060), (0.0062, 0.0078), (0.0086, 0.0088), (0.0090, 0.0100), (0.0084, 0.0112), (0.0072, 0.0112), (0.0050, 0.0103), (0, 0.0100)], "rubber-black", 28), p, n))
    p, n = top(-0.022, -0.008); parts.append(place(turned("disk", [(0.0118, -0.002), (0.0118, 0.0006), (0.0105, 0.0014), (0, 0.0009)], g, 28), p, n))
    for a, c in ((0.0085, 0.0030), (0.0030, 0.0085)): o = box("cross", (-a, -c, 0.0), (a, c, 0.0034), k, 0.0012); parts.append(place(o, p, n))
    p, n = top(0.044, 0.021)
    for i, m in enumerate(("glass-bottle-green", "plastic-red-gloss", "plastic-yellow-gloss", "plastic-blue-satin")): a = -math.pi / 2 + (0, 1, 2, -1)[i] * math.pi / 2; q, w = top(0.044 + 0.0108 * math.cos(a), 0.021 + 0.0108 * math.sin(a)); parts.append(place(turned("key", [(0.0051, -0.002), (0.0051, 0.0018), (0.0046, 0.0026), (0, 0.0031)], g, 20), q, w)); parts.append(place(turned("dot", [(0.0022, 0.0029), (0.0021, 0.00325), (0, 0.0034)], m, 12), q, w))
    p, n = top(0, 0.026); parts.append(place(turned("home", [(0.0080, -0.002), (0.0080, 0.0007), (0.0072, 0.0012), (0, 0.0014)], "plastic-silver-gray", 24), p, n))
    for x in (-0.012, 0.012): p, n = top(x, 0.012); parts.append(place(prism("small", [(-0.002, 0.0032, 0.0020, 0.0018), (0.0006, 0.0032, 0.0020, 0.0018), (0.0010, 0.0026, 0.0015, 0.0013)], g, 0.0018, 3), p, n))
    for s in (-1, 1): parts.append(bar("bumper", bend([(s * 0.014, 0.0445, 0.0315), (s * 0.034, 0.0455, 0.0310), (s * 0.056, 0.0385, 0.0275), (s * 0.066, 0.0270, 0.0240)], 4), 0.0085, 0.0060, g, across=(0, 0.3, 1), r=0.0022, corner=2)); parts.append(bar("trigger", bend([(s * 0.036, 0.0420, 0.022), (s * 0.038, 0.0520, 0.0175), (s * 0.040, 0.0500, 0.0080)], 4), 0.020, 0.0060, g, across=(1, 0, 0), r=0.0024, corner=2))
    fuse("controller", parts); from plush import ground; ground(None)
