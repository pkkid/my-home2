// The TVs: which channel and which video they pick, what happens when one does not play, and that YouTube hears nothing before one is on. A stand-in plays YouTube.
//   node tools/tv-test.mjs [--webgl] [--real] [picture folder]      --real: also a minute with the real YouTube
import { createServer } from 'vite';
import { launch } from './browser.mjs';
import { CHANNELS, listing, ROOMS } from '../server/channels.ts';
import { readFileSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const real = args.includes('--real');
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
  width: 1280,
  height: 720,
  webgpu: !webgl,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
const asked = [];
const played = [];
const shipped = listing(JSON.parse(readFileSync('src/channels.json', 'utf8')));
const day = new Date(Date.now() - 864e5 * 30).toISOString().slice(0, 10);
const old = new Date(Date.now() - 864e5 * 400).toISOString().slice(0, 10);
const names = Object.keys(CHANNELS);
const made = Object.fromEntries(
  names.map((c, i) => [c, [1, 2, 3].map(n => [`made-up-${i}-${n}`, day]).concat([[`too-old-${i}-0`, old]])]),
);
let mode = 'good';
const owner = id =>
  names.find(
    (c, i) =>
      id.startsWith(`made-up-${i}`) || shipped.channels[c]?.some(v => v[0] === id) || id === `UULF${CHANNELS[c]}`,
  );
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 400)));
page.on('request', r => {
  if (/youtube|google|ytimg/.test(r.url())) asked.push(r.url());
});
page.on('console', m => {
  const t = m.text();
  if (t.startsWith('PLAYER ')) played.push(t.slice(7));
});
const player =
  f => `<body style="margin:0;background:#c33"><script>const say=(event,info)=>parent.postMessage(JSON.stringify({event,info}),'*'),mode='${mode}';let n=0;
const run=v=>{console.log('PLAYER '+v);setTimeout(()=>{if(mode==='bad'||(mode==='first'&&!n++))say('onError',150);else say('onStateChange',1)},150)};
addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.event==='listening')run(${JSON.stringify(f)});if(m.func==='loadVideoById')run(m.args[0]);if(m.func==='loadPlaylist')run(m.args[0].list);if(m.func==='pauseVideo')console.log('PLAYER pause');if(m.func==='test-end')say('onStateChange',0)});</script>`;
await page.route('**/channels', r => r.fulfill({ json: { made: day, channels: made } }));
await page.route('https://www.youtube-nocookie.com/**', r => {
  const u = new URL(r.request().url());
  const v = u.pathname.split('/').pop();
  return r.fulfill({ contentType: 'text/html', body: player(v === 'videoseries' ? u.searchParams.get('list') : v) });
});
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?scene=house&person=0${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => lab.rest);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    document.getElementById('enter')?.click();
  });
  await wait(1500);
  const stand = (room, far) =>
    page.evaluate(
      ([room, far]) => {
        const T = lab.THREE;
        const t = lab.world.cfg.tvs.find(q => q.room === room);
        const v = p => new T.Vector3(p[0], p[2], -p[1]);
        const c = v(t.center);
        const eye = c.clone().addScaledVector(v([...t.way.slice(0, 2), 0]).normalize(), far);
        eye.y = c.y;
        lab.player.place(eye, c);
      },
      [room, far],
    );
  /** Stands where the TV can be used. A bed or a sofa may be in the way of some spots. */
  const go = async room => {
    for (const far of [1.8, 1.4, 1.1, 2.2]) {
      await stand(room, far);
      await wait(500);
      if (/the TV/.test(await prompt())) return;
    }
  };
  const turn = (room, on) =>
    page.evaluate(
      ([room, on]) => lab.world.day.choose(lab.world.cfg.tvs.find(q => q.room === room).lamp, on),
      [room, on],
    );
  const prompt = () =>
    page.evaluate(() =>
      document.getElementById('prompt').classList.contains('on') ? document.getElementById('prompt').textContent : '',
    );
  const shot = async n => {
    if (dir) await page.screenshot({ path: `${dir}/${n}.png` });
  };
  const until = async (what, s = 8) => {
    for (let i = 0; i < s * 10; i++) {
      if (await what()) return true;
      await wait(100);
    }
    return false;
  };
  check('YouTube hears nothing before a TV is on', !asked.length, asked[0] ?? '');
  for (const room of Object.keys(ROOMS))
    await page
      .evaluate(
        c => lab.world.loading.visit(c),
        await page.evaluate(room => {
          const q = lab.world.cfg.tvs.find(t => t.room === room);
          const T = lab.THREE;
          return new T.Vector3(q.center[0], q.center[2], -q.center[1]);
        }, room),
      )
      .catch(() => {});
  for (const room of Object.keys(ROOMS)) {
    await go(room);
    await wait(1200);
    const seen = new Set();
    let wrong = '';
    let last = '';
    let twice = 0;
    for (let i = 0; i < 3; i++) {
      const n = played.length;
      await turn(room, true);
      if (!(await until(() => played.length > n))) {
        wrong ||= 'nothing played';
        break;
      }
      const v = played.at(-1);
      const c = owner(v);
      if (!ROOMS[room].includes(c) || v.startsWith('too-old')) wrong ||= v;
      if (c === last) twice++;
      last = c;
      seen.add(c);
      await wait(250);
      if (i < 2) {
        await turn(room, false);
        await wait(100);
      }
    }
    check(
      `${room}: only its own channels, and different ones`,
      !wrong && seen.size > 1 && !twice,
      wrong || [...seen].join(', '),
    );
    await wait(300);
    await shot(`tv-${room}`);
    const n = played.length;
    const before = owner(played.at(-1));
    const p = await prompt();
    check(`${room}: the TV offers the next channel`, /Turn off the TV/.test(p) && /Next channel/.test(p), p);
    await page.keyboard.press('KeyF');
    check(
      `${room}: F changes the channel`,
      (await until(() => played.length > n)) && owner(played.at(-1)) !== before,
      played.at(-1),
    );
    await turn(room, false);
    await wait(200);
    check(`${room}: off means off`, await page.evaluate(() => !document.getElementById('stream')));
  }
  await go('living');
  await wait(300);
  mode = 'first';
  let n = played.length;
  await turn('living', true);
  check('a video that does not play is skipped', await until(() => played.length === n + 2), played.slice(n).join(' '));
  await wait(500);
  check(
    'and the next one shows',
    await page.evaluate(() => !!document.getElementById('stream') && lab.world.day.screen.tv.hole.value === 1),
  );
  n = played.length;
  await page.evaluate(() =>
    document.getElementById('stream').contentWindow.postMessage(JSON.stringify({ func: 'test-end' }), '*'),
  );
  check(
    'after a video comes another of the same channel',
    (await until(() => played.length > n)) && owner(played.at(-1)) === owner(played[n - 1]),
    played.slice(n - 1).join(' '),
  );
  await turn('living', false);
  await wait(200);
  mode = 'bad';
  n = played.length;
  await turn('living', true);
  check(
    'if nothing plays, our own picture does',
    (await until(() => played.length - n >= 6)) &&
      (await until(() =>
        page.evaluate(() => !document.getElementById('stream') && !lab.world.day.screen.tv.hole.value),
      )) &&
      played.length - n === 6,
    `${played.length - n} tries`,
  );
  await turn('living', false);
  await wait(200);
  mode = 'good';
  n = played.length;
  await turn('living', true);
  check('the next time it tries again', await until(() => played.length > n));
  await turn('living', false);
  await wait(300);
  if (real) {
    await page.unroute('https://www.youtube-nocookie.com/**');
    await page.unroute('**/channels');
    await page.reload();
    await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
    await page.evaluate(() => lab.rest);
    await page.evaluate(() => {
      HTMLCanvasElement.prototype.requestPointerLock = async () => {};
      document.getElementById('enter')?.click();
    });
    await wait(1500);
    await go('living');
    await wait(500);
    for (let i = 0; i < 3; i++) {
      await turn('living', true);
      const ok = await until(() => page.evaluate(() => lab.world.day.screen?.tv.hole.value === 1), 20);
      await wait(2500);
      check(
        'the real YouTube plays',
        ok,
        await page.evaluate(() => document.getElementById('stream')?.src.replace(/\?.*/, '') ?? 'no player'),
      );
      await shot(`tv-real-${i}`);
      await turn('living', false);
      await wait(300);
    }
  }
} catch (e) {
  check('test ran to the end', false, String(e.stack ?? e).slice(0, 600));
} finally {
  await close();
  await server.close();
}
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
