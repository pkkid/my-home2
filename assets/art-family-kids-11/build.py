"""Child's drawing, winding path of a board game."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.canvas("family-kids-11", (0.215, 0.23), 0.004, r=0.0008)
