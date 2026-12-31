"""Two hardcovers in cloth lying on each other, the upper one smaller and turned a little."""
import math
from mathutils import Matrix
from bl.common import *
from cloth_book import lying


def build():
    a = lying("under", .250, .180, .030, "cloth-bound-ink", lines=((.08,), (.92,)), seed=1); b = lying("upper", .210, .140, .022, "cloth-bound-cream", lines=((.14, .16, .30), (.86,)), gilt="metal-bronze-copper", seed=2)
    b.data.transform(Matrix.Translation((-.006, -.004, .0300)) @ Matrix.Rotation(math.radians(9), 4, "Z")); join("books", [a, b])
