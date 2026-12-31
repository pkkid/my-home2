"""The visitor's right hand, between thumb, index, and middle finger, just before a throw, the tip pointing away. The hand itself is made in assets/hand-open/handkit.py."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "hand-open"))
import handkit


def build(): handkit.build("dart")
