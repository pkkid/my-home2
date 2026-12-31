"""Panorama of a lighthouse with a white mat."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("foyer-lighthouse", (0.93, 0.33), 0.02, depth=0.022, mat='paint-brown-black', board='paint-e8e8e4', opening=(0.827, 0.227), glass=True)
