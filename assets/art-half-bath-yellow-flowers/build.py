"""Stacked stones with yellow flowers, canvas."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.canvas("half-bath-yellow-flowers", (0.305, 0.305), 0.02)
