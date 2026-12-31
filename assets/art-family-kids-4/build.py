"""Child's painting, striped sunset, in a thin white frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("family-kids-4", (0.45, 0.33), 0.007, depth=0.016, mat='paint-furniture-white', lip=0.004)
