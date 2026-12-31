"""Narrow dark walnut ledge for a record sleeve."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/bedrooms-kit"))
import bedkit as k


def build(): k.ledge(.32, .055, lip=.028, t=.012, back=0)
