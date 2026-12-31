"""The medium one of the three open black shadow boxes. See shadow-box-black."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("shadow_box", ROOT / "assets/shadow-box-black/build.py"); boxes = importlib.util.module_from_spec(spec); spec.loader.exec_module(boxes)


def build():
    boxes.shadow_box(0.175, 0.172)
