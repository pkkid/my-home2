"""An origami bird of flat black metal, wings up. It stands a little off the wall on round pads."""
from bl.common import *
from birds import *


def build():
    o, put = bird(UP, 0.337, 0.245); pads = [place(lathe("pad", [(0.0040, 0), (0.0040, 0.0027)], "rubber-black", segments=10), (put(p)[0], 0, put(p)[1]), (0, -1, 0)) for p in ((543, 115), (880, 210), (329, 700), (835, 700))]; fuse("bird", [o] + pads)
