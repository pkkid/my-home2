"""Dancers in a wide tan mat and a carved antique frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('bedroom-3-dancers', (.40, .27), .024, mat='metal-gold-antique', depth=.026, profile=[(0, 0), (0, .014, .002), (.004, .022, .003), (.011, .026, .004), (.016, .020, .003), (.020, .021, .002), (.024, .016)], lip=.010, board='paint-c9b393', opening=(.235, .112), core='paint-5b4a46', glass=True)
