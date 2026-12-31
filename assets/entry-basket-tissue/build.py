"""Small dark basket with a box of tissues in a navy cover. It stands on the tank of the toilet."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from things import basket, center, together
import shapes as s


def build():
    b = basket("basket", 0.265, 0.135, 0.095, rows=7, stakes=18, mat="entry-wicker-dark"); c = s.box("cover", (-0.108, -0.052, 0.012), (0.108, 0.052, 0.100), "fabric-shell-midnight", 0.004); s.world_uv(c); rim = s.slab("slot", [(0.055 * s.math.cos(a), 0.022 * s.math.sin(a)) for a in (s.math.tau * k / 28 for k in range(28))], 0.0995, 0.1012, "paper-tissue" if False else "fabric-cotton-white", edge=0.0006)
    tissue = s.sheet("tissue", [[(-0.040 + 0.080 * i / 8, 0.010 * s.math.sin(i * 1.1 + j * 0.7) * (1 - j / 9), 0.100 + 0.010 * j - 0.0016 * abs(i - 4) * j * 0.55) for i in range(9)] for j in range(6)], "fabric-cotton-white", 0.0006); center(together("basket", b + [c, rim, tissue]))
