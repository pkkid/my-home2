// Compresses the geometry of a scene: node tools/squeeze.mjs in.glb out.glb [--yard] [--keep name,name]
//   --yard: outdoors, where shapes may be a little simpler.      --keep: things that bend and need all their points, such as the adjustable bed
// Points are rounded to a sixteenth of a millimeter on one shared grid and come out as ordinary numbers. Printed labels and displays lie
// only a fifth of a millimeter in front of what they are on. src/engine/meshcodec.ts packs these whole numbers, and pack.py packs the result once more.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { existsSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { pack } from '../src/engine/meshcodec.ts';

const args = process.argv.slice(2);
const yard = args.includes('--yard');
const keepAt = args.indexOf('--keep');
const keep = new Set(keepAt < 0 ? [] : args[keepAt + 1].split(','));
const [from, to] = args;
const GRID = yard
  ? {
      POSITION: 2 ** 14,
      NORMAL: 2 ** 6,
      TEXCOORD_0: 2 ** 10,
      TEXCOORD_1: 2 ** 14,
      _SWAY: 2 ** 6,
      _SHUT: 2 ** 14,
      _SHUTN: 2 ** 6,
      _OPEN: 2 ** 14,
    }
  : {
      POSITION: 2 ** 14,
      NORMAL: 2 ** 7,
      TEXCOORD_0: 2 ** 11,
      TEXCOORD_1: 2 ** 14,
      _SWAY: 2 ** 6,
      _SHUT: 2 ** 14,
      _SHUTN: 2 ** 6,
      _OPEN: 2 ** 14,
    };
/** From which size on a flat face counts as one (twice its area in square meters), and how far a simpler shape may be from the real one, in meters. Things that grow, food, and loose ground have no edges anybody could compare. What is wrapped tightly around something else (`close`) stays as it is, or the inner thing would show through, and so does what is polished, because reflections show every change. */
const FACE = yard ? 6e-4 : 6e-5;
const NEAR = yard ? 0.002 : 0.0005;
const LOOSE = yard ? 0.004 : 0.002;
const close = /^(label|juice|milk|liquid|dartboard)-/;
const loose = /^(petal|leaf(?!-aquatic)|stem|soil|gravel|stone-lava|wood-chips|produce|food|moss|bark)-/;
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
await MeshoptSimplifier.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(from);
const done = new Set();

// The yard is one large surface per material. Cut into parts, those behind the visitor or behind the house need not be drawn.
const part = ([x, , z]) =>
  z > 14.2 ? 'street' : z > -0.45 ? 'front' : x < -9 && z < -12 ? 'shed' : x < 0.2 ? 'left' : 'right';
