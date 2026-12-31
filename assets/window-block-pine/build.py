"""The small window high in the rec room: glass blocks, a pine lining of short boards, and pine trim."""
from winkit import *


def build():
    h = glass_blocks("rec-side-window", y=0.100); pine_lining(h, 0.060, seed=50, planks=0.14); pine_casing(h, 0.085, foot=True, seed=70); finish()
