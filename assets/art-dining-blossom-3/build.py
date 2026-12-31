"""Blossom tree on canvas, part 3 of 3."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.canvas("dining-blossom-3", (0.398, 0.592), 0.035)
