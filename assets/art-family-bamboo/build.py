"""Tall ink bamboo in a thin black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("family-bamboo", (0.31, 0.93), 0.013, depth=0.018)
