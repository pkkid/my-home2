"""Two hardcover books without titles, one on the other, the upper one turned a little."""
from kidkit import *


from wallkit import book


def build():
    lie = Matrix.Rotation(math.radians(-90), 4, "Y"); parts = book(0.150, 0.225, 0.028, "paper-cover-navy", "paper-cover-cream", Matrix.Translation((0.1125, 0, 0.014)) @ lie); fuse("book-low", parts); parts = book(0.130, 0.200, 0.022, "paper-cover-rust", "paper-cover-cream", Matrix.Translation((0, 0, 0.0392)) @ Matrix.Rotation(math.radians(7), 4, "Z") @ Matrix.Translation((0.100, 0, 0)) @ lie); fuse("book-top", parts)
