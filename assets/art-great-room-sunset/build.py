"""The framed abstract over the console: black frame, white mat, glass."""
import importlib.util
from bl.common import *
spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed("great-room-sunset", (1.19, 1.15), .055, depth=.032, lip=.016, board="paint-e8e8e4", opening=(.93, .89), glass=True, radius=.004, profile=[(0, 0), (0, .024, .004), (.012, .032, .004), (.040, .030, .004), (.055, .020, .002), (.055, .016)])
