// Checks the grips that are worked out in the page (digits.ts): whether the fingers of the largest and the smallest hand really touch what they hold.   node web/tools/grips.test.mjs [--all]
import * as THREE from 'three/webgpu';
import { existsSync, readFileSync } from 'node:fs';
import { digits, touch } from '../src/engine/digits.ts';
import { GRIPS } from '../src/engine/duet.ts';
let bad = 0;
const check = (n, ok, info = '') => {
  if (!ok) bad++;
  if (!ok || process.argv.includes('--all')) console.log(ok ? 'ok  ' : 'FAIL', n, info);
};
const dir = `${import.meta.dirname}/../public/data/people`;
const NAMES = ['thumb', 'index', 'middle', 'ring', 'little'];
const KIND = { '<u2': Uint16Array, '<i2': Int16Array, '|i1': Int8Array, '|u1': Uint8Array };
for (const who of ['person-a', 'person-b', 'person-c', 'person-d']) {
  if (!existsSync(`${dir}/${who}.glb`)) {
    console.log('no packed people here');
    break;
  }
  const glb = readFileSync(`${dir}/${who}.glb`);
  const n = glb.readUInt32LE(12);
  const j = JSON.parse(glb.subarray(20, 20 + n));
  const bin = readFileSync(`${dir}/arms/${who}.bin`);
  const data = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.length);
  const m = bin.readUInt32LE(0);
  const h = JSON.parse(bin.subarray(4, 4 + m));
  const at = ([from, size, kind]) => new KIND[kind](data, 4 + m + from, size);
  const shape = { step: h.step, bones: h.bones, grips: new Map(Object.entries(h.grips)), get: k => at(h[k]) };
  const node = b => j.nodes.find(q => q.name === `${b}_r`);
  const world = b => {
    let i = j.nodes.findIndex(q => q.name === `${b}_r`);
    let out = new THREE.Matrix4();
    while (i >= 0) {
      const q = j.nodes[i];
      if (/^person/.test(q.name)) break;
      out.premultiply(
        new THREE.Matrix4().compose(
          new THREE.Vector3(...(q.translation ?? [0, 0, 0])),
          new THREE.Quaternion(...(q.rotation ?? [0, 0, 0, 1])),
          new THREE.Vector3(1, 1, 1),
        ),
      );
      i = j.nodes.findIndex(p => p.children?.includes(i));
    }
    return out;
  };
  const hands = digits(
    shape,
    b => new THREE.Vector3(...node(b).translation),
    b => world(b).invert(),
    NAMES,
  );
  check(
    `${who}: finger pads are where a nail is not`,
    hands.pad.every(p => p.y > 0.008 && p.y < 0.03 && Math.hypot(p.x, p.z) > 0.003 && Math.hypot(p.x, p.z) < 0.014),
    JSON.stringify(hands.pad.map(p => p.toArray().map(x => +(x * 1000).toFixed(1)))),
  );
  for (const [name, t] of Object.entries(GRIPS)) {
    const g = touch(shape, hands, t);
    const far = g.off.map(o => +(o * 1000).toFixed(1));
    check(
      `${who}: ${name}`,
      g.off.every((o, d) => o < (name.startsWith('chord') && !d ? 0.01 : 0.007)),
      `mm away: ${far}`,
    );
  }
}
if (bad) process.exit(1);
