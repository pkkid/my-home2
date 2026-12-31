"""Right curtain. Origin: outer edge on the axis of the rod, at floor height."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build(): tied(-1, "fabric-floral-bright", 9)