const MANY = 1200;
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (!mesh || !/^outside(-things)?-(shell|dynamic)/.test(node.getName())) continue;
  const made = new Map();
  for (const p of mesh.listPrimitives()) {
    const ix = p.getIndices().getArray();
    const at = p.getAttribute('POSITION').getArray();
    if (ix.length < MANY * 3) continue;
    const lists = new Map();
    for (let i = 0; i < ix.length; i += 3) {
      const k = part([0, 1, 2].map(c => (at[ix[i] * 3 + c] + at[ix[i + 1] * 3 + c] + at[ix[i + 2] * 3 + c]) / 3));
      let l = lists.get(k);
      if (!l) lists.set(k, (l = []));
      l.push(ix[i], ix[i + 1], ix[i + 2]);
    }
    for (const [k, l] of lists) {
      const map = new Map();
      const order = [];
      const index = Uint32Array.from(l, v => {
        let n = map.get(v);
        if (n === undefined) {
          map.set(v, (n = order.length));
          order.push(v);
        }
        return n;
      });
      const q = doc
        .createPrimitive()
        .setMaterial(p.getMaterial())
        .setIndices(doc.createAccessor().setType('SCALAR').setArray(index).setBuffer(p.getIndices().getBuffer()));
      for (const n of p.listSemantics()) {
        const a = p.getAttribute(n);
        const w = a.getElementSize();
        const from = a.getArray();
        const to = new from.constructor(order.length * w);
        order.forEach((v, i) => {
          for (let c = 0; c < w; c++) to[i * w + c] = from[v * w + c];
        });
        q.setAttribute(
          n,
          doc
            .createAccessor()
            .setType(a.getType())
            .setArray(to)
            .setNormalized(a.getNormalized())
            .setBuffer(a.getBuffer()),
        );
      }
      let m = made.get(k);
      if (!m) {
        made.set(k, (m = doc.createMesh(`${mesh.getName()}~${k}`).setExtras(mesh.getExtras())));
        const twin = doc
          .createNode(`${node.getName()}~${k}`)
          .setMesh(m)
          .setExtras({ ...node.getExtras(), name: undefined, part_of_yard: k })
          .setMatrix(node.getMatrix());
        (node.getParentNode() ?? doc.getRoot().listScenes()[0]).addChild(twin);
      }
      m.addPrimitive(q);
    }
    mesh.removePrimitive(p);
    p.dispose();
  }
  if (!mesh.listPrimitives().length) node.setMesh(null);
}
// In polished things reflections show the smallest tilt, so their normals are kept eight times as fine.
const spec = id => {
  const f = new URL(`../../materials/${id}/material.json`, import.meta.url);
  return existsSync(f) ? JSON.parse(readFileSync(f)) : id.startsWith('paint-') ? {} : null;
};
const shiny = id => (spec(id ?? '')?.roughness ?? 1) < 0.3;
const gridOf = (name, id) => GRID[name] * (name === 'NORMAL' && shiny(id) ? 8 : 1);
for (const mesh of doc.getRoot().listMeshes())
  for (const p of mesh.listPrimitives())
    for (const name of p.listSemantics()) {
      const a = p.getAttribute(name);
      const grid = gridOf(name, p.getMaterial()?.getName());
      if (!grid || done.has(a)) continue;
      done.add(a);
      const v = a.getArray();
      if (!(v instanceof Float32Array)) continue;
      a.setArray(v.map(x => Math.round(x * grid) / grid));
    }
// Where a surface lies in its picture matters only if it has one, and metal takes no light from a light map (materials.ts). Zeros cost nothing, and points that differed only there become one.
const blank = a => a?.setArray(new Float32Array(a.getArray().length));
const uses = new Map();
const shown = /^(screen|display|lcd|clock|panel|dial)-/;
for (const mesh of doc.getRoot().listMeshes())
  for (const p of mesh.listPrimitives()) {
    const id = p.getMaterial()?.getName() ?? '';
    const s = spec(id);
    const plain = !!s && !s.kind && !Object.keys(s.files ?? {}).length && !shown.test(id);
    const metal = !!s && !s.kind && (s.metallic ?? 0) >= 0.5;
    for (const [name, idle] of [
      ['TEXCOORD_0', plain],
      ['TEXCOORD_1', metal],
    ]) {
      const a = p.getAttribute(name);
      if (a) uses.set(a, (uses.get(a) ?? true) && idle);
    }
  }
for (const [a, idle] of uses) if (idle) blank(a);
await doc.transform(prune({ keepAttributes: true, keepLeaves: true, keepExtras: true }), weld());

