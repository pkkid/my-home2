"""White dryer like dryer-front-door-white, but with a plain white door and a dark gray console, as in the video."""
import pathlib

code = (pathlib.Path(__file__).resolve().parents[1] / "dryer-front-door-white/build.py").read_text(); a = code.index('fr = loft("doorframe"'); b = code.index("def before(o)")
front_ = code[a:b].replace('"metal-silver-satin", role="dynamic", angle=40', 'E, role="dynamic", angle=40', 1).replace('g], "screen-black-gloss"', 'g], E', 1); code = code[:a] + front_ + code[b:]
exec(compile(code, "dryer", "exec")); plain = build


def build():
    plain()
    for o in list(bpy.context.scene.objects):                     # the console is dark gray here
        if o.name.startswith("body"):
            for i, m in enumerate(o.data.materials):
                if m and "silver" in m.name: o.data.materials[i] = material("plastic-charcoal-shell")
