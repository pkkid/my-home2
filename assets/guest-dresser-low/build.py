"""Honey maple dresser with three drawers and a taller cabinet on its right."""
from lowerkit import *


def build():
    """The low part and the cabinet are one piece, with the same foot line."""
    a = chest(-0.546, 0.170, 0.455, 0.80, [(1, [1]), (1, [1]), (1, [1])], seed=2); b = chest(0.1725, 0.546, 0.460, 0.98, [(1, [1])], seed=5, doors=True); fuse("dresser", a + b)