// Leaves out points that make no difference anybody could see. Open edges stay as they are, so that no gap opens where two surfaces meet.
const WEIGHT = { NORMAL: 0.02, TEXCOORD_0: 0.3, TEXCOORD_1: 2, _SWAY: 0.02 };
const bends = new Set();
const named = n => {
  for (let q = n; q; q = q.getParentNode()) if (keep.has(q.getName()) || /^fish-/.test(q.getName())) return true;
  return false;
};
for (const n of doc.getRoot().listNodes()) if (n.getMesh() && (n.getSkin() || named(n))) bends.add(n.getMesh());
/** The rim of flat faces next to a rounded edge. If one of these points went to the edge, the whole face would be shaded as if it were bent, and polished things show that at once. */
function rims(ix, at, nor) {
  const n = at.length / 3;
  const flat = new Uint8Array(n);
  const bent = new Uint8Array(n);
  const lock = new Uint8Array(n);
  const a = [0, 0, 0];
  const b = [0, 0, 0];
  const like = (i, j) =>
    nor[i * 3] * nor[j * 3] + nor[i * 3 + 1] * nor[j * 3 + 1] + nor[i * 3 + 2] * nor[j * 3 + 2] >
    0.9995 *
      Math.hypot(nor[i * 3], nor[i * 3 + 1], nor[i * 3 + 2]) *
      Math.hypot(nor[j * 3], nor[j * 3 + 1], nor[j * 3 + 2]);
  for (let t = 0; t < ix.length; t += 3) {
    const [p, q, r] = [ix[t], ix[t + 1], ix[t + 2]];
    if (!like(p, q) || !like(q, r) || !like(p, r)) {
      bent[p] = bent[q] = bent[r] = 1;
      continue;
    }
    for (let c = 0; c < 3; c++) {
      a[c] = at[q * 3 + c] - at[p * 3 + c];
      b[c] = at[r * 3 + c] - at[p * 3 + c];
    }
    if (Math.hypot(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]) > FACE)
      flat[p] = flat[q] = flat[r] = 1;
  }
  for (let i = 0; i < n; i++) lock[i] = flat[i] & bent[i];
  return lock;
}
let was = 0;
let now = 0;
for (const mesh of doc.getRoot().listMeshes())
  for (const p of mesh.listPrimitives()) {
    const index = p.getIndices();
    const ix = Uint32Array.from(index.getArray());
    was += ix.length / 3;
    now += ix.length / 3;
    const id = p.getMaterial()?.getName() ?? '';
    if (bends.has(mesh) || ix.length < 90 || shiny(id) || close.test(id)) continue;
    const at = p.getAttribute('POSITION').getArray();
    const n = at.length / 3;
    const parts = Object.keys(WEIGHT)
      .map(k => [k, p.getAttribute(k)])
      .filter(([, a]) => a);
    const wide = parts.reduce((s, [, a]) => s + a.getElementSize(), 0);
    const all = new Float32Array(n * wide);
    const weights = [];
    const free = loose.test(id);
    let o = 0;
    for (const [k, a] of parts) {
      const v = a.getArray();
      const w = a.getElementSize();
      for (let i = 0; i < n; i++) for (let c = 0; c < w; c++) all[i * wide + o + c] = v[i * w + c];
      for (let c = 0; c < w; c++) weights.push(WEIGHT[k] / (free && k === 'NORMAL' ? 5 : 1));
      o += w;
    }
    const [out] = MeshoptSimplifier.simplifyWithAttributes(
      ix,
      at,
      3,
      all,
      wide,
      weights,
      free ? null : rims(ix, at, p.getAttribute('NORMAL').getArray()),
      0,
      free ? LOOSE : NEAR,
      free ? ['ErrorAbsolute'] : ['ErrorAbsolute', 'LockBorder'],
    );
    if (!out.length) continue;
    now += (out.length - ix.length) / 3;
    p.setIndices(doc.createAccessor().setType('SCALAR').setArray(out).setBuffer(index.getBuffer()));
  }
