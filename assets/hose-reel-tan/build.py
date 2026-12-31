"""Tan hose reel cart: two molded side frames with an arch between the wheel and the front foot, uprights that lean back to a grip, a reel with six oval holes in each disc, and a dark green hose wound on neatly. The wheels are at the back (+Y)."""
from bl.common import *
from porchkit import *

TAN, HOSE = "plastic-tan-cart", "hose-green-dark"; HUB = 0.420


def minus(o, cutters, bevel=0.0):
    """Takes shapes out of a part."""
    for c in cutters: m = o.modifiers.new("cut", "BOOLEAN"); m.object = c; m.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    for c in cutters: bpy.data.objects.remove(c)
    if bevel:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.edges.ensure_lookup_table(); e = [k for k in bm.edges if len(k.link_faces) == 2 and k.calc_face_angle(0) > 0.9]; bmesh.ops.bevel(bm, geom=e, offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True); bm.to_mesh(me); bm.free()
    harden(o, 30); world_uv(o); return o


def oval(cy, cz, a, b, turn, n=16):
    return [(cy + a * math.cos(t) * math.cos(turn) - b * math.sin(t) * math.sin(turn), cz + a * math.cos(t) * math.sin(turn) + b * math.sin(t) * math.cos(turn)) for t in (2 * math.pi * k / n for k in range(n))]


