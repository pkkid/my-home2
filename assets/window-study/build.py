"""Pair of double-hung windows of the study, 3 x 2 panes in each sash."""
from winkit import *


def build():
    hung_window("study-window", (3, 2)); finish()
