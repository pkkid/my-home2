"""Wall outlet, two sockets, white. The parts are in assets/kit/plates.py. Wall at y=0."""
from bl.common import *
from plates import *


def build():
    fuse("outlet", [plate(1, []), *duplex()])
