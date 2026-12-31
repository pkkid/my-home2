"""Colored shapes in a black frame with a white mat."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("dining-geometric", (0.427, 0.534), 0.016, depth=0.018, board='paint-e8e8e4', opening=(0.292, 0.399), glass=True)
