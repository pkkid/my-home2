"""Soft gray bath mat with a cloudy velvet pattern and a narrow stitched edge."""
from bl.common import *
from bathkit import *

from matkit import mat


def build(): mat(0.93, 0.55, "mat-velvet-gray", 0.012, seed=6, high=0.014, groove=0.0018, corner=0.014)
