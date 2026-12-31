"""Cream pillow with tan and sage leaves. The shape is in assets/rec-room-kit/reckit.py."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.soft.pillow('pillow', .47, 'fabric-leaf-print', 3900, stuffing=5.8, seed=17, piping=.004, print_size=.5)
