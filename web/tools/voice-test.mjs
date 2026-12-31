// Voices: the real house and a small second page talk with each other through the real service on this computer. Chrome's made-up microphone beeps.
//   node tools/voice-test.mjs [--webgl] [picture folder]
import { address, args, browse, check, nap, run, service, until } from './stage.mjs';
const PORT = 8797;
const dir = args.dir ?? '../build/tmp/voice';
await service(PORT, { vars: { VOICES: 'local' } });
const { page, context } = await browse('voice', {
  width: 1440,
  height: 810,
  args: [
    '--mute-audio',
    '--autoplay-policy=no-user-gesture-required',
    '--use-fake-device-for-media-stream',
    '--use-fake-ui-for-media-stream',
  ],
});
page.on('response', async r => {
  if (/\.json($|\?)|channels/.test(r.url()) && /html/.test(r.headers()['content-type'] ?? ''))
    console.log('     html instead of', r.url());
});
const shot = async n => {
  if (dir) await page.screenshot({ path: `${dir}/voice-${n}.png` });
};
const facts = () => page.evaluate(() => lab.voice.facts);
const pick = id => page.evaluate(i => document.querySelector(`#voicerow [data-id="${i}"]`).click(), id);
await run(async () => {
  await page.addInitScript(() => {
    window.mics = 0;
    const m = navigator.mediaDevices;
    const was = m?.getUserMedia.bind(m);
    if (m)
      m.getUserMedia = c => {
        window.mics++;
        return sessionStorage.getItem('slow')
          ? new Promise(r => {
              window.allow = () => r(was(c));
            })
          : was(c);
      };
    if (sessionStorage.getItem('slow')) navigator.permissions.query = async () => ({ state: 'prompt' });
  });
  await page.goto(await address('&together'));
  await page.waitForSelector('#people:not([hidden])', { timeout: 60000 });
  await page.click('#people button:nth-child(3)');
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.waitForSelector('#enter:not([hidden])');
  await shot('start');
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await nap(1500);
  check(
    'alone, nobody is asked for the microphone',
    (await page.evaluate(() => window.mics)) === 0 && !(await facts()).mic,
  );
  // The other one: only the connections, with a tone as a voice, two meters in front of the visitor
  const other = await context.newPage();
  await other.goto(new URL('/src/voice.css', await address()).href);
  await other.evaluate(async () => {
    const { Calls } = await import('/src/engine/calls.ts');
    const ctx = new AudioContext();
    const tone = ctx.createOscillator();
    const out = ctx.createMediaStreamDestination();
    const g = ctx.createGain();
    g.gain.value = 0.3;
    tone.connect(g).connect(out);
    tone.start();
    await ctx.resume();
    const ws = new WebSocket(`ws://${location.host}/together`);
    const say = (...m) => ws.send(JSON.stringify(m));
    let list = [];
    const calls = (window.calls = new Calls(
      (w, x) => say('call', w, x),
      () => say('relay'),
      (p, t) => {
        window.meter = null;
        if (t) {
          const el = new Audio();
          el.muted = true;
          el.srcObject = new MediaStream([t]);
          el.play();
          const a = ctx.createAnalyser();
          ctx.createMediaStreamSource(el.srcObject).connect(a);
          window.meter = () => {
            const d = new Float32Array(2048);
            a.getFloatTimeDomainData(d);
            return Math.max(...d);
          };
        }
      },
    ));
    window.say = say;
    window.voice = does => {
      window.does = does;
      say('voice', does, calls.page);
      calls.set(list, does);
    };
    calls.speak(out.stream.getAudioTracks()[0]);
    ws.onmessage = e => {
      if (e.data === '.') return;
      const [k, a, b] = JSON.parse(e.data);
      if (k === 'voices') {
        list = a.filter(o => o[2] !== calls.page);
        calls.set(list, window.does ?? 0);
      } else if (k === 'call') calls.hear(a, b);
      else if (k === 'relay') calls.relay(a);
    };
    await new Promise(r => {
      ws.onopen = r;
    });
    say('hi', `made-up-visitor-voice-${Date.now()}`);
    say('be', 0);
    window.at = (x, y, z) =>
      say('at', Math.round(x * 100), Math.round(y * 100), Math.round(z * 100), 0, 0, 0, 0, 0, 82, 0, 0);
  }, PORT);
  await page.bringToFront();
  const feet = await page.evaluate(() => lab.player.feet.toArray());
  const stand = far => other.evaluate(p => window.at(...p), [feet[0], feet[1], feet[2] - far]);
  await stand(2);
  await other.evaluate(() => window.voice(3));
  check('with company, the microphone is taken', await until(async () => (await facts()).mic));
  check(
    'the two are connected',
    await until(async () => (await facts()).connected === 1, 20),
    JSON.stringify(await facts()),
  );
  check('always on: the microphone is live', (await facts()).live);
  check(
    'the other one is heard',
    await until(async () => {
      const [h] = (await facts()).heard;
      return h?.loud > 0.8 && h.level > 0.05;
    }),
    JSON.stringify((await facts()).heard),
  );
  check(
    'and hears this one',
    await until(() => other.evaluate(() => window.meter?.() > 0.01)),
    String(await other.evaluate(() => window.meter?.())),
  );
  check(
    'signs for both',
    await page.evaluate(
      () => !!document.querySelector('#voice .mic.live') && document.querySelectorAll('#voice img').length === 1,
    ),
  );
  await shot('talk');
  await stand(8);
  check(
    'further away it is quieter',
    await until(async () => {
      const { loud } = (await facts()).heard[0];
      return loud > 0.05 && loud < 0.5;
    }),
    JSON.stringify((await facts()).heard),
  );
  await stand(17);
  check('far away it is gone', await until(async () => (await facts()).heard[0].loud === 0));
  await stand(2);
  // The menu
  await page.keyboard.press('Escape');
  await nap(700);
  await shot('menu');
  const off = await page.evaluate(
    () =>
      [...document.querySelectorAll('#foot button')]
        .filter(b => b.offsetParent)
        .filter(b => {
          const r = b.getBoundingClientRect();
          return r.left < 0 || r.right > innerWidth || r.bottom > innerHeight;
        }).length,
  );
  check('all choices are on the screen', off === 0);
  await page.evaluate(() => document.querySelector('#voicerow .one').click());
  check('one is muted', await until(async () => (await facts()).heard[0].loud === 0));
  await page.evaluate(() => document.querySelector('#voicerow .one').click());
  check('and heard again', await until(async () => (await facts()).heard[0].loud > 0.8));
  await pick('mute');
  check('mute others', await until(async () => (await facts()).does === 1 && (await facts()).heard[0]?.loud === 0));
  await pick('mute');
  await pick('press');
  await page.click('#enter');
  await nap(400);
  check(
    'press to talk: quiet at first',
    await until(async () => {
      const f = await facts();
      return f.mic && !f.live;
    }),
  );
  await page.keyboard.down('KeyZ');
  check('live while Z is held', await until(async () => (await facts()).live, 2));
  await page.keyboard.up('KeyZ');
  check('and quiet again', await until(async () => !(await facts()).live, 2));
  await pick('off');
  check(
    'off: the microphone is given back, the other is still heard',
    await until(async () => {
      const f = await facts();
      return !f.mic && f.does === 2 && f.connected === 1 && f.heard[0]?.level > 0.05;
    }),
    JSON.stringify(await facts()),
  );
  await pick('on');
  check('on again', await until(async () => (await facts()).live));
  await other.evaluate(() => window.voice(0));
  check(
    'nobody left: the microphone is given back',
    await until(async () => {
      const f = await facts();
      return !f.mic && !f.connected;
    }),
  );
  await other.evaluate(() => window.voice(3));
  check(
    'and they find each other again',
    await until(async () => {
      const f = await facts();
      return f.live && f.connected === 1;
    }, 20),
  );
  // Somebody is here already, and the browser asks: it does so before the house takes the mouse
  await page.evaluate(() => sessionStorage.setItem('slow', '1'));
  await page.reload();
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 120000 });
  await page.waitForSelector('#enter:not([hidden])');
  await nap(500);
  check('not asked before walking in', (await page.evaluate(() => window.mics)) === 0);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  const gone = () => page.evaluate(() => document.getElementById('start').classList.contains('gone'));
  await page.click('#enter');
  await nap(600);
  check('the first screen waits for the answer', (await page.evaluate(() => window.mics)) === 1 && !(await gone()));
  await page.evaluate(() => window.allow());
  check(
    'and then the visit begins, with a voice',
    (await until(async () => (await gone()) && (await facts()).live)) &&
      (await until(async () => (await facts()).connected === 1, 20)),
  );
});
