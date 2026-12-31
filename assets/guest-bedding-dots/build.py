"""Mattress, white bedspread with scribbled ovals in charcoal, pink, aqua, and lilac, and three pillows."""
from bedding import *


def build():
    """Built with the headboard at y=1.037, then moved to the bed of guest-headboard-bed."""
    y0, y1 = -1.012, 1.018; m = mattress(y0, y1, "fabric-cotton-white", 0.60); c = comforter("print-scribble-dots", 2.12, 1.96, 0.72, 9000, y0, y1, [((-0.76, -1.02, 0.05), (0.76, 1.0, 0.25))], seed=3, turn=0.006, fill=0.007, slack=0.022); h = headboard(1.030)
    a = pillow("pillow-left", 0.68, 0.44, "linen-oatmeal-slub", 2200, lean(-0.38, 0.800, 0.665, 24, -3, 2), (m, c, h), seed=2, puff=0.9); b = pillow("pillow-right", 0.68, 0.44, "linen-oatmeal-slub", 2200, lean(0.36, 0.800, 0.665, 24, 2, -1), (m, c, h, a), seed=5, puff=0.9)
    pillow("pillow-rings", 0.62, 0.42, "fabric-taupe-ring", 2200, lean(0.26, 0.690, 0.80, 34, 5, 3), (m, c, h, a, b), seed=3, puff=0.8, thick=0.17); bpy.data.objects.remove(h); move_all(0, -0.150)
