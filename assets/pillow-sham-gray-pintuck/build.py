"""Sham that matches the duvet: pinch pleats on the front, a narrow flat border, soft filling that has sunk a little, leaning far back."""
from bl.common import *
from pillow import pillow


def build(): pillow("sham", .74, .46, "fabric-sateen-gray", 7000, lean=42, fat=.235, seed=4, flange=.030, loose=.085, pitch=.115, slump=.30, step=.0070, twist=.12, hold=.008, bend=.012)
