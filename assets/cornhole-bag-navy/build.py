"""One of the cornhole bags, see bag.py in assets/cornhole-bag-red."""
import importlib.util, pathlib
from bl.common import *

s = importlib.util.spec_from_file_location("bag", pathlib.Path(__file__).resolve().parent.parent / "cornhole-bag-red" / "bag.py"); bag = importlib.util.module_from_spec(s); s.loader.exec_module(bag)


def build(): return [bag.bag("cloth-duck-navy", 8)]
