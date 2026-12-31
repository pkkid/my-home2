"""Chrome hand shower on a wall arm. Wall at y=0.16, z=0 is the lowest point of the hose. The head sprays toward -y and down."""
from handshower import handshower


def build(): handshower("metal-chrome-polished", "hose-chrome-ribbed", 0.160, 0.975, [(0.115, 0.974), (0.082, 0.960)], (0.050, 0.900), (-0.098, 1.042), (-0.72, -0.69), 0.0)
