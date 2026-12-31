"""Small fridge with a freezer on top, steel doors. The shape is in assets/rec-room-kit/reckit.py."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.fridge(.48, .50, 1.18, .82)
