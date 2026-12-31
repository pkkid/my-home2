"""Ceiling fan on the vault: brushed nickel on a long rod, five espresso blades, four frosted bells. The works of fan-bronze-5blade-bells, hung lower and from a sloped ceiling.
Origin: where the rod's axis meets the ceiling, which rises .4908 per meter toward -Y."""
import importlib.util
from bl.common import *
spec = importlib.util.spec_from_file_location("bells", ROOT / "assets/fan-bronze-5blade-bells/build.py"); f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
f.BRONZE, f.IRON, f.BLADE, f.GLASS, f.TIP = "metal-nickel-brushed", "metal-nickel-brushed", "wood-espresso", "glass-frosted-white", .660
DROP, RISE = .390, .4908


def build():
    f.build(); lean = Matrix.Rotation(-math.atan(RISE), 3, "X")
    for o in list(bpy.data.objects):
        if o.type != "MESH": continue
        for v in o.data.vertices:
            if v.co.z < -.075: v.co.z -= DROP
            elif math.hypot(v.co.x, v.co.y) > .0116 or v.co.z > -.05: v.co = lean @ v.co
        o.data.update()
