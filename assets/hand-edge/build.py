"""The visitor's right hand at the right edge of something flat and 24 mm thick: a tray, a pack of cheese, a s'more."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "hand-open"))
import handkit


def build(): handkit.build("edge")
