"""An old wired doorbell: a plain cream plastic plate with rounded corners, a shallow ring, and a round button in it. The back is at y=0, the front at -Y."""
from bl.common import *

W, H, D = 0.042, 0.080, 0.0080


def build():
    plate = box("doorbell-plate", (-W / 2, -D, 0), (W / 2, 0, H), "plastic-doorbell-cream", bevel=0.0028, role="dynamic")
    ring = lathe("ring", [(0.0142, 0), (0.0142, 0.0011), (0.0136, 0.0017), (0.0124, 0.0017), (0.0118, 0.0011), (0.0118, 0)], "plastic-doorbell-cream", segments=40, role="dynamic")
    push = lathe("doorbell-push", [(0, 0.0050), (0.006, 0.0047), (0.0092, 0.0040), (0.0106, 0.0030), (0.0110, 0.0018), (0.0110, -0.0010)], "plastic-doorbell-cream", segments=40, role="dynamic")
    gap = lathe("gap", [(0, 0.0003), (0.0119, 0.0003)], "plastic-black-matte", segments=32, role="dynamic")
    for o in (ring, push, gap): o.data.transform(Matrix.Translation((0, -D, 0.040)) @ Matrix.Rotation(math.pi / 2, 4, "X")); o.data.update()
    screws = [lathe("screw", [(0, 0.0009), (0.0020, 0.0007), (0.0025, 0.0001)], "plastic-doorbell-cream", segments=16, role="dynamic") for _ in range(2)]
    for s, z in zip(screws, (0.0085, H - 0.0085)): s.data.transform(Matrix.Translation((0, -D, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")); s.data.update()
    push.data.transform(Matrix.Translation((0, D, -0.040))); push.location = (0, -D, 0.040)
    plate = join("doorbell-plate", [plate, ring, gap, *screws])
    plate.data.transform(Matrix.Translation((0, 0, -H / 2))); push.location.z -= H / 2
    for o in (plate, push): world_uv(o)
