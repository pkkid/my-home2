"""Small seaside picture in a red frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-shore', (0.22, 0.17), 0.026, mat='wood-russet-varnished', glass=True)
