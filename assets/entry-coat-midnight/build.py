"""A long coat that hangs by the loop in its collar. Sewn and dropped like jacket-navy-hung, with a longer body. Wall and origin as there."""
import pathlib

code = (pathlib.Path(__file__).resolve().parents[1] / "jacket-navy-hung/build.py").read_text()
for a, b in (('"fabric-shell-navy"', '"fabric-shell-midnight"'), ("STEP, HOOK = 0.0115", "STEP, HOOK = 0.0135"), ("((0.262, -0.420), False), ((0.256, -0.690), True), ((0.000, -0.700), True)", "((0.268, -0.420), False), ((0.290, -0.880), True), ((0.000, -0.890), True)"), ("q.y < -0.655", "q.y < -0.845"), ("Random(4)", "Random(12)"), ("s.shrink_max = 0.20", "s.shrink_max = 0.10")): assert a in code, a; code = code.replace(a, b)
exec(compile(code, "jacket", "exec"))
