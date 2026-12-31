"""Builds the four people, their clips, and their materials.

    pipeline/capped.sh 5 .tools/blender/blender -b --factory-startup -P assets/people/build.py -- [person-a ...] [--draft]

First run assets/people/fetch.sh once. Each person is described by plain numbers in person-a.json and so on. To change somebody, change the
numbers and build again. Then run pipeline/people.py, which makes the small files for the browser. --draft paints smaller pictures and leaves materials/ alone.

What happens: finish.py cut (shape the body, cut the clothes), drape.py (Blender hangs them), finish.py sew (skin, hair, and clothes on one
skeleton, with their pictures), clips.py (the movements), and glb.py (the files).
"""
import pathlib, subprocess, sys
import bpy

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; WORK = ROOT / "build/people-work"; WORK.mkdir(parents=True, exist_ok=True)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; draft = "--draft" in args; who = [a for a in args if not a.startswith("--")] or sorted(p.stem for p in HERE.glob("person-*.json"))
PY = ["uv", "run", "-q", "--with", "numpy", "--with", "scipy", "--with", "opencv-python-headless", "--with", "embreex", "--with", "trimesh", "python"]


def run(*jobs):
    """Runs jobs side by side, two at a time, and stops at the first that fails."""
    for i in range(0, len(jobs), 2):
        now = [(j, subprocess.Popen([str(a) for a in j], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for j in jobs[i:i + 2]]
        for j, p in now:
            out = p.communicate()[0]; print("\n".join(l for l in out.splitlines() if "triangles" in l or "MB" in l or "Error" in l))
            if p.returncode: raise SystemExit(out[-3000:])


py = lambda name, *a: [*PY, HERE / name, *a]
run(*[py("finish.py", "cut", w, WORK) for w in who])
run(*[[bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "-P", HERE / "drape.py", "--", WORK / f"{w}-cut.npz", WORK / f"{w}-cloth.npz"] for w in who])
run(*[py("finish.py", "sew", w, WORK, 1024 if draft else 2048) for w in who])
run(py("clips.py", WORK)); run(*[py("glb.py", "person", w, WORK) for w in who], py("glb.py", "clips", WORK))
if not draft: run(py("materials.py", WORK, *who))
