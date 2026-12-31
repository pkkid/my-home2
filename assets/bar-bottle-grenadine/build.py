"""Grenadine with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.030, 0.140, 0.180, 0.225), 0.130, "drink-dark-red", cap(0.210), 6, 0.040, label_size=(0.066, 0.066), cap_mat="plastic-red-gloss")
