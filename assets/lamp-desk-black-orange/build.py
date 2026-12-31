"""Black desk lamp with a jointed arm, springs, a cone shade, and a knitted orange cap on top of it. It leans toward its front (-Y)."""
from kidkit import *


def build():
    k, s = "metal-black-powder", "plastic-black-satin"; parts = [turned("foot", [(0, 0), (0.074, 0), (0.0765, 0.002), (0.0765, 0.012), (0.0745, 0.0155), (0.066, 0.018), (0.024, 0.0205), (0.020, 0.024), (0.0185, 0.036), (0.0, 0.037)], "enamel-black", 44, angle=32)]
    A, B, C = Vector((0, 0.004, 0.048)), Vector((0, 0.042, 0.285)), Vector((0, -0.030, 0.470)); parts.append(rod("pin", [(0, 0.0, 0.030), A], 0.0070, k, 12))
    for p, w in ((A, 0.016), (B, 0.017), (C, 0.015)): parts.append(rod("axle", [p + Vector((-w, 0, 0)), p + Vector((w, 0, 0))], 0.0042, "metal-nickel", 10)); parts += [turned("knob", [(0, 0), (0.0095, 0), (0.0105, 0.002), (0.0095, 0.0085), (0, 0.009)], s, 16)]; place(parts[-1], p + Vector((w, 0, 0)), (1, 0, 0)); parts.append(box("joint", tuple(p - Vector((0.0095, 0.016, 0.014))), tuple(p + Vector((0.0095, 0.016, 0.014))), k, 0.004))
    for a, b in ((A, B), (B, C)):
        d = (b - a).normalized(); n = d.cross(Vector((1, 0, 0)))
        for x in (-0.0118, 0.0118): parts.append(bar("arm", [a + Vector((x, 0, 0)) + n * 0.008, b + Vector((x, 0, 0)) + n * 0.008], 0.0085, 0.0032, k, across=tuple(n), r=0.0008, corner=1, ease=0.0004)); parts.append(bar("arm", [a + Vector((x, 0, 0)) - n * 0.010, b + Vector((x, 0, 0)) - n * 0.010], 0.0065, 0.0028, k, across=tuple(n), r=0.0008, corner=1, ease=0.0004))
        for x in (-0.0175, 0.0175):                          # springs beside the arm
            p, q = a + d * 0.018, a + d * 0.092; turns = 13; S = []
            for i in range(turns * 7 + 1): t = i / (turns * 7); w = 2 * math.pi * turns * t; S.append(p.lerp(q, t) + Vector((x + 0.0042 * math.cos(w), 0, 0)) + n * 0.0042 * math.sin(w))
            parts.append(rod("spring", S, 0.0007, "metal-nickel", 4)); parts.append(rod("wire", [q, q + d * 0.055], 0.0008, "metal-nickel", 4)); parts[-1].data.transform(Matrix.Translation((x, 0, 0)))
    d = Vector((0, -0.56, -0.83)).normalized(); top = C + Vector((0, -0.020, 0.020)); parts.append(bar("holder", [C, top + d * 0.010], 0.013, 0.008, k, r=0.002)); prof = [(0, -0.018), (0.0270, -0.018), (0.0300, -0.014), (0.0310, 0.024), (0.0330, 0.030), (0.0470, 0.046), (0.0600, 0.072), (0.0690, 0.104), (0.0725, 0.128), (0.0735, 0.1300), (0.0722, 0.1312), (0.0705, 0.1290), (0.0665, 0.105), (0.0575, 0.074), (0.0440, 0.0480), (0.0, 0.0400)]
    c = turned("shade", prof, "enamel-black", 44, angle=40); place(c, top, d); parts.append(c)
    for i in range(10): q = box("vent", (-0.0022, 0.0300, 0.000), (0.0022, 0.0314, 0.014), "rubber-black", 0.0004); q.data.transform(Matrix.Rotation(i * math.pi / 5, 4, "Z")); place(q, top, d); parts.append(q)
    w = lathe("lining", [(0.0702, 0.1280), (0.0662, 0.1050), (0.0572, 0.0742), (0.0437, 0.0484), (0.0, 0.0404)], "enamel-white-warm", segments=36, role="dynamic"); w.data.flip_normals(); place(w, top, d); parts.append(w); sk = turned("socket", [(0, 0.040), (0.017, 0.040), (0.018, 0.043), (0.018, 0.060), (0.0145, 0.0615), (0, 0.0615)], "plastic-white", 20); place(sk, top, d); parts.append(sk)
    b, cap = bulb("bulb", top + d * 0.066, d, size=0.70, segments=18); parts.append(cap); r = random.Random(2); hat = []                     # the cap: soft wool, pulled over the end of the shade
    for i in range(15):
        t = i / 14; a = t * math.pi / 2; hat.append((0.0430 * math.cos(a) ** 0.62 + (0.0016 if i < 2 else 0), 0.012 - 0.054 * math.sin(a) ** 1.05))
    prof = [(0.0345, 0.013), (0.0440, 0.0165), (0.0485, 0.0120), (0.0480, 0.0030), (0.0440, -0.0010)] + [(q, z - 0.012) for q, z in hat[1:]]; h = turned("cap", prof, "fabric-knit-orange", 36, around=True, angle=80)
    for v in h.data.vertices: v.co += v.co.normalized() * 0.0022 * noise.noise(v.co * 55)
    place(h, top, d); parts.append(h); parts.append(rod("cord", bend([(0.012, 0.066, 0.010), (0.016, 0.090, 0.004), (0.030, 0.120, 0.0032)], 4), 0.0030, "rubber-black", 8)); fuse("lamp", parts)
    for o in bpy.data.objects:                              # the middle of the whole lamp is the origin; the foot stands 0.031 behind it
        if o.type == "MESH": o.data.transform(Matrix.Translation((0, 0.0315, 0)) @ o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
