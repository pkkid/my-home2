"""Striped crochet throw, folded narrow, laid over the back of sofa-charcoal-3seat near its end. Fits x -0.78 on that sofa."""
import os
os.environ["ONLY"] = "back"
from bl.common import *
from throwdrape import drape


def build(): drape("knit-crochet-stripe", at=-.78, width=.36, rear=.50, front=.40, yaw=-4, thick=.011, triangles=5200, seed=8, bend=1.2)
