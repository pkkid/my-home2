#!/usr/bin/env -S uv run --quiet --with shapely --with numpy --with scipy --with manifold3d python
"""Notes the height of the land from pipeline/blockout.py where the street and its lawns meet the yard, in land.json. Run it again after the ground has changed.

    assets/street-kit/land.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
src = (ROOT / "pipeline/blockout.py").read_text().split("\ndef left_turn")[0]; g = {"__name__": "land", "__file__": str(ROOT / "pipeline/blockout.py")}; exec(compile(src, "blockout", "exec"), g)
grid, gx, gy, CELL = g["grid"], g["gx"], g["gy"], g["CELL"]; r = lambda a: [round(float(v), 4) for v in a]; n = int((-15.5 - gy[0]) / CELL) + 2
out = dict(about="Heights of the ground in house coordinates, from pipeline/blockout.py. south: rows from y0 up, west and east: the edges of the site", cell=CELL, x0=float(gx[0]), y0=float(gy[0]), south=[r(a) for a in grid[:n]], west=r(grid[:, 0]), east=r(grid[:, -1]))
(pathlib.Path(__file__).parent / "land.json").write_text(json.dumps(out)); print(len(gx), len(gy), n, grid[:n].min(), grid[:n].max(), "west", out["west"][::8], "east", out["east"][::8], "row -16.6", grid[17][::10], gy[17], gx[-1])
