"""A cereal bowl. What can be in it: four kinds of cereal, milk, a spoon, and what is left when it is empty."""
from tableware import *
from leftovers import crumbs
BOTTOM = 0.0088


def inside(name, parts, z):
    """Something in the bowl, with its origin on the bottom, so that the browser can make it less."""
    o = fuse(name, parts, "dynamic"); o.data.transform(Matrix.Translation((0, 0, z - BOTTOM))); o.location = (0, 0, BOTTOM); return o


def build():
    prof = [(0, 0.0050), (0.030, 0.0050), (0.0325, 0.0), (0.0365, 0.0), (0.0380, 0.0060), (0.0530, 0.0190), (0.0680, 0.0400), (0.0745, 0.0600), (0.0755, 0.0620), (0.0740, 0.0632), (0.0722, 0.0615), (0.0655, 0.0420), (0.0505, 0.0225), (0.0330, 0.0105), (0, 0.0085)]
    fuse("bowl", [turned(prof, (0, 0, 0), (0, 0, 1), "glaze-blue-gray", 64, 60)], "dynamic"); fuse("leftovers", [turned([(0.0360, 0), (0.030, 0.0004), (0, 0.0004)], (0, 0, 0.0128), (0, 0, 1), "liquid-milk", 40, role="dynamic"), *crumbs(9, 0.026, 0.0131, "food-bun-crumb", 5)], "dynamic")
    for k, name in enumerate(("loops", "flakes", "clusters", "moons")): inside(f"cereal-{name}", heap(k, 0.0655), 0.0415)
    # from the rim to the middle and up, or its face looks down and nobody sees it
    inside("milk", [turned([(0.0666, -0.0002), (0.0655, 0), (0, 0)], (0, 0, 0), (0, 0, 1), "liquid-milk", 44, 60, role="dynamic")], 0.0437)
    s = spoon(); s.data.transform(Matrix.Rotation(math.radians(38), 4, "Z") @ Matrix.Translation((-0.026, 0, 0.0115)) @ Matrix.Rotation(math.radians(-29), 4, "Y")); fuse("spoon", [s], "dynamic")
