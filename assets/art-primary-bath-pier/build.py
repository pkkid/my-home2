"""Sepia pier in a wide pewter frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.pewter("primary-bath-pier", (0.54, 0.54), (0.300, 0.300))
