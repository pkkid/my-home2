"""Porch lantern. A dark hood with ridges over a square body with cut corners: four clear leaded panes, each with a beveled diamond, and four narrow amber ones. Hangs on a chain, open at the bottom, with a clear bulb. The ceiling is at height 0."""
from bl.common import *
from porchkit import *

IRON, LEAD = "iron-black-satin", "metal-lead-dark"


def cut_square(h, c, z): return [(x, y, z) for x, y in ((h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c), (-h + c, -h))]


def build():
    zt, zg, zb = -0.512, -0.714, -0.957; h, c = 0.1185, 0.0215; p = [turned("canopy", [(0.0648, 0.0), (0.0665, -0.002), (0.0665, -0.016), (0.0640, -0.021), (0.0560, -0.0245), (0.0140, -0.0275), (0.0120, -0.0310), (0, -0.0315)], IRON, 48)]
    # chain: open links, each turned a quarter against the next
    def link(z, long, wide, wire, spin):
        a = long / 2 - wide / 2; pts = [(wide / 2 * math.cos(t), 0, z + (a if math.sin(t) >= 0 else -a) + wide / 2 * math.sin(t)) for t in (2 * math.pi * k / 14 for k in range(14))]; o = rod("link", pts, wire, IRON, 7, role="shell", closed=True); o.data.transform(Matrix.Rotation(spin, 4, "Z")); return o
    p.append(link(-0.0385, 0.022, 0.016, 0.0018, 0)); n = 17; top, bot = -0.0480, -0.4920; step = (top - bot) / n
    for k in range(n): p.append(link(top - step * (k + 0.5) + 0.0010, step + 0.0070, 0.0165, 0.00165, math.pi / 2 * ((k + 1) % 2) + 0.12 * math.sin(k * 2.1)))
    p.append(link(-0.4965, 0.024, 0.017, 0.0020, 0)); p.append(turned("cap", [(0, zt + 0.0100), (0.0055, zt + 0.0100), (0.0068, zt + 0.0060), (0.0100, zt + 0.0030), (0.0460, zt - 0.0005), (0.0510, zt - 0.0025), (0.0520, zt - 0.0050), (0.0500, zt - 0.0075), (0.0400, zt - 0.0080)], IRON, 40))
    # hood: folded sheet with a thin inside and doubled seams along its corners
    t0, tc = 0.0440, 0.0095; HOOD = "metal-black-powder"; p.append(loft_("hood", [cut_square(h + 0.0030, c, zg), cut_square(h + 0.0030, c, zg + 0.0050), cut_square(t0, tc, zt - 0.0060)], HOOD, angle=20)); p.append(loft_("lining", [cut_square(h + 0.0010, c, zg), cut_square(h - 0.0010, c, zg + 0.0060), cut_square(t0 - 0.003, tc, zt - 0.0100)], IRON, flip=True, angle=20, cap=True)); p.append(loft_("edge", [cut_square(h + 0.0030, c, zg), cut_square(h + 0.0010, c, zg)], IRON, flip=True))
    for a, b in zip(cut_square(h + 0.0033, c, zg + 0.002), cut_square(t0 + 0.0003, tc, zt - 0.0070)): p.append(rod("seam", [a, b], [0.0021, 0.0017], IRON, 7, role="shell"))
    p.append(loft_("band", [cut_square(h + 0.0042, c, zg - 0.0065), cut_square(h + 0.0050, c, zg - 0.0050), cut_square(h + 0.0050, c, zg + 0.0030), cut_square(h + 0.0036, c, zg + 0.0045)], IRON, angle=20)); p.append(loft_("band in", [cut_square(h - 0.0030, c, zg - 0.0065), cut_square(h - 0.0030, c, zg + 0.0045)], IRON, flip=True, angle=20)); p.append(loft_("band low", [cut_square(h + 0.0042, c, zg - 0.0065), cut_square(h - 0.0030, c, zg - 0.0065)], IRON, flip=True))
    # glass and lead
    z0, z1 = zb + 0.0022, zg - 0.0060; w = h - c; zm = (z0 + z1) / 2 + 0.004; dw, dh = 0.029, 0.052; clear, amber, lead, gems = [], [], [], []; T = 0.0024
    for q in range(4):
        R = Matrix.Rotation(math.pi / 2 * q, 4, "Z"); P = lambda x, z, y=-h: R @ Vector((x, y, z)); n = R @ Vector((0, -1, 0)); side = R @ Vector((1, 0, 0)); up = Vector((0, 0, 1)); D = [(0, zm - dh), (dw, zm), (0, zm + dh), (-dw, zm)]
        for poly in ([(-w, z0), (0, z0), D[0], D[3], (-w, zm)], [(0, z0), (w, z0), (w, zm), D[1], D[0]], [(w, zm), (w, z1), (0, z1), D[2], D[1]], [(0, z1), (-w, z1), (-w, zm), D[3], D[2]]): clear.append(pane("pane", [P(*v) for v in poly]))
        for sgn in (-1, 1):                                              # the diamond is thicker in the middle, with a flat face and four slanted ones
            y = -h - sgn * 0.0004; bm = bmesh.new(); A = [bm.verts.new(P(x, z, y)) for x, z in D]; B = [bm.verts.new(P(x * 0.60, zm + (z - zm) * 0.60, y - sgn * 0.0030)) for x, z in D]
            for k in range(4): f = (A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]); bm.faces.new(f if sgn > 0 else f[::-1])
            bm.faces.new(B if sgn > 0 else B[::-1]); o = finish("gem", bm, "glass-clear", "glass", 10, fix=False); world_uv(o); gems.append(o)
        for a, b in ((D[0], D[1]), (D[1], D[2]), (D[2], D[3]), (D[3], D[0]), ((0, z0), D[0]), (D[2], (0, z1)), ((-w, zm), D[3]), (D[1], (w, zm))):
            u = P(*b) - P(*a); lead.append(bar("came", P(*a), P(*b), 0.0030, 0.0030, LEAD, u.cross(n), bevel=0.0009))
        for z in (z0, z1): lead.append(bar("rim", P(-w - 0.001, z), P(w + 0.001, z), 0.0055, 0.0042, LEAD, up, bevel=0.0010))
        C = [R @ Vector(v) for v in ((h - c, -h, 0), (h, -h + c, 0))]; amber.append(pane("amber", [C[0] + up * z0, C[1] + up * z0, C[1] + up * z1, C[0] + up * z1], "glass-stain-amber")); e = (C[1] - C[0]).normalized()
        for z in (z0, z1): lead.append(bar("rim", C[0] + up * z, C[1] + up * z, 0.0055, 0.0042, LEAD, up, bevel=0.0010))
        for v in C: lead.append(rod("corner", [v + up * (z0 - 0.0022), v + up * z1], 0.0027, LEAD, 8, role="shell"))
        x = math.pi / 2 * q; p.append(bar("spider", (R @ Vector((0.010, 0, zg + 0.030))), (R @ Vector((h * 0.90, 0, zg + 0.030))), 0.010, 0.0016, IRON, (R @ Vector((0, 1, 0)))))
    p.append(turned("socket", [(0, zg + 0.052), (0.0150, zg + 0.050), (0.0175, zg + 0.046), (0.0175, zg + 0.012), (0.0190, zg + 0.010), (0.0190, zg - 0.0040), (0.0150, zg - 0.0045), (0.0140, zg + 0.0050)], "plastic-black-satin", 28)); p.append(rod("stem", [(0, 0, zg + 0.05), (0, 0, zt - 0.006)], 0.0050, IRON, 10, role="shell"))
    prof = [(12.6, -4), (13.0, 3)] + [tuple(v) for v in bend([(13.4, 8), (17.5, 22), (24.5, 38), (29.2, 52), (30.0, 62), (26.8, 76), (18.0, 87), (8.0, 92)], 3)] + [(0, 93.5)]
    wires = [[(-13, 0, 52), (-9, 2, 58), (-4.5, 0, 53), (0, -2, 58.5), (4.5, 0, 53), (9, 2, 58), (13, 0, 52)]]; g, f, s = filament_bulb((0, 0, zg - 0.0040), (0, 0, -1), prof, wires, wire=0.0012)
    fuse("lantern", p + s); fuse("lead", lead); fuse("glass", clear + gems); fuse("amber", amber); g.name = "bulb-glass"; fuse("bulbs", f)["role"] = "light"
