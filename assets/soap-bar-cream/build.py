"""A bar of cream soap that has been used a few times: soft edges and a shallow oval pressed into its top."""
from bl.common import *
from bathkit import *


def build():
    o = lambda a, b: oval(a, b, 40, p=2.9); R = [(o(0.034, 0.019), 0.0), (o(0.0385, 0.0235), 0.0012), (o(0.0415, 0.0262), 0.0050), (o(0.0430, 0.0275), 0.0115), (o(0.0418, 0.0264), 0.0180), (o(0.0385, 0.0234), 0.0222), (o(0.0335, 0.0190), 0.0244), (o(0.0285, 0.0148), 0.0248), (o(0.0262, 0.0130), 0.0243), (o(0.0235, 0.0108), 0.0234), (o(0.0120, 0.0055), 0.0231)]
    stack("bar", R, "soap-cream", role="dynamic", angle=70)
