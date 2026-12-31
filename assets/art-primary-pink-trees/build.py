"""Painted pink trees in a thin black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("primary-pink-trees", (0.85, 0.645), 0.0225, depth=0.018, glass=True)
