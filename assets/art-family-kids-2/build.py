"""Child's painting, green eye."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.canvas("family-kids-2", (0.28, 0.2), 0.016)
