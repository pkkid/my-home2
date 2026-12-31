// Where the triangles of the packed house are: node web/tools/triangles.mjs [--top 40] [--rooms kitchen,hall] [--pack folder] [--materials]
// Lists every room, and the assets with the most triangles in all their places together. Grown plants, the lawn, and people are not in it.
// The light maps behind an asset have to be baked again when its shape changes. The number is how many of its triangles are in each.
// --raw: from the room builds before packing, which also know the pieces outdoors.
// --materials: also what they are made of. The points of joined shapes know their piece from pieces.json, which pack.py writes.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { glb, unpack } from '../src/engine/meshcodec.ts';
import { unlzma } from '../src/engine/lzma.ts';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
const args = process.argv.slice(2);
const take = f => {
  const i = args.indexOf(f);
  return i < 0 ? '' : args.splice(i, 2)[1];
};
const root = new URL('../../', import.meta.url).pathname;
const json = f => JSON.parse(readFileSync(f));
const top = +(take('--top') || 40);
const rooms = take('--rooms').split(',').filter(Boolean);
const pack = take('--pack') || `${root}build/pack`;
const mats = args.includes('--materials');
const raw = args.includes('--raw');
const asset = {};
const learn = q => {
  if (Array.isArray(q)) q.forEach(learn);
  else if (q && typeof q === 'object') {
    if (q.id && q.asset) asset[q.id] = q.asset;
    Object.values(q).forEach(learn);
  }
};
for (const f of readdirSync(`${root}house/layout`)) {
  const l = json(`${root}house/layout/${f}`);
  learn(l);
  for (const a of l.art ?? []) asset[a.id] = `art-${a.id}`;
}
learn(json(`${root}house/lights.json`));
Object.assign(asset, json(`${root}rooms/house/scene.json`).openings);
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const open = f => {
  if (readFileSync(f).toString('latin1', 0, 4) !== 'LZM0')
    throw new Error(`${f} is from before the last change of pack.py: pack the house again`);
  const { head, surfaces } = unpack(unlzma(readFileSync(f)), (to, n, size, from) =>
    MeshoptDecoder.decodeIndexBuffer(to, n, size, from),
  );
  return new Uint8Array(glb(head, surfaces));
};
const all = new Map();
const byRoom = [];
for (const room of readdirSync(`${pack}/house`)
  .filter(f => f.endsWith('.mesh'))
  .map(f => f.slice(0, -5))) {
  if (rooms.length && !rooms.includes(room)) continue;
  const doc = await io.readBinary(
    raw ? new Uint8Array(readFileSync(`${root}build/house/${room}/room.glb`)) : open(`${pack}/house/${room}.mesh`),
  );
  const side = `${root}build/house/${room}/pieces.json`;
  const pieces = !raw && existsSync(side) ? json(side) : {};
  let sum = 0;
  for (const node of doc.getRoot().listNodes())
    node
      .getMesh()
      ?.listPrimitives()
      .forEach((p, k) => {
        const ix = p.getIndices().getArray();
        const name = node.getExtras().name ?? node.getName();
        const q = pieces[node.getName()];
        const own = p.getAttribute('_PIECE')?.getArray();
        const at =
          own ?? (q?.parts[k] ? new Uint16Array(Uint8Array.from(Buffer.from(q.parts[k], 'base64')).buffer) : null);
        const m = p.getMaterial()?.getName();
        const names = (node.getExtras().pieces ?? '').split(' ');
        sum += ix.length / 3;
        for (let i = 0; i < ix.length; i += 3) {
          const id = at ? ((q?.ids ?? names)[Math.round(at[ix[i]]) - 1] ?? '?') : name.split('/')[0];
          const a = asset[id] ?? id;
          let e = all.get(a);
          if (!e) all.set(a, (e = { n: 0, ids: new Set(), rooms: new Set(), mats: new Map(), maps: new Map() }));
          const map = node.getExtras().atlas;
          if (map) e.maps.set(map, (e.maps.get(map) ?? 0) + 1);
          e.n++;
          e.ids.add(id);
          e.rooms.add(room);
          e.mats.set(m, (e.mats.get(m) ?? 0) + 1);
        }
      });
  byRoom.push([room, sum]);
}
byRoom.sort((a, b) => b[1] - a[1]);
for (const [r, n] of byRoom) console.log(r.padEnd(18), String(n).padStart(8));
console.log('all'.padEnd(18), String(byRoom.reduce((s, r) => s + r[1], 0)).padStart(8), '\n');
for (const [a, e] of [...all].sort((a, b) => b[1].n - a[1].n).slice(0, top)) {
  console.log(
    a.padEnd(36),
    String(e.n).padStart(7),
    `in ${e.ids.size} places`.padEnd(14),
    [...e.rooms].join(' ') + (e.maps.size ? `   light maps: ${[...e.maps].map(q => q.join(' ')).join(', ')}` : ''),
  );
  if (mats)
    console.log(
      '      ' +
        [...e.mats]
          .sort((a, b) => b[1] - a[1])
          .slice(0, 5)
          .map(([m, n]) => `${m} ${n}`)
          .join(', '),
    );
}
