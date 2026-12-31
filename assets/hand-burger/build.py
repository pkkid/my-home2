"""The visitor's right hand around a burger, thumb below, fingers on top."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "hand-open"))
import handkit


def build(): handkit.build("burger")
