"""Made together with the amber glass: runs materials/glass-stain-amber/make.py."""
import pathlib, runpy
runpy.run_path(str(pathlib.Path(__file__).resolve().parents[1] / "glass-stain-amber/make.py"), run_name="__main__")
