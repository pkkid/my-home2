"""Black and white print in a wide black frame"""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed("entry-laundry-2", (0.29, 0.37), 0.034, board="paint-efeee9", opening=(0.14, 0.21), glass=True)
