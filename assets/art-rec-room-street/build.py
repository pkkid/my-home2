"""Old photograph of a street, dark mat, gold frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-street', (0.66, 0.54), 0.034, mat='metal-gold-antique', glass=True, board='paint-3a2624', opening=(0.44, 0.31), profile=[(0, 0), (0, 0.02, 0.003), (0.0102, 0.034, 0.005), (0.0187, 0.024, 0.004), (0.027200000000000002, 0.028, 0.003), (0.034, 0.018, 0.002), (0.034, 0.012)], depth=0.017)
