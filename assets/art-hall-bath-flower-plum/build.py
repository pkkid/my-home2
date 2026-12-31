"""Flower print, plum, pewter frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('hall-bath-flower-plum', (.33, .28), .022, mat='metal-pewter-brushed', depth=.020, board='paint-efeee9', opening=(.2, .15), glass=True)
