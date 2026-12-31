"""A soup spoon of plain steel, handle toward -Y."""
from tableware import *



def build(): fuse("spoon", [lay(spoon(), (0, 0.095, 0), -90)], "dynamic")
