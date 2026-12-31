"""Oil-rubbed bronze paper holder with a full roll. The wall, here the side of the vanity, is at y=0.067, z=0 is the underside of the roll's place."""
from bl.common import *
from bathkit import *

from bell import rail; from bars import roll


def build(): fuse("holder", rail(0.205, 0.072, 0.066, "metal-bronze-dark", r=0.0065), "dynamic"); roll(0.066); shift(y=-0.005)
