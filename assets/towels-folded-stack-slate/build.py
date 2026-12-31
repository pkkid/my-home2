import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from things import thing


def build(): thing("towels-folded-stack-slate")
