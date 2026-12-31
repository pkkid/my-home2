"""Deep black frame with sixteen small landscapes, in the place of family photos."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)


def build(): kit.framed("primary-collage", (.48, .55), .030, "paint-black-wood", .055, .024, glass=True)
