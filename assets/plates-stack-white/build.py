"""Six white dinner plates in a stack."""
import pathlib
from tableware import *


from importlib.util import module_from_spec, spec_from_file_location
s = spec_from_file_location("plate", pathlib.Path(__file__).resolve().parents[1] / "plate-dinner-white/build.py"); plate = module_from_spec(s); s.loader.exec_module(plate)


def build(): fuse("plates", [turned(plate.PROFILE, (0.0012 * math.sin(k * 2.1), 0.001 * math.cos(k * 1.7), 0.0062 * k), (0, 0, 1), "ceramic-white", 44, 60, role="dynamic") for k in range(6)], "dynamic")
