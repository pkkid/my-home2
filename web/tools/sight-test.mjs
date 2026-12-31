// Checks that nothing is skipped that could be seen: every view is drawn twice, once with everything and once without what the engine
// thinks is hidden, and the two must match. One spot in every room and a few outdoors, or all with --every, --yard, or --room. node tools/sight-test.mjs [--webgl] [--every] [--yard] [--room id] [dir for pictures of differences]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync, writeFileSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const every = args.includes('--every') || args.includes('--yard') || args.includes('--room');
const room = args.includes('--room') ? args.splice(args.indexOf('--room'), 2)[1] : '';
const dir = args.find(a => !a.startsWith('--'));
if (dir) mkdirSync(dir, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'silent' });
await server.listen();
const { page, close } = await launch({ width: 960, height: 540, webgpu: !webgl, rush: false, args: ['--mute-audio'] });
page.on('pageerror', e => console.log('ERR', e.message));
await page.goto(
  `http://localhost:${server.httpServer.address().port}/?nostream&nogloss&quality=best&scene=house${webgl ? '&webgl' : ''}`,
);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
await page.evaluate(() => lab.rest);
const spots = await page.evaluate(
  async ([yard, every]) => {
    const { cameras, zones } = lab.world.cfg;
    const out = [];
    const put = (n, x, y, z, outdoors) => {
      cameras[n] = { eye: [x, y, z], target: [x + 1, y + 1, z], fov: 65, out: outdoors };
      out.push(n);
    };
    if (yard) {
      for (const [x, y] of [
        [-4, -9],
        [0, -4],
        [4, -8],
        [9, -3],
        [12, 5],
        [11, 12],
        [6, 14],
        [2.5, 13],
        [-3, 15],
        [-3, 22],
        [-9, 10],
        [-10, 2],
        [-11, 15],
        [-26, 14],
        [-34, -1],
        [-24, -9],
        [33, 15],
        [26, -8],
        [42, 5],
      ])
        put(`yard ${x} ${y}`, x, y, 1.6, true);
      for (const [x, y, z] of [
        [-3, 2.8, 8.1],
        [5.5, 2.8, 8.1],
        [-4.8, 11.2, 5.3],
        [-0.5, 9, 6],
        [2, 10.3, 4.3],
        [6.3, 7.5, 5.2],
        [-7, 0.2, 4.4],
        [-7, 6.2, 4.3],
        [8.5, 5.2, 6.3],
        [-11.5, 14, 4.9],
      ])
        put(`yard, on a roof ${x} ${y}`, x, y, z, true);
      return out;
    }
    // The stairs: a spot on every step, and one where the whole house once vanished. No plan of a floor covers all of them.
    put('stairs/noted', 0.924, 5.75, 2.445 + 1.65);
    if (!every)
      for (const [x, y, z] of [
        [0, -4, 1.6],
        [12, 5, 1.6],
        [-3, 15, 1.6],
        [-3, 2.8, 8.1],
      ])
        put(`yard ${x} ${y}`, x, y, z, true);
    const steps = new Set();
    const [lo, hi] = zones.hall.bounds;
    for (let f = lo[2]; f < hi[2] - 1.6; f += 0.15)
      for (let x = lo[0]; x < hi[0]; x += 0.15)
        for (let y = lo[1]; y < hi[1]; y += 0.15) {
          const g = lab.player.room(new lab.THREE.Vector3(x, f, -y));
          if (g === null || g < 0.08 || !zones.hall.floors.every(q => Math.abs(g - q.low) > 0.08)) continue;
          const k = g.toFixed(every ? 1 : 0);
          if (steps.has(k)) continue;
          steps.add(k);
          put(`stairs/${k}`, x, y, g + 1.65);
        }
    const inside = (p, x, y) => {
      let hit = false;
      for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
        const [ax, ay] = p[i];
        const [bx, by] = p[j];
        if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit;
      }
      return hit;
    };
    let seed = 7;
    const chance = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (const [n, z] of Object.entries(zones))
      if (z.indoor && !z.closet)
        z.floors.forEach((f, k) => {
          const xs = f.plan.map(p => p[0]);
          const ys = f.plan.map(p => p[1]);
          const lo = [Math.min(...xs), Math.min(...ys)];
          const hi = [Math.max(...xs), Math.max(...ys)];
          let got = 0;
          for (let i = 0; i < 200 && got < (every ? 4 : 1); i++) {
            const x = lo[0] + (hi[0] - lo[0]) * chance();
            const y = lo[1] + (hi[1] - lo[1]) * chance();
            if (
              [
                [0, 0],
                [0.3, 0],
                [-0.3, 0],
                [0, 0.3],
                [0, -0.3],
              ].every(([a, b]) => inside(f.plan, x + a, y + b)) &&
              lab.player.room(new lab.THREE.Vector3(x, f.low, -y)) !== null
            )
              put(`${n}/${k}-${got}`, x, y, f.low + (got++ % 2 ? 1.1 : 1.6));
          }
        });
    return out;
  },
  [args.includes('--yard'), every],
);
// 50 of 129,600 pixels: a mirror seen in another mirror shows a stored picture, which may differ a little.
let bad = 0;
let looks = 0;
// Wherever a visitor can stand indoors, the engine must know which room that is. Otherwise it takes the place for the yard and hides the house.
if (!args.includes('--yard')) {
  const lost = await page.evaluate(() => {
    const { world: w, player, THREE } = lab;
    const out = new Set();
    const at = new THREE.Vector3();
    const inside = (p, x, y) => {
      let hit = false;
      for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
        const [ax, ay] = p[i];
        const [bx, by] = p[j];
        if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit;
      }
      return hit;
    };
    const near = (q, x, y) =>
      q.floors.some(f =>
        [
          [0, 0],
          [0.2, 0],
          [-0.2, 0],
          [0, 0.2],
          [0, -0.2],
        ].some(([a, b]) => inside(f.plan, x + a, y + b)),
      ); // the box around an L-shaped room also holds a bit of the yard
    for (const [n, q] of Object.entries(w.cfg.zones))
      if (q.floors && n !== 'shed') {
        const [lo, hi] = q.bounds;
        const top = Math.max(...q.floors.map(f => f.high));
        for (let x = lo[0] + 0.05; x < hi[0]; x += 0.12)
          for (let y = lo[1] + 0.05; y < hi[1]; y += 0.12)
            if (near(q, x, y))
              for (let f = lo[2]; f < hi[2] - 1.6; f += 0.3) {
                const g = player.room(at.set(x, f, -y));
                if (g !== null && g > lo[2] - 0.05)
                  for (const e of [1.1, 1.65, 1.9])
                    if (g + e < top && !w.plan.roomAt(at.set(x, g + e, -y)))
                      out.add(`${n} at ${x.toFixed(1)} ${y.toFixed(1)}, eyes ${(g + e).toFixed(1)}`);
              }
      }
    return [...out];
  });
  looks++;
  if (lost.length) {
    bad++;
    console.log(
      `${lost.length} places indoors belong to no room, such as ${lost.filter((_, i) => i % Math.ceil(lost.length / 5) === 0).join('; ')}`,
    );
  }
}
for (const s of spots) {
  if (!s.startsWith(room)) continue;
  const r = await page.evaluate(
    async ([name, every]) => {
      const { world: w, renderer: R, camera: c, THREE } = lab;
      await lab.shot(name, lab.world.cfg.times.day ? 'day' : 'midday', []);
      const out = [];
      const W = 480;
      const H = 270;
      const rt = (lab.rt ??= new THREE.RenderTarget(W, H, {
        type: THREE.HalfFloatType,
        depthBuffer: true,
        samples: 0,
      }));
      const light = lab.output.exposure.value;
      /** Lets time pass. Only the last moment redraws the sun's shadows and the light. */
      const skip = n => {
        for (let i = 1; i <= n; i++) {
          w.sky.shadows.idle = i < n;
          w.update(1 / 60, c);
        }
      };
      const doors = w.openings.filter(o => o.cfg.door);
      const take = async whole => {
        w.view.whole = whole;
        R.setRenderTarget(rt);
        R.render(w.scene, c);
        R.setRenderTarget(null);
        const raw = await R.readRenderTargetPixelsAsync(rt, 0, 0, W, H);
        return Uint8Array.from(
          raw,
          v => 255 * Math.min(1, Math.max(0, THREE.DataUtils.fromHalfFloat(v) * light)) ** 0.45,
        );
      };
      for (const open of [false, true]) {
        if (open) {
          for (const o of doors) {
            o.target = 1;
            if (o.cfg.seconds) {
              o.t = 1;
              o.place();
            }
          }
          skip(70);
        }
        for (let k = every ? 0 : +open; k < 6; k += every ? 1 : 2)
          for (const tip of k % 2 ? [-0.35] : [0.1]) {
            c.rotation.set(tip, (k * Math.PI) / 3 + 0.3, 0, 'YXZ');
            c.updateMatrixWorld();
            w.update(0, c);
            await take(false);
            const a = await take(false);
            const b = await take(true);
            let n = 0;
            let m = 0;
            for (let i = 0; i < a.length; i += 4) {
              const d = Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2]));
              if (d > 40) n++;
              m = Math.max(m, d);
            }
            const who = [];
            if (n > 50) {
              // which things were skipped although they show
              const skipped = [];
              const plain = w.view.plain;
              w.view.whole = false;
              const drawn = new Set();
              w.view.plain = (o, q, cam, ...r) => {
                if (cam === c) drawn.add(o);
                return plain(o, q, cam, ...r);
              };
              R.setRenderTarget(rt);
              R.render(w.scene, c);
              w.view.whole = true;
              w.view.plain = (o, q, cam, ...r) => {
                if (cam === c && !drawn.has(o)) skipped.push(o);
                return plain(o, q, cam, ...r);
              };
              R.render(w.scene, c);
              R.setRenderTarget(null);
              let out = new Set(skipped);
              w.view.plain = (o, q, cam, ...r) => {
                if (cam !== c || !out.has(o)) plain(o, q, cam, ...r);
              };
              const differs = async some => {
                out = new Set(some);
                const q = await take(true);
                let n = 0;
                for (let i = 0; i < b.length; i += 4)
                  if (
                    Math.max(Math.abs(q[i] - b[i]), Math.abs(q[i + 1] - b[i + 1]), Math.abs(q[i + 2] - b[i + 2])) > 40
                  )
                    n++;
                return n;
              };
              const find = async some => {
                if (who.length > 5) return;
                const n = await differs(some);
                if (n < 12) return;
                if (some.length === 1) {
                  const [o] = some;
                  const z = o.userData.spot;
                  who.push(
                    `${o.userData.name ?? o.name ?? ''} ${o.parent?.name ?? ''} ${o.material.name} in ${z.zones} ${n} px, box ${[...z.box.min, ...z.box.max].map(v => v.toFixed(1))}`,
                  );
                  return;
                }
                const half = some.length >> 1;
                await find(some.slice(0, half));
                await find(some.slice(half));
              };
              await find(skipped);
              w.view.plain = plain;
            }
            out.push({ who, open, k, n, m, a: n > 50 ? [...a] : null, b: n > 50 ? [...b] : null });
          }
        if (open) {
          for (const o of doors) {
            o.target = o.cfg.start;
            if (o.cfg.seconds) {
              o.t = 0;
              o.place();
            }
          }
          skip(70);
        }
      }
      w.view.whole = false;
      return out;
    },
    [s, every],
  );
  for (const q of r) {
    looks++;
    if (!q.a) continue;
    bad++;
    console.log(`${s} turned ${q.k * 60} doors ${q.open ? 'open' : 'as they start'}: ${q.n} pixels differ`);
    for (const t of q.who) console.log('    ', t);
    if (dir)
      for (const k of ['a', 'b'])
        writeFileSync(
          `${dir}/${s.replace(/[ /]/g, '_')}-${q.k}-${+q.open}-${k === 'a' ? 'drawn' : 'whole'}.ppm`,
          Buffer.concat([Buffer.from('P6\n480 270\n255\n'), Buffer.from(q[k].filter((_, i) => i % 4 < 3))]),
        );
  }
}
// The pictures that reflections come from, all six sides of each.
if (!room || room === 'reflections')
  for (const [n, side, some, all] of await page.evaluate(async () => {
    const { world: w, renderer: R, THREE } = lab;
    const out = [];
    await lab.shot(Object.keys(w.cfg.cameras)[0], lab.world.cfg.times.day ? 'day' : 'midday', []);
    for (const p of new Set([...w.rooms.values()].map(r => r.probe))) {
      if (!p) continue;
      const light = [];
      for (const whole of [true, true, true, true, false, true]) {
        if (light.length > 11) light.splice(0, 6);
        w.view.whole = whole;
        w.view.seen = new Set(w.chunks.values());
        w.light.stale.clear();
        w.light.stale.set(p, { since: 0, turns: 1 });
        w.place();
        w.light.capture();
        for (let k = 0; k < 6; k++) {
          const v = await R.readRenderTargetPixelsAsync(p.cube, 0, 0, p.cube.width, p.cube.width, 0, k);
          let sum = 0;
          for (let i = 0; i < v.length; i += 4) sum += Math.min(4, THREE.DataUtils.fromHalfFloat(v[i + 1]));
          light.push((sum / v.length) * 4);
        }
      }
      for (let k = 0; k < 6; k++) out.push([p.name, k, light[k], light[k + 6]]);
    }
    w.view.whole = false;
    return out;
  })) {
    looks++;
    if (Math.abs(some - all) <= 0.03 * all + 1e-3) continue;
    bad++;
    console.log(`reflections of ${n}, side ${side}: light ${some.toFixed(4)}, should be ${all.toFixed(4)}`);
  }
console.log(`${looks} views, ${bad} with something missing`);
await close();
await server.close();
process.exit(bad ? 1 : 0);
