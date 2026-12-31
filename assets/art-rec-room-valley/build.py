"""Black and white valley, black frame, white mat."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-valley', (0.5, 0.39), 0.022, mat='paint-black-wood', glass=True, board='paint-efeee9', opening=(0.34, 0.23))
