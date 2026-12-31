"""Tall abstract in teal and cream behind a black mat in a wide black frame"""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed("entry-abstract", (0.48, 0.76), 0.055, depth=0.026, board="paper-cover-black", opening=(0.26, 0.50), glass=True)
