"""White closet shelf with a chrome rod, 1.28 m wide."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from things import rod_shelf


def build(): rod_shelf(1.28)
