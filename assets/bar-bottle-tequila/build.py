"""Tequila with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.033, 0.165, 0.200, 0.255), 0.150, "drink-gold", cap(0.240, r=0.0165, h=0.024), 3, 0.045, cap_mat="cork-natural")
