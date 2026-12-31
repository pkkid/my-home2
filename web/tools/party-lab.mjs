// Gets the headset and its shelf ready for lab/party.html: node tools/party-lab.mjs   (after building the assets with pipeline/run.sh asset <id>)
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
const root = resolve(import.meta.dirname, '../..');
const to = `${root}/build/pack/lab`;
const ASSETS = [
  'vr-headset-white',
  'vr-controller-white',
  'vr-controller-white-left',
  'tv-console-barn',
  'media-box-dark',
  'books-row-three',
];
const all = {};
mkdirSync(to, { recursive: true });
for (const a of ASSETS) {
  const b = readFileSync(`${root}/build/assets/${a}/asset.glb`);
  const j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString());
  writeFileSync(`${to}/${a}.glb`, b);
  for (const { name } of j.materials) {
    const m = JSON.parse(readFileSync(`${root}/materials/${name}/material.json`, 'utf8'));
    const files = {};
    for (const k of ['color', 'normal', 'roughness'])
      if (m.files?.[k]) {
        files[k] = `${name}-${m.files[k]}`;
        copyFileSync(`${root}/materials/${name}/${m.files[k]}`, `${to}/${files[k]}`);
      }
    all[name] = {
      color: m.color,
      dyed: m.dyed,
      roughness: m.roughness,
      metallic: m.metallic,
      normal: m.normal_strength,
      size: m.size_m,
      files,
    };
  }
}
writeFileSync(`${to}/materials.json`, JSON.stringify(all));
console.log(to, Object.keys(all).length, 'materials');
