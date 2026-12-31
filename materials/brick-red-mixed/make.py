#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Made together with the fireplace brick: runs materials/brick-fireplace/make.py."""
import pathlib, runpy; runpy.run_path(str(pathlib.Path(__file__).resolve().parents[1] / "brick-fireplace/make.py"), run_name="__main__")
