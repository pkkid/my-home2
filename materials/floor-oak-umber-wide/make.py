"""The floor of the whole house: dark umber stained oak planks, 127 mm wide, boards along x. Uses pipeline/strip_floor.py with its own numbers.

    uv run --python 3.12 --with numpy --with scipy --with opencv-python-headless python materials/floor-oak-umber-wide/make.py"""
import pathlib, sys
ID = "floor-oak-umber-wide"; ROOT = pathlib.Path(__file__).resolve().parents[2]; f = ROOT / "pipeline/strip_floor.py"; s = f.read_text()
mine = dict(board=0.127, rows=22, dark="3c261c", mid="6d4a39", light="94694f", grain=0.15, tone=0.40, streak=0.12, gap=0.62, rough=0.25, note="Oak planks, 127 mm, boards along x, warm brown stain, semi-gloss. Main floor and upstairs")
s = s.replace("ID = sys.argv[1]", f"FLOORS[{ID!r}] = {mine!r}; ID = sys.argv[1]", 1); sys.argv = [str(f), ID]
exec(compile(s, str(f), "exec"), {"__file__": str(f), "__name__": "__main__"})
