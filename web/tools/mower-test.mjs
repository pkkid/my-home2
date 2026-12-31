// Drives the mower with real keys: out of the shed, over the lawn, against things, and back off it. Also puts a can into its cup holder.
//   node tools/mower-test.mjs [--webgl] [--sweep] [picture folder]      --sweep: instead, the drive against everything in the yard, after changing how it moves
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const brief = args.includes('--sweep');
const dir = args.find(a => !a.startsWith('--'));
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({
  width: 1280,
  height: 720,
  webgpu: !webgl,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
  return ok;
};
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 500)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.waitForFunction(() => lab.world.mower && lab.world.carry.things.length, null, { timeout: 180000 });
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    lab.world.day.setTime('day', true);
  });
  await page.click('#enter');
  const wait = s => page.evaluate(t => lab.step(t), s);
  const prompt = () =>
    page.evaluate(() => {
      const p = document.getElementById('prompt');
      return p.classList.contains('on') ? p.textContent : '';
    });
  const state = () => page.evaluate(() => ({ ...lab.world.mower.state, mown: lab.world.materials.cut.mown }));
  const shot = async n => {
    if (dir) {
      await page.evaluate(async () => {
        for (let i = 0; i < 5; i++) {
          lab.step(0.02);
          await new Promise(r => requestAnimationFrame(r));
        }
      });
      await page.screenshot({ path: `${dir}/${n}.png` });
    }
  };
  const stand = (x, y, z, to) =>
    page.evaluate(
      ([x, y, z, to]) => {
        const V = (x, y, z) => new lab.THREE.Vector3(x, z, -y);
        lab.player.place(V(x, y, z + 1.65), V(...to));
        lab.step(0.3);
      },
      [x, y, z, to],
    );
  const drive = async (keys, s) => {
    for (const k of keys) await page.keyboard.down(k);
    await wait(s);
    for (const k of keys) await page.keyboard.up(k);
  };
  if (!brief) {
    const from = await state();
    await page.evaluate(() => lab.world.setDoor(false, /shed/));
    await stand(-11.75, 15.0, -0.34, [from.x, from.y, 0.4]);
    await shot('in-shed');
    check('offers to get on', /Get on the mower/.test(await prompt()), await prompt());
    await page.keyboard.press('KeyE');
    await wait(2.5);
    check('sits on it', await page.evaluate(() => lab.player.settled && lab.world.mower.riding));
    await shot('seat');
    await drive(['KeyW'], 4);
    let s = await state();
    check('closed doors stop it', s.x < -10.7, `x ${s.x.toFixed(2)}`);
    await page.evaluate(() => lab.world.setDoor(true, /shed/));
    await wait(0.5);
    await drive(['KeyW'], 1.75);
    s = await state();
    check(
      'drives out over the ramp',
      s.x > -9 && s.z < -0.36,
      `x ${s.x.toFixed(2)} height ${s.z.toFixed(2)} pitch ${(s.pitch * 57.3).toFixed(1)}`,
    );
    await shot('out');
    // The raised beds stand opposite the ramp, so it turns as soon as it is down
    const h = s.heading;
    await drive(['KeyW', 'KeyA'], 1.5);
    s = await state();
    check('A turns left', s.heading > h + 0.6, `${((s.heading - h) * 57.3).toFixed(0)} degrees`);
    await shot('turned');
    await drive(['KeyW'], 1.5);
    s = await state();
    check('mows', s.blades && s.mown > 1, `${s.mown.toFixed(1)} square meters`);
    check(
      'the view turns along',
      await page.evaluate(() => Math.abs(Math.sin(lab.player.yaw - lab.world.mower.state.heading)) < 0.35),
    );
    const m = s.mown;
    await drive(['KeyW', 'KeyA'], 3.2);
    await drive(['KeyW'], 2);
    await shot('stripes');
    await drive(['KeyS'], 2);
    s = await state();
    check('goes on mowing', s.mown > m + 3, `${s.mown.toFixed(1)} square meters`);
    await wait(2);
    s = await state();
    check('stops by itself', s.speed === 0);
    await page.keyboard.press('KeyE');
    await wait(0.5);
    check('E does not get off', await page.evaluate(() => lab.world.mower.riding));
    await page.keyboard.press('KeyQ');
    await wait(1.5);
    check('gets off', await page.evaluate(() => !lab.player.seated && !lab.world.mower.riding));
    await shot('beside');
    const eye = await page.evaluate(() => {
      const c = lab.camera.position;
      const m = lab.world.mower.state;
      return Math.hypot(c.x - m.x, -c.z - m.y);
    });
    check('stands beside it', eye > 0.7 && eye < 1.8, eye.toFixed(2));
    // With a can in the hand: E drinks, Q uses the cup holder, and only then gets off
    await page.evaluate(() => {
      const t = lab.world.carry.things.find(t => t.cfg.kind === 'drink');
      lab.world.carry.take(t);
      lab.step(0.6);
      const m = lab.world.mower;
      m.mount();
      lab.world.sit(m.seat, () => m.dismount());
      lab.step(1.4);
    });
    let t = await prompt();
    check(
      'offers the can and the cup holder',
      /can/.test(t) && /Q *Put it in the cup holder/.test(t) && !/Get off/.test(t),
      t,
    );
    await page.keyboard.press('KeyQ');
    await wait(0.3);
    await page.evaluate(() => {
      lab.player.pitch = -0.9;
      lab.player.yaw += 0.62;
      lab.step(0.1);
    });
    t = await prompt();
    await shot('cup');
    check(
      'the can stands in the cup holder',
      await page.evaluate(() => {
        const t = lab.world.carry.things.find(t => t.cfg.kind === 'drink');
        return !lab.world.carry.held && t.root.parent === lab.world.mower.root;
      }),
      t,
    );
    const cup = () =>
      page.evaluate(() => {
        const v = new lab.THREE.Vector3();
        lab.world.carry.things.find(t => t.cfg.kind === 'drink').root.getWorldPosition(v);
        return lab.world.mower.root.worldToLocal(v).distanceTo(lab.world.mower.cup);
      });
    await drive(['KeyW'], 1.5);
    check('and rides along', (await cup()) < 0.01, (await cup()).toFixed(3));
    // Against everything: full speed in many directions from here, never inside a wall and never off the ground
    let worst = 0;
    for (let k = 0; k < 3; k++) {
      await drive(['KeyW', 'ShiftLeft', k % 2 ? 'KeyA' : 'KeyD'], 1.2 + k * 0.17);
      await drive(['KeyW', 'ShiftLeft'], 5);
      await drive(['KeyS', 'KeyA'], 1.5);
      s = await state();
      worst = Math.max(worst, Math.abs(s.pitch), Math.abs(s.roll));
      check(
        `tour ${k}`,
        Number.isFinite(s.x) && s.z > -3.2 && s.z < 0.2,
        `${s.x.toFixed(1)} ${s.y.toFixed(1)} height ${s.z.toFixed(2)}`,
      );
      if (k === 4) await shot('tour');
    }
    check('never tips far', worst < 0.42, `${(worst * 57.3).toFixed(0)} degrees`);
    await shot('end');
  }
  // Against every bed, trunk, border, wall, fence, and the edge of the grounds, all of them found in the data: it goes on by itself while W is held, or gets away with the other keys.
  await page.evaluate(() => {
    // puts the mower down on the lawn, facing something, with somebody on it
    const { world: w, THREE } = lab;
    const m = w.mower;
    const open = (x, y) =>
      [
        [0, 0],
        [0.7, 0],
        [-0.7, 0],
        [0, 0.7],
        [0, -0.7],
      ].every(([a, b]) => w.grass.open(x + a, y + b));
    const ground = (x, y) => {
      const ray = new THREE.Ray(new THREE.Vector3(x, 1.2, -y), new THREE.Vector3(0, -1, 0));
      let z = -9;
      for (const s of w.solids)
        if (!s.object) {
          const h = s.bvh.raycastFirst(ray, 2);
          if (h) z = Math.max(z, h.point.y);
        }
      return z;
    };
    const put = (x, y, heading) => {
      const z = ground(x, y);
      lab.player.release();
      if (m.riding) m.dismount();
      m.follow([x, z, -y, heading, 0, 0, 0, 0], true);
      m.led = null;
      m.speed = m.steer = 0;
      const s = Math.sin(heading);
      const c = Math.cos(heading);
      m.heights = [
        [0.37, 0.64],
        [-0.37, 0.64],
        [0.37, -0.53],
        [-0.37, -0.53],
      ].map(([l, a]) => ground(x + s * a + c * l, y - (c * a - s * l)));
      m.mount();
      m.since = 2;
    };
    const level = (x, y) => {
      const z = ground(x, y);
      return [0, 1, 2, 3, 4, 5, 6, 7].every(k =>
        [0.45, 0.9].every(
          r => Math.abs(ground(x + r * Math.sin((k * Math.PI) / 4), y + r * Math.cos((k * Math.PI) / 4)) - z) < 0.3,
        ),
      );
    }; // not in a hedge
    const facing = (x, y) => {
      for (const from of [1.8, 2.2, 2.8, 3.4])
        for (let k = 0; k < 12; k++) {
          const a = (k * Math.PI) / 6 + 0.13;
          const px = x + Math.sin(a) * from;
          const py = y - Math.cos(a) * from;
          if (open(px, py) && level(px, py)) return [px, py, Math.atan2(x - px, -(y - py))];
        }
      return null;
    };
    window.yard = { ground, open, put, facing };
  });
  // One of each kind with real keys: into it, back, and away
  if (!brief) {
    const kinds = await page.evaluate(() => {
      const { stops, zones } = lab.world.cfg;
      const [lo, hi] = zones.shed.bounds;
      const mid = (l, i) => [(l[i][0] + l[(i + 1) % l.length][0]) / 2, (l[i][1] + l[(i + 1) % l.length][1]) / 2];
      const first = l => l.map(p => yard.facing(...p)).find(Boolean);
      return {
        bed: first(stops.beds[0].map((_, i) => mid(stops.beds[0], i))),
        trunk: first(stops.trunks),
        'property line': first(stops.edge.map((_, i) => mid(stops.edge, i))),
        'deck steps': first(
          Array.from({ length: (stops.steps.length / 27) | 0 }, (_, i) => stops.steps.slice(i * 27, i * 27 + 2)),
        ),
        shed: first([
          [(lo[0] + hi[0]) / 2, lo[1]],
          [(lo[0] + hi[0]) / 2, hi[1]],
          [lo[0], (lo[1] + hi[1]) / 2],
        ]),
      };
    });
    for (const [kind, spot] of Object.entries(kinds)) {
      if (!check(`${kind}: a place to try`, !!spot)) continue;
      await page.evaluate(p => {
        yard.put(...p);
        lab.world.mower.mount();
        lab.world.sit(lab.world.mower.seat, () => lab.world.mower.dismount());
        lab.step(1.2);
      }, spot);
      await drive(['KeyW', 'ShiftLeft'], 4);
      await shot(`into-${kind.replace(' ', '-')}`);
      const a = await state();
      let far = 0;
      for (const [keys, s] of [
        [['KeyS'], 1.5],
        [['KeyW', 'KeyA'], 1],
        [['KeyW', 'KeyA'], 1],
      ]) {
        await drive(keys, s);
        const b = await state();
        far = Math.max(far, Math.hypot(a.x - b.x, a.y - b.y));
      }
      check(`${kind}: gets away with S and then W and A`, far > 0.7, `${far.toFixed(1)} m`);
    }
    // A ladder that stands at the garage, straight ahead
    {
      await page.evaluate(() => {
        lab.world.ladder.hear([2, -6.9, -0.253, 1.206, 0, 0.253, 0.915], 0, true);
        yard.put(-6.9, -5, Math.PI);
        lab.world.mower.mount();
        lab.world.sit(lab.world.mower.seat, () => lab.world.mower.dismount());
        lab.step(1.2);
      });
      await drive(['KeyW'], 4);
      const a = await state();
      await shot('into-ladder');
      check(
        'a standing ladder stops it or turns it aside',
        (a.y < -1.2 && a.y > -3.2) || Math.abs(a.x + 6.9) > 0.5,
        `x ${a.x.toFixed(2)} y ${a.y.toFixed(2)}`,
      );
      await drive(['KeyS'], 1.5);
      const b = await state();
      check('and it backs away', b.y < a.y - 0.7, `y ${b.y.toFixed(2)}`);
      await page.evaluate(() => lab.world.ladder.hear([0], 0, true));
    }
    // The net below all that: when it cannot move, F pulls it out, from the seat and from beside it
    const wedge = spot =>
      page.evaluate(p => {
        const { world: w } = lab;
        const m = w.mower;
        yard.put(...p);
        m.step = m.escape = () => null;
        m.blocked = () => {
          delete m.step;
          delete m.escape;
        };
        m.mount();
        w.sit(m.seat, () => m.dismount());
        lab.step(1.2);
      }, spot);
    let t = '';
    const loose = () => page.evaluate(() => lab.world.mower.blocked());
    const at = await page.evaluate(() => yard.facing(...lab.world.cfg.stops.trunks.find(p => yard.facing(...p))));
    const before = at;
    await wedge(before);
    await drive(['KeyW'], 3);
    await page.keyboard.down('KeyW');
    await wait(3);
    t = await prompt();
    await shot('stuck');
    check('offers to pull it free from the seat', /F *Pull the mower free/.test(t), t);
    await loose();
    await page.keyboard.press('KeyF');
    await page.keyboard.up('KeyW');
    const a = await state();
    await wait(0.4);
    check('is pulled, not thrown', await page.evaluate(() => lab.world.mower.towed));
    const half = await state();
    await wait(1.6);
    const b = await state();
    check(
      'stands in the open yard then',
      Math.hypot(b.x - a.x, b.y - a.y) > 0.6 &&
        (await page.evaluate(([x, y]) => yard.open(x, y), [b.x, b.y])) &&
        Math.hypot(half.x - a.x, half.y - a.y) < Math.hypot(b.x - a.x, b.y - a.y),
      `${Math.hypot(b.x - a.x, b.y - a.y).toFixed(1)} m`,
    );
    await drive(['KeyW'], 1.2);
    const c = await state();
    check('and drives on', Math.hypot(c.x - b.x, c.y - b.y) > 0.6);
    await wait(1.5);
    await page.evaluate(p => {
      yard.put(...p);
      lab.world.mower.mount();
      lab.world.sit(lab.world.mower.seat, () => lab.world.mower.dismount());
      lab.step(1.2);
    }, before);
    await drive(['KeyW'], 1.1);
    await wait(1.5);
    await page.keyboard.press('KeyQ');
    await wait(1.5);
    const s1 = await state();
    await page.evaluate(() => {
      const m = lab.world.mower;
      const V = lab.THREE.Vector3;
      for (const [x, z] of [
        [1.5, 0],
        [-1.5, 0],
        [0, -1.8],
        [1.2, -1.2],
        [-1.2, -1.2],
      ]) {
        const p = m.root.localToWorld(new V(x, 0, z));
        const h = lab.player.room(p);
        if (h === null) continue;
        lab.player.place(p.setY(h + 1.65), m.root.localToWorld(new V(0, 0.45, 0)));
        lab.step(0.3);
        if (/mower/.test(document.getElementById('prompt').textContent)) return;
      }
    });
    t = await prompt();
    await shot('beside-stuck');
    check('offers it beside the mower too', /Get on the mower.*F *Pull it free/.test(t), t);
    await page.keyboard.press('KeyF');
    await wait(2.2);
    const s2 = await state();
    check(
      'and pulls it out',
      Math.hypot(s2.x - s1.x, s2.y - s1.y) > 0.6 && (await page.evaluate(([x, y]) => yard.open(x, y), [s2.x, s2.y])),
      `${Math.hypot(s2.x - s1.x, s2.y - s1.y).toFixed(1)} m`,
    );
    await shot('pulled');
  }
  if (!brief) {
    // Through an overhead garage door: not while it is closed, in over the driveway once it is open, and out again backward
    for (const [side, x] of [['right', -3.72]]) {
      const start = () =>
        page.evaluate(x => {
          const m = lab.world.mower;
          lab.player.release();
          if (m.riding) m.dismount();
          m.follow([x, yard.ground(x, -4), 4, Math.PI, 0, 0, 0, 0], true);
          lab.step(0.3);
          m.mount();
          lab.world.sit(m.seat, () => m.dismount());
          lab.step(1.2);
        }, x);
      const open = on =>
        page.evaluate(
          ([on, side]) => {
            lab.world.setDoor(on, new RegExp(`garage-overhead-${side}`));
            lab.step(0.1);
          },
          [on, side],
        );
      await open(false);
      await start();
      await drive(['KeyW'], 4);
      let s = await state();
      check(`${side} garage door: closed, it stops the mower`, s.y < -0.3, `y ${s.y.toFixed(2)}`);
      await open(true);
      await start();
      await drive(['KeyW'], 4);
      s = await state();
      check(
        `${side} garage door: drives in`,
        s.y > 0.9 && Math.abs(s.z + 0.18) < 0.06,
        `y ${s.y.toFixed(2)} height ${s.z.toFixed(2)}`,
      );
      await shot(`garage-${side}-in`);
      await drive(['KeyS'], 6);
      s = await state();
      check(`${side} garage door: and out again`, s.y < -1, `y ${s.y.toFixed(2)}`);
      await shot(`garage-${side}-out`);
    }
    // Along the timbers of the play area: nothing long is left between them and the stripe
    {
      await page.evaluate(() => {
        yard.put(-10.45, 20.2, Math.PI);
        lab.world.mower.mount();
        lab.world.sit(lab.world.mower.seat, () => lab.world.mower.dismount());
        lab.step(1.2);
      });
      await drive(['KeyW'], 3.2);
      const s = await state();
      const long = await page.evaluate(() => {
        const { cut } = lab.world.materials;
        const { grass } = lab.world;
        let n = 0;
        let all = 0;
        for (let x = -11.6; x < -11; x += 0.1)
          for (let y = 21.5; y < 25; y += 0.1)
            if (grass.open(x, y)) {
              all++;
              if (!cut.isShort(x, y)) n++;
            }
        return n / all;
      });
      check(
        'cuts along the play area by itself',
        s.y > 25 && long < 0.1,
        `y ${s.y.toFixed(1)}, ${(long * 100).toFixed(0)}% long`,
      );
    }
    // The yards of the neighbors: their grass is always short, so nothing is cut there. It stops at the fences on the far sides and at the houses
    for (const [name, x, y, turn, ok] of [
      ['left', -20, 14, -90, s => s.x > -36.4 && s.x < -33],
      ['right', 26.5, -9, 90, s => s.x > 41 && s.x < 45.6],
      ['up to the white house', -16.2, 5, -90, s => s.x > -18.5 && s.x < -16.4],
    ]) {
      await page.evaluate(
        ([x, y, turn]) => {
          lab.world.materials.cut.start(lab.renderer);
          const m = lab.world.mower;
          lab.player.release();
          if (m.riding) m.dismount();
          const g = lab.world.solids
            .map(s =>
              s.object
                ? null
                : s.bvh.raycastFirst(
                    new lab.THREE.Ray(new lab.THREE.Vector3(x, 0.5, -y), new lab.THREE.Vector3(0, -1, 0)),
                    2,
                  )?.point.y,
            )
            .filter(v => v != null);
          m.follow([x, Math.max(...g), -y, (turn * Math.PI) / 180, 0, 0, 0, 0], true);
          lab.step(0.3);
          m.mount();
          lab.world.sit(m.seat, () => m.dismount());
          lab.step(1.4);
        },
        [x, y, turn],
      );
      const from = await state();
      await drive(['KeyW', 'ShiftLeft'], 9);
      const s = await state();
      await shot(`yard-${name.replaceAll(' ', '-')}`);
      check(
        `the yard on the ${name}`,
        ok(s) && (name.length > 6 || s.mown === from.mown),
        `${s.x.toFixed(1)} ${s.y.toFixed(1)}, ${(s.mown - from.mown).toFixed(1)} square meters`,
      );
    }
  }
  if (brief) {
    const sweep = await page.evaluate(() => {
      const { world: w, THREE } = lab;
      const m = w.mower;
      const { stops, lawn } = w.cfg;
      const want = new THREE.Vector2();
      const { open, ground, put } = yard;
      const runs = [];
      const go = (x, y, s, enough = 99) => {
        const a = [m.at.x, m.at.z];
        want.set(x, y);
        let far = 0;
        for (let t = 0; t < s && far < enough; t += 1 / 60) {
          m.drive(want, false);
          m.update(1 / 60);
          far = Math.max(far, Math.hypot(m.at.x - a[0], m.at.z - a[1]));
        }
        return far;
      };
      const ours = (x, y) => {
        let on = false;
        const e = stops.edge;
        for (let i = 0, j = e.length - 1; i < e.length; j = i++)
          if (e[i][1] > y !== e[j][1] > y && x < ((e[j][0] - e[i][0]) * (y - e[i][1])) / (e[j][1] - e[i][1]) + e[i][0])
            on = !on;
        return on;
      }; // grass also shows past the edge, where nobody gets
      const toward = (kind, x, y) => {
        for (const from of [2.2, 2.8])
          for (let k = 0; k < 12; k++) {
            const a = (k * Math.PI) / 6 + 0.13;
            const px = x + Math.sin(a) * from;
            const py = y - Math.cos(a) * from;
            if (!open(px, py) || !ours(px, py)) continue;
            runs.push([kind, px, py, Math.atan2(x - px, -(y - py))]);
            return;
          }
      };
      for (const b of stops.beds)
        b.forEach((p, i) => {
          const q = b[(i + 1) % b.length];
          toward('bed', (p[0] + q[0]) / 2, (p[1] + q[1]) / 2);
        });
      for (const [x, y] of stops.trunks) toward('trunk', x, y);
      stops.edge.forEach((p, i) => {
        const q = stops.edge[(i + 1) % stops.edge.length];
        toward('edge', (p[0] + q[0]) / 2, (p[1] + q[1]) / 2);
      });
      for (let x = lawn.area[0] + 1; x < lawn.area[2]; x += 2.9)
        for (let y = lawn.area[1] + 1; y < lawn.area[3]; y += 2.9)
          if (open(x, y) && ours(x, y)) for (let k = 0; k < 4; k++) runs.push(['lawn', x, y, (k * Math.PI) / 2 + 0.4]);
      // What is in the way, for the list of problems
      const why = () => {
        const at = [...w.solids, ...m.fences]
          .filter(s => s !== m.solid && m.touches(s))
          .map(s => s.name ?? s.object?.name ?? (m.fences.includes(s) ? 'fence' : 'solid'));
        return `${at.join('+') || 'nothing'}${m.wheels(m.here) ? '' : ' wheels'}`;
      };
      const out = { runs: runs.length, stopped: [], caught: [], pulled: [], lost: [], skipped: 0 };
      const t0 = performance.now();
      for (const [kind, x, y, h] of runs) {
        put(x, y, h);
        if (!m.free(m.here) || !m.wheels(m.here)) {
          out.skipped++;
          continue;
        }
        const spot = `${kind} ${x.toFixed(1)} ${y.toFixed(1)} ${h.toFixed(1)}`;
        go(0, 1, 4);
        const at = [m.at.x, m.at.z, m.heading];
        if (go(0, 1, 3, 0.35) < 0.35) out.stopped.push(spot);
        // The way a person would try: back, then turning either way
        if (
          ![
            [0, -1],
            [1, 1],
            [-1, 1],
            [1, -1],
            [-1, -1],
          ].some(([a, b]) => go(a, b, 2.2, 0.91) > 0.9)
        ) {
          out.caught.push(`${spot} -> ${at[0].toFixed(2)} ${(-at[1]).toFixed(2)} ${at[2].toFixed(2)} by ${why()}`);
          if (m.pull) {
            m.pull();
            const p = [m.at.x, m.at.z];
            for (let t = 0; t < 2; t += 1 / 60) m.update(1 / 60);
            if (Math.hypot(m.at.x - p[0], m.at.z - p[1]) > 0.7 && go(0, 1, 2, 0.91) > 0.9) out.pulled.push(spot);
          }
        }
        if (!w.plan.zoneAt(m.at) && (ground(m.at.x, -m.at.z) < -5 || Math.abs(ground(m.at.x, -m.at.z) - m.at.y) > 0.5))
          out.lost.push(`${spot} -> ${m.at.toArray().map(v => v.toFixed(2))}`);
      }
      m.dismount();
      out.ms = Math.round(performance.now() - t0);
      return out;
    });
    const some = l => l.filter((_, i) => i % Math.ceil(l.length / 12) === 0).join('; ');
    console.log(`     ${sweep.runs} runs, ${sweep.skipped} of them not possible, in ${sweep.ms} ms`);
    check('always gets away', !sweep.caught.length, `${sweep.caught.length} times caught: ${some(sweep.caught)}`);
    check(
      'hardly ever stops while W is held',
      sweep.stopped.length < sweep.runs * 0.03,
      `${sweep.stopped.length} times: ${some(sweep.stopped)}`,
    );
    check('never leaves the ground', !sweep.lost.length, some(sweep.lost));
  }
} catch (e) {
  check('test ran', false, String(e.stack ?? e).slice(0, 600));
}
console.log(`${bad} problems`);
await close();
await server.close();
process.exit(bad ? 1 : 0);
