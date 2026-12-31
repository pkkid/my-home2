"""Anime poster with a printed black border."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.sheet("bedroom-b-poster-6", (0.45, 0.61), lift=0.006)
