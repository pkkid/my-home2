"""Wall outlet, two sockets, dark brown. The parts are in assets/kit/plates.py. Wall at y=0."""
from bl.common import *
from plates import *


def build():
    fuse("outlet", [plate(1, [], "plastic-brown-dark"), *duplex(0, "plastic-brown-dark", "metal-bronze-dark", "rubber-black")])
