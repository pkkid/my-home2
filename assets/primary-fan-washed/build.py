"""Ceiling fan on a rod below the ridge: brushed pewter, five gray washed blades, a pull chain, no lamp. Blades and arms come from the great room fan of the sister house.
Origin: the ridge is a little above the canopy, which reaches into both slopes."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("nickelfan", pathlib.Path(__file__).resolve().parents[1] / "fan-nickel-5blade" / "build.py"); old = importlib.util.module_from_spec(s); s.loader.exec_module(old)
from bl.common import *
from lampkit import *
M = "metal-nickel-brushed"; old.NICKEL = M


def build():
    fixed = [turned("canopy", [(.066, .026), (.068, -.004), (.066, -.012), (.060, -.032), (.045, -.050), (.027, -.058), (.0225, -.052)], M, segments=40, role="shell"), turned("rod", [(0, -.036), (.0205, -.048), (.0185, -.063), (.0118, -.068), (.0118, -.560)], M, segments=20, role="shell")]
    cup = turned("cup", [(.062, -.727), (.070, -.729), (.072, -.735), (.070, -.752), (.058, -.768), (.034, -.778), (.012, -.781), (.0115, -.786), (.006, -.790), (0, -.791)], M, segments=36, role="shell"); smooth(cup, 35); fixed.append(cup)
    fixed.append(tube("chain", [Vector((.045, 0, z)) for z in (-.765, -.80, -.86, -.92)], [.0011] * 4, M, 6)); fixed.append(turned("pull", [(0, -.918), (.003, -.920), (.0052, -.930), (.0040, -.942), (0, -.946)], M, segments=12)); fuse("fan-fixed", fixed)
    seed = lathe("bulb", [(0, -.004), (.004, 0), (0, .004)], "bulb-warm", segments=6, role="light"); seed.location = (0, 0, -.745); apply_transform(seed)      # inside the cup, never seen: the program knows a fan by its light, and this one gives none
    motor = turned("motor", [(.0125, -.552), (.030, -.553), (.070, -.558), (.110, -.568), (.136, -.584), (.146, -.602), (.148, -.640), (.144, -.656), (.150, -.660), (.150, -.668), (.140, -.676), (.115, -.692), (.098, -.700), (.095, -.724), (.060, -.7255)], M, segments=52, role="dynamic"); smooth(motor, 32); parts = [motor]
    for i in range(5):
        b = old.blade(i); b.data.materials.clear(); b.data.materials.append(material("wood-ash-gray-washed"))
        for o in [b] + old.arm(): o.data.transform(Matrix.Rotation(2 * math.pi * i / 5 + .3, 4, "Z")); parts.append(o)
    fuse("spin", parts)
