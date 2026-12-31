"""A folded piece of cotton for the work table."""
from famkit import *


def build(): p, z = folded(0.254, 0.194, 4, 0.0086, "fabric-cotton-blue-dot", 0, 5); center([join("fabric", p)])
