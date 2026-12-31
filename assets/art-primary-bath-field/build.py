"""Wide field under an evening sky, stand-in, thin silver frame."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)


def build(): kit.framed("primary-bath-field", (.50, .43), .010, "metal-silver-satin", .020, .006, board="paint-efeee9", opening=(.29, .238), glass=True)