def build():
    p, h = [], []
    low = [(-0.205, 0.0), (-0.150, 0.0), (-0.138, 0.055), (-0.108, 0.135), (-0.055, 0.195), (0.015, 0.216), (0.078, 0.200), (0.116, 0.158), (0.128, 0.105), (0.136, 0.060), (0.150, 0.046), (0.186, 0.050), (0.202, 0.085), (0.194, 0.140), (0.158, 0.225), (0.105, 0.315), (0.074, 0.385), (0.066, 0.440), (0.040, 0.482), (0.0, 0.497), (-0.040, 0.482), (-0.070, 0.435), (-0.110, 0.345), (-0.160, 0.215), (-0.196, 0.085)]
    slot = [(-0.079, 0.322), (-0.062, 0.312), (-0.056, 0.292), (-0.066, 0.262), (-0.105, 0.180), (-0.140, 0.118), (-0.150, 0.112), (-0.153, 0.124), (-0.132, 0.205), (-0.100, 0.292), (-0.090, 0.315)]
    up = [(-0.052, 0.452), (-0.030, 0.412), (0.012, 0.396), (0.050, 0.420), (0.088, 0.500), (0.138, 0.660), (0.176, 0.820), (0.190, 0.900), (0.184, 0.932), (0.160, 0.942), (0.136, 0.930), (0.122, 0.890), (0.088, 0.740), (0.040, 0.600), (-0.020, 0.505)]
    for s in (-1, 1):
        x = s * 0.180; a, b = sorted((x, x + s * 0.022)); p.append(minus(extrude("side", low, b - a, TAN, axis="x", at=a), [extrude("hole", slot, 0.06, TAN, axis="x", at=min(a, b) - 0.02)], 0.0035))
        a, b = sorted((x + s * 0.0200, x + s * 0.0400)); p.append(extrude("upright", up, b - a, TAN, axis="x", at=a, bevel=0.0055, segments=3))
        p.append(place(turned("hub ring", [(0.0640, -0.001), (0.0620, 0.006), (0.0560, 0.010), (0.0420, 0.012), (0.0400, 0.008), (0.0400, -0.002)], TAN, 40), (x + s * 0.0390, 0, HUB), (s, 0, 0))); p.append(place(turned("hub cap", [(0.0395, 0.002), (0.0390, 0.0080), (0.0330, 0.0130), (0.0140, 0.0155), (0, 0.0155)], "plastic-black-satin", 32), (x + s * 0.0390, 0, HUB), (s, 0, 0)))
        # wheel: black with a treaded rim, five sunk fields, and a light cap
        w = (x + s * 0.0450, 0.170, 0.078); W = [turned("tire", [(0.030, 0.004), (0.058, 0.004), (0.062, 0.0010), (0.0720, 0.0), (0.0765, 0.0030), (0.0780, 0.0080), (0.0780, 0.0220), (0.0765, 0.0270), (0.0720, 0.0300), (0.0620, 0.0290), (0.0590, 0.0240), (0.0300, 0.0240)], "plastic-black-satin", 48), turned("inner", [(0.0300, 0.0240), (0.0280, 0.0290), (0.0190, 0.0310)], "plastic-black-satin", 32), turned("cap", [(0.0185, 0.0300), (0.0180, 0.0335), (0.0150, 0.0350), (0, 0.0352)], TAN, 28), turned("back", [(0.0300, 0.004), (0.0, 0.004)], "plastic-black-satin", 24)]
        for k in range(5): W.append(place(box("spoke", (0.028, -0.0055, 0.0220), (0.0610, 0.0055, 0.0285), "plastic-black-satin", 0.0014), spin=2 * math.pi * k / 5))
        p += [place(o, w, (s, 0, 0)) for o in W]
        # reel disc with six oval holes and a rolled rim
        x0 = s * 0.150; holes = [extrude("hole", oval(0.118 * math.cos(t), HUB + 0.118 * math.sin(t), 0.041, 0.024, t + 0.62), 0.05, TAN, axis="x", at=x0 - 0.025) for t in (2 * math.pi * k / 6 + 0.3 for k in range(6))]; a, b = sorted((x0, x0 + s * 0.0045))
        disc = extrude("disc", [(0.1905 * math.cos(t), HUB + 0.1905 * math.sin(t)) for t in (2 * math.pi * k / 60 for k in range(60))], b - a, TAN, axis="x", at=a); p.append(minus(disc, holes, 0.0010))
        p.append(place(turned("rim", [(0.1890, -0.004), (0.1960, -0.0050), (0.2010, -0.0030), (0.2025, 0.0015), (0.2010, 0.0065), (0.1960, 0.0085), (0.1890, 0.0070)], TAN, 64), (x0, 0, HUB), (s, 0, 0))); p.append(place(turned("boss", [(0.0620, 0.0040), (0.0600, 0.0120), (0.0450, 0.0160), (0.0450, 0.032)], TAN, 36), (x0, 0, HUB), (s, 0, 0)))
    # grip, back panel with an X brace, front tray, axle
    p.append(rod("grip", corner_path([(-0.205, 0.158, 0.918), (-0.150, 0.150, 0.926), (0.150, 0.150, 0.926), (0.205, 0.158, 0.918)], 0.05, 4), 0.0165, TAN, 18, role="shell")); tilt = Matrix.Translation((0, 0.128, 0.740)) @ Matrix.Rotation(-0.24, 4, "X"); q = [box("panel", (-0.196, -0.006, -0.045), (0.196, 0.006, 0.045), TAN, 0.003)]
    for z in (-0.040, 0.040): q.append(box("edge", (-0.196, -0.014, z - 0.004), (0.196, 0.010, z + 0.004), TAN, 0.002))
    p += turn_all(q, tilt); p.append(slab("tray", [(-0.198, 0.006), (-0.152, 0.004), (-0.128, 0.052), (-0.120, 0.090), (-0.126, 0.092), (-0.137, 0.058), (-0.158, 0.014), (-0.196, 0.014)], -0.180, 0.180, TAN, (1, 0, 0), 4, bevel=0.0015)); p.append(rod("axle", [(-0.232, 0.170, 0.078), (0.232, 0.170, 0.078)], 0.0065, "steel-galvanized", 12, role="shell")); p.append(slab("rear bar", [(0.120, 0.190), (0.150, 0.200), (0.138, 0.232), (0.108, 0.222)], -0.180, 0.180, TAN, (1, 0, 0), 5, bevel=0.003))
    # crank on the right
    x = 0.180 + 0.039 + 0.0150
    # hose: side by side on the drum, its ends seen through the holes, a few loose turns on top
    r = 0.0088; L = 0.1455; m = 16; prof = []
    for k in range(m):
        c = -L + r + k * (2 * L - 2 * r) / (m - 1); prof += [(0.1600 + r * math.sin(t), c - r * math.cos(t)) for t in (math.pi * j / 4 + 0.10 * (j == 0) for j in range(4))]
    h.append(place(turned("wound", prof, HOSE, 44, angle=70), (0, 0, HUB), (1, 0, 0)))
    for s in (-1, 1): prof = [(0.070 + (k + j / 4) * 2 * r, L - r * 0.15 + r * 0.75 * math.sin(math.pi * j / 4) - r) for k in range(6) for j in range(4)]; h.append(place(turned("side", prof, HOSE, 44, angle=70), (0, 0, HUB), (s, 0, 0)))
    P = []; n = 40
    for i in range(int(2.55 * n) + 1): a = -2 * math.pi * i / n + 0.4; t = i / n; P.append((0.055 - 0.046 * t + 0.010 * math.sin(a * 0.7), 0.1772 * math.cos(a) * (1 + 0.012 * math.sin(3.1 * t)), HUB + 0.1772 * math.sin(a) * (1 + 0.012 * math.sin(3.1 * t))))
    P = [Vector(v) for v in P]; e = P[-1]; d = (P[-1] - P[-2]).normalized()
    h.append(pole("turns", P, r, HOSE, segments=8, along=True, once=True)); k = place(turned("end", [(r, -0.004), (0.0112, -0.003), (0.0116, 0.0), (0.0116, 0.020), (0.0152, 0.021), (0.0160, 0.023), (0.0160, 0.042), (0.0150, 0.044), (0.0120, 0.044), (0.0118, 0.030), (0, 0.030)], "metal-brass-satin", 20), e, d); h.append(k)
    # short black hose from the hub to the ground behind the cart
    h.append(place(turned("inlet", [(0.0125, -0.004), (0.0125, 0.0060), (0.0155, 0.0070), (0.0160, 0.0090), (0.0160, 0.0140), (0.0150, 0.0155), (0.0110, 0.0155), (0.0108, 0.0050), (0, 0.0050)], "metal-brass-satin", 18), (-0.2340, 0, HUB), (-1, 0, 0))); turn_all([fuse("cart", p), fuse("hose", h)], Matrix.Translation((0, -0.022, 0)))
