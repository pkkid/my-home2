"""Gin in green glass with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.033, 0.190, 0.215, 0.270), 0, None, cap(0.254), 1, 0.060, shell="glass-bottle-olive", cap_mat="metal-silver-satin")
