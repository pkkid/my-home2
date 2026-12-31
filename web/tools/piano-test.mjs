// The piano: sits down with real keys, turns the pages, plays, and looks whether the right keys go down under the right fingers.
//   node tools/piano-test.mjs [--webgl] [--phone] [--song=0,1,2,3,4,5] [picture folder]
import { createServer } from 'vite';
import { launch } from './browser.mjs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const phone = args.includes('--phone');
const only = args
  .find(a => a.startsWith('--song='))
  ?.slice(7)
  .split(',')
  .map(Number) ?? [0];
const dir = args.find(a => !a.startsWith('--'));
const wait = ms => new Promise(r => setTimeout(r, ms));
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({
  ...(phone ? { width: 844, height: 390, phone } : { width: 1280, height: 720 }),
  webgpu: !webgl,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
const asked = [];
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 500)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type()) && !/packed again/.test(m.text()))
    console.log('     browser says:', m.text().slice(0, 300));
});
page.on('request', r => {
  if (/\/piano\/|piano\.ts|pianist/.test(r.url())) asked.push(r.url());
});
const shot = async n => {
  if (dir) await page.screenshot({ path: `${dir}/${n}.png` });
};
const until = async (what, s = 10) => {
  for (let i = 0; i < s * 10; i++) {
    if (await what()) return true;
    await wait(100);
  }
  return false;
};
const prompt = () =>
  page.evaluate(() =>
    document.getElementById('prompt').classList.contains('on') ? document.getElementById('prompt').textContent : '',
  );
const state = () =>
  page.evaluate(() => {
    const p = lab.world.recital.piano;
    if (!p) return null;
    const { keys, ...s } = p.state;
    return { ...s, found: keys.length, mine: p.mine };
  });
const E = () => (phone ? page.touchscreen.tap(422, 150) : page.keyboard.press('KeyE'));
const F = () => (phone ? page.locator('#more').tap() : page.keyboard.press('KeyF'));
const before = () =>
  page.evaluate(async () => {
    const T = lab.THREE;
    const s = lab.world.cfg.seats.find(q => q.item === 'piano-bench');
    const v = p => new T.Vector3(p[0], p[2], -p[1]);
    await lab.world.loading.visit(v(s.eye));
    const at = v(s.stand);
    at.y += 1.65;
    const to = v(s.eye);
    to.y -= 0.7;
    lab.player.place(at, to);
  });
