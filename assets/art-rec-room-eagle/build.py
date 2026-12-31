"""Painted inn sign with an eagle."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.inn_sign('rec-room-eagle', .22, .32, 'paint-3a2b28', 'paint-6b2a26', .29, .46)
