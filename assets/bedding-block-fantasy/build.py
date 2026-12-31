"""Bedding of the weathered queen bed: mattress in a pale blue sheet, a comforter with our own blocky dungeon adventure, two white pillows, and a green one.
z counts from the floor the bed stands on. The bed's middle is 0.07 behind this origin (toward the headboard, +Y, by -0.07)."""
from bedding import *


def build():
    y0, y1 = -1.018, 1.008; rails = [((s * 0.794, -1.03, 0.17) if s > 0 else (-0.828, -1.03, 0.17), (0.828, 1.0, 0.421) if s > 0 else (-0.794, 1.0, 0.421)) for s in (-1, 1)] + [((-0.84, -1.075, 0.17), (0.84, -1.029, 0.423))]
    m = mattress(y0, y1, "fabric-cotton-ice", 0.63); c = comforter("print-block-dungeon", 2.00, 1.75, 0.63, 8000, y0, y1, rails, seed=2, turn=0.012); h = headboard(1.020)
    a = pillow("pillow-left", 0.66, 0.46, "fabric-cotton-white", 3200, lean(-0.42, 0.830, 0.735, 52, 2, 1), (m, c, h), seed=1); b = pillow("pillow-middle", 0.66, 0.46, "fabric-cotton-white", 3200, lean(0.10, 0.800, 0.745, 47, -5, -3), (m, c, h, a), seed=2); pillow("pillow-green", 0.52, 0.42, "print-leaf-blocks", 1700, lean(0.545, 0.790, 0.71, 40, -8, 2), (m, c, h, b), seed=3, puff=0.9)
    bpy.data.objects.remove(h); move_all(0, 0.07)
