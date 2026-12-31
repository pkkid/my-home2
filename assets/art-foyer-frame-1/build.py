"""Small brown-black frame with the characters of the game, 1. The picture comes from assets/art-kit/family.py."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("foyer-frame-1", (0.23, 0.145), 0.026, mat="paint-brown-black", depth=0.02, lip=0.009, profile=[(0, 0), (0, 0.018, 0.002), (0.004, 0.02, 0.002), (0.0190, 0.02, 0.002), (0.0245, 0.0135, 0.001), (0.026, 0.011)], glass=True)
