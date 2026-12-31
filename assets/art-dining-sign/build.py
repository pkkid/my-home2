"""White board sign with a black edge. A wooden clip holds a small landscape."""
import importlib.util
from shapes import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    W, H = 0.35, 0.235; r = kit.ring("edge", (-W / 2, -H / 2, W / 2, H / 2), [(0, 0), (0, 0.020, 0.0008), (0.0025, 0.020, 0.0008), (0.0025, 0.017)], "paint-black-wood"); p = kit.picture("sign", W - 0.005, H - 0.005, 0.0185, "art-dining-sign")
    x, z = -W / 2 + W * 241 / 1050, H / 2 - H * 215 / 705; c = [board("clip", (x - 0.006, -0.0275, z - 0.030), (x + 0.006, -0.0185, z + 0.034), "wood-birch-amber", "z", 0.0012, 3), rod("spring", [(x - 0.0075, -0.0285, z + 0.004), (x + 0.0075, -0.0285, z + 0.004)], 0.0022, "metal-chrome-brushed", 8)]
    for o in c: o["role"] = "shell"
    fuse("sign-parts", [r] + c)
