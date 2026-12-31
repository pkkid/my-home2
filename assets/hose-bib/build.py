"""Brass garden tap with a round scalloped wheel, dark green. The back is at y=0, the origin in the middle of the wall flange."""
from bl.common import *
from porchkit import *


def build():
    B = "metal-brass-satin"; out = [place(turned("flange", [(0, 0), (0.0260, 0.0), (0.0270, 0.0010), (0.0270, 0.0030), (0.0250, 0.0050), (0.0170, 0.0070), (0.0130, 0.0100), (0.0108, 0.0106)], B, 36), (0, 0, 0), (0, -1, 0)), place(turned("neck", [(0.0110, 0.006), (0.0110, 0.0200), (0.0125, 0.0215), (0.0135, 0.0230), (0.0135, 0.0340), (0.0120, 0.0360)], B, 28), (0, 0, 0), (0, -1, 0))]
    c = Vector((0, -0.050, 0)); out.append(place(turned("body", [(0, -0.0165), (0.0090, -0.0155), (0.0145, -0.0105), (0.0165, 0.0), (0.0150, 0.0095), (0.0135, 0.0130), (0.0135, 0.0165)], B, 32), c, Vector((0, -0.72, 0.69)))); s = Vector((0, -0.72, 0.69)).normalized()
    out.append(rod("spout", bend([c + Vector((0, 0.002, -0.004)), c + Vector((0, -0.008, -0.013)), c + Vector((0, -0.016, -0.024)), c + Vector((0, -0.0185, -0.034))], 4), [0.0128 - 0.0010 * i / 12 for i in range(13)], B, 22, role="shell")); e = c + Vector((0, -0.0185, -0.034)); th = [(0.0118, 0.004)]
    for k in range(5): z = -0.001 - k * 0.0026; th += [(0.0118, z), (0.0131, z - 0.0009), (0.0131, z - 0.0015), (0.0118, z - 0.0024)]
    out.append(place(turned("thread", th + [(0.0112, -0.0150), (0.0092, -0.0150), (0.0090, -0.0060), (0, -0.0060)], B, 28), e))
    out += [place(turned("bonnet", [(0.0150, 0.0145), (0.0155, 0.0155), (0.0155, 0.0215), (0.0145, 0.0230), (0.0085, 0.0235)], B, 6), c, s), place(turned("stem", [(0.0085, 0.0230), (0.0085, 0.0290), (0.0045, 0.0300), (0.0045, 0.0420)], B, 20), c, s)]
    # wheel with eight scallops and four openings between its spokes
    n = 64; edge = lambda r, a: r * (1 + 0.050 * math.cos(8 * a)); w = []; prof = [(0.0215, 0.0372), (0.0290, 0.0366), (0.0300, 0.0385), (0.0300, 0.0425), (0.0290, 0.0445), (0.0230, 0.0440), (0.0215, 0.0425)]; bm = bmesh.new(); L = [[bm.verts.new((edge(r, a) * math.cos(a) if r > 0.022 else r * math.cos(a), edge(r, a) * math.sin(a) if r > 0.022 else r * math.sin(a), z)) for a in (2 * math.pi * k / n for k in range(n))] for r, z in prof]
    for a, b in zip(L, L[1:] + L[:1]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    g = "enamel-green-tap" if (ROOT / "materials/enamel-green-tap").exists() else "plastic-black-satin"; o = finish("rim", bm, g, "shell", 40); world_uv(o); w.append(o)
    for k in range(4): w.append(place(box("spoke", (0.004, -0.0042, 0.0378), (0.0225, 0.0042, 0.0424), g, 0.0012), spin=k * math.pi / 2 + 0.4))
    w.append(turned("hub", [(0.0090, 0.0360), (0.0095, 0.0370), (0.0095, 0.0440), (0.0085, 0.0450), (0.0045, 0.0450)], g, 24)); w.append(turned("nut", [(0.0060, 0.0448), (0.0062, 0.0452), (0.0062, 0.0482), (0.0055, 0.0490), (0, 0.0492)], B, 6)); out += [place(o, c, s) for o in w]
    fuse("tap", out)
