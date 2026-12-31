"""White enameled alcove tub: flat rim, a recessed apron in front (-y), an oval-cornered basin with a sloped back rest at +x, drain and overflow at -x."""
from bl.common import *
from bathkit import *

W, D, H = 1.473, 0.735, 0.35; E = "porcelain-white"; FRONT = -D / 2      # 3.5 mm clear of the walls at both ends: what touches them catches light from the next room


def build():
    # basin: its middle is a little to the back, because the front rim is wider
    cy, bw, bd = 0.012, W - 0.150, D - 0.170; n = 10; rows = []
    prof = [(H, -0.0100, 0, 0.115), (H - 0.0015, -0.0040, 0, 0.115), (H - 0.0065, 0.0010, 0, 0.115), (H - 0.0150, 0.0045, 0, 0.115), (H - 0.040, 0.0085, 0.004, 0.115), (0.260, 0.0140, 0.018, 0.118), (0.200, 0.0220, 0.045, 0.122), (0.150, 0.0300, 0.075, 0.126), (0.110, 0.0400, 0.105, 0.130), (0.085, 0.0520, 0.128, 0.135), (0.068, 0.0700, 0.150, 0.140), (0.058, 0.0830, 0.172, 0.145), (0.0525, 0.1010, 0.200, 0.150), (0.0500, 0.1240, 0.235, 0.150)]
    for z, i, slope, r in prof: w = bw - 2 * i - slope; rows.append((rrect(w, bd - 2 * i, min(r, (bd - 2 * i) / 2 - 0.002), n, cx=-slope / 2, cy=cy), z))
    dr = (-0.468, 0.020); rim = [(rrect(W, D, 0.004, n), H - 0.045), (rrect(W, D, 0.004, n), H - 0.012), (rrect(W - 0.002, D - 0.002, 0.004, n), H - 0.0050), (rrect(W - 0.008, D - 0.008, 0.004, n), H - 0.0010), (rrect(W - 0.016, D - 0.016, 0.004, n), H)]
    rows = around(rim + rows, dr); rows += drained(*rows[-1], dr, 0.026, 0.0462, 0.066); top = loft("top", [lay(p, z) for p, z in rows], E, angle=80); s = sum(p.normal.z * p.area for p in top.data.polygons)
    if s < 0: top.data.flip_normals()
    harden(top, 80)
    # apron: rounded over at the top, with a wide shallow panel pressed in
    y = FRONT; cols = np.array([0, 0.055, 0.075, 0.090, 0.105, 0.20, 0.5, 0.80, 0.895, 0.910, 0.925, 0.945, 1.0]); cx = [-W / 2 + 0.0004 + (W - 0.0008) * c for c in cols]; zs = [0, 0.018, 0.030, 0.040, 0.050, 0.10, 0.18, 0.232, 0.242, 0.252, 0.264, 0.285, H - 0.0452]
    ease = lambda t: t * t * (3 - 2 * t); f = lambda v, a, b: ease(max(0, min(1, (v - a) / (b - a))))
    def deep(x, z): u = (x + W / 2) / W; return 0.020 * min(f(u, 0.055, 0.105), f(1 - u, 0.055, 0.105)) * min(f(z, 0.018, 0.050), f(H - 0.07 - z, 0.016, 0.050))
    apron = loft("apron", [[(x, y + deep(x, z), z) for x in cx] for z in zs], E, wrap=False, angle=80)
    if sum(p.normal.y * p.area for p in apron.data.polygons) > 0: apron.data.flip_normals()
    smooth(apron, 80); ends = [box("end", (s * W / 2, FRONT + 0.001, 0), (s * (W / 2 - 0.002), D / 2, H - 0.044), E, bevel=0) for s in (-1, 1)]; fuse("tub", [top, apron] + ends, "shell")
    M = "metal-chrome-polished"; x, yy = dr; ring = turned("ring", [(0.0230, -0.008), (0.0230, -0.0015), (0.0245, 0.0018), (0.0290, 0.0024), (0.0325, 0.0012), (0.0330, -0.0008)], M, segments=32, at=(x, yy, 0.0468)); grid = stack("grid", [(oval(0.0232, 0.0232, 24, x, yy), 0.0450), (oval(0.0232, 0.0232, 24, x, yy), 0.0462)], M, angle=30); holes = []
    for r, m in ((0.0062, 6), (0.0145, 12)):
        for i in range(m): a = 2 * math.pi * i / m + r * 40; holes.append(stack("hole", [(oval(0.0023, 0.0023, 8, x + r * math.cos(a), yy + r * math.sin(a)), h) for h in (0.0460, 0.04635)], "rubber-black"))
    # overflow plate on the end wall, tilted like the wall, with a trip lever
    q = Vector((-(bw / 2) + 0.0135, 0.012, 0.268)); d = Vector((1, 0, 0.13)).normalized(); plate = turned("plate", [(0.0375, -0.004), (0.0375, 0.0030), (0.0355, 0.0055), (0.0280, 0.0078), (0.0120, 0.0088), (0, 0.0090)], M, segments=36, at=q, toward=d)
    slot = box("slot", (-0.0022, -0.0110, 0.0086), (0.0022, 0.0110, 0.0093), "rubber-black", bevel=0); place(slot, q, d); bolts = [turned("bolt", [(0.0045, 0.0072), (0.0045, 0.0094), (0.0030, 0.0102), (0, 0.0104)], M, segments=12, at=q + Vector((0, s * 0.0205, 0)), toward=d) for s in (-1, 1)]; trip = sweep("trip", [q + d * 0.007, q + d * 0.014 + Vector((0, 0, -0.002)), q + d * 0.018 + Vector((0, 0, -0.012)), q + d * 0.019 + Vector((0, 0, -0.022))], [oval(0.0030, 0.0024, 10), oval(0.0036, 0.0026, 10), oval(0.0045, 0.0022, 10), oval(0.0036, 0.0016, 10)], M, side=(0, 1, 0))
    fuse("drain", [ring, grid, plate, slot, trip] + holes + bolts, "dynamic")
