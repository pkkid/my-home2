"""Black and white print of a river wall and a bridge, black frame, white mat."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)


def build(): kit.framed("primary-river", (.40, .40), .036, "paint-black-wood", .022, .007, board="paint-efeee9", opening=(.178, .178), glass=True)
