"""Print of a harbor in blue."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-harbor', (0.5, 0.39), 0.024, mat='wood-cherry-dark', glass=True, board='paint-e2d3c0', opening=(0.36, 0.23))
