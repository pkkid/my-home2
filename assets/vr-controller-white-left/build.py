"""The controller for the left hand: the mirror image of vr-controller-white."""
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("right", Path(__file__).resolve().parents[1] / "vr-controller-white/build.py"); right = importlib.util.module_from_spec(spec); spec.loader.exec_module(right)
def build(): right.build(-1)
