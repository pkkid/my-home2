"""Black and white print with a white mat in a thin white frame"""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed("entry-laundry-1", (0.42, 0.52), 0.016, "paint-trim-white", 0.022, board="paint-efeee9", opening=(0.27, 0.35), glass=True)
