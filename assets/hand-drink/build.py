"""The visitor's right hand, around the middle of the can, thumb on the near left, fingers wrapped behind. The hand itself is made in assets/hand-open/handkit.py."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "hand-open"))
import handkit


def build(): handkit.build("drink")
