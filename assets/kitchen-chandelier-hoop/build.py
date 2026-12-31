"""Six lights on a black hoop over the dinette table."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from lights import wheel


def build(): wheel()
