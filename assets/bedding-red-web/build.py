"""Bedding of the espresso queen bed: mattress, a red comforter with our own pale spider on a slate web, a white pillow with gray
veins, a red pillow with white webs, and a small navy one with an off-white grid.
z counts from the floor the bed stands on. The bed's middle is 0.099 behind this origin."""
from bedding import *


def build():
    y0, y1 = -1.012, 1.018; rails = [((s * 0.786, -1.05, 0.14) if s > 0 else (-0.826, -1.05, 0.14), (0.826, 1.0, 0.391) if s > 0 else (-0.786, 1.0, 0.391)) for s in (-1, 1)] + [((-0.83, -1.10, 0.14), (0.83, -1.05, 0.401))]
    m = mattress(y0, y1, "fabric-cotton-white", 0.66); c = comforter("print-web-red", 2.08, 1.86, 0.66, 7500, y0, y1, rails, seed=5, turn=-0.008, wall=0.866, shift=-0.085); h = headboard(1.030)
    a = pillow("pillow-veined", 0.66, 0.46, "fabric-cotton-marble", 2000, lean(0.40, 0.840, 0.735, 54, -2, -1), (m, c, h), seed=1); b = pillow("pillow-web", 0.66, 0.46, "print-web-white", 2000, lean(-0.38, 0.845, 0.735, 56, 2, 1), (m, c, h, a), seed=4)
    pillow("pillow-grid", 0.58, 0.38, "fabric-navy-pane", 1900, lean(-0.13, 0.640, 0.70, 44, -7, 3), (m, c, h, a, b), seed=3, puff=0.9, thick=0.17); bpy.data.objects.remove(h); move_all(0, 0.099)
