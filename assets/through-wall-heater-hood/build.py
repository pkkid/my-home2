"""Back of a wall heater: a folded metal hood with a flange against the siding, slanted sides, slots along the top and both sides, and a smooth plate on four screws in front of a dark gap. The back is at y=0, the origin in the middle."""
from bl.common import *
from porchkit import *

PUTTY = "enamel-putty-outdoor"


def build():
    W, H = 0.310, 0.225; hw, hh, D = 0.258, 0.178, 0.234; ring = lambda w, h, y, r=0.004: [(x, -y, z) for x, z in outline(w, h, r, 3)]
    b0, b1 = (0.298, 0.213, 0.004), (hw, hh, D); p = [loft_("hood", [ring(W, H, 0.0), ring(W, H, 0.0014), ring(W - 0.0006, H - 0.0006, 0.0020), ring(b0[0] + 0.001, b0[1] + 0.001, 0.0022), ring(b0[0], b0[1], 0.0050), ring(hw + 0.0010, hh + 0.0010, D - 0.0030), ring(hw - 0.0020, hh - 0.0020, D), ring(hw - 0.038, hh - 0.034, D), ring(hw - 0.040, hh - 0.036, D - 0.002), ring(hw - 0.040, hh - 0.036, D - 0.022)], PUTTY, angle=22)]
    p.append(prism("well", [(D - 0.0225, hw - 0.039, hh - 0.035, 0.003), (D - 0.0215, hw - 0.039, hh - 0.035, 0.003)], "plastic-black-matte", wall=True))
    # plate in front of the opening: rounded corners, a rolled edge, standing on four posts
    w2, h2 = hw - 0.046, hh - 0.036; Q = D + 0.0440; GRAY = "enamel-gray-outdoor"; p.append(prism("neck", [(D - 0.020, w2 - 0.030, h2 - 0.028, 0.006), (Q + 0.004, w2 - 0.030, h2 - 0.028, 0.006)], "plastic-black-matte", wall=True)); p.append(prism("plate", [(Q + 0.0060, w2 - 0.004, h2 - 0.004, 0.012), (Q, w2, h2, 0.014), (Q + 0.0130, w2, h2, 0.014), (Q + 0.0158, w2 - 0.0022, h2 - 0.0022, 0.0125), (Q + 0.0165, w2 - 0.0060, h2 - 0.0060, 0.010)], GRAY, wall=True, corner=6))
    for x in (-1, 1):
        for y in (-1, 1): q = (x * (w2 - 0.020), y * (h2 - 0.018)); p += screw((q[0], -Q - 0.0164, q[1]), (0, -1, 0), 0.0062, "metal-aluminum-satin", cross=True, role="shell"); p.append(place(turned("post", [(0.0060, 0), (0.0060, 0.074)], PUTTY, 12), (q[0], -D + 0.022, q[1]), (0, -1, 0)))
    # slots: dark openings, each with the pressed-in lip above it
    def slots(a0, a1, along, count, long, wide):
        """a0: middle of the face at the wall, a1: at the front edge."""
        a0, a1, u = Vector(a0), Vector(a1), Vector(along); v = (a1 - a0).normalized(); n = u.cross(v); n = n if n.dot(Vector((a0.x, 0, a0.z))) > 0 else -n; mid = a0.lerp(a1, 0.52)
        for k in range(count):
            t = (k - (count - 1) / 2) * wide; M = Matrix.Translation(mid + u * t + n * 0.0002) @ Matrix((u, v, n)).transposed().to_4x4(); flip = u.cross(v).dot(n) < 0
            s = prism("slot", [(-0.0010, 0.0056, long / 2, 0.0055), (0.0003, 0.0056, long / 2, 0.0055)], "plastic-black-matte", corner=2); r = hoop("lip", [(-0.0014, -0.0006), (-0.0012, 0.0006), (0.0002, 0.0009), (0.0011, -0.0004)], 0.0056, long / 2, 0.0055, PUTTY, corner=3); l = box("louver", (0.0012, -long / 2 + 0.004, 0.0003), (0.0042, long / 2 - 0.004, 0.0008), PUTTY, 0)
            for o in (s, r, l):
                o.data.transform(M)
                if flip: o.data.flip_normals()
                p.append(o)
    slots((0, -b0[2] - 0.001, b0[1]), (0, -D + 0.003, hh + 0.001), (1, 0, 0), 21, 0.062, 0.0240)
    for s in (-1, 1): slots((s * b0[0], -b0[2] - 0.001, 0), (s * (hw + 0.001), -D + 0.003, 0), (0, 0, 1), 15, 0.062, 0.0225)
    for x, z in [(x, H - 0.006) for x in (-0.28, -0.10, 0.10, 0.28)] + [(x, -H + 0.006) for x in (-0.28, 0.28)]: p += screw((x, -0.0020, z), (0, -1, 0), 0.0040, "metal-aluminum-satin", cross=True, role="shell")
    fuse("hood", p)