try {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/?nostream&scene=house&person=0${webgl ? '&webgl' : ''}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => lab.rest);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await (phone ? page.locator('#enter').tap() : page.click('#enter'));
  await wait(1200);
  await before();
  await wait(1200);
  check('nothing of the piano is loaded before somebody sits there', !asked.length, asked[0] ?? '');
  check('the bench can be sat on', /Sit on the/.test(await prompt()), await prompt());
  await shot('0-standing');
  await E();
  check('the piano loads', await until(async () => (await state())?.mine));
  await wait(2600);
  let s = await state();
  let p = await prompt();
  check('all 88 keys were found', s.found === 88, s.found);
  check('it offers the first song', /Play Gymnop/.test(p), p);
  check('the recorded notes are there', await until(async () => (await state()).sound), '');
  await shot('1-book');
  await F();
  await wait(350);
  await shot('2-turning');
  await wait(1300);
  s = await state();
  p = await prompt();
  check('F turns to the next song', s.song === 1 && /Clair de lune/.test(p), p);
  await shot('3-turned');
  const count = await page.evaluate(() => lab.world.recital.piano.count);
  for (let i = 1; i < count; i++) {
    await F();
    await wait(300);
  }
  s = await state();
  check('and around again to the first', s.song === 0);
  await wait(1200);
  const listen = () =>
    page.evaluate(
      () =>
        new Promise(done => {
          const out = { misses: [], wrong: 0, due: 0, frames: 0, loud: 0, worst: 0 };
          const m = lab.world.sounds.music;
          const a = m.ctx.createAnalyser();
          const d = new Float32Array(2048);
          m.out.connect(a);
          const t0 = performance.now();
          let last = t0;
          const go = () => {
            const n = performance.now();
            out.worst = Math.max(out.worst, n - last);
            last = n;
            const c = lab.world.recital.piano.check();
            out.misses.push(...c.misses);
            out.due += c.due;
            out.wrong += c.down.filter(v => v < 0.9).length;
            out.frames++;
            a.getFloatTimeDomainData(d);
            for (const v of d) out.loud = Math.max(out.loud, Math.abs(v));
            if (n - t0 < 5000) requestAnimationFrame(go);
            else {
              m.out.disconnect(a);
              out.misses.sort((x, y) => x - y);
              done({
                frames: out.frames,
                due: out.due,
                wrong: out.wrong,
                loud: +out.loud.toFixed(3),
                worst: Math.round(out.worst),
                miss: out.misses.length
                  ? [0.5, 0.95, 1].map(
                      q =>
                        +(
                          out.misses[Math.min(out.misses.length - 1, Math.floor(q * out.misses.length))] * 1000
                        ).toFixed(1),
                    )
                  : null,
              });
            }
          };
          go();
        }),
    );
  for (const i of only) {
    while ((await state()).song !== i) {
      await F();
      await wait(1300);
    }
    await E();
    await wait(3500);
    s = await state();
    check(`${s.title}: it plays`, s.playing && s.there === 1, `${s.time.toFixed(1)} of ${s.length} s`);
    if (!i) {
      await shot('4-playing');
    }
    if (i) {
      await page.evaluate(t => {
        const p = lab.world.recital.piano;
        p.stop();
        p.play(t);
      }, [0, 82, 58, 40, 60, 52][i]);
      await wait(1200);
    }
    const l = await listen();
    await shot(`5-playing-${i}`);
    check(`${s.title}: the keys go down`, l.due > 50 && l.wrong < l.due * 0.02, `${l.wrong} of ${l.due} not down`);
    check(`${s.title}: under the fingers`, l.miss && l.miss[1] < 13, `${l.miss} mm (middle, 95 %, worst)`);
    check(`${s.title}: it sounds`, l.loud > 0.02 && l.loud < 0.99, `peak ${l.loud}, longest frame ${l.worst} ms`);
    if (i === 1) {
      await until(async () => (await state()).time > 91.5, 12);
      s = await state();
      check('the leaf turns in the middle of a long song', s.spread === 1, s.time.toFixed(1));
      await shot('6-second-leaf');
    }
    if (!i) {
      {
        const p = await prompt();
        check('the words are out of the way', !p || /^Is it slow/.test(p), p);
      }
      await page.keyboard.press('KeyM');
      await wait(300);
      check(
        'M turns the music off',
        await page.evaluate(() => {
          const m = lab.world.sounds.music;
          return m.out.gain.value < 0.01;
        }),
      );
      await page.keyboard.press('KeyM');
    }
    await E();
    await wait(1300);
    s = await state();
    check(`${s.title}: E stops it`, !s.playing && s.there === 0);
  }
  await E();
  await wait(2500);
  if (phone) {
    const b = await page.locator('#stick').boundingBox();
    const x = b.x + b.width / 2;
    const y = b.y + b.height / 2;
    const cdp = await page.context().newCDPSession(page);
    const touch = (type, ...p) =>
      cdp.send('Input.dispatchTouchEvent', { type, touchPoints: p.map(([x, y]) => ({ x, y, id: 1 })) });
    await touch('touchStart', [x, y]);
    await touch('touchMove', [x, y + 45]);
    await wait(500);
    await touch('touchEnd');
  } else {
    await page.keyboard.down('KeyS');
    await wait(250);
    await page.keyboard.up('KeyS');
  }
  await wait(1200);
  s = await state();
  check('standing up stops it', !s.playing && !s.mine, JSON.stringify(s));
  check('and the hands are gone', await page.evaluate(() => !lab.world.recital.piano.stage.children[0].visible));
  await shot('7-after');
} catch (e) {
  check('test ran to the end', false, String(e.stack ?? e).slice(0, 600));
} finally {
  await close();
  await server.close();
}
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
