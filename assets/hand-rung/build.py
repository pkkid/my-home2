"""The visitor's right hand around a rung of the ladder, thumb below. The left one is the same, mirrored. The hand itself is made in assets/hand-open/handkit.py."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "hand-open"))
import handkit


def build(): handkit.build("rung")
