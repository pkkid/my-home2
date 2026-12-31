"""Outdoor outlet: a gray box with a rounded flap over the sockets."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "enamel-gray-outdoor"


def build():
    p = [plate("box", 0.080, 0.125, 0.026, M, 0.008, corner=5), plate("flap", 0.068, 0.108, 0.034, M, 0.012, y=0.028, corner=5), rod("hinge", [(-0.030, -0.030, 0.056), (0.030, -0.030, 0.056)], 0.0035, M, 10), box("tab", (-0.010, -0.050, -0.0585), (0.010, -0.040, -0.052), M, 0.002, role="dynamic")]; settle([fuse("outlet", p)])
