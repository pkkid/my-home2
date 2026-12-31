"""Print of white blossoms on turquoise, champagne frame, white mat."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)


def build(): kit.framed("primary-bath-blossoms", (.40, .34), .034, "metal-nickel-brushed", .024, .013, profile=[(0, 0), (0, .020, .002), (.004, .024, .002), (.010, .024, .002), (.014, .019, .001), (.026, .016, .002), (.030, .018, .001), (.034, .018, .001), (.034, .011)], board="paint-efeee9", opening=(.200, .160), glass=True)
