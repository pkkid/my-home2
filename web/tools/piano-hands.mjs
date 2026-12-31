// How well the hands at the piano reach their keys, for all songs from start to end, without a browser. Prints the distance of the fingertips from the middle of their keys, in mm.
//   node tools/piano-hands.mjs [worst]      worst: also list the notes with the largest distance
import { readFileSync } from 'node:fs';
import { createServer } from 'vite';
const list = process.argv.includes('worst');
const server = await createServer({
  server: { middlewareMode: true, hmr: false, ws: false, watch: null },
  appType: 'custom',
  logLevel: 'error',
});
const bin = readFileSync(new URL('../src/piano/hand.bin', import.meta.url));
globalThis.fetch = async () => ({
  ok: true,
  arrayBuffer: async () => bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.length),
});
globalThis.self ??= globalThis;
let bad = 0;
try {
  const { Pianist, down } = await server.ssrLoadModule('/src/engine/pianist.ts');
  const { KEY } = await server.ssrLoadModule('/src/engine/piano-keys.ts');
  const { default: data } = await server.ssrLoadModule('/src/piano/songs.json');
  const p = await Pianist.make(async () => null);
  for (const h of p.hands) h.skin = () => {};
  for (const s of data.songs) {
    const notes = [[], []];
    for (let i = 0; i < s.notes.length; i += 6) {
      const [t, up, , midi, , who] = s.notes.slice(i, i + 6);
      notes[who >> 3].push({ t: t / 1000, up: (t + up) / 1000, finger: who & 7, key: KEY.get(midi), side: who >> 3 });
    }
    const ways = s.hands.map(w => w.map(([t, x, b]) => [t / 1000, x / 1e4, b / 100]));
    const side = [];
    const deep = [];
    const worst = new Map();
    for (let t = -1.5; t < s.length; t += 1 / 60) {
      p.play(
        1 / 60,
        t,
        ways,
        notes,
        [0, 1].map(h => {
          const i = notes[h].findIndex(n => n.up > t - 3);
          return i < 0 ? notes[h].length : i;
        }),
        1,
        true,
      );
      p.hands.forEach((h, k) => {
        for (const n of notes[k])
          if (n.finger && t > n.t + 0.03 && t < n.up - 0.03) {
            const [x, , z] = h.tip(n.finger);
            const dx = Math.abs(x - n.key.x) * 1000;
            const dz = Math.abs(z - (0.745 + 0.0085 + (n.key.black ? 0.0118 : 0) - 0.0095 * down(n, t))) * 1000;
            side.push(dx);
            deep.push(dz);
            if (dx > (worst.get(n) ?? 0)) worst.set(n, dx);
          }
      });
    }
    const q = l => {
      l.sort((a, b) => a - b);
      return [0.5, 0.95, 0.99, 1].map(f => l[Math.min(l.length - 1, Math.floor(f * l.length))].toFixed(1)).join(', ');
    };
    if (side[Math.floor(side.length * 0.95)] > 13) bad++;
    console.log(`${s.title}: beside ${q(side)}   above or below ${q(deep)}   (middle, 95 %, 99 %, worst)`);
    if (list)
      for (const [n, d] of [...worst].sort((a, b) => b[1] - a[1]).slice(0, 12))
        console.log(
          `   ${d.toFixed(0)} mm: ${n.side ? 'right' : 'left'} finger ${n.finger}, key ${n.key.midi}, ${n.t.toFixed(2)} to ${n.up.toFixed(2)} s`,
        );
  }
} finally {
  await server.close();
}
process.exit(bad ? 1 : 0);
