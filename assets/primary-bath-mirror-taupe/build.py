"""Wide mirror in a flat gray brown frame with a dark inner step. Wall at y=0, the origin is the middle of the back."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)
from bl.common import *


def build():
    W, H, w = 1.45, .92, .072; o = (-W / 2, -H / 2, W / 2, H / 2); i = (-W / 2 + w - .012, -H / 2 + w - .012, W / 2 - w + .012, H / 2 - w + .012)
    kit.finish([kit.ring("frame", o, [(0, 0), (0, .028, .002), (.004, .030, .002), (w - .012, .025, .002)], "primary-metal-taupe"), kit.ring("step", i, [(0, .025), (.002, .020, .001), (.012, .016, .001), (.012, .010)], "metal-pewter-dark"), kit.slab("backing", W - .02, H - .02, 0, .008, "cardboard-gray")], "frame", "shell")
    x, z = W / 2 - w, H / 2 - w; me = bpy.data.meshes.new("mirror"); me.from_pydata([(-x, -.0105, -z), (x, -.0105, -z), (x, -.0105, z), (-x, -.0105, z)], [], [(0, 1, 2, 3)]); add("mirror", me, "mirror-silver", role="mirror")
