"""Botanical print, orange, in a weathered wood frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("nook-botanical-2", (0.302, 0.388), 0.02, depth=0.02, mat='wood-gray-taupe', lip=0.009, radius=0.0016, glass=True)
