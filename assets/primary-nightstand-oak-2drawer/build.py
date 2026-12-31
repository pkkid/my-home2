"""Nightstand of the honey oak set."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build(): case(.55, .42, .56, 1, 2)
