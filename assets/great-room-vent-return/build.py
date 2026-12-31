"""Long white return air grille: five fields of slanted blades. Wall at y=0, origin in the middle."""
from shapes import *
P = "paint-trim-white"


def build():
    W, H, e = .80, .20, .022; p = []; hw, hh = W / 2, H / 2
    for a, b in (((-hw, -hh), (hw, -hh + e)), ((-hw, hh - e), (hw, hh)), ((-hw, -hh + e), (-hw + e, hh - e)), ((hw - e, -hh + e), (hw, hh - e))): p.append(box("frame", (a[0], -.008, a[1]), (b[0], 0, b[1]), P, .0015))
    p.append(box("dark", (-hw + .01, -.0012, -hh + .01), (hw - .01, -.0004, hh - .01), "plastic-black-matte", 0)); w = (W - 2 * e - 4 * .016) / 5
    for i in range(5):
        x = -hw + e + i * (w + .016)
        if i: p.append(box("bar", (x - .016, -.008, -hh + e), (x, -.001, hh - e), P, .001))
        for k in range(12): z = -hh + e + (k + .5) * (H - 2 * e) / 12; p.append(ribbon("blade", [(x + w / 2, -.0016, z + .0042), (x + w / 2, -.0045, z + .0005), (x + w / 2, -.0076, z - .0050)], w, .0010, P, bevel=.0003))
    for s in (-1, 1): p += screw((s * (hw - .011), -.008, 0), (0, -1, 0), .0035, P, role="shell")
    fuse("grille", p)
