"""Colored old postcard of a canal."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-canal', (0.42, 0.33), 0.028, mat='wood-cherry-dark', glass=True)
