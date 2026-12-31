"""White return air grille with two fields of fine blades, high on the wall."""
from vents import *


def build():
    two_panel(0.500, 0.205, "paint-trim-white"); o = bpy.data.objects["register"]; o.data.transform(Matrix.Rotation(-math.pi / 2, 4, "X"))
    for i, m in enumerate(o.data.materials):                      # the blades are gray here, not black
        if m and m.name.startswith("plastic-charcoal"): o.data.materials[i] = material("metal-paint-gray")
    world_uv(o)
