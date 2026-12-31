"""Dark rum with a made-up label."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "bar-kit"))
from barkit import *


def build(): bottle(round_body(0.0365, 0.150, 0.205, 0.265), 0.140, "drink-dark-brown", cap(0.249), 2, 0.040, label_size=(0.078, 0.078), cap_mat="foil-gold")
