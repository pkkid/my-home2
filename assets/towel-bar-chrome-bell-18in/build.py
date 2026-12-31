"""Chrome 18 in towel bar on bell-shaped posts, with one plain white hand towel. The bar runs along x at y=0; the wall is at y=0.035, z=0 is just under the bar."""
from bl.common import *
from bathkit import *

from bars import hung
C = "metal-chrome-polished"


def build():
    z = 0.020; L = 0.052; Y = -0.017; X = 0.212; parts = [turned("bar", [(0.0078, -X), (0.0078, X)], C, segments=22, at=(0, Y, z), toward=(1, 0, 0))]
    for s in (-1, 1):
        parts.append(turned("post", [(0.0258, 0), (0.0262, 0.0016), (0.0258, 0.0046), (0.0240, 0.0060), (0.0236, 0.0078), (0.0218, 0.0092), (0.0196, 0.0180), (0.0160, 0.0300), (0.0128, 0.0400), (0.0112, L - 0.006)], C, segments=36, at=(s * X, 0.035, z), toward=(0, -1, 0)))
        parts.append(turned("cap", [(0, -0.0135), (0.0100, -0.0133), (0.0118, -0.0120), (0.0118, 0.0112), (0.0110, 0.0128), (0.0060, 0.0135), (0, 0.0136)], C, segments=28, at=(s * X, Y, z), toward=(s, 0, 0)))
    fuse("bar", parts); hung("towel", "towel-terry-white", None, width=0.270, front=0.340, back=0.310, bar=(0.045, Y, z), seed=12, r=0.0082, layers=1, thick=0.0050)
