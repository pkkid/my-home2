"""Small mountain picture in a dark frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-hill', (0.24, 0.19), 0.02, mat='paint-black-wood', glass=True)
