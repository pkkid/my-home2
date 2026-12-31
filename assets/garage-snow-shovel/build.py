"""Snow shovel, teal scoop, bent steel shaft."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    p = hook(0, -0.045); y = -0.06; T = "paint-1c5a57"; p += [pipe([(0, y, -0.10), (0, y, -0.35), (0, y - 0.055, -0.55), (0, y - 0.02, -0.80), (0, y, -1.02)], 0.0135, "metal-aluminum-satin", 0.12, 14), pipe([(0, y, -0.12), (-0.06, y, -0.07), (-0.06, y, -0.005), (0.06, y, -0.005), (0.06, y, -0.07), (0, y, -0.12)], 0.011, "plastic-black-satin", 0.02, 10)]
    b = B.loft("scoop", [[(x * 0.245, y - 0.065 * math.sin(t * math.pi * 0.8) + 0.02 - 0.012 * abs(x) ** 4 * (1 - t) * 3 + (0.004 if i % 2 else 0), -0.98 - 0.44 * t) for i, x in enumerate(__import__('numpy').linspace(-1, 1, 25))] for t in __import__('numpy').linspace(0, 1, 9)], T, wrap=False, angle=30); m = b.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.004; bpy.context.view_layer.objects.active = b; bpy.ops.object.modifier_apply(modifier="s")
    p += [b, box("strip", (-0.245, y + 0.012 - 0.065 * math.sin(math.pi * 0.8), -1.425), (0.245, y + 0.017 - 0.065 * math.sin(math.pi * 0.8), -1.395), S, 0.0006, role="dynamic"), box("socket", (-0.024, y - 0.020, -1.10), (0.024, y + 0.022, -0.99), T, 0.008)]; fuse("tool", p)
