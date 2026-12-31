"""Cartoon fox over comic panels, oak frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('bedroom-2-fox', (.58, .72), .025, mat='wood-oak-brown', depth=.020, glass=True)
