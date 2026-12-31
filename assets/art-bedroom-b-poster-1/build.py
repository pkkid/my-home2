"""Hero poster in a clip frame, 1 of 3."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.clipped("bedroom-b-poster-1", (0.28, 0.445), board=0.007)
