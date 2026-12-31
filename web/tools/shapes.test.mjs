// Shapes and plants must come out of their files as they went in: the browser guesses along with the packer, and one wrong guess would tear the whole room.   node web/tools/shapes.test.mjs
import { MeshoptDecoder as D, MeshoptEncoder as E } from 'meshoptimizer';
import { glb, pack, unpack } from '../src/engine/meshcodec.ts';
import { packPlant, unpackPlant } from '../src/engine/plantcodec.ts';
await D.ready;
await E.ready;
let bad = 0;
const check = (n, ok) => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', n);
};
const read = (a, b, c, d) => D.decodeIndexBuffer(a, b, c, d);
let seed = 7;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
/** A bumpy sheet, cut along every fourth row, with its last point unused. */
function sheet(w, bits, wild) {
  const P = [];
  const N = [];
  const U = [];
  const ix = [];
  for (let y = 0; y < w; y++)
    for (let x = 0; x < w; x++)
      for (let twice = y % 4 === 3 ? 2 : 1; twice; twice--) {
        const z = Math.sin(x * 0.7) * Math.cos(y * 0.4) + (wild ? random() : 0);
        const n = [-Math.cos(x * 0.7), Math.sin(y * 0.4), 1];
        const l = Math.hypot(...n);
        P.push(x * 0.1, y * 0.1, z * 0.1);
        N.push(...n.map(v => v / l));
        U.push(x / w, y / w + (twice - 1) * 0.5);
      }
  const n = P.length / 3;
  for (let i = 0; i < n * 2; i++) {
    const a = Math.floor(random() * (n - 5));
    ix.push(a, a + 1, a + 2 + Math.floor(random() * 2));
  }
  const part = (a, size, b) => ({ size, bits: b, data: Int32Array.from(a, v => Math.round(v * 2 ** b)) });
  return {
    index: Uint32Array.from(ix),
    points: n,
    parts: {
      POSITION: part(P, 3, bits),
      NORMAL: part(N, 3, 7),
      TEXCOORD_0: part(U, 2, 11),
      TEXCOORD_1: part(
        U.map(() => 0),
        2,
        14,
      ),
      _SWAY: part(N, 3, 6),
    },
  };
}
const all = [sheet(9, 14), sheet(30, 14, true), sheet(3, 9)];
const corners = Uint32Array.from(all.flatMap(s => [...s.index]));
const index = E.encodeIndexBuffer(new Uint8Array(corners.buffer), corners.length, 4);
read(new Uint8Array(corners.buffer), corners.length, 4, index);
let at = 0;
for (const s of all) s.index = corners.slice(at, (at += s.index.length));
const js = { asset: { version: '2.0' }, meshes: [{ primitives: [{ material: 0 }, {}] }, { primitives: [{}] }] };
const was = structuredClone(all);
const got = unpack(pack(js, all, index), read);
const same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
check(
  'shapes come back exactly',
  got.surfaces.length === 3 &&
    got.surfaces.every(
      (s, i) =>
        same(s.index, was[i].index) && Object.entries(was[i].parts).every(([k, p]) => same(s.parts[k].data, p.data)),
    ),
);
const file = new DataView(glb(got.head, got.surfaces));
check(
  'as a glTF file',
  file.getUint32(0, true) === 0x46546c67 &&
    file.getUint32(8, true) === file.byteLength &&
    got.head.accessors.length === 18 &&
    got.head.meshes[0].primitives[0].material === 0,
);
for (const branches of [5, 400]) {
  // twigs that share branches, and twigs that do not
  const n = 500;
  const turn = Array.from({ length: n }, () => {
    const q = [0, 0, 0, 0].map(() => random() - 0.5);
    const l = Math.hypot(...q);
    return q.map(v => v / l);
  });
  const f = (size, make) => ({
    size,
    data: Float32Array.from({ length: n * size }, (_, i) => make(Math.floor(i / size), i % size)),
  });
  const s = all[2];
  const list = {
    'b0.lod0.index': { size: 1, data: s.index },
    'b0.lod0.position': { size: 3, data: Float32Array.from(s.parts.POSITION.data, v => v / 512) },
    'b0.lod0.color': { size: 3, data: Float32Array.from({ length: s.points * 3 }, random) },
    'b0.offset': f(3, () => random() * 9 - 4),
    'b0.turn': f(4, (i, c) => turn[i][c]),
    'b0.flex': f(4, (i, c) => (c % 2 ? (((i % branches) * 7) % 100) / 100 : random())),
    'b0.look': f(4, (_, c) => (c ? random() : 1)),
  };
  const back = unpackPlant(
    packPlant(list, ['b0'], true, { pack: (i, c, z) => E.encodeIndexBuffer(i, c, z), read }),
    read,
  );
  const off = { position: 0.0003, color: 0.003, offset: 0.0026, flex: 0.003, look: 0.01 };
  check(
    `a plant with ${branches} branches comes back`,
    Object.entries(off).every(([k, most]) => {
      const key = Object.keys(list).find(q => q.endsWith(`.${k}`));
      return (
        list[key].data.length === back[key].data.length &&
        list[key].data.every((v, i) => Math.abs(v - back[key].data[i]) <= most)
      );
    }) && turn.every((q, i) => Math.abs(q.reduce((d, v, c) => d + v * back['b0.turn'].data[i * 4 + c], 0)) > 0.9995),
  );
}
process.exit(bad ? 1 : 0);
