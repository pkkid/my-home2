"""Bird's eye view of a battlefield in a gold frame."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.framed('rec-room-panorama', (1.08, 0.76), 0.052, mat='metal-gold-antique', glass=True, profile=[(0, 0), (0, 0.02, 0.003), (0.0156, 0.034, 0.005), (0.0286, 0.024, 0.004), (0.0416, 0.028, 0.003), (0.052, 0.018, 0.002), (0.052, 0.012)], depth=0.017)
