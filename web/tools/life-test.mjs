// The small signs of life: soft seats, curtains that stir, clouds, the bird, fireflies, the car, the doorbell, and waving.
//   node tools/life-test.mjs [--webgl] [--phone] [--only seats,curtains,...] [picture folder]     --phone looks only at the Wave button there
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const phone = args.includes('--phone');
const only = (process.env.PARTS || args.find((a, i) => args[i - 1] === '--only'))?.split(',');
const dir = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--only');
if (dir) mkdirSync(dir, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({
  ...(phone ? { width: 390, height: 844, phone } : { width: 1280, height: 720 }),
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
const nap = ms => page.waitForTimeout(ms);
const wait = s => page.evaluate(t => lab.step(t), s);
const prompt = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.textContent : '';
  });
const shot = async n => {
  if (!dir) return;
  await page.evaluate(() => {
    document.body.classList.add('shot');
    for (let i = 0; i < 4; i++) lab.step(0.001);
  });
  await page.screenshot({ path: `${dir}/${n}.png` });
  await page.evaluate(() => document.body.classList.remove('shot'));
};
/** Puts the visitor on the floor at a spot, in house coordinates, looking at another. */
const stand = (x, y, z, to) =>
  page.evaluate(
    ([x, y, z, to]) => {
      const V = (x, y, z) => new lab.THREE.Vector3(x, z, -y);
      lab.player.place(V(x, y, z + 1.65), V(...to));
      lab.step(0.3);
      lab.player.place(lab.player.camera.position.clone(), V(...to));
      lab.step(0.05);
    },
    [x, y, z, to],
  );
const time = async t => {
  await page.evaluate(async t => {
    lab.hold(false); // light arrives only while the house runs
    await lab.world.loading.prepare(t);
    lab.world.day.setTime(t, true);
    lab.step(0.2);
  }, t);
};

const parts = {
  async seats() {
    const sofa = await page.evaluate(() => {
      const c = lab.world.cfg.seats.find(q => q.item === 'sofa-1');
      return { eye: c.eye, stand: c.stand };
    });
    const look = () =>
      page.evaluate(() => {
        const s = lab.world.cushions.all.find(s => s.item === 'sofa-1');
        let off = 0;
        for (const p of s.pieces ?? [])
          p.index.forEach((k, i) => {
            off = Math.max(
              off,
              Math.hypot(
                p.at.getX(k) - p.rest[i * 3],
                p.at.getY(k) - p.rest[i * 3 + 1],
                p.at.getZ(k) - p.rest[i * 3 + 2],
              ),
            );
          });
        return { off, busy: s.busy };
      });
    await stand(...sofa.stand, [sofa.eye[0], sofa.eye[1], sofa.eye[2] - 0.75]);
    await page.keyboard.press('KeyE');
    await wait(3);
    const a = await look();
    check(
      'the sofa gives way and then rests',
      a.off > 0.02 && a.off < 0.12 && !a.busy,
      `${(a.off * 100).toFixed(1)} cm`,
    );
    await page.keyboard.down('KeyW');
    await wait(0.2);
    await page.keyboard.up('KeyW');
    await wait(15);
    const b = await look();
    check('and comes back to where it was', b.off < 1e-4 && !b.busy, `${(b.off * 1000).toFixed(3)} mm`);
  },
  async curtains() {
    const much = () => page.evaluate(() => lab.world.drapes.much);
    const fan = () =>
      page.evaluate(() => {
        const f = lab.world.day.fans.get('bedroom-b-fan/spin');
        f.on = !f.on;
      });
    const here = c => /^bedroom-b/.test(c.id);
    await stand(-3.6, 2.6, 2.6, [-2.7, 0, 3.6]);
    await fan();
    await wait(9);
    const a = await much();
    check(
      'curtains stir under a fan, only in its room',
      a.some(here) && a.every(c => (here(c) ? c.fan > 0.004 && c.fan < 0.016 : c.fan < 1e-5)),
      a.map(c => `${c.id} ${(c.fan * 100).toFixed(2)}`).join(', '),
    );
    await fan();
    await wait(27);
    check(
      'and settle',
      (await much()).every(c => !c.fan),
    );
  },
  async bird() {
    const spot = [-5, 20];
    const bird = () =>
      page.evaluate(() => {
        const b = lab.world.life.bird;
        const p = b.mesh.position;
        return { state: b.state, high: p.y - lab.world.grass.height(p.x, -p.z), x: p.x, y: -p.z };
      });
    await stand(spot[0], spot[1] - 7, 0, [...spot, 0]);
    check(
      'a bird comes',
      await page.evaluate(([x, y]) => {
        for (let k = 0; k < 20; k++)
          if (lab.world.life.bird.come(lab.camera.position, [], new lab.THREE.Vector3(x, 0, -y))) return true;
        return false;
      }, spot),
    );
    let s;
    for (let i = 0; i < 40 && (s = await bird()).state === 'coming'; i++) await wait(0.25);
    check('and stands on the grass', s.high >= 0 && s.high < 0.08, `${(s.high * 100).toFixed(1)} cm`);
    await stand(s.x, s.y - 2, 0, [s.x, s.y, 0]);
    await wait(0.2);
    check('it flees from somebody close', /leaving|away/.test((await bird()).state));
  },
  async car() {
    const car = () =>
      page.evaluate(() => {
        const c = lab.world.life.car;
        return { here: c.here, x: c.root.position.x, speed: c.speed };
      });
    await stand(4, -13.5, -0.75, [0, -20, 0.2]);
    await page.evaluate(() => {
      const l = lab.world.life;
      window.keep = l.walkers;
      l.car.come([], 1);
      l.walkers = eye => [eye, new lab.THREE.Vector3(5, 0, 20.5)];
    });
    await wait(22);
    let c = await car();
    check(
      'a car waits for somebody on the road',
      c.here && c.speed < 0.05 && c.x < 0 && c.x > -4,
      `${(5 - c.x).toFixed(1)} m before them`,
    );
    await page.evaluate(() => {
      lab.world.life.walkers = window.keep;
    });
    await wait(30);
    check('then drives on and is gone', !(await car()).here);
  },
  async bell() {
    await page.evaluate(() => {
      window.heard = [];
      const s = lab.world.sounds;
      s.wake();
      s.told = (name, at, loud, veil) => window.heard.push({ name, loud: loud * veil.loud });
    });
    await page.waitForFunction(() => lab.world.sounds.has('chime'), null, { timeout: 30000 });
    const rung = () => page.evaluate(() => window.heard.filter(h => h.name === 'chime'));
    for (const [where, x, y] of [
      ['in front of the doors', -0.35, -0.8],
      ['beside it', -1.05, -0.95],
    ]) {
      for (let i = 0; i < 2; i++) await stand(x, y, 0, [-0.981, -0.12, 1.226]);
      const t = await prompt();
      check(`the bell can be rung from ${where}`, /Ring the doorbell/.test(t), `"${t}"`);
    }
    await shot('bell');
    await page.keyboard.press('KeyE');
    await wait(0.1);
    await page.keyboard.press('KeyE');
    await wait(0.1);
    check('it rings once', (await rung()).length === 1);
    await wait(2);
    await stand(-5, 6, -1.7, [0, 0, 1.5]);
    await nap(500);
    await wait(0.4);
    await page.evaluate(() => lab.world.bell.hear());
    const all = await rung();
    check('heard in the basement', all.length === 2 && all[1].loud > 0.09, JSON.stringify(all.at(-1)));
  },
  async wave() {
    await page.waitForFunction(() => lab.world.crowd.me, null, { timeout: 30000 });
    const high = () =>
      page.evaluate(() => {
        const p = lab.world.crowd.me;
        const y = n => p.P[p.ix(n)].y;
        return y('hand_r') - y('arm_r');
      });
    await stand(1, 2, 0, [1, 5, 1.5]);
    const a = await high();
    await page.keyboard.press('KeyV');
    await wait(1);
    const b = await high();
    await wait(3);
    const c = await high();
    check('V waves', a < -0.1 && b > 0.05 && Math.abs(c - a) < 0.05, [a, b, c].map(v => v.toFixed(2)).join(' '));
  },
  async clouds() {
    const see = () =>
      page.evaluate(() => {
        const l = lab.world.sky.light.value;
        return { sun: l.x + l.y + l.z, over: lab.world.life.overcast };
      });
    const come = () => page.evaluate(() => lab.world.life.clouds.come());
    await page.evaluate(() => lab.world.life.clouds.clear()); // one may have come by itself
    await stand(-9.5, -9, 0.1, [0, 2, 2.5]);
    await page.evaluate(() => {
      const c = lab.world.life.clouds;
      c.k = 0;
      c.shade();
      lab.step(0.05);
    });
    const a = await see();
    await come();
    await wait(8);
    const b = await see();
    await wait(24);
    const c = await see();
    check(
      'a cloud takes the sun and gives all of it back',
      b.sun < a.sun * 0.6 && b.sun > a.sun * 0.15 && Math.abs(c.sun - a.sun) < a.sun * 0.05 && c.over === 1,
      `${((b.sun / a.sun) * 100).toFixed(0)}%, then ${((c.sun / a.sun) * 100).toFixed(1)}%`,
    );
    const flies = () => page.evaluate(() => lab.world.life.flies.mesh.visible);
    const day = await flies();
    await come();
    await wait(8);
    await time('night');
    await wait(4);
    check('at night no cloud, but fireflies', (await see()).over === 1 && !day && (await flies()));
  },
  async phone() {
    await page.waitForFunction(() => lab.world.crowd.me, null, { timeout: 30000 });
    for (const [name, width, height] of [
      ['upright', 390, 844],
      ['sideways', 844, 390],
    ]) {
      await page.setViewportSize({ width, height });
      await nap(1500);
      const over = await page.evaluate(() => {
        const box = i => document.getElementById(i)?.getBoundingClientRect();
        const w = box('wave');
        return w?.width
          ? ['bar', 'stick', 'jump', 'duck', 'daytime', 'prompt', 'putdown', 'more', 'getoff']
              .filter(i => {
                const q = box(i);
                return q?.width && w.left < q.right && q.left < w.right && w.top < q.bottom && q.top < w.bottom;
              })
              .concat(w.bottom > innerHeight || w.left < 0 ? ['the edge'] : [])
          : ['not there'];
      });
      check(`${name}, the button covers nothing`, !over.length, over.join(', '));
      await page.locator('#wave').tap();
      check(
        'and waves',
        await page
          .waitForFunction(() => lab.world.crowd.me.greeting.on, null, { timeout: 5000 })
          .then(
            () => true,
            () => false,
          ),
      );
    }
  },
};
try {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/?nostream&scene=house&person=1${webgl ? '&webgl' : ''}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  check('renderer', await page.evaluate(w => !!lab.renderer.backend.isWebGPUBackend === !w, webgl));
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await time('day');
  for (const [n, run] of Object.entries(parts))
    if (phone ? n === 'phone' : n !== 'phone' && (!only || only.includes(n))) {
      const from = Date.now();
      try {
        await run();
      } catch (e) {
        check(`${n} ran to the end`, false, String(e.stack ?? e).slice(0, 600));
      }
      console.log(`-- ${n}: ${Math.round((Date.now() - from) / 1000)} s`);
    }
} catch (e) {
  check('test ran to the end', false, String(e.stack ?? e).slice(0, 600));
} finally {
  await close();
  await server.close();
}
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
