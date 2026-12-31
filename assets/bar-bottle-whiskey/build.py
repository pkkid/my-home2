"""Whiskey with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.033, 0.175, 0.222, 0.285), 0.178, "drink-amber", cap(0.268, h=0.022), 0, 0.052, cap_mat="wood-walnut")
