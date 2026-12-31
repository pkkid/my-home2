"""Forest of bare trunks with a dark mat."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("bedroom-a-forest", (0.4, 0.31), 0.02, depth=0.018, board='paint-3b3937', opening=(0.274, 0.192), glass=True, core='paint-3b3937')
