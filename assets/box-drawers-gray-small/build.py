"""Three clear gray drawers in a black plastic frame."""
from famkit import *


def build():
    w, d, h = 0.16, 0.232, 0.20; y = -0.112; body, front = [], []; K = "plastic-black-satin"
    b = lambda lo, hi, e=0.0015: body.append(uvd(box("b", lo, hi, K, bevel=e, role="dynamic")))
    b((-w / 2, y, h - 0.007), (w / 2, y + d, h), 0.0025); b((-w / 2, y, 0.0), (w / 2, y + d, 0.006), 0.002)
    for s in (-1, 1): p, q = sorted((s * w / 2, s * (w / 2 - 0.005))); b((p, y + 0.0004, 0.004), (q, y + d - 0.0004, h - 0.004), 0.0018)
    n = 3; H = (h - 0.013) / n; b((-w / 2 + 0.004, y + 0.030, 0.005), (w / 2 - 0.004, y + 0.032, h - 0.005), 0)
    for i in range(n):
        z0 = 0.006 + i * H; hw = w / 2 - 0.0065
        if i: b((-w / 2 + 0.004, y + 0.001, z0 - 0.0014), (w / 2 - 0.004, y + d - 0.002, z0 + 0.0014), 0.0006)
        front.append(uvd(box("f", (-hw, y - 0.002, z0 + 0.0030), (hw, y + 0.002, z0 + H - 0.0036), "plastic-drawer-smoke", bevel=0.0012, role="dynamic"))); front.append(uvd(box("f", (-hw, y - 0.0065, z0 + H - 0.0075), (hw, y - 0.0015, z0 + H - 0.0045), "plastic-drawer-smoke", bevel=0.0010, role="dynamic")))
        front.append(uvd(box("f", (-0.021, y - 0.0080, z0 + H * 0.36), (0.021, y - 0.0015, z0 + H * 0.36 + 0.0035), "plastic-drawer-smoke", bevel=0.0014, role="dynamic")))
    center([fuse("body", body), fuse("fronts", front)])


def uvd(o): world_uv(o); return o
