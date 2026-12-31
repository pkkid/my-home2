// Moves furniture with real keys and mouse buttons, in a copy of house/, so nothing real changes.   node tools/furniture-test.mjs [--webgl] [--light] [picture folder]
// --light only moves a chair and waits for its new light, with the real baker. It needs 8 GB of free memory and the GPU.
import { cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { createServer } from 'vite';
import { launch } from './browser.mjs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const dir = args.find(a => !a.startsWith('--'));
const real = resolve(realpathSync('public/data'), '../..');
const root = mkdtempSync(join(tmpdir(), 'furniture-'));
cpSync(join(real, 'house'), join(root, 'house'), { recursive: true });
const light = args.includes('--light');
const link = (d, not) => {
  mkdirSync(join(root, d), { recursive: true });
  for (const n of readdirSync(join(real, d))) if (!not.includes(n)) symlinkSync(join(real, d, n), join(root, d, n));
};
link('', ['house', 'build', '.git', 'reference']);
link('build', ['house', 'tmp']);
link('build/house', ['live']);
process.env.FURNITURE_ROOT = root;
if (!light) process.env.FURNITURE_LIGHT = 'off';
const file = f => readFileSync(join(root, 'house', f), 'utf8');
const item = (f, id) => {
  const d = JSON.parse(file(f));
  return (d.items ?? d.lights).find(i => i.id === id);
};
const server = await createServer({
  server: { port: 0, hmr: light ? undefined : false, watch: null },
  logLevel: 'error',
});
await server.listen();
const { page, close } = await launch({ width: 1280, height: 720, webgpu: !webgl });
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 700)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 400));
});
const open = async () => {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(async () => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    await lab.rest;
    const { THREE, player, world } = lab;
    window.V = (x, y, z) => new THREE.Vector3(x, z, -y);
    window.stand = async (eye, to) => {
      player.place(V(...eye), V(...to));
      await world.loading.visit(V(...eye));
      player.place(V(...eye), V(...to));
      lab.step(0.1);
    };
    window.look = to => {
      const e = lab.camera.position;
      const c = V(...to);
      const d = c.sub(e);
      player.yaw = Math.atan2(-d.x, -d.z);
      player.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
      lab.step(0.05);
    };
    window.around = id => {
      const b = new THREE.Box3();
      world.scene.traverse(o => {
        if (
          o.isMesh &&
          !o.userData.pieces &&
          [o, o.parent].some(q => String(q?.userData.name ?? q?.name).startsWith(`${id}/`))
        )
          b.expandByObject(o);
      });
      return b;
    };
    window.middle = id => {
      const b = around(id);
      const c = b.getCenter(new THREE.Vector3());
      return [c.x, -c.z, c.y].map(v => +v.toFixed(3));
    };
    window.click = () => lab.mover.use(true); // without a mouse lock a real click drags
  });
  await page.click('#enter');
};
const wait = (s = 0.1) => page.evaluate(s => lab.step(s), s);
const hud = () =>
  page.evaluate(() => {
    const h = document.getElementById('furniture');
    return h.hidden ? '' : h.innerText;
  });
