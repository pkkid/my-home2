"""A black steel wall cabinet with two doors. Slanted door edges, ribbed aluminum strips in the middle, one lock. Stays closed."""
from garagekit import *


def build():
    w, h, d = 0.74, 0.83, 0.30; yb = -(d - 0.0297); z0, z1 = -h / 2, h / 2; x = w / 2
    body = [box("body", (-x, yb, z0), (x, 0, z1), BLACK, bevel=0.0022), box("lip", (-x + 0.02, yb + 0.03, z0 - 0.0002), (x - 0.02, -0.02, z0 + 0.0005), "backing-black", bevel=0)]
    parts = steel_door(-x + 0.003, -0.0008, z0 + 0.003, z1 - 0.003, yb, -1) + steel_door(0.0008, x - 0.003, z0 + 0.003, z1 - 0.003, yb, 1) + lock((0.062, yb - 0.0219, z0 + 0.095))
    fuse("cabinet", body[:1] + parts, "shell"); bpy.data.objects.remove(body[1])
