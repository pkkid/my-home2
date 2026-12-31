"""Large anime poster in a thin glossy frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build():
    kit.framed("bedroom-b-poster-4", (0.61, 0.91), 0.013, depth=0.014, mat='lacquer-black-gloss', lip=0.003, radius=0.002, glass=True)
