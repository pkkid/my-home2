import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from closetkit import wear


def build(): wear("trousers-charcoal-hanger")
