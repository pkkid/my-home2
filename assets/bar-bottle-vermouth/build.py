"""Sweet vermouth in dark glass with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.0370, 0.185, 0.235, 0.300), 0, None, cap(0.284), 4, 0.060, shell="glass-bottle-green", label_size=(0.080, 0.080), cap_mat="foil-gold")
