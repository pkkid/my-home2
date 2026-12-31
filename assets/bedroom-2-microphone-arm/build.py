"""Microphone on a spring arm, clamped to a desk."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.mic_arm()
