"""Serving tray with 24 mm thick grips."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cookout-kit"))
from cookkit import *


import things


def build(): things.tray()
