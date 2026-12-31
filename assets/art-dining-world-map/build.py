"""World map on a dark ground in a rustic wood frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("dining-world-map", (0.909, 0.619), 0.024, depth=0.022, mat='wood-brown-umber', lip=0.006, radius=0.0018)
