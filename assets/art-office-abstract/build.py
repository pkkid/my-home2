"""Large stormy abstract in a thin black float frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.floated("office-abstract", (1.205, 0.615), (1.187, 0.597))
