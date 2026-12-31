"""Ceiling plate with three small spots on swivels, brushed nickel. Ceiling at z=0."""
from bl.common import *
from hallkit import *


N = "metal-nickel-brushed"
HEADS = [(200, 215, 34), (320, 300, 42), (80, 65, 38)]      # place on the plate, where it points, how far from straight down (degrees)


def build():
    parts = [turned("plate", [(0.0, -0.0190), (0.1120, -0.0190), (0.1240, -0.0182), (0.1300, -0.0160), (0.1330, -0.0125), (0.1340, -0.0080), (0.1340, 0.0)], N, segments=60)]
    parts.append(place(lathe("nut", [(0.0085, -0.001), (0.0085, 0.0030), (0.0060, 0.0052), (0.0, 0.0060)], N, segments=20), (0, 0, -0.0190), (0, 0, -1)))
    for i, (where, turn, tilt) in enumerate(HEADS):
        a, b, c = map(math.radians, (where, turn, tilt)); base = Vector((0.078 * math.cos(a), 0.078 * math.sin(a), -0.0190)); parts.append(place(turned("foot", [(0.0170, -0.001), (0.0170, 0.0032), (0.0150, 0.0050), (0.0070, 0.0056), (0.0070, 0.0110), (0.0, 0.0115)], N, segments=22), base, (0, 0, -1)))
        side = Vector((-math.sin(b), math.cos(b), 0)); hinge = base + Vector((0, 0, -0.0480)); w = 0.0315; yoke = [hinge + side * -w + Vector((0, 0, -0.0060)), hinge + side * -w + Vector((0, 0, 0.0220)), hinge + side * -(w - 0.0040) + Vector((0, 0, 0.0320)), hinge + side * -(w - 0.0140) + Vector((0, 0, 0.0375)), hinge + side * (w - 0.0140) + Vector((0, 0, 0.0375)), hinge + side * (w - 0.0040) + Vector((0, 0, 0.0320)), hinge + side * w + Vector((0, 0, 0.0220)), hinge + side * w + Vector((0, 0, -0.0060))]
        parts.append(ribbon("yoke", yoke, 0.0085, 0.0018, N, up=side.cross(Vector((0, 0, 1))), bevel=0.0005))
        for s in (-1, 1): parts.append(place(lathe("knob", [(0.0052, -0.0050), (0.0052, 0.0022), (0.0040, 0.0036), (0.0, 0.0040)], N, segments=14), hinge + side * w * s, side * s))
        aim = Vector((math.cos(b) * math.sin(c), math.sin(b) * math.sin(c), -math.cos(c)))
        head = turned("head", [(0.0, -0.0300), (0.0105, -0.0295), (0.0190, -0.0262), (0.0235, -0.0200), (0.0252, -0.0120), (0.0274, 0.0300), (0.0290, 0.0500), (0.0300, 0.0560), (0.0300, 0.0590), (0.0282, 0.0594), (0.0262, 0.0420)], N, segments=32); parts.append(place(head, hinge, aim))
        dish = turned("dish", [(0.0264, 0.0530), (0.0250, 0.0535), (0.0238, 0.0500), (0.0190, 0.0420), (0.0120, 0.0360)], "metal-chrome-polished", segments=28); parts.append(place(dish, hinge, aim)); g = lathe(f"bulb-{i + 1}", [(0.0175, 0.0425), (0.0165, 0.0475), (0.0120, 0.0515), (0.0060, 0.0534), (0.0, 0.0540)], "bulb-warm", segments=24, role="light"); smooth(g, 50); place(g, hinge, aim)
    fuse("fixture", parts)
