"""Dinette curtain, right one. Origin: outer edge on the axis of the rod, at floor height."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build(): tied(-1, "fabric-floral-brown", 5, top=2.20, low=0.02, tie=1.02, wide=0.66, flat=1.35, waves=8)
