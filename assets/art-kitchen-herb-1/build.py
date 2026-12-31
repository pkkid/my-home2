"""Small gray plaque with a plant in a white pail. An original picture in place of the real one, which no frame shows sharply."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "art-kit"))
import kit


def build(): kit.framed("kitchen-herb-1", (0.13, 0.14), 0.012, mat="wood-ash-gray-washed", depth=0.014)
