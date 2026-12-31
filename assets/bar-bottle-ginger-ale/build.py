"""Ginger ale with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.033, 0.180, 0.228, 0.265, foot=0.006), 0, None, cap(0.251, h=0.016), 7, 0.066, shell="glass-bottle-olive", cap_mat="plastic-green-tool")
