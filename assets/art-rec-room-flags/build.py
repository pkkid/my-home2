"""Flags of two centuries in a long black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-flags', (0.68, 0.206), 0.026, mat='paint-black-wood', glass=True)
