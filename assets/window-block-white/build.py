"""A basement window of glass blocks, with white trim on the room side."""
from winkit import *


def build():
    h = glass_blocks("guest-side-window", y=0.100); picture_frame(h); finish()
