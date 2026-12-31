"""White double wall plate: a rocker for the lights on the left, a fan control with four buttons on the right. Wall at y=0."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("switches", ROOT / "assets/switch-plate-rocker-single/build.py"); sw = importlib.util.module_from_spec(spec); spec.loader.exec_module(sw)
G = 0.0230                                                  # half of the 46 mm between the two


def build():
    parts = [sw.plate(sw.DOUBLE, (-G, G)), *sw.frame(-G)]
    for x, z, t in ((-G, 0.0484, 82), (G, 0.0484, 70), (-G, -0.0484, 95), (G, -0.0484, 88)): parts += sw.screw(x, z, t)
    w, h = 0.0163, 0.0331; insert = box("insert", (G - w, -0.0068, -h), (G + w, -0.0008, h), sw.WHITE, 0.0009); zs = [0.0195, 0.0065, -0.0065, -0.0195]
    for z in zs: cut(insert, (G - 0.0100, -0.02, z - 0.0040), (G + 0.0100, -0.0030, z + 0.0040))
    apply(insert); harden(insert, 20); parts.append(insert)
    for z in zs: parts.append(box("gap", (G - 0.0100, -0.0034, z - 0.0040), (G + 0.0100, -0.0029, z + 0.0040), sw.DARK, 0))
    sw.fuse("plate", parts); sw.rocker(-G); buttons = []
    for z in zs:                                            # each one slopes out toward its lower edge
        b = box("b", (G - 0.0095, -0.0092, z - 0.0035), (G + 0.0095, -0.0035, z + 0.0035), sw.WHITE, 0.0008)
        for v in b.data.vertices:
            if v.co.y < -0.007: v.co.y -= 0.0016 * (z - v.co.z) / 0.0035
        buttons.append(b)
    o = sw.fuse("fan-buttons", buttons); o.data.transform(Matrix.Translation((-G, 0.0035, 0))); o.location = (G, -0.0035, 0)
