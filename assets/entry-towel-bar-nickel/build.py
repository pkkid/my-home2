"""Towel bar like towel-bar-chrome-bell-18in, in brushed nickel."""
import pathlib

code = (pathlib.Path(__file__).resolve().parents[1] / "towel-bar-chrome-bell-18in/build.py").read_text().replace('"metal-chrome-polished"', '"metal-nickel-brushed"'); exec(compile(code, "bar", "exec"))
