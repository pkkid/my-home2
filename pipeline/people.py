#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with opencv-python-headless python
"""Makes the small files of the people for the browser, in build/pack/people/.

    pipeline/capped.sh 4 pipeline/people.py [person-a ...]

Geometry and clips are rounded and compressed with Meshopt. Pictures become KTX2 textures: bumps as UASTC like everywhere else in the house, colors of
skin and strands of hair as ETC1S, which is several times smaller and good enough for them. The people do not go through pack.py, which knows no skeletons.
"""
import json, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from textures import KTX

ROOT = pathlib.Path(__file__).resolve().parent.parent; SRC, MAT, OUT = ROOT / "assets/people", ROOT / "materials", ROOT / "build/pack/people"
# gltf-transform is part of web/. Points keep an eighth of a millimeter, like the house. Turns of bones keep 16 bits.
SQUEEZE = r"""
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'; import { reorder, resample } from '@gltf-transform/functions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
const [from, to] = process.argv.slice(2); await MeshoptEncoder.ready; await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), doc = await io.read(from), done = new Set();
const small = (a, C, k) => { a.setArray(C.from(a.getArray(), v => Math.round(Math.max(-1, Math.min(1, v)) * k))).setNormalized(true); }, GRID = { POSITION: 2 ** 13, TEXCOORD_0: 2 ** 13, TEXCOORD_1: 2 ** 9 };
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) for (const n of p.listSemantics()) { const a = p.getAttribute(n); if (done.has(a)) continue; done.add(a); if (n === 'NORMAL') small(a, Int8Array, 127); else if (GRID[n]) a.setArray(a.getArray().map(x => Math.round(x * GRID[n]) / GRID[n])); }
await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }), resample({ tolerance: 1e-4 }));
for (const a of doc.getRoot().listAnimations()) for (const s of a.listSamplers()) { const o = s.getOutput(); if (o.getType() === 'VEC4' && !done.has(o)) { done.add(o); small(o, Int16Array, 32767); } }
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE }); await io.write(to, doc);
"""


def ktx(images, dst, *how, srgb=False):
    """how: the settings of the encoder. Several images become the layers of one texture."""
    with tempfile.TemporaryDirectory() as t:
        names = []
        for i, img in enumerate(images): names.append(f"{t}/{i}.png"); cv2.imwrite(names[-1], img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        subprocess.run([str(KTX), "create", "--format", ("R8G8B8A8" if images[0].shape[2] == 4 else "R8G8B8") + ("_SRGB" if srgb else "_UNORM"), "--assign-tf", "srgb" if srgb else "linear", "--assign-primaries", "bt709", "--generate-mipmap", *(["--layers", str(len(images))] if len(images) > 1 else []), *how, *names, str(dst.with_suffix(".part"))], check=True, capture_output=True, text=True); dst.with_suffix(".part").replace(dst)


ETC = ["--encode", "basis-lz", "--clevel", "4", "--qlevel", "185"]; UASTC = lambda l: ["--encode", "uastc", "--uastc-quality", "2", "--uastc-rdo", "--uastc-rdo-l", str(l), "--zstd", "19"]


def material(name):
    src, out = MAT / name, OUT / "materials" / name; spec = json.loads((src / "material.json").read_text()); f = spec["files"]; read = lambda k: cv2.imread(str(src / f[k])); out.mkdir(parents=True, exist_ok=True); made = []; new = max(p.stat().st_mtime for p in [pathlib.Path(__file__), *(src / x for x in f.values())])
    def todo(k): made.append(k); p = out / f"{k}.ktx2"; return p if not p.exists() or p.stat().st_mtime < new else None
    if "color" in f and (p := todo("color")): c = read("color"); ktx([cv2.resize(c, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)], p, *UASTC(3), srgb=True) if name.startswith("cloth") else ktx([c], p, *ETC, srgb=True)      # large plain cloth shows the color specks of ETC1S
    if "normal" in f and (p := todo("surface")): n, r = read("normal"), read("roughness"); ktx([np.dstack([r[..., 1], n[..., 1], n[..., 2]])], p, *UASTC(4))
    if "strands" in f and (p := todo("strands")): s = read("strands"); g = s[..., 2]; ktx([np.dstack([g, g, g, s[..., 1]])], p, *ETC)
    if "cloth-0" in f and (p := todo("weave")): ktx([read(f"cloth-{i}") for i in range(sum(k.startswith("cloth-") for k in f))], p, *UASTC(4))
    (out / "material.json").write_text(json.dumps({**{"color": "#ffffff", "roughness": 0.5, **{k: spec[k] for k in ("id", "color", "roughness") if k in spec}}, "files": {}, "pictures": made}))      # people.ts loads the pictures itself


def main():
    who = sys.argv[1:] or json.loads((SRC / "asset.json").read_text())["people"]; OUT.mkdir(parents=True, exist_ok=True); script = ROOT / "web/node_modules/.people-squeeze.mjs"; script.write_text(SQUEEZE)
    try:
        (OUT / "outfits").mkdir(exist_ok=True); more = [f"outfits/{p.stem}" for w in who for p in sorted((SRC / "outfits").glob(f"{w}-*.glb"))]; new = lambda n: (SRC / f"{n}.glb", OUT / f"{n}.glb"); squeeze = lambda n: subprocess.run(["node", str(script), *map(str, new(n))], check=True, cwd=ROOT / "web")
        with ThreadPoolExecutor(4) as pool: list(pool.map(squeeze, [*who, "people-clips", *(n for n in more if not new(n)[1].exists() or new(n)[1].stat().st_mtime < new(n)[0].stat().st_mtime)]))
    finally: script.unlink()
    eye = OUT / "materials/skin-cornea"; eye.mkdir(parents=True, exist_ok=True); (eye / "material.json").write_text(json.dumps({"id": "skin-cornea", "kind": "glass"}))      # the clear front of the eyes, and the lenses of glasses
    with ThreadPoolExecutor(3) as pool: list(pool.map(material, ["hair-strands", "cloth-people-weave", "skin-arm", "skin-arm-smooth", "nail-hand", *[p.parent.name for w in who for g in (f"skin-{w}*", f"cloth-people-{w[-1]}*") for p in sorted(MAT.glob(f"{g}/material.json"))]]))
    for f in (SRC / "portraits").glob("*.webp"): (OUT / f.name).write_bytes(f.read_bytes())      # for the first screen, from web/tools/portraits.mjs
    for f in (p for p in (SRC / "outfits").iterdir() if p.suffix in (".json", ".webp")): (OUT / "outfits" / f.name).write_bytes(f.read_bytes())      # names and small pictures, for the closets
    size = lambda *p: sum(q.stat().st_size for q in p) / 1e6; shared = size(OUT / "people-clips.glb", *(OUT / "materials/hair-strands").glob("*"), *(OUT / "materials/cloth-people-weave").glob("*")); total = shared; print(f"shared by all: {shared:.2f} MB")
    for w in who: s = size(OUT / f"{w}.glb", *(OUT / f"materials/skin-{w}").glob("*"), *(OUT / f"materials/cloth-people-{w[-1]}").glob("*")); total += s; print(f"{w}: {s:.2f} MB")
    print(f"together: {total:.2f} MB, and the other outfits, each loaded when somebody wears it: {size(*(OUT / 'outfits').glob('*.glb'), *(p for d in (OUT / 'materials').glob('*-[1-9]') for p in d.glob('*'))):.1f} MB")


if __name__ == "__main__": main()
