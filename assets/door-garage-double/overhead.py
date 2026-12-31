"""The way of the garage door of this house. bl/sectional.py holds the same numbers, and its functions read them when they are called, so this sets the ones of our door first.

Run it to write the ways into asset.json:  python3 assets/door-garage-double/overhead.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
import bl.sectional as S

O = next(o for o in json.loads((ROOT / "house/house.json").read_text())["openings"] if o["id"] == "garage-overhead")
W, H, HALF = O["width"], O["top"], O["depth"] / 2; D = H - 2.13
S.WALL, S.HIGH, S.STEP = HALF, H, H / 4; S.FACE = FACE = -HALF - 0.010 - S.THICK; S.ROLL = FACE - 0.038; S.CORNER, S.BACK = 1.965 + D, -2.72
S.PINS = PINS = [0.065, S.STEP, 2 * S.STEP, 3 * S.STEP, 2.0 + D]; S.TRAVEL = 2.08 + D; S.CABLE = (-HALF - 0.048, 2.345 + D), (FACE - 0.010, 0.075); S.RAIL, S.REST, S.HOLD = 2.424 + D, -0.3275, (FACE - 0.045, 2.066 + D)
along = S.along

if __name__ == "__main__":
    f = pathlib.Path(__file__).parent / "asset.json"; spec = json.loads(f.read_text()); w = S.ways(); names = ["section-1", "section-2", "section-3", "section-4", "cables"]
    spec["moving"] = [dict(object=n, type="track", axis=[1, 0, 0], travel=round(S.TRAVEL, 4), default=0, frames=w[n]) for n in names]; spec["opens"] = [dict(say="garage door", parts=names)]
    text = json.dumps(spec, indent=1); import re; f.write_text(re.sub(r"\[\s+([-\d., \n]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]", text) + "\n"); print({k: getattr(S, k) for k in "WALL HIGH CORNER BACK PINS TRAVEL CABLE RAIL REST HOLD".split()})
