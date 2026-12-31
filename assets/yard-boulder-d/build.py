"""A field boulder, half sunk into the river stone."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *



def build(): o = boulder("boulder", (0, 0, 0), (0.42, 0.36, 0.24), 30, 4 if 0.42 > 0.8 else 3, rough=0.26); middle([o])
