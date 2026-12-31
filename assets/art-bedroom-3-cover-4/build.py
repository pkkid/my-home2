"""Record sleeve, own design 4."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.canvas('bedroom-3-cover-4', (.31, .31), depth=.0040, r=.0006)
