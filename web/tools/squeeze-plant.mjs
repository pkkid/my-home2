// Makes grown plants small for the browser: node tools/squeeze-plant.mjs <out dir> <in dir with plant.json> <plant.bin> [<out dir> <in dir> <plant.bin> ...]
// Writes plant.json and plant.raw, which pack.py packs once more into plant.bin. What is in there: src/engine/plantcodec.ts.
import { MeshoptDecoder as D, MeshoptEncoder as E, MeshoptSimplifier as S } from 'meshoptimizer';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { packPlant } from '../src/engine/plantcodec.ts';
await D.ready;
await E.ready;
await S.ready;
const TYPES = {
  float32: Float32Array,
  uint32: Uint32Array,
  uint16: Uint16Array,
  int16: Int16Array,
  int8: Int8Array,
  uint8: Uint8Array,
};

const jobs = process.argv.slice(2);
let before = 0;
let after = 0;
const encode = {
  pack: (i, n, size) => E.encodeIndexBuffer(i, n, size),
  read: (to, n, size, from) => D.decodeIndexBuffer(to, n, size, from),
};
for (let j = 0; j < jobs.length; j += 3) {
  const [out, from, bin] = jobs.slice(j, j + 3);
  const info = JSON.parse(readFileSync(`${from}/plant.json`));
  const file = readFileSync(bin);
  const blob = file.buffer.slice(file.byteOffset, file.byteOffset + file.length);
  const tall = info.height > 4;
  const list = {};
  for (const [k, a] of Object.entries(info.arrays)) {
    if (/^b\d+\.open$/.test(k)) continue;
    const raw = new TYPES[a.type](blob, a.at, a.size * a.count);
    list[k] = { size: a.size, data: a.scale ? Float32Array.from(raw, v => v * a.scale) : raw };
  }
  for (const k of Object.keys(list).filter(k => k.endsWith('.index'))) {
    const base = k.slice(0, -6);
    const parts = Object.keys(list).filter(
      q => q.startsWith(`${base}.`) && q !== k && q.split('.').length === base.split('.').length + 1,
    );
    const at = list[`${base}.position`].data;
    const n = at.length / 3;
    let index = Uint32Array.from(list[k].data);
    if (base.startsWith('wood') && index.length > 300) {
      // thin twigs of wood have more sides than anybody can count
      const wide = parts
        .filter(q => !q.endsWith('position'))
        .map(q => ({ ...list[q], w: q.endsWith('normal') ? 0.004 : q.endsWith('uv') ? 0.06 : 0.01 }));
      const stride = wide.reduce((s, a) => s + a.size, 0);
      const all = new Float32Array(n * stride);
      let o = 0;
      for (const a of wide) {
        for (let i = 0; i < n; i++) for (let c = 0; c < a.size; c++) all[i * stride + o + c] = a.data[i * a.size + c];
        o += a.size;
      }
      index = S.simplifyWithAttributes(
        index,
        Float32Array.from(at),
        3,
        all,
        stride,
        wide.flatMap(a => Array(a.size).fill(a.w)),
        null,
        0,
        tall ? 0.002 : 0.0007,
        ['ErrorAbsolute'],
      )[0];
    }
    const [to, count] = E.reorderMesh(index, true, true); // the shape is the same, its points stand in an order that packs well
    for (const q of parts) {
      const { data, size } = list[q];
      const made = new Float32Array(count * size);
      for (let i = 0; i < n; i++)
        if (to[i] !== 0xffffffff) for (let c = 0; c < size; c++) made[to[i] * size + c] = data[i * size + c];
      list[q] = { data: made, size };
    }
    list[k] = { data: index, size: 1 };
  }
  const { arrays: _, ...rest } = info;
  const raw = packPlant(
    list,
    info.batches.map(b => b.name),
    tall,
    encode,
  );
  mkdirSync(out, { recursive: true });
  writeFileSync(`${out}/plant.raw`, raw);
  writeFileSync(`${out}/plant.json`, JSON.stringify(rest));
  before += file.length;
  after += raw.length;
}
console.log(`plants ${(before / 1e6).toFixed(1)} MB, as whole numbers ${(after / 1e6).toFixed(1)} MB`);
