"""Dark frame with a landscape."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("primary-small-photo", (0.27, 0.31), 0.018, depth=0.018, mat='paint-brown-black', lip=0.007, glass=True)
