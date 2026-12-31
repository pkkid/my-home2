// The house remembers its lawn: a real browser mows, everybody leaves, the service restarts, and the next visitor finds the same stripes, which then grow back over days.
//   node tools/remember-test.mjs [--webgl] [picture folder]      The service runs on a port of its own. Days go by in a copy of it, whose clock for the grass is ahead.
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { address, args, browse, check, errors, nap, run, service, stranger, until } from './stage.mjs';
const work = mkdtempSync(join(tmpdir(), 'remember-'));
const start = days =>
  service(8797, {
    state: work,
    change: days && {
      'visitors.ts': [['\n      now,\n', `\n      () => now() + ${days * 864e5},\n`]],
    },
  });
let stop = await start(0);
const { browser } = await browse('remember', { args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] });
const STRIPE = { x: 3, y: -14.5 }; // on the lawn in front of the house
const enter = async () => {
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 } });
  const page = await context.newPage();
  errors(page, 'remember');
  await page.goto(await address('&together'));
  await page.waitForSelector('#people button:not([disabled])', { timeout: 60000 });
  await page.click('#people button:not([disabled])');
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => lab.rest);
  await page.waitForSelector('#enter:not([hidden])', { timeout: 60000 });
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    lab.world.day.setTime('day', true);
  });
  await page.click('#enter');
  await nap(1000);
  return { page, leave: () => context.close() };
};
/** The map of the grass without the neighbors' lawns, which are always short. The first call must see a fresh lawn. */
let theirs = null;
const map = page =>
  page
    .evaluate(async () => {
      const { cut } = lab.world.materials;
      const { width: w, height: h } = cut.target;
      const a = await lab.renderer.readRenderTargetPixelsAsync(cut.target, 0, 0, w, h);
      let s = '';
      const b = new Uint8Array(a.buffer, a.byteOffset, a.byteLength);
      for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768));
      return btoa(s);
    })
    .then(s => {
      const b = Buffer.from(s, 'base64');
      theirs ??= Buffer.from(b);
      for (let i = 0; i < b.length; i += 4) if (theirs[i + 2]) b.fill(0, i, i + 3);
      return b;
    });
/** The share of the mown places that look different, and how much is mown. */
const differ = (a, b) => {
  let all = 0;
  let off = 0;
  for (let i = 0; i < a.length; i += 4) {
    if (a[i + 2] < 128 && b[i + 2] < 128) continue;
    all++;
    if (Math.abs(a[i + 2] - b[i + 2]) > 40 || Math.abs(a[i] - b[i]) > 8 || Math.abs(a[i + 1] - b[i + 1]) > 8) off++;
  }
  return { all, off: off / Math.max(1, all) };
};
const look = async (page, name) => {
  await until(() => page.evaluate(() => !lab.link.others.size), 25);
  await page.evaluate(({ x, y }) => {
    const V = lab.THREE.Vector3;
    const z = lab.world.mower.pose[1];
    if (lab.player.seated) lab.player.leave();
    lab.player.place(new V(x - 2.6, z + 1.65, -y + 2.4), new V(x + 3, z, -y - 0.6));
  }, STRIPE);
  await nap(900);
  if (args.dir) await page.screenshot({ path: `${args.dir}/${name}.png` });
};
const ride = page =>
  page.evaluate(({ x, y }) => {
    const { world: w, THREE } = lab;
    const m = w.mower;
    if (m.riding) return;
    const ray = new THREE.Ray(new THREE.Vector3(x, 1.5, -y), new THREE.Vector3(0, -1, 0));
    let z = -9;
    for (const s of w.solids)
      if (!s.object) {
        const h = s.bvh.raycastFirst(ray, 2);
        if (h) z = Math.max(z, h.point.y);
      }
    m.follow([x, z, -y, Math.PI / 2, 0, 0, 0, 0], true);
    m.led = null;
    m.mount();
    w.sit(m.seat, () => m.dismount());
  }, STRIPE);
const state = page =>
  page.evaluate(() => {
    const c = lab.world.materials.cut;
    const n = document.getElementById('mown');
    return { share: c.share, mown: c.mown, corner: n.hidden ? '' : n.textContent, on: lab.link.on };
  });

await run(async () => {
  let { page, leave } = await enter();
  await look(page, '0-long');
  check('a fresh lawn at first', (await state(page)).mown === 0);
  await map(page);
  await ride(page);
  await until(
    () => page.evaluate(() => lab.player.settled && lab.world.mower.since > 1 && lab.world.materials.cut.known),
    30,
  );
  check('knows what counts', await page.evaluate(() => lab.world.materials.cut.known));
  check('nothing is done yet', (await state(page)).corner === '0% mown', JSON.stringify(await state(page)));
  const drive = async (keys, s) => {
    for (const k of keys) await page.keyboard.down(k);
    await nap(s * 1000);
    for (const k of keys) await page.keyboard.up(k);
  };
  await drive(['KeyW'], 3.4);
  await drive(['KeyW', 'KeyA'], 2.6);
  await drive(['KeyW'], 2);
  await nap(1200);
  let s = await state(page);
  check('mows a stripe', s.share > 0 && s.mown > 6, JSON.stringify(s));
  await page.keyboard.press('KeyQ');
  await nap(1500);
  await look(page, '1-mown');
  const first = await map(page);
  // Everybody stands still until the service has gone to sleep, and somebody new comes
  await nap(12000);
  const v = await stranger('late');
  await nap(300);
  v.say('be', 3);
  check(
    'the lawn survives a sleep of the service',
    await until(() => v.last('house')?.[1].cut.length > 30),
    `${v.last('house')?.[1].cut.length / 4} points`,
  );
  v.close();
  await leave();
  await nap(1500);
  await stop();
  stop = await start(0); // everybody is gone, and the service starts again
  ({ page, leave } = await enter());
  s = await state(page);
  check('the next visitor finds it mown', s.mown > 6, JSON.stringify(s));
  const second = await map(page);
  const d = differ(first, second);
  check('with the same stripes', d.all > 5000 && d.off < 0.06, `${d.all} places, ${(d.off * 100).toFixed(1)}% differ`);
  await look(page, '2-next-visitor');
  // The page stays open while the service is away for six days. All other days are in lawn.test.mjs
  await stop();
  await until(async () => !(await state(page)).on, 20);
  stop = await start(6);
  check(`day 6: comes back by itself`, await until(async () => (await state(page)).on, 60));
  await nap(1000);
  s = await state(page);
  const m = await map(page);
  let z = 0;
  for (let i = 2; i < m.length; i += 4) z = Math.max(z, m[i]);
  check(`day 6: counts what is short`, s.mown > 6, JSON.stringify(s));
  check(`day 6: as high as it should be`, z > 120 && z < 148, z);
  await look(page, `3-day-6`);
  await leave();
  await stop();
  rmSync(work, { recursive: true, force: true });
});
