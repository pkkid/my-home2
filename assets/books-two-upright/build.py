"""Two paperbacks without titles standing side by side, the second one leaning on the first."""
from kidkit import *


from wallkit import book


def build():
    fuse("book-1", book(0.128, 0.190, 0.026, "paper-cover-teal", "paper-cover-cream", Matrix.Translation((-0.026, 0, 0)), hard=False)); a = math.radians(-9); t = 0.020; fuse("book-2", book(0.124, 0.182, t, "paper-cover-cream", "paper-cover-rust", Matrix.Translation((-0.0126 + 0.182 * math.sin(-a) + 0.0004, 0.001, 0)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((t / 2, 0, 0)), hard=False))
