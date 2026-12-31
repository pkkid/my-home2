"""Two-seat bench of the same set, with a post, beam, and leg in the middle."""
from bl.common import *
from deckset import seat


def build(): seat(1.25, middle=True)
