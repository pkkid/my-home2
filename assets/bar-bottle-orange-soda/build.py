"""Orange soda with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.033, 0.170, 0.215, 0.250, foot=0.006), 0.185, "juice-orange", cap(0.236, h=0.016), 5, 0.062, cap_mat="plastic-orange")
