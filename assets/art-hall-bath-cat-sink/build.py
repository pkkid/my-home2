"""Framed cat poster, cat in a sink."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("hall-bath-cat-sink", (0.235, 0.325), 0.02, depth=0.02, lip=0.007, glass=True)
