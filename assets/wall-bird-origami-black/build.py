"""An origami bird of flat black metal, wing down. It stands a little off the wall on round pads."""
from bl.common import *
from birds import *


def build():
    o, put = bird(DOWN, 0.25, 0.285); pads = [place(lathe("pad", [(0.0040, 0), (0.0040, 0.0027)], "rubber-black", segments=10), (put(p)[0], 0, put(p)[1]), (0, -1, 0)) for p in ((165, 232), (612, 100), (364, 770))]; fuse("bird", [o] + pads)
