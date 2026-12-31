"""Framed print in dark red wood with a wide cream mat"""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed("entry-lake", (0.36, 0.30), 0.026, "wood-cherry-dark", 0.022, board="paint-efeee9", opening=(0.19, 0.13), glass=True)
