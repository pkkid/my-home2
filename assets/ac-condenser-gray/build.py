"""Outdoor unit of the air conditioner: a gray steel box with fine louvers on all sides and a fan under a round grille."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "metal-paint-gray"


def build():
    w, H = 0.37, 0.84; P = [prism("pan", [(0.03, w, w, 0.03), (0.09, w, w, 0.03)], M), prism("cap", [(H - 0.075, w, w, 0.03), (H - 0.018, w, w, 0.03), (H, w - 0.018, w - 0.018, 0.028)], M), box("coil", (-w + 0.03, -w + 0.03, 0.08), (w - 0.03, w - 0.03, H - 0.07), "coil-fins-aluminum", 0)]
    for k in range(20):
        z = 0.105 + k * 0.033
        for a in range(4): o = slab("louver", [(-w + 0.002, z), (-w + 0.018, z + 0.022), (-w + 0.021, z + 0.022), (-w + 0.005, z)], -w + 0.04, w - 0.04, M, (1, 0, 0), 1, bevel=0) if False else extrude("louver", [(-w + 0.002, z), (-w + 0.018, z + 0.022), (-w + 0.022, z + 0.022), (-w + 0.006, z)], 2 * w - 0.08, M, axis="x", at=-w + 0.04); place(o, spin=a * math.pi / 2); P.append(o)
    for a in range(4): x, y = (w - 0.022) * (1 if a in (0, 3) else -1), (w - 0.022) * (1 if a < 2 else -1); P.append(box("post", (x - 0.022, y - 0.022, 0.08), (x + 0.022, y + 0.022, H - 0.07), M, 0.006)); P.append(box("foot", (x - 0.04, y - 0.04, 0), (x + 0.02, y + 0.02, 0.035), "rubber-black", 0.004))
    P.append(turned("well", [(0.30, H + 0.0012), (0, H + 0.0012)], "backing-black", 40))
    for r in np.arange(0.05, 0.31, 0.028): P.append(rod("ring", [(r * math.cos(a), r * math.sin(a), H + 0.022 - r * 0.03) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.0028, "metal-black-powder", 4, closed=True))
    for k in range(8): a = math.pi * k / 4; P.append(rod("spoke", [(0.04 * math.cos(a), 0.04 * math.sin(a), H + 0.020), (0.315 * math.cos(a), 0.315 * math.sin(a), H + 0.004)], 0.004, "metal-black-powder", 5))
    P.append(turned("hub", [(0, H + 0.030), (0.045, H + 0.026), (0.050, H + 0.016), (0, H + 0.012)], "metal-black-powder", 20)); o = fuse("condenser", P); o["role"] = "dynamic"; middle([o])
