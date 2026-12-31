"""Old map of battlefields in a black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-battle-map', (0.6, 0.78), 0.026, mat='paint-black-wood', glass=True)
