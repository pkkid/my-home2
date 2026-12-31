"""Dark bronze towel bar with a beige hand towel."""
from lowerkit import *
import bathkit as B


M = "metal-bronze-dark"


def build():
    p = [B.rod("bar", [(-.22, -.055, 0), (.22, -.055, 0)], .0075, M, 12)]
    for s in (-1, 1): p.append(B.turned("foot", [(.030, 0), (.030, .004), (.026, .008), (.013, .014), (.011, .040), (.015, .046), (.015, .062), (0, .066)], M, 32, at=(s * .22, 0, 0), toward=(0, -1, 0)))
    fuse("bar", p); fuse("towel", B.towel("t", .20, .31, .24, (.075, -.055, 0), "towel-ribbed-beige", seed=5, cols=26))