await doc.transform(
  prune({ keepAttributes: true, keepLeaves: true, keepExtras: true }),
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
);
// Small things that visitors can take are joined with others until somebody does (web/src/engine/small.ts). Their triangles are put side by side here, and their points too, so that
// a list of how many each has is all the browser needs to cut one out: "cuts" holds the names, and for every material the number of triangles of each.
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  const { pieces: ids } = node.getExtras();
  if (!mesh || !ids || !/-dynamic-loose/.test(node.getName())) continue;
  const names = ids.split(' ');
  const counts = mesh.listPrimitives().map(p => {
    const ix = p.getIndices().getArray();
    const of = p.getAttribute('_PIECE').getArray();
    const lists = names.map(() => []);
    for (let i = 0; i < ix.length; i += 3) lists[Math.round(of[ix[i]]) - 1].push(ix[i], ix[i + 1], ix[i + 2]);
    const all = lists.flat();
    const name = new Map();
    const order = [];
    for (const v of all)
      if (!name.has(v)) {
        name.set(v, order.length);
        order.push(v);
      }
    for (const n of p.listSemantics()) {
      const a = p.getAttribute(n);
      const w = a.getElementSize();
      const old = a.getArray();
      const to = new old.constructor(order.length * w);
      order.forEach((v, i) => {
        for (let c = 0; c < w; c++) to[i * w + c] = old[v * w + c];
      });
      p.setAttribute(
        n,
        doc
          .createAccessor()
          .setType(a.getType())
          .setArray(to)
          .setNormalized(a.getNormalized())
          .setBuffer(a.getBuffer()),
      );
    }
    const to = new (order.length > 65535 ? Uint32Array : Uint16Array)(all.length);
    all.forEach((v, i) => {
      to[i] = name.get(v);
    });
    p.setIndices(doc.createAccessor().setType('SCALAR').setArray(to).setBuffer(p.getIndices().getBuffer()));
    return lists.map(l => l.length / 3);
  });
  node.setExtras({ ...node.getExtras(), cuts: [ids, ...counts] });
}
await doc.transform(prune({ keepAttributes: true, keepLeaves: true, keepExtras: true }));
// Which piece of furniture every point came from goes into a file of its own, for moving furniture in development (web/src/dev/furniture.ts).
const pieces = {};
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  const { pieces: ids, ...rest } = node.getExtras();
  if (!mesh || !ids) continue;
  node.setExtras(rest);
  pieces[node.getName()] = {
    ids: ids.split(' '),
    parts: mesh.listPrimitives().map(p => {
      const a = p.getAttribute('_PIECE');
      return a ? Buffer.from(Uint16Array.from(a.getArray(), Math.round).buffer).toString('base64') : '';
    }),
  };
}
for (const mesh of doc.getRoot().listMeshes()) {
  const { pieces: _, ...rest } = mesh.getExtras();
  mesh.setExtras(rest);
  for (const p of mesh.listPrimitives()) {
    const a = p.getAttribute('_PIECE');
    if (a) {
      p.setAttribute('_PIECE', null);
      if (!a.listParents().some(q => q.propertyType === 'Primitive')) a.dispose();
    }
  }
}
if (Object.keys(pieces).length && !yard) writeFileSync(to.replace(/\.glb$/, '.pieces'), JSON.stringify(pieces));
// meshoptimizer packs which corners belong together. It may turn triangles, so everything else goes by how they come out of it.
const prims = doc
  .getRoot()
  .listMeshes()
  .flatMap(m => m.listPrimitives());
const corners = new Uint32Array(prims.reduce((s, p) => s + p.getIndices().getCount(), 0));
let at = 0;
for (const p of prims) {
  corners.set(p.getIndices().getArray(), at);
  at += p.getIndices().getCount();
}
const index = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(corners.buffer), corners.length, 4);
MeshoptDecoder.decodeIndexBuffer(new Uint8Array(corners.buffer), corners.length, 4, index);
at = 0;
const surfaces = prims.map(p => ({
  index: corners.subarray(at, (at += p.getIndices().getCount())),
  points: p.getAttribute('POSITION').getCount(),
  parts: Object.fromEntries(
    p.listSemantics().map(k => {
      const a = p.getAttribute(k);
      const grid = gridOf(k, p.getMaterial()?.getName());
      if (!grid || a.getComponentType() !== 5126) throw new Error(`${k} needs a grid in tools/squeeze.mjs`);
      return [
        k,
        {
          size: a.getElementSize(),
          bits: Math.log2(grid),
          data: Int32Array.from(a.getArray(), v => Math.round(v * grid)),
        },
      ];
    }),
  ),
}));
const js = (await io.writeJSON(doc)).json;
delete js.accessors;
delete js.bufferViews;
delete js.buffers;
for (const m of js.meshes ?? [])
  for (const p of m.primitives) {
    delete p.indices;
    delete p.attributes;
  }
if (js.animations || js.skins || js.images) throw new Error('only shapes fit into this file');
const out = pack(js, surfaces, index);
writeFileSync(to, out);
const mb = n => (n / 1e6).toFixed(2);
console.log(
  `geometry ${mb(statSync(from).size)} MB, whole numbers ${mb(out.length)} MB, triangles ${Math.round(was / 1e3)} to ${Math.round(now / 1e3)} thousand`,
);
