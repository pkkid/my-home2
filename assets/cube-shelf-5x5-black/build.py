"""Cube shelf with 25 open compartments."""
from cubes import *


def build():
    parts, _ = unit(5, 5, (1.82, 0.39, 1.82)); fuse("shelf", parts)
