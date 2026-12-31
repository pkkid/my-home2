// The poses for hiding, with real keys in the finished house: lying down with C, crawling under the beds, X from pose to pose, walls, corners, and what another visitor sees.
//   node tools/poses-test.mjs [--webgl] [picture folder]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync, readFileSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const dir = args.find(a => !a.startsWith('--'));
if (dir) mkdirSync(dir, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1280, height: 720, webgpu: !webgl, args: ['--mute-audio'] });
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
const run = (f, a) => page.evaluate(f, a);
const step = s => run(s => lab.step(s), s);
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 500)));
const part = async (name, f) => {
  try {
    await f();
  } catch (e) {
    check(name, false, String(e.stack ?? e).slice(0, 500));
  }
};
const state = () =>
  run(() => {
    const p = lab.player;
    return {
      posture: p.posture,
      tall: +p.tall.toFixed(2),
      up: p.tall === p.high,
      ducks: p.ducks,
      at: [p.feet.x, -p.feet.z, p.feet.y].map(v => +v.toFixed(2)),
      facing: +(p.facing * 57.3).toFixed(0),
    };
  });
const go = async (at, to) => {
  await run(
    async ([a, b]) => {
      const V = p => new lab.THREE.Vector3(p[0], p[2], -p[1]);
      await lab.world.loading.visit(V(a));
      lab.player.place(V(a), V(b));
      lab.step(0.3);
    },
    [at, to],
  );
};
const hold = async (key, s) => {
  await page.keyboard.down(key);
  await step(s);
  await page.keyboard.up(key);
  await step(0.05);
};
const lie = async () => {
  await page.keyboard.down('KeyC');
  await new Promise(r => setTimeout(r, 1120));
  await page.keyboard.up('KeyC');
  await step(1.3);
};
/** A picture of the own character from outside, or what the visitor sees. */
const shot = async (name, from) => {
  if (!dir) return;
  await run(async from => {
    const { world: w, camera: c, THREE } = lab;
    const me = w.crowd.me;
    const near = c.layers.mask;
    const was = [c.position.clone(), c.quaternion.clone()];
    if (from) {
      me.own(false);
      c.layers.set(0);
      const p = lab.player;
      const a = p.facing;
      const r = ([ahead, left, up]) =>
        new THREE.Vector3(
          p.feet.x - Math.sin(a) * ahead - Math.cos(a) * left,
          p.feet.y + up,
          p.feet.z - Math.cos(a) * ahead + Math.sin(a) * left,
        );
      c.position.copy(r(from.slice(0, 3)));
      c.lookAt(r(from.slice(3)));
      c.updateMatrixWorld();
    }
    lab.output.exposure.value = w.light.exposureAt(c.position);
    for (let i = 0; i < 4; i++) {
      w.update(0.001, c);
      lab.draw();
      await new Promise(r => requestAnimationFrame(r));
    }
    me.own(true);
    c.layers.mask = near;
    c.position.copy(was[0]);
    c.quaternion.copy(was[1]);
  }, from ?? null);
  await page.screenshot({ path: `${dir}/${name}.png` });
};
try {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/?nostream&scene=house&person=3${webgl ? '&webgl' : ''}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const failed = await run(() => window.labError);
  if (failed) throw new Error(failed);
  await run(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await run(() => {
    document.body.classList.add('shot');
    lab.world.day.setTime('day', true);
  });
  for (let i = 0; i < 100 && !(await run(() => !!lab.world.crowd.me)); i++) await new Promise(r => setTimeout(r, 200));
  // On the lawn, with room all around
  const lawn = [-6.5, -6, 1.5];
  await part('lawn', async () => {
    await go(lawn, [-6.5, -12, 1.5]);
    await page.keyboard.press('KeyC');
    await step(0.4);
    check('a tap on C only ducks', !(await state()).posture && (await state()).ducks, JSON.stringify(await state()));
    await page.keyboard.press('KeyC');
    await step(1);
    await lie();
    let s = await state();
    check('holding C lies down', s.posture === 'tummy' && s.tall < 0.3, JSON.stringify(s));
    await shot('tummy', [1.2, 1.9, 1.0, -0.5, 0, 0.2]);
    const eyes = await run(() => {
      const e = lab.world.crowd.me.eyes();
      const p = lab.player;
      return [Math.hypot(e.x - p.feet.x, e.z - p.feet.z), e.y - p.feet.y];
    });
    check(
      'the eyes of the character are where the visitor looks from',
      eyes[0] < 0.06 && Math.abs(eyes[1] - 0.27) < 0.1,
      eyes.map(v => v.toFixed(2)).join(),
    );
    const a = s.at;
    await page.keyboard.down('KeyW');
    await step(1.55);
    await shot('crawl', [1.2, 1.9, 1.0, -0.5, 0, 0.2]);
    await step(0.45);
    await page.keyboard.up('KeyW');
    s = await state();
    const far = Math.hypot(s.at[0] - a[0], s.at[1] - a[1]);
    check(
      'and crawls slowly',
      s.posture === 'tummy' && far > 0.6 && far < 1.15,
      `${(far / 2).toFixed(2)} meters a second`,
    );
    await page.keyboard.press('Space');
    await step(1.5);
    s = await state();
    check('Space gets up', !s.posture && s.up, JSON.stringify(s));
    const seen = [];
    for (let i = 0; i < 6; i++) {
      await page.keyboard.press('KeyX');
      await step(1.3);
      s = await state();
      seen.push(s.posture);
      if (i < 5 && s.posture) await shot(`lawn-${s.posture}`, [2.6, 1.6, 1.1, 0, 0, 0.6]);
    }
    check(
      'X goes through the poses there is room for, and around again',
      ['ball', 'side', 'supine', 'tummy', 'tree', 'ball'].join() === seen.join(),
      seen.join(),
    );
    await hold('KeyW', 0.8);
    await step(1);
    s = await state();
    check('a step ends it', !s.posture && s.up, JSON.stringify(s));
  });
  // Under the beds: from every side, straight ahead until something stops them. Hidden means that head and feet are both below the bed
  for (const item of ['bedroom-a-bed', 'bedroom-b-bed'])
    await part(item, async () => {
      const {
        position: [px, py],
        size,
        rotation,
      } = JSON.parse(readFileSync(new URL(`../../house/layout/${item.slice(0, 9)}.json`, import.meta.url))).items.find(
        i => i.id === item,
      );
      const [w, l] = rotation % 180 ? [size[1], size[0]] : size;
      const below = ([x, y]) => Math.abs(x - px) < w / 2 && Math.abs(y - py) < l / 2;
      const bed = await run(item => {
        const s = lab.world.cfg.seats.filter(s => s.item === item && s.lying);
        const z = s[0].stand[2];
        return {
          mid: [0, 1].map(k => s.reduce((a, q) => a + q.eye[k] + q.way[k] * 0.55, 0) / s.length),
          z,
          way: s[0].way,
        };
      }, item);
      const gap = await run(({ mid, z }) => {
        const { THREE, world } = lab;
        const out = [];
        for (let x = -0.6; x <= 0.61; x += 0.2)
          for (let y = -0.6; y <= 0.61; y += 0.2) {
            const r = new THREE.Ray(new THREE.Vector3(mid[0] + x, z + 0.02, -(mid[1] + y)), new THREE.Vector3(0, 1, 0));
            let d = 9;
            for (const q of world.solids)
              if (!q.object) {
                const h = q.bvh.raycastFirst(r, THREE.DoubleSide);
                if (h) d = Math.min(d, h.distance);
              }
            out.push(d);
          }
        out.sort((a, b) => a - b);
        return [out[0], out[out.length >> 1], out.at(-1)].map(v => +v.toFixed(2));
      }, bed);
      console.log(`     ${item}: free below it, least, middle, most:`, gap.join(' '));
      let best = null;
      for (let k = 0; k < 8 && !best; k++) {
        const a = (k * Math.PI) / 4;
        const from = [bed.mid[0] + Math.sin(a) * 1.75, bed.mid[1] + Math.cos(a) * 1.75, bed.z + 1.65];
        const ok = await run(
          async ([f, t]) => {
            const V = p => new lab.THREE.Vector3(p[0], p[2], -p[1]);
            await lab.world.loading.visit(V(f));
            const y = lab.player.room(V([f[0], f[1], f[2] - 1.65]));
            if (y === null) return false;
            lab.player.place(V(f), V(t));
            lab.step(0.3);
            return true;
          },
          [from, [...bed.mid, bed.z + 1.2]],
        );
        if (!ok) continue;
        await lie();
        const s0 = await state();
        if (s0.posture !== 'tummy') continue;
        await run(([x, y]) => {
          const p = lab.player;
          p.swung = null;
          p.yaw = Math.atan2(-(x - p.feet.x), -(-y - p.feet.z));
        }, bed.mid);
        await hold('KeyW', 5);
        const s = await state();
        const a1 = s.facing / 57.3;
        const feet = [s.at[0] + Math.sin(a1) * 1.45, s.at[1] - Math.cos(a1) * 1.45];
        const head = below(s.at);
        const all = head && below(feet);
        console.log(
          `     from ${k * 45} degrees: head ${head ? 'below' : 'outside'}, feet ${below(feet) ? 'below' : 'outside'}`,
          JSON.stringify(s),
        );
        if (all) best = s;
      }
      check(`${item}: somebody can hide under it`, !!best);
      if (!best) return;
      await shot(`${item}-under`);
      await shot(`${item}-beside`, [0.6, 2.2, 0.5, -0.3, 0, 0.2]);
      await page.keyboard.press('Space');
      await step(1);
      let s = await state();
      check('nobody gets up below a bed', s.posture === 'tummy', JSON.stringify(s));
      await page.keyboard.press('KeyX');
      await step(1);
      s = await state();
      check(
        'other flat poses work there',
        ['side', 'supine', 'tummy'].includes(s.posture) && s.tall < 0.4,
        JSON.stringify(s),
      );
      if (s.posture !== 'tummy') {
        await hold('KeyW', 0.5);
        s = await state();
        check('and a walking key crawls on', s.posture === 'tummy', JSON.stringify(s));
      }
      let out = false;
      for (let k = 0; k < 10 && !out; k++) {
        await run(k => {
          lab.player.yaw += k ? 0.9 : 0;
        }, k);
        await hold(k ? 'KeyW' : 'KeyS', 5);
        await page.keyboard.press('Space');
        await step(1.4);
        out = (await state()).up;
        const s = await state();
        if (!out && !s.posture && !s.ducks) await lie();
      }
      check('and out again', out, JSON.stringify(await state()));
    });
  // Walls and corners of the hall and the bedroom
  await part('walls', async () => {
    const found = {};
    for (const room of ['bedroom-b', 'office', 'loft', 'dining', 'foyer', 'kitchen']) {
      const spots = await run(room => {
        const q = lab.world.cfg.zones[room];
        if (!q?.floors) return [];
        const f = q.floors[0];
        const out = [];
        for (let i = 0; i < 400 && out.length < 12; i++) {
          const V = lab.THREE.Vector3;
          const p = new V(lab.player.feet.x, f.low, 0);
          const c = Object.keys(lab.world.cfg.cameras).find(c => c === `go-${room}`);
          const e = lab.world.cfg.cameras[c];
          if (!e) return [];
          const eye = e.eye ?? e.position ?? e.at;
          if (!eye) return [JSON.stringify(e)];
          p.set(eye[0] + Math.sin(i * 12.9) * 2.4, f.low, -(eye[1] + Math.sin(i * 78.2) * 2.4));
          const y = lab.player.room(p);
          if (y !== null && lab.world.plan.roomAt(p.clone().setY(y + 1.6))?.name === room)
            out.push([p.x, -p.z, y + 1.65]);
        }
        return out;
      }, room);
      if (typeof spots[0] === 'string') {
        console.log('     camera:', spots[0]);
        break;
      }
      for (const at of spots)
        for (const a of [0, 1.57, 3.14, 4.71]) {
          await run(
            async ([at, a]) => {
              const V = lab.THREE.Vector3;
              lab.player.place(new V(at[0], at[2], -at[1]), new V(at[0] - Math.sin(a), at[2], -at[1] - Math.cos(a)));
              lab.step(0.02);
            },
            [at, a],
          );
          for (const p of ['wall', 'peek'])
            if ((found[p] ?? 0) < 3) {
              const ok = await run(async p => {
                const q = lab.player;
                q.jump();
                q.posture = null;
                q.tall = q.high;
                q.ducks = false;
                if (!q.strike(p)) return false;
                await lab.world.loading.visit(lab.camera.position);
                lab.step(1.3);
                return q.posture === p;
              }, p);
              if (ok) {
                found[p] = (found[p] ?? 0) + 1;
                const s = await state();
                console.log('    ', p, room, JSON.stringify(s));
                const n = `${p}-${found[p]}`;
                await shot(n, p === 'wall' ? [2.0, 0.8, 1.5, 0, 0, 0.9] : [-1.7, 1.1, 1.7, 0.2, 0, 1.0]);
                if (p === 'peek') await shot(`${n}-view`);
                await run(() => {
                  lab.player.upright();
                  lab.step(0.05);
                });
              }
            }
        }
    }
    for (const p of ['wall', 'peek']) check(`${p}: there are places for it`, (found[p] ?? 0) > 0, found[p] ?? 0);
  });
  // The seeker of a round turns to the wall behind them and counts there, and is free again afterwards. The round is told the way the service tells it
  await part('count', async () => {
    const at = [-5.0, 1.38, 4.29];
    await go(at, [0, 1.38, 4.29]);
    await run(() => {
      const h = lab.hide;
      const me = lab.link?.who ?? -1;
      window.round = phase => h.hear({ phase, players: [me, 9], seeker: me, found: [], won: [], left: 30000 });
      round('hide');
    });
    await step(1.5);
    let s = await state();
    const wall = await run(() => {
      const p = lab.player;
      const w = p.near(1.2, false);
      return w && { d: w.d, faces: w.out.x * Math.sin(p.facing) + w.out.z * Math.cos(p.facing) };
    });
    check(
      'the seeker counts with the face to a wall',
      s.posture === 'count' && !!wall && wall.d < 0.5 && wall.faces > 0.95,
      JSON.stringify([s, wall]),
    );
    await shot('count', [-1.7, 1.1, 1.7, 0.2, 0, 1.0]);
    await run(() => round('seek'));
    await step(0.3);
    s = await state();
    check('and is free when the search begins', !s.posture && !(await run(() => lab.player.frozen)), JSON.stringify(s));
    await run(() => lab.hide.hear(null));
  });
  // What is sent to the others comes back the same
  await part('messages', async () => {
    await go(lawn, [-6.5, -12, 1.5]);
    await lie();
    const s = await run(async () => {
      const { POSES } = await import('/src/engine/together.ts');
      const { pose, state } = await import('/src/engine/share.ts');
      const p = pose(lab.world, lab.player, '', false);
      const q = state(lab.world, p);
      return { sent: POSES[p.pose], way: p.way, pose: q.pose, facing: lab.player.facing, drawn: q.way };
    });
    check(
      'the pose and the way of the body are sent',
      s.sent === 'tummy' && s.pose === 'tummy' && Math.abs(s.way - s.facing) < 0.01 && s.drawn === s.way,
      JSON.stringify(s),
    );
  });
} catch (e) {
  check('test ran', false, String(e.stack ?? e).slice(0, 600));
} finally {
  await close();
  await server.close();
}
console.log(bad ? `${bad} PROBLEMS` : 'all good');
process.exit(bad ? 1 : 0);
