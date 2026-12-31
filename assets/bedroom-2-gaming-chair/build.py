"""High back gaming chair, black with a gray mesh middle and loop arms."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.gaming_chair()
