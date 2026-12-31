"""A steel saucepan with a long handle toward -Y. Its lid is a part of its own."""
from tableware import *



def build(): fuse("pan", [*pot(0.082, 0.088), *grip(0.082, 0.068, 0.165)], "dynamic"); fuse("lid", lid(0.082, 0.089, rise=0.012), "dynamic")
