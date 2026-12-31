"""Small black frame with a black and white print, leaning on the counter. The rear is at +y."""
import importlib.util
from shapes import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("entry-small-print", (0.175, 0.150), 0.014, board="paint-efeee9", opening=(0.10, 0.075), glass=True); T = Matrix.Rotation(math.radians(-14), 4, "X")
    for o in bpy.context.scene.objects: o.data.transform(T)
    P = [v.co for o in bpy.context.scene.objects for v in o.data.vertices]; m = [(min(c) + max(c)) / 2 for c in zip(*P)]; z = min(p.z for p in P)
    for o in bpy.context.scene.objects: o.data.transform(Matrix.Translation((0, -m[1], -z)))
