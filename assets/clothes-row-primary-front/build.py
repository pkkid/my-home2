import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from closetkit import hang


def build(): hang("clothes-row-primary-front")
