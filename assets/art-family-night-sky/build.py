"""Swirling night sky in a thin black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("family-night-sky", (0.95, 0.65), 0.009, depth=0.02, board='paint-e6e5e0', opening=(0.922, 0.622), glass=True)
