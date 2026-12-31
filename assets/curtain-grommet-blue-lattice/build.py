"""Blue lattice curtain on rings. Pulled back it is 0.66 m wide, closed it covers the right half of the window, up to the middle bracket of the rod."""
from bl.covers import curtain


def build(): curtain("fabric-lattice-blue", 0.66, 1.62, 0.45, many=14, depth=0.056, shut_depth=0.034, top=2.245, seed=4, rod=2.215, metal="metal-black-powder", bunch=(5, 10, 0.5))
