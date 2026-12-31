"""A tall steel pot for pasta or soup, with its lid on."""
from tableware import *



def build(): fuse("pot", [*pot(0.112, 0.150), ear(0.112, 0.120, 1), ear(0.112, 0.120, -1), *lid(0.112, 0.151)], "dynamic")
