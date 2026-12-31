"""A s'more, golden or burnt, whole and with bites out of it."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cookout-kit"))
from cookkit import *


import things


def build(): things.smore()