const shot = async n => {
  if (dir) await page.screenshot({ path: `${dir}/${n}.png` });
};
const middle = id => page.evaluate(id => middle(id), id);
const rest = async () => {
  await page.waitForFunction(() => !lab.world.picker.without, null, { timeout: 20000 });
  await wait();
};
const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
try {
  const before = {
    office: file('layout/office.json'),
    living: file('layout/living.json'),
    lights: file('lights.json'),
  };
  await open();
  if (light) {
    const chair = 'office-chair-back';
    const time = async (name, f, limit) => {
      const t = Date.now();
      await page.waitForFunction(f, null, { timeout: limit * 1000, polling: 200 }).catch(async () => {
        throw new Error(`${name}: not after ${limit} s. ${await hud()}`);
      });
      await wait();
      const s = (Date.now() - t) / 1000;
      console.log(`     ${name} after ${s.toFixed(0)} s`);
      return s;
    };
    await page.evaluate(() => {
      stand([0.6, 0.9, 4.289], [0.6, 1.9, 3.0]);
      window.fresh = [];
      const { world } = lab;
      const old = world.light.relight.bind(world);
      world.light.relight = (a, l, t) => {
        fresh.push(`${a} ${l}`);
        old(a, l, t);
      };
      setInterval(() => lab.step(0.1), 100);
    });
    await page.keyboard.press('KeyB');
    await time('the light is ready', () => /light is ready/.test(document.getElementById('furniture').innerText), 100);
    const c0 = await middle(chair);
    await page.evaluate(c => look(c), c0);
    await shot('light-0');
    await page.evaluate(() => click());
    await page.evaluate(c => look([c[0] - 0.5, c[1] - 0.6, c[2]]), c0);
    await shot('light-1');
    await page.evaluate(() => click());
    const s = await time(
      'new light is in',
      () => /New light is in/.test(document.getElementById('furniture').innerText),
      200,
    );
    await page.waitForTimeout(3000);
    const got = await page.evaluate(() => fresh);
    check('the light that is on came first', got.includes('office day-early') && s < 90, got.join(', '));
    await shot('light-2');
    await page.keyboard.press('Control+KeyZ');
    await rest();
    await time(
      'the old light is back',
      () => !/__furniture/.test(JSON.stringify(lab.world.cfg.baked.atlases.office)),
      60,
    );
    await page.waitForTimeout(1500);
    check(
      'back in its old place, the light is the old one too',
      await page.evaluate(() => fresh.length >= 4 && fresh.slice(-2).every(f => f.startsWith('office '))),
      (await page.evaluate(() => fresh)).join(', '),
    );
    await shot('light-3');
    throw 'done';
  }
  // Off by default
  await page.evaluate(() => stand([0.6, 1.6, 4.289], [0.5, 3.1, 3.3]));
  const desk = item('layout/office.json', 'office-desk-back');
  const table = [desk.position[0] - 0.9, desk.position[1] - desk.size[1] / 2 + 0.06, desk.position[2] + desk.size[2]];
  await page.evaluate(t => look(t), table);
  check('off by default', (await hud()) === '');
  await page.evaluate(() => {
    window.held = click();
  });
  check('a click is a click', !(await page.evaluate(() => held)));
  // The Esc page switches it on
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  check(
    'Esc shows the keys',
    await page.evaluate(
      () =>
        !document.getElementById('start').classList.contains('gone') &&
        /move furniture: off/.test(document.getElementById('keys').innerText),
    ),
  );
  await shot('esc');
  await page.keyboard.press('KeyB');
  check(
    'B on it switches furniture on',
    /move furniture: on/.test(await page.evaluate(() => document.getElementById('keys').innerText)),
  );
  await page.keyboard.press('Escape');
  await page.waitForTimeout(100);
  await wait();
  check('Esc goes back', await page.evaluate(() => document.getElementById('start').classList.contains('gone')));
  // A chair on the floor
  const chair = 'office-chair-back';
  const c0 = await middle(chair);
  await page.evaluate(() => stand([0.6, 0.9, 4.289], [0.6, 1.9, 3.0]));
  await page.evaluate(c => look([c[0], c[1], c[2]]), c0);
  check('it names what is in the middle', (await hud()).length > 10, (await hud()).replaceAll('\n', ' | '));
  await shot('aimed');
  await page.evaluate(() => click());
  check('a click picks it up', await page.evaluate(() => lab.mover.busy));
  await page.evaluate(c => look([c[0] - 0.5, c[1] - 0.6, c[2]]), c0);
  await shot('held');
  const c1 = await middle(chair);
  check('it follows the view', far(c0, c1) > 0.3, `${far(c0, c1).toFixed(2)} m`);
  check('and stays on the floor', Math.abs(c0[2] - c1[2]) < 0.002);
  await page.mouse.move(640, 360);
  await page.mouse.wheel(0, 100);
  await wait();
  await page.keyboard.press('ArrowRight');
  await wait();
  await page.evaluate(() => click());
  await rest();
  const now = item('layout/office.json', chair);
  const was = JSON.parse(before.office).items.find(i => i.id === chair);
  check(
    'the layout file has the new place',
    far(now.position, was.position) > 0.3 && (((now.rotation - was.rotation) % 360) + 360) % 360 === 5,
    `${was.position} ${was.rotation} -> ${now.position} ${now.rotation}`,
  );
  await shot('placed');
  const other = JSON.parse(file('layout/office.json'));
  const old = JSON.parse(before.office);
  check(
    'and nothing else changed',
    other.items.every((q, i) => q.id === chair || JSON.stringify(q) === JSON.stringify(old.items[i])),
    other.items
      .filter((q, i) => JSON.stringify(q) !== JSON.stringify(old.items[i]))
      .map(q => q.id)
      .join(' '),
  );
  const seat = await page.evaluate(id => {
    const a = lab.world.anchors.find(a => a.item === id);
    return a && [a.points[0].x, -a.points[0].z];
  }, chair);
  check(
    'the place to sit went along',
    !seat || Math.hypot(seat[0] - now.position[0], seat[1] - now.position[1]) < 0.4,
    String(seat),
  );
  const c2 = await middle(chair);
  check(
    'looking at it in its new place finds it',
    await page
      .evaluate(
        ([c, id]) => {
          look(c);
          return (
            lab.world.picker.aim(
              new lab.THREE.Ray(lab.camera.position.clone(), lab.camera.getWorldDirection(new lab.THREE.Vector3())),
              6,
            )?.object && document.getElementById('furniture').innerText
          );
        },
        [c2, chair],
      )
      .then(t => t && !/is on\n/.test(t)),
  );
  await page.keyboard.press('KeyZ');
  await wait();
  check('Z alone does nothing', far(await middle(chair), c2) < 0.002);
  const told = () =>
    page.evaluate(id => {
      let n = 0;
      lab.world.scene.traverse(o => {
        if (o.isMesh && [o, o.parent].some(q => String(q?.userData.name ?? q?.name).startsWith(`${id}/`)))
          n += o.userData.steps ?? 0;
      });
      return n;
    }, chair);
  const t0 = await told();
  await page.keyboard.press('Control+KeyZ');
  const t1 = await told();
  await rest();
  check('Ctrl+Z puts it back', far(await middle(chair), c0) < 0.002 && file('layout/office.json') === before.office);
  check('and the picture hears of it', t1 > t0, `${t0} -> ${t1}`);
  // A mat keeps to the spot where it was picked up, and a chair below it stays. R turns, Shift is finer
  const mat = 'office-gaming-mat';
  const fold = await middle('office-chair-folding');
  const g0 = item('layout/office.json', mat).position;
  await page.evaluate(() => stand([-0.1, 1.15, 4.289], [-0.1, 0, 3.4]));
  await page.evaluate(g => look([g[0] + 0.25, g[1] + 0.06, g[2] + 0.004]), g0);
  await page.evaluate(() => click());
  await wait();
  const g1 = await middle(mat);
  check(
    'a mat does not jump into the middle of the view',
    Math.hypot(g1[0] - g0[0], g1[1] - g0[1]) < 0.012,
    `${g0} -> ${g1}`,
  );
  await page.keyboard.down('Shift');
  await wait();
  check('Shift makes the mouse finer', (await page.evaluate(() => lab.controls.fine)) < 0.5);
  await page.keyboard.press('KeyR');
  await page.keyboard.up('Shift');
  await page.keyboard.press('KeyR');
  await page.evaluate(g => look([g[0] + 0.33, g[1] + 0.06, g[2] + 0.004]), g0);
  await shot('mat');
  await page.evaluate(() => click());
  await rest();
  const g2 = item('layout/office.json', mat);
  check(
    'R turns it by 15 degrees, and with Shift by 1',
    Math.abs(((((g2.rotation - 180) % 360) + 360) % 360) - 16) < 0.01,
    String(g2.rotation),
  );
  check(
    'the chair below stays',
    far(fold, await middle('office-chair-folding')) < 0.002 && Math.abs(g2.position[0] - g0[0] - 0.08) < 0.015,
    String(g2.position),
  );
  await page.keyboard.press('Control+KeyZ');
  await rest();
  // What visitors carry away never changes the house. Picked up here, its new place is its home
  const small = 'office-thermometer';
  const f0 = item('layout/office.json', small).position;
  const away = await page.evaluate(
    ([id, p]) => {
      const { world: w } = lab;
      const t = w.small.cut(id);
      w.carry.take(t);
      lab.step(0.5);
      w.carry.put({
        point: V(p[0], p[1], p[2]).setY(p[2] - t.foot.low),
        yaw: Math.PI,
        parent: w.kept.get('office').group,
      });
      lab.step(0.5);
      const at = w.small.way(id);
      return at && [at.x, -at.z, at.y];
    },
    [small, [0.2, 0.05, g0[2]]],
  );
  check('play leaves the layout alone', !!away && file('layout/office.json') === before.office, String(away));
  const f1 = await middle(small);
  await page.evaluate(() => stand([0.3, 1.1, 4.289], [0.2, 0, 3.5]));
  await page.evaluate(c => look(c), f1);
  await page.evaluate(() => click());
  await wait();
  const f2 = await middle(small);
  check('it is picked up where it lies', far(f1, f2) < 0.02, `${f1} -> ${f2}`);
  await page.evaluate(c => look([c[0] + 0.1, c[1], c[2]]), f1);
  await shot('small');
  await page.evaluate(() => click());
  await rest();
  const f3 = item('layout/office.json', small).position;
  const home = await page.evaluate(id => {
    const { world: w } = lab;
    const t = w.small.cut(id);
    lab.step(0.1);
    const c = t.root.getWorldPosition(new lab.THREE.Vector3());
    lab.step(2);
    return [c.x, -c.z, !w.small.cuts.size];
  }, small);
  check(
    'and where it was put down is its home',
    Math.abs(f3[0] - 0.3) < 0.03 && Math.hypot(home[0] - f3[0], home[1] - f3[1]) < 0.02 && home[2],
    `${f0} -> ${f3}, ${home}`,
  );
  await page.evaluate(() => stand([0.3, 1.1, 4.289], [0.2, 0, 3.5]));
  await page.keyboard.press('Control+KeyZ');
  await rest();
  check('Ctrl+Z works for it too', file('layout/office.json') === before.office);
  // A desk with everything on it, and against the wall
  const monitor = 'office-3d-printer';
  await page.evaluate(() => stand([0.6, 1.3, 4.289], [0.5, 3.1, 3.3]));
  await page.evaluate(t => look(t), table);
  const t = await hud();
  await page.evaluate(() => click());
  const m0 = await middle(monitor);
  const m2 = await middle('office-spool');
  await page.evaluate(t => look([t[0] + 0.3, t[1] - 0.25, t[2]]), table);
  const m1 = await middle(monitor);
  check(
    'what is on a desk goes along',
    far(m0, m1) > 0.25 && Math.abs(far(m2, await middle('office-spool')) - far(m0, m1)) < 0.002,
    `${t.split('\n')[0]}: ${far(m0, m1).toFixed(2)} m`,
  );
  await shot('desk');
  await page.evaluate(t => look([t[0] - 0.5, t[1] + 2, t[2]]), table);
  const p = await page.evaluate(() => {
    const b = around('office-desk-back');
    return [b.min.x, -b.max.z, b.max.x, -b.min.z];
  });
  check('and it stays inside the room', p[0] > -1.18 && p[3] < 3.34, p.map(v => v.toFixed(2)).join(' '));
  await page.keyboard.press('KeyQ');
  await rest();
  check('Q puts it back', far(await middle(monitor), m0) < 0.002 && file('layout/office.json') === before.office);
  // A lamp from table to table, a picture on its wall
  const lamp = 'office-lamp-left';
  const l0 = item('lights.json', lamp);
  await page.evaluate(() => stand([0.2, 1.2, 4.289], [-0.4, -0.2, 3.5]));
  await page.evaluate(c => look([c[0], c[1], c[2] + 0.01]), l0.mount);
  await page.evaluate(() => click());
  const deskFront = JSON.parse(before.office).items.find(i => i.id === 'office-desk-front');
  await page.evaluate(t => look(t), [0.35, -0.1, deskFront.position[2] + deskFront.size[2]]);
  await wait();
  await shot('lamp');
  await page.evaluate(() => click());
  await rest();
  const l1 = item('lights.json', lamp);
  check(
    'a lamp moves on the table, and its light with it',
    Math.abs(l1.mount[0] - 0.35) < 0.12 &&
      Math.abs(l1.mount[0] - l0.mount[0] - (l1.position[0] - l0.position[0])) < 0.002 &&
      Math.abs(l1.mount[2] - l0.mount[2]) < 0.01,
    `${l0.mount} -> ${l1.mount}`,
  );
  const picture = 'office-abstract';
  const art = () => JSON.parse(file('layout/office.json')).art.find(a => a.id === picture).center;
  const q0 = art();
  await page.evaluate(() => stand([0.6, 1.5, 4.289], [-1.1, 1.5, 4.27]));
  await page.evaluate(c => look(c), q0);
  await page.evaluate(() => click());
  await page.evaluate(c => look([c[0], c[1] + 0.3, c[2] + 0.1]), q0);
  const q1 = await middle(picture);
  check(
    'a picture slides along its wall',
    Math.abs(q1[0] - q0[0]) < 0.03 && Math.abs(q1[1] - q0[1] - 0.3) < 0.03 && Math.abs(q1[2] - q0[2] - 0.1) < 0.03,
    `${q0} -> ${q1}`,
  );
  await page.evaluate(() => click());
  await rest();
  check('and the file has its center', far(art(), q1) < 0.03, String(art()));
  await shot('picture');
  // A page that is opened again shows the same
  await open();
  await page.evaluate(() => stand([0.6, 1.5, 4.289], [-1.1, 1.5, 4.27]));
  await rest();
  check(
    'after a reload everything is where it was put',
    far(await middle(picture), q1) < 0.003,
    `${await middle(picture)}`,
  );
  // A sofa stops visitors in its new place, and people sit on it there
  await page.keyboard.press('KeyB');
  const sofa = 'coffee-table';
  const q = item('layout/living.json', sofa);
  const s0 = [q.position[0], q.position[1], q.position[2] + q.size[2]];
  await page.evaluate(c => stand([c[0] + 0.2, c[1] - 1.5, 2.462], c), s0);
  await page.evaluate(c => look([c[0] + 0.24, c[1] - 0.42, c[2]]), s0);
  await page.waitForTimeout(700);
  await wait();
  console.log('     ', (await hud()).split('\n')[0]);
  await page.evaluate(() => click());
  await page.evaluate(c => look([c[0] + 0.64, c[1] - 0.62, c[2]]), s0);
  const chess = await middle('chess-set');
  await shot('living');
  await page.evaluate(() => click());
  await rest();
  const q2 = item('layout/living.json', sofa);
  const chess2 = item('layout/living.json', 'chess-set');
  check(
    'the coffee table moved with the chess set',
    far(q.position, q2.position) > 0.2 &&
      Math.hypot(chess[0] - chess2.position[0], chess[1] - chess2.position[1]) < 0.1,
    `${far(q.position, q2.position).toFixed(2)} m`,
  );
  const stop = await page.evaluate(
    async ([a, z]) => {
      const { player } = lab;
      const at = (x, y) => {
        player.place(V(x, y - 1.2, 0.812 + 1.65), V(x, y, 0.812 + 1.65));
        player.move.set(0, 1);
        for (let i = 0; i < 90; i++) player.update(1 / 60);
        player.move.set(0, 0);
        return -player.feet.z - (y - 1.2);
      };
      return at(...a.slice(0, 2));
    },
    [q2.position],
  );
  check('and stops visitors where it is now', stop < 1.1, `walked ${stop.toFixed(2)} m`);
  await page.keyboard.press('KeyB');
  check('B switches it off', (await hud()) === '');
} catch (e) {
  if (e !== 'done') check('finished', false, String(e.stack ?? e).slice(0, 900));
}
await close();
await server.close();
rmSync(root, { recursive: true });
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
