"""Old parchment with the opening of the Constitution."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-constitution', (0.68, 0.83), 0.032, mat='paint-black-wood', glass=True)
