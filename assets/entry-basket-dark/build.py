"""Long basket woven from dark brown strips, for the cubbies of the hall tree."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from things import basket, center, together


def build(): center(together("basket", basket("basket", 0.50, 0.21, 0.185, rows=11, stakes=26, mat="entry-wicker-dark")))
