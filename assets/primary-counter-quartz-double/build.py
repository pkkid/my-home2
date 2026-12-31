"""White quartz counter for two undermount basins, with a splash along the wall. Its underside is z=0. The basins stand at x = -.47 and .47, y = -.03."""
import importlib.util, pathlib
from bl.common import *
from bathkit import *
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)
STONE, W, D, T = "quartz-white-speckled", 1.555, .57, .030


def build():
    o = kit.plate("top", [rrect(W, D, .004)] + [rrect(.437, .297, .019, cx=x, cy=-.03)[::-1] for x in (-.47, .47)], 0, T, STONE, .0025); o.data.transform(Matrix.Rotation(math.radians(-90), 4, "X"))
    zs = [v.co.z for v in o.data.vertices]
    if min(zs) < -.001: o.data.transform(Matrix.Translation((0, 0, -min(zs))))
    world_uv(o); splash = box("splash", (-W / 2 + .0005, D / 2 - .0195, T - .0002), (W / 2 - .0005, D / 2, .13), STONE, bevel=.002); fuse("counter", [o, splash])
