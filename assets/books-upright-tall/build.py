"""Fourteen tall books. The last four lean on the others."""
from famkit import *


def build(): book_row("tall", soft=lambda i: i not in (0, 1, 3, 4, 5, 6, 13), lean=2.2, lean_from=7)
