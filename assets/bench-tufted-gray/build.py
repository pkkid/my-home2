"""Bench: a thick charcoal linen seat with three rows of eight buttons on splayed, tapered dark legs."""
from bl.common import *
from hallkit import *

HW, HD, TOP, UNDER, WOOD, CLOTH = 0.565, 0.200, 0.440, 0.318, "wood-espresso", "fabric-linen-charcoal"
BX, BY = [-0.4725 + 0.135 * i for i in range(8)], [-0.094, 0.0, 0.094]


def lines(lo, hi, marks, r, step, near):
    """Grid lines that are close together at the round edges and around the buttons."""
    out = [lo, lo + r * 0.35, lo + r, hi - r, hi - r * 0.35, hi]
    for m in marks: out += [m + d for d in near]
    out = sorted(out); full = [out[0]]
    for v in out[1:]:
        gap = v - full[-1]
        if gap < 0.0028 and v != hi: continue
        n = max(1, round(gap / step)); base = full[-1]; full += [base + gap * i / n for i in range(1, n + 1)]
    return full


def tuft(p, n):
    """How the cloth lies: domed, pulled down hard at each button, with a soft fold from button to button across the seat."""
    up = max(0, n.z) ** 2; x, y = p.x, p.y; ex, ey = 1 - (abs(x) / HW) ** 6, 1 - (abs(y) / HD) ** 4; z = 0.011 * max(0, ex) * max(0, ey)
    dx = min(((x - b) for b in BX), key=abs); dy = min(((y - b) for b in BY), key=abs); d = math.hypot(dx, dy); w = 0.75 + 0.25 * noise.noise(Vector((x * 9, y * 9, 2)))
    z -= 0.0165 * math.exp(-(d / 0.0135) ** 1.4) + 0.0065 * math.exp(-(d / 0.034) ** 2)
    reach = max(0.0, 1 - max(0.0, abs(y) - 0.094) / 0.070); z -= 0.0050 * w * math.exp(-(dx / 0.0075) ** 2) * reach * (0.55 + 0.45 * math.cos(y / 0.094 * math.pi * 2)) + 0.0022 * math.exp(-(dx / 0.022) ** 2) * reach
    z -= 0.0012 * math.exp(-(dy / 0.012) ** 2) * (0.5 + 0.5 * noise.noise(Vector((x * 6, y * 3, 9)))); z += 0.0011 * noise.noise(Vector((x * 8, y * 12, 4)))
    side = 1 - up; puff = 0.0022 * math.sin(math.pi * max(0, min(1, (p.z - UNDER) / (TOP - UNDER)))) * side + 0.0009 * noise.noise(Vector((x * 7, y * 7, p.z * 16))) * side
    return Vector((0, 0, z * up)) + Vector((n.x, n.y, 0)) * (puff - 0.0022 * side)


def leg(sx, sy):
    """Rounded, tapered, and leaning out both ways."""
    a, b = Vector((sx * 0.508, sy * 0.150, UNDER)), Vector((sx * 0.547, sy * 0.178, 0)); S = []
    for k in range(7): t = k / 6; S.append((a.lerp(b, t), 0.0265 - 0.0115 * t, 0.0165 - 0.0030 * t))
    bm = bmesh.new(); L = [[bm.verts.new((c.x + x, c.y + y, c.z)) for x, y in outline(w, d, min(w, d) * 0.55, 3)] for c, w, d in S]; c, w, d = S[-1]; L[-1:] = [[bm.verts.new((c.x + x, c.y + y, 0.002)) for x, y in outline(w, d, d * 0.55, 3)], [bm.verts.new((c.x + x, c.y + y, 0.0)) for x, y in outline(w - 0.002, d - 0.002, d * 0.5, 3)]]; n = len(L[0])
    for p, q in zip(L, L[1:]):
        for k in range(n): bm.faces.new((p[k], q[k], q[(k + 1) % n], p[(k + 1) % n]))
    bm.faces.new(L[-1]); bm.faces.new(L[0]); return grain(finish("leg", bm, WOOD, "shell", 50, hard=False), "z", 3 + sx + 2 * sy)


def build():
    near = (-0.034, -0.022, -0.0135, -0.0075, -0.003, 0.003, 0.0075, 0.0135, 0.022, 0.034); xs = lines(-HW, HW, BX, 0.018, 0.03, (-0.026, -0.0135, -0.0065, -0.002, 0.002, 0.0065, 0.0135, 0.026)); ys = lines(-HD, HD, BY, 0.018, 0.03, (-0.026, -0.0135, -0.0065, -0.002, 0.002, 0.0065, 0.0135, 0.026))
    zs = [UNDER, UNDER + 0.004, UNDER + 0.012, 0.36, 0.395, TOP - 0.018, TOP - 0.006, TOP]; parts = [cushion_box("seat", xs, ys, zs, 0.018, CLOTH, tuft, low=0.010)]
    for x in BX:
        for y in BY:
            b = lathe("button", [(0.0098, -0.0020), (0.0100, 0.0010), (0.0088, 0.0034), (0.0055, 0.0050), (0, 0.0056)], CLOTH, segments=12); z = TOP + tuft(Vector((x, y, TOP)), Vector((0, 0, 1))).z; b.location = (x, y, z + 0.0034); parts.append(apply_transform(b))
    fuse("seat", parts); w = [leg(sx, sy) for sx in (-1, 1) for sy in (-1, 1)] + [board("rail", (-0.485, s * 0.150 - 0.010, 0.290), (0.485, s * 0.150 + 0.010, UNDER + 0.002), WOOD, "x", 0.0012, 8 + s) for s in (-1, 1)] + [board("rail", (s * 0.508 - 0.010, -0.135, 0.286), (s * 0.508 + 0.010, 0.135, UNDER + 0.002), WOOD, "y", 0.0012, 12 + s) for s in (-1, 1)]
    w.append(box("dust", (-0.545, -0.180, UNDER + 0.0005), (0.545, 0.180, UNDER + 0.0025), "plastic-black-matte", 0)); fuse("frame", w)
