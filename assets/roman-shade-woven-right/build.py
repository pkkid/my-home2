"""The right one of the two woven roman shades: the same shade, 3 cm narrower, with its own soft waves."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("roman_shade", ROOT / "assets/roman-shade-woven/build.py"); shades = importlib.util.module_from_spec(spec); spec.loader.exec_module(shades)


def build():
    shades.shade(1.58, seed=5)
