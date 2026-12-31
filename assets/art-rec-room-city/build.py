"""Long old photograph of a city in a red brown frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-city', (1.16, 0.46), 0.075, mat='wood-cherry-rubbed', glass=True, profile=[(0, 0), (0, 0.016, 0.003), (0.04, 0.032, 0.01), (0.07, 0.02, 0.003), (0.075, 0.014)], depth=0.018)
