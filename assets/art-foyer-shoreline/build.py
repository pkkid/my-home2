"""Beach at dusk in a flat black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("foyer-shoreline", (0.41, 0.325), 0.025, mat='wood-brown-umber', depth=0.018)
