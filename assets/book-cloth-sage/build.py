"""One hardcover in sage green cloth, lying flat, spine to the front."""
from cloth_book import lying


def build(): lying("book", .215, .145, .026, "cloth-bound-sage", lines=((.09, .105), (.895, .91)))
