// Puts on the VR headset in the living room with real keys, plays a little of Block Party, and takes it off again: node tools/test.mjs headset
// Its pictures are in build/tmp/headset afterwards.
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const dir = resolve(import.meta.dirname, '../../build/tmp/headset');
mkdirSync(dir, { recursive: true });
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, typeof info === 'string' ? info : JSON.stringify(info));
};
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1280, height: 800, webgpu: !webgl });
page.setDefaultTimeout(20000);
page.on('pageerror', e => check('page error', false, String(e?.stack ?? e).slice(0, 400)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
const nap = ms => page.waitForTimeout(ms);
const shot = async n => {
  await page.screenshot({ path: `${dir}/${n}.png` });
};
const key = k => page.keyboard.press(k);
const prompt = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.innerText.replace(/\s+/g, ' ') : '';
  });
const now = () =>
  page.evaluate(() => {
    const h = lab.world.headset;
    return {
      on: h.on,
      state: h.party?.state ?? '',
      at: h.party?.now ?? 0,
      cut: h.party?.round?.blocks.filter(b => b.state === 'cut').length ?? 0,
      paused: !!h.party?.paused,
      sheets: document.querySelectorAll('#party').length,
      feet: lab.player.feet.toArray().map(q => +q.toFixed(2)),
      lies: h.things.every(t => t.o.position.distanceTo(t.from.at) < 1e-6),
      seated: lab.player.seated,
    };
  });
const until = async (f, ms = 15000) => {
  const t = Date.now();
  while (Date.now() - t < ms) {
    if (f(await now())) return true;
    await nap(50);
  }
  return false;
};
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  const loaded = () =>
    page.evaluate(
      () =>
        performance.getEntriesByType('resource').filter(r => /src\/vr\/(party|stage)\b|songs\/.*mp3/.test(r.name))
          .length,
    );
  check('the game is not loaded before', (await loaded()) === 0);
  check('all three things are there', (await page.evaluate(() => lab.world.headset.things.length)) === 3);
  // Twice, because the eyes first settle at the height of the character
  for (let i = 0; i < 2; i++) {
    await page.evaluate(() => {
      const p = lab.world.cfg.placed['vr-headset'];
      const { y } = lab.camera.position;
      lab.player.place(
        new lab.THREE.Vector3(p[0] + 1.6, Math.abs(y - p[2] - 1.2) < 0.4 ? y : p[2] + 1.17, -p[1]),
        new lab.THREE.Vector3(p[0] + 0.05, p[2] + 0.06, -p[1]),
      );
    });
    await nap(700);
  }
  await nap(1100);
  check('offers it', /Put on the VR headset/.test(await prompt()), await prompt());
  await shot('1-shelf');
  const before = await now();
  await key('KeyE');
  await nap(700);
  await shot('2-lift');
  await nap(450);
  await shot('3-on');
  check('the game opens', await until(s => s.state === 'menu'));
  await nap(900);
  await shot('4-menu');
  check('nothing else is said', (await prompt()) === '');
  for (const k of ['KeyT', 'KeyR', 'KeyN', 'KeyH', 'KeyL', 'Tab']) await key(k);
  await nap(200);
  check(
    'the keys of the house do nothing',
    await page.evaluate(
      () =>
        !document.getElementById('needs').classList.contains('up') &&
        lab.world.headset.on &&
        !document.body.classList.contains('free') &&
        !document.getElementById('bar').checkVisibility(),
    ),
  );
  await page.evaluate(() => {
    lab.world.headset.party.auto = 0.02;
    lab.needs.level.relaxed = 0.5;
  });
  await key('KeyE');
  check('a song begins', await until(s => s.state === 'playing'));
  check('blocks are cut', await until(s => s.cut >= 3, 14000), await now());
  await shot('5-play');
  check('playing relaxes', await page.evaluate(() => lab.needs.level.relaxed > 0.5));
  await key('Escape');
  await nap(400);
  const a = await now();
  await nap(700);
  const b = await now();
  check('Esc stops the song', a.paused && a.at === b.at, [a.at, b.at]);
  await shot('6-esc');
  await key('Escape');
  check('and it goes on', await until(s => !s.paused && s.at > b.at + 0.5));
  await key('KeyQ');
  await until(s => s.state !== 'playing');
  await nap(300);
  if ((await now()).state === 'results') await key('KeyQ');
  check('back to the songs', await until(s => s.state === 'menu'));
  await key('KeyQ');
  await nap(800);
  await shot('7-off');
  check('takes it off', await until(s => !s.on), await now());
  await nap(1100);
  const after = await now();
  check(
    'everything lies on the shelf, and the visitor stands where they stood',
    after.lies &&
      !after.sheets &&
      !after.seated &&
      Math.hypot(after.feet[0] - before.feet[0], after.feet[2] - before.feet[2]) < 0.05,
    [before.feet, after],
  );
  await shot('8-after');
  await page.keyboard.down('KeyS');
  await nap(500);
  await page.keyboard.up('KeyS');
  const walked = await now();
  check('walking works again', Math.hypot(walked.feet[0] - after.feet[0], walked.feet[2] - after.feet[2]) > 0.3);
} catch (e) {
  check('the test ran to its end', false, String(e?.stack ?? e).slice(0, 500));
  await shot('error').catch(() => {});
}
await close();
await server.close();
process.exit(bad ? 1 : 0);
