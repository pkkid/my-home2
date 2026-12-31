"""Three folded pieces of cotton on a pile."""
from famkit import *


def build():
    out, z = [], 0
    for i, (m, n, t, w, d, at) in enumerate((("fabric-cotton-blue-dot", 5, 0.0086, 0.236, 0.234, (0, 0)), ("fabric-linen-cream", 4, 0.0092, 0.228, 0.226, (0.002, 0.002)), ("fabric-cotton-green-sprig", 5, 0.0080, 0.222, 0.224, (-0.003, 0.001)))): p, z = folded(w, d, n, t, m, z, i + 1, at); out += p
    center([join("fabric", out)])
