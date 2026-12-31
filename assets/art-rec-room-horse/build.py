"""Small painted inn sign with a horse."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.inn_sign('rec-room-horse', .19, .235, 'wood-antique-dark', 'metal-gold-antique', .24, .34)
