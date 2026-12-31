"""Narrow pine cart with a black tray and two wine racks. The shape is in assets/rec-room-kit/reckit.py."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.bar_cart()
