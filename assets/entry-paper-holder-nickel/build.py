"""Paper holder like paper-holder-bronze, in brushed nickel."""
import pathlib

code = (pathlib.Path(__file__).resolve().parents[1] / "paper-holder-bronze/build.py").read_text().replace('"metal-bronze-dark"', '"metal-nickel-brushed"'); exec(compile(code, "holder", "exec"))
