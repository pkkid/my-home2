"""Everything for s'mores on a tray."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "cookout-kit"))
from cookkit import *


import things


def build(): things.smores_tray()
