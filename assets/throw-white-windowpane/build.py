"""White windowpane throw, folded, laid over the back of sofa-charcoal-3seat. Fits x 0.385 on that sofa."""
import os
os.environ["ONLY"] = "back"
from bl.common import *
from throwdrape import drape


def build(): drape("fabric-windowpane-cream", at=.45, width=.60, rear=.48, front=.52, yaw=4, thick=.007, triangles=6000, seed=3, uv_turn=True)
