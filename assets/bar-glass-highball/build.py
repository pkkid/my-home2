"""Highball glass with three drinks to choose from."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


import highball


def build(): highball.highball()
