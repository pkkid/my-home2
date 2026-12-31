// Uses the yard with real keys: the umbrella, the fans of the units outside, how much of the lawn is mown, up to the party, and a timed run.
//   node tools/yard-test.mjs [--webgl] [picture folder]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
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
  await page.waitForFunction(() => lab.world.mower, null, { timeout: 60000 });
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
  const shot = async n => {
    if (dir) await page.screenshot({ path: `${dir}/${n}.png` });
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
  // The umbrella
  const state = () =>
    page.evaluate(() => {
      const o = lab.world.openings.find(o => o.cfg.id.startsWith('umbrella/'));
      const box = new lab.THREE.Box3();
      const at = new lab.THREE.Vector3();
      for (const m of o.folds[0].meshes) {
        const p = m.geometry.attributes.position;
        for (let i = 0; i < p.count; i += 7)
          box.expandByPoint(at.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld));
      }
      const s = box.getSize(at);
      return {
        t: o.t,
        wide: Math.max(s.x, s.z),
        top: box.max.y,
        low: box.min.y,
        strap: o.cfg.parts.some(p => p.type === 'loosen' && lab.world.objects.get(p.object).visible),
      };
    });
  await stand(8.2, 10.2, -0.035, [9.5, 11, 1.3]);
  let u = await state();
  check('the umbrella is closed at first', u.t === 0 && u.wide < 0.5 && u.strap, `${u.wide.toFixed(2)} m wide`);
  let t = await prompt();
  check('offers to open it', /open.*umbrella/i.test(t), t);
  await shot('umbrella-closed');
  await page.keyboard.press('KeyE');
  await wait(0.8);
  u = await state();
  check('unfolds slowly', u.t > 0.2 && u.t < 0.8 && !u.strap, u.t.toFixed(2));
  await shot('umbrella-half');
  await wait(1.5);
  u = await state();
  check(
    'is about 2.7 m across',
    u.t === 1 && u.wide > 2.5 && u.wide < 2.9 && u.low > 1.8,
    `${u.wide.toFixed(2)} m, from ${u.low.toFixed(2)} to ${u.top.toFixed(2)}`,
  );
  await shot('umbrella-open');
  t = await prompt();
  check('offers to close it', /close.*umbrella/i.test(t), t);
  await page.keyboard.press('KeyE');
  await wait(2.5);
  u = await state();
  check('folds up again', u.t === 0 && u.wide < 0.5 && u.strap);
  // The fans always turn, and the sun's maps do not mind
  const fans = await page.evaluate(() => {
    const w = lab.world;
    const all = w.coolers.map(c => c.id);
    const out = [];
    let touched = 0;
    const old = w.sky.shadows.touch;
    for (const c of w.coolers) {
      lab.player.place(c.at.clone().add(new lab.THREE.Vector3(3, 1, 0)), c.at);
      lab.step(0.5);
      const a = c.object.quaternion.clone();
      w.sky.shadows.touch = function () {
        touched++;
        old.call(this);
      };
      lab.step(0.05);
      out.push(a.angleTo(c.object.quaternion));
      w.sky.shadows.touch = old;
    }
    return { all, out, touched };
  });
  check('both fans turn', fans.all.length === 2 && fans.out.every(a => a > 0.1), JSON.stringify(fans));
  check('without new shadows', fans.touched === 0, fans.touched);
  // How much is mown. The number shows only on the mower.
  const corner = () =>
    page.evaluate(() => {
      const c = document.getElementById('mown');
      return c.hidden ? '' : c.textContent;
    });
  check('no number without the mower', (await corner()) === '');
  await page.evaluate(() => {
    lab.world.setDoor(true, /shed/);
    const m = lab.world.mower;
    m.mount();
    lab.world.sit(m.seat, () => m.dismount());
  });
  let s = null;
  for (let k = 0; k < 40 && !s?.known; k++) {
    await wait(0.5);
    s = await page.evaluate(() => {
      const c = lab.world.materials.cut;
      return { known: c.known, size: c.size, share: c.share };
    });
  }
  check('knows what there is to mow', s.known && s.size > 400 && s.size < 1500, `${s.size.toFixed(0)} square meters`);
  check('shows the percent', (await corner()) === '0% mown', await corner());
  const mow = (from, to) =>
    page.evaluate(
      ([from, to]) => {
        const { cut } = lab.world.materials;
        for (let x = from; x < to; x += 0.95)
          cut.mow(lab.renderer, [
            {
              was: [
                [x, -16],
                [x + 1, -16],
              ],
              now: [
                [x, 35],
                [x + 1, 35],
              ],
              way: [0, 1],
            },
          ]);
        lab.step(0.1);
        return cut.share;
      },
      [from, to],
    );
  await mow(-36, -19);
  check("the neighbors' grass does not count", (await corner()) === '0% mown', await corner());
  let share = await mow(-18.5, 0);
  check('counts ours', share > 0.2 && share < 0.8, `${share.toFixed(2)}, ${await corner()}`);
  check('no party yet', await page.evaluate(() => document.getElementById('praise').hidden));
  for (let x = 0; x < 26 && share < 1; x += 2) share = await mow(x, x + 2);
  const real = await page.evaluate(() => {
    const c = lab.world.materials.cut;
    return c.got[1] / c.all[1];
  });
  check(
    '95 percent are enough',
    share === 1 && real >= 0.95,
    `${(real * 100).toFixed(0)}% really mown, ${await corner()}`,
  );
  await wait(0.2);
  check(
    'the mower has to go back',
    /Now put the mower back/.test(await corner()) &&
      (await page.evaluate(
        () =>
          lab.chores.lines().find(l => l.id === 'lawn').name === 'Put the mower back in the shed' &&
          !document.getElementById('confetti'),
      )),
    await corner(),
  );
  await page.evaluate(() => {
    for (let i = 0; i < 8; i++) lab.step(1);
  });
  await page.keyboard.press('KeyQ');
  await wait(1.6);
  check('Q gets off', !(await page.evaluate(() => lab.world.mower.riding)));
  check(
    'the party',
    await page.evaluate(() => !document.getElementById('praise').hidden && !!document.getElementById('confetti')),
    await page.evaluate(() => document.getElementById('praise').textContent),
  );
  await page.waitForTimeout(900);
  await shot('party');
  await wait(8);
  check('ends', await page.evaluate(() => document.getElementById('praise').hidden));
  // The timed run, on grass that is all short already
  await page.evaluate(() => {
    const m = lab.world.mower;
    m.mount();
    lab.world.sit(m.seat, () => m.dismount());
    lab.step(1.4);
    m.pull();
  });
  await wait(2.5);
  t = await prompt();
  check('offers a timed run', /F ?Timed run, 90 seconds/.test(t), t);
  await shot('race-offer');
  await page.keyboard.press('KeyF');
  await wait(1);
  t = await prompt();
  check('the clock waits for the first grass', /Never mind.*clock starts/.test(t) && !/sq ft/.test(await corner()), t);
  await page.keyboard.down('KeyW');
  await wait(5);
  await shot('race-run');
  const ran = await page.evaluate(() => [lab.race.left, lab.race.ground.area]);
  check(
    'short grass counts',
    ran[0] > 80 && ran[0] < 89 && ran[1] > 5 && ran[1] < 22 && /^1:2\d [\d,]+ sq ft100% mown$/.test(await corner()),
    `${ran}, ${await corner()}`,
  );
  await page.evaluate(() => {
    lab.race.left = 0.5;
    lab.race.time += 85;
  });
  await wait(1);
  await page.keyboard.up('KeyW');
  await wait(1);
  t = await prompt();
  check('says how much it was', /Another timed run.*square feet. That is the one to beat/.test(t), t);
  check('and the corner keeps it', /^100% mown[\d,]+$/.test(await corner()), await corner());
  await shot('race-done');
  await page.keyboard.press('KeyQ');
  await wait(1.5);
  check('no number after getting off', (await corner()) === '');
} catch (e) {
  check('test ran', false, String(e.stack ?? e).slice(0, 600));
}
console.log(`${bad} problems`);
await close();
await server.close();
process.exit(bad ? 1 : 0);
