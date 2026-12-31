#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Made together with the others: runs materials/siding-lap-bluegray/make.py for this one."""
import pathlib, runpy, sys; sys.argv[1:] = ["siding-lap-barn-red"]; runpy.run_path(str(pathlib.Path(__file__).resolve().parents[1] / "siding-lap-bluegray/make.py"), run_name="__main__")
