"""Old photograph of a tower, white mat."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-tower', (0.48, 0.57), 0.028, mat='wood-cherry-dark', glass=True, board='paint-efeee9', opening=(0.25, 0.33))
