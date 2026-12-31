"""Upright pipe cover, 1.9 m, with a rounded cap at the top where the pipes go into the wall. The back is at y=0, the origin at the lower end."""
from bl.common import *
from cover import *


def build():
    fuse("cover", [channel("run", [(0, 0), (0, 1.830)]), wall_cap((0, 1.8070), (0, 1)), sleeve((0, 0.900), (0, 0.965)), sleeve((0, 0.0), (0, 0.045))])
