"""Misty mountains in a light wood box frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("primary-mountains", (0.592, 0.88), 0.01, depth=0.032, mat='wood-tan-natural', lip=0.004)
