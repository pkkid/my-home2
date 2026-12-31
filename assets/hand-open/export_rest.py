"""Writes the unposed hand to build/assets/hand-open/rest.npz, which materials/skin-hand/make.py paints on.

    .tools/blender/blender -b --factory-startup -P assets/hand-open/export_rest.py"""
import pathlib, sys
R = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "pipeline"), str(R / "assets/hand-open")]
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import handkit
(R / "build/assets/hand-open").mkdir(parents=True, exist_ok=True); handkit.rest(R / "build/assets/hand-open/rest.npz")
