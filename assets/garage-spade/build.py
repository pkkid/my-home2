"""Round point shovel with a D handle."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    p = hook(0, -0.045); y = -0.05; p += [rod("shaft", [(0, y, -0.10), (0, y, -0.72)], 0.0165, W, segments=16), pipe([(0, y, -0.12), (-0.055, y, -0.07), (-0.055, y, -0.005), (0.055, y, -0.005), (0.055, y, -0.07), (0, y, -0.12)], 0.010, "plastic-black-satin", 0.02, 10)]
    b = B.loft("blade", [[(x * w, y - 0.030 * (1 - (x * 1.0) ** 2) * c - 0.004, z) for x in (-1, -0.6, -0.2, 0.2, 0.6, 1)] for z, w, c in ((-0.70, 0.022, 0.6), (-0.76, 0.085, 0.7), (-0.80, 0.102, 0.8), (-0.93, 0.100, 0.8), (-1.00, 0.070, 0.6), (-1.05, 0.012, 0.2))], "steel-galvanized", wrap=False, angle=50); m = b.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.0022; bpy.context.view_layer.objects.active = b; bpy.ops.object.modifier_apply(modifier="s")
    p.append(b); fuse("tool", p)
