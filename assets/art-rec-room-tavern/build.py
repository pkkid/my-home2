"""Print of men in red coats at a tavern table."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-tavern', (0.56, 0.46), 0.042, mat='paint-black-wood', glass=True, board='paint-e6d9c6', opening=(0.36, 0.26), profile=[(0, 0), (0, 0.024, 0.003), (0.014, 0.026, 0.004), (0.02, 0.018, 0.002), (0.034, 0.02, 0.003), (0.042, 0.014, 0.001), (0.042, 0.012)], depth=0.017)
