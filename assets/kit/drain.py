"""Pop-up drain of a bathroom sink: a polished ring, a dark gap, and a mushroom cap that stands a little open."""
from bathkit import *


def popup(name, at, metal, lift=0.0085, dark="rubber-black"):
    x, y, z = at; ring = turned("ring", [(0.0150, -0.012), (0.0150, 0.0006), (0.0165, 0.0018), (0.0195, 0.0022), (0.0222, 0.0014), (0.0230, 0.0000), (0.0228, -0.0015)], metal, segments=40, at=at)
    cap = turned("cap", [(0.0, lift - 0.002), (0.0150, lift - 0.002), (0.0172, lift - 0.0008), (0.0178, lift + 0.0008), (0.0168, lift + 0.0022), (0.0130, lift + 0.0034), (0.0070, lift + 0.0040), (0, lift + 0.0042)], metal, segments=40, at=at)
    stem = turned("stem", [(0.0, -0.012), (0.0148, -0.012), (0.0125, -0.004), (0.0110, 0.0), (0.0110, lift - 0.0022)], dark, segments=24, at=at); tail = turned("tail", [(0, -z), (0.0170, -z), (0.0170, -0.0045), (0.0215, -0.004), (0.0215, -0.0016)], metal, segments=20, at=at)
    return fuse(name, [ring, cap, tail, stem], "dynamic")
