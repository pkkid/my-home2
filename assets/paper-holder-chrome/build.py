"""Chrome paper holder with turned posts and a full roll. The wall, or here the side of the vanity, is at y=0.045."""
from bl.common import *
from bathkit import *

from bars import *


def build(): paper(0.172, 0.060, 0.057, "metal-chrome-polished"); roll(0.060); shift(y=-0.012)
