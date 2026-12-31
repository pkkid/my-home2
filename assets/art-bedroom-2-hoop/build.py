"""A leap to the basket, thin black frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('bedroom-2-hoop', (.91, .61), .0125, depth=.020, glass=True)
