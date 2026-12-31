"""A folding work stand, folded flat and hung upside down by its foot bar on two forks of the tool rail: black pressed steel, bamboo jaws with holes, four orange swivel pads.
z = 0 is the underside of the top bar, the wall is y = 0."""
from garagekit import *

D = dict(role="dynamic")

B, W, RED, RUB = "enamel-black-pebble", "bamboo-butcher-block", "plastic-orange-red", "rubber-black"


def channel(a, b, wide, deep, face, t=0.0016):
    """Pressed steel channel from a to b, open to the wall. face: which way its web looks."""
    a, b = V(a), V(b); d = b - a; L = d.length; w, h = wide / 2, deep; sec = [(-w, h), (-w, 0.004), (-w + 0.004, 0), (-w * 0.45, 0), (-w * 0.30, 0.0035), (w * 0.30, 0.0035), (w * 0.45, 0), (w - 0.004, 0), (w, 0.004), (w, h), (w - t, h), (w - t, 0.0045), (w - 0.0045, t), (w * 0.45 + 0.0006, t), (w * 0.30 + 0.0006, 0.0035 + t), (-w * 0.30 - 0.0006, 0.0035 + t), (-w * 0.45 - 0.0006, t), (-w + 0.0045, t), (-w + t, 0.0045), (-w + t, h)]
    o = plate(sec, L, B, 0.0004, "xy", 0, segments=1, angle=40, **D); z = d.normalized(); y = -(V(face) - z * V(face).dot(z)).normalized(); x = y.cross(z); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = a; o.data.transform(m); o.data.update(); return o


def jaw(z0, z1, y, shift):
    X = 0.305; zz = (z0 + z1) / 2; h = z1 - z0; X0 = (-0.262, -0.176, -0.088, 0.0, 0.088, 0.176, 0.262); o = box("jaw", (-X, y, z0), (X, y + 0.022, z1), W, bevel=0.0025, **D)
    bore(o, [turned([(0, -0.02), (0.0100, -0.02), (0.0100, 0.05), (0, 0.05)], (x, y, zz + (0.026 if k % 2 else -0.026)), (0, 1, 0), W, 20) for k, x in enumerate(X0)]); harden(o, 35); return grain(o, "x", shift)


def build():
    p = []; F = (0, -1, 0); y = -0.072
    p.append(channel((-0.268, y, 0.019), (0.268, y, 0.019), 0.038, 0.030, F)); p += [box("cap", (s * 0.268 - 0.010, y - 0.0030, -0.0020 + 0.002), (s * 0.268 + 0.010, y + 0.0320, 0.0400), RUB, bevel=0.004, **D) for s in (-1, 1)]
    for s in (-1, 1):
        p.append(channel((s * 0.248, y + 0.001, 0.006), (s * 0.248, y + 0.001, -0.560), 0.032, 0.026, F)); p.append(channel((s * 0.226, y - 0.004, -0.004), (s * 0.088, y - 0.004, -0.196), 0.036, 0.020, F)); p.append(channel((s * 0.206, -0.036, -0.030), (s * 0.206, -0.036, -0.700), 0.030, 0.022, F))
        for q in ((s * 0.226, y - 0.0050, -0.010), (s * 0.100, y - 0.0050, -0.180), (s * 0.248, y + 0.0005, -0.300)): p += hexbolt(q, F, 0.0062, 0.0050)
        # rail that carries the jaws, its screw, and the crank at the end
        p.append(channel((s * 0.190, -0.090, -0.166), (s * 0.190, -0.090, -0.566), 0.044, 0.026, F)); p.append(rod((s * 0.190, -0.080, -0.560), (s * 0.190, -0.080, -0.640), 0.0060, "steel-galvanized", 12, **D)); p.append(turned([(0, 0), (0.0110, 0), (0.0120, 0.002), (0.0120, 0.020), (0.0100, 0.022), (0, 0.022)], (s * 0.190, -0.080, -0.612), (0, 0, -1), "plastic-black-satin", 20, **D))
        a = V((s * 0.190, -0.080, -0.628)); b = a + V((s * 0.044, 0, 0)); p.append(plate(rrect(min(a.x, b.x) - 0.010, a.y - 0.0095, max(a.x, b.x) + 0.010, a.y + 0.0095, 0.0090, 5), 0.010, "plastic-black-satin", 0.0030, "xy", a.z - 0.008, **D)); p.append(turned([(0.0055, 0), (0.0055, 0.006), (0.0100, 0.010), (0.0125, 0.022), (0.0120, 0.042), (0.0080, 0.050), (0, 0.051)], b - V((0, 0, 0.006)), (0, 0, -1), "plastic-black-satin", 20, **D))
        p += [box("foot", (s * 0.206 - 0.019, -0.042, -0.722), (s * 0.206 + 0.019, -0.008, -0.690), RUB, bevel=0.005, **D)]
    p.append(channel((-0.200, -0.030, -0.540), (0.200, -0.030, -0.540), 0.030, 0.014, F)); p.append(channel((-0.200, -0.030, -0.120), (0.200, -0.030, -0.120), 0.030, 0.014, F))
    p.append(jaw(-0.336, -0.176, -0.114, (0.13, 0.21))); p.append(jaw(-0.512, -0.352, -0.114, (0.57, 0.66)))
    # swivel pads: two over the edge of the upper jaw, one at each end
    for x, z, t in ((-0.076, -0.180, 8), (0.074, -0.182, -6), (-0.289, -0.232, 86), (0.287, -0.258, -84)):
        o = [plate(soften([(-0.0165, -0.012), (0.0165, -0.012), (0.0165, 0.0105), (0.006, 0.0105), (0, 0.0055), (-0.006, 0.0105), (-0.0165, 0.0105)], 0.003, 3), 0.0190, RED, 0.0024, "xz", -0.1335, **D), turned([(0.0092, 0), (0.0092, 0.022)], (0, -0.1140, 0), (0, 1, 0), RED, 14, **D)]
        for q in o: bake(q); q.data.transform(Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(t), 4, "Y")); q.data.update()
        p += o
    fuse("stand", p, "dynamic")
