"""Canvas, a large painted flower on pink."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)


def build(): kit.canvas("primary-flower", (.405, .405), .03)
