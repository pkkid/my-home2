// What low needs do: dirt and what it leaves behind, tired eyes, no jump for the hungry, doors that slam, the bathroom, and that none of it happens during a game or on the tour. The rules alone are in needs.test.mjs.
//   node tools/test.mjs woes     PICTURES=<folder> takes pictures on the way
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
const webgl = process.argv.includes('--webgl');
const dir = process.env.PICTURES;
if (dir) mkdirSync(dir, { recursive: true });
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
page.on('pageerror', e => check('page error', false, String(e.stack || e.message || e.name || e).slice(0, 500)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
page.on('requestfailed', r =>
  console.log(
    '     did not load:',
    r
      .url()
      .replace(/^.*?:\d+/, '')
      .slice(0, 160),
  ),
);
const wait = s => page.evaluate(t => lab.step(t), s);
const shot = async n => {
  if (dir) await page.screenshot({ path: `${dir}/${n}.png` });
};
const prompt = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.textContent : '';
  });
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
const set = o =>
  page.evaluate(o => {
    Object.assign(lab.needs.level, { fed: 0.8, hydrated: 0.8, clean: 0.8, rested: 0.8, relaxed: 0.8 }, o);
    lab.step(0.1);
  }, o);
const hall = () => stand(0.2, 1.2, 0, [0.2, 4, 1.4]);
const walk = async s => {
  await page.keyboard.down('KeyW');
  await wait(s);
  await page.keyboard.up('KeyW');
};
const is = () =>
  page.evaluate(() => ({
    line: lab.woes.line,
    shown: lab.woes.shown,
    ...lab.world.smells,
    load: lab.player.load,
    short: lab.player.short,
    winded: lab.player.winded,
    seat: lab.player.seatNow?.id ?? '',
    bath: lab.needs.bathroom,
    step: lab.world.crowd.me.smudge.step,
  }));
try {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/?nostream&scene=house&person=0${webgl ? '&webgl' : ''}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await page.evaluate(async () => {
    await lab.world.loading.prepare('day');
    lab.world.day.setTime('day', true);
    lab.step(0.3);
  });
  await page.waitForFunction(() => lab.world.crowd.me, null, { timeout: 60000 });
  let s;

  await hall();
  await walk(0.6);
  s = await is();
  check('nobody starts dirty', !s.shown && !s.prints && !s.puffs && !s.flies && s.load === 1, JSON.stringify(s));
  await set({ clean: 0.01 });
  await hall();
  await walk(1);
  s = await is();
  check(
    'dirt leaves footprints, a smell, and flies',
    s.shown === 3 && s.step === 3 && s.prints > 0 && s.puffs > 0 && s.flies === 4,
    JSON.stringify(s),
  );
  await shot('dirt');
  await page.evaluate(() => lab.needs.did('hands'));
  await wait(0.1);
  check('washed hands are clean, and nothing else', (await is()).shown === 7);
  await set({});
  await wait(45);
  s = await is();
  check('and all of it goes away', !s.shown && !s.prints && !s.puffs && !s.flies, JSON.stringify(s));

  await set({ fed: 0.01, relaxed: 0.01 });
  await hall();
  const jumps = [];
  for (let i = 0; i < 3; i++)
    jumps.push(
      await page.evaluate(() => {
        lab.player.jump();
        const j = lab.player.jumping;
        lab.step(1);
        return j;
      }),
    );
  check('only the third try jumps', jumps.join() === 'false,false,true', jumps.join());
  const quick = await page.evaluate(() => {
    const o = lab.world.openings.find(o => o.cfg.id.startsWith('closet-foyer-left'));
    const use = lab.world.usual(o.parts[0].object, new lab.THREE.Vector3());
    const time = () => {
      use.use();
      let t = 0;
      while (o.t !== o.target && t < 3) {
        lab.step(0.03);
        t += 0.03;
      }
      return t;
    };
    lab.needs.level.relaxed = 0.01;
    const a = time();
    time();
    lab.needs.level.relaxed = 0.8;
    lab.step(0.1);
    return [a, time()];
  });
  check('doors slam', quick[0] < quick[1] * 0.6, quick.map(t => t.toFixed(2)).join(' and then '));

  await set({ rested: 0.01 });
  check('tired people walk slower', (await is()).load === 0.75);
  const sofa = await page.evaluate(() => {
    const { eye, stand } = lab.world.cfg.seats.find(q => q.item === 'sofa-1');
    return { eye, stand };
  });
  await stand(...sofa.stand, [sofa.eye[0], sofa.eye[1], sofa.eye[2] - 0.75]);
  await page.keyboard.press('KeyE');
  let slept = false;
  for (let i = 0; i < 32 && !slept; i++) {
    await wait(0.5);
    slept = await page.evaluate(() => lab.woes.dozes);
  }
  check('they nod off on the sofa', slept);
  await page.evaluate(() => {
    lab.player.yaw += 0.1;
    lab.step(0.05);
  });
  check('and a look around wakes them', !(await page.evaluate(() => lab.woes.dozes)));
  await walk(1.5);

  // A whole sleep in bed, from aiming at the blanket. The young ones sleep only in their own room
  const bed = item =>
    page.evaluate(i => {
      const { eye, stand, way } = lab.world.cfg.seats.find(q => q.item === i);
      return [stand, [eye[0] + way[0] * 0.75, eye[1] + way[1] * 0.75, eye[2] - 0.5]];
    }, item);
  const lie = async item => {
    const [[x, y, z], to] = await bed(item);
    await stand(x + (to[0] - x) * 0.05, y, z, to);
    const said = await prompt();
    await page.keyboard.press(/Make the bed/.test(said) ? 'KeyF' : 'KeyE');
    await wait(7);
    return said;
  };
  const who = n =>
    page.evaluate(n => {
      lab.world.who = n;
    }, n);
  const sleeps = () => page.evaluate(() => lab.woes.sleeping);
  await set({ rested: 0.1 });
  await who(2);
  let said = await lie('bedroom-b-bed');
  check('nobody young sleeps in the wrong bed', /Lie down/.test(said) && !(await sleeps()), said);
  await walk(1.6);
  said = await lie('bedroom-a-bed');
  check('but in their own', /Lie down/.test(said) && (await sleeps()), said);
  await shot('lids');
  await wait(7);
  check(
    'it gets dark',
    await page.evaluate(
      () =>
        +document.getElementById('slumber').style.opacity === 1 &&
        document.getElementById('slumber').className === 'on',
    ),
  );
  await shot('asleep');
  await wait(24);
  check(
    'and they wake up rested',
    !(await sleeps()) &&
      (await page.evaluate(
        () => lab.needs.level.rested > 0.9 && document.getElementById('slumber').style.opacity === '0',
      )),
    String(await page.evaluate(() => lab.needs.level.rested)),
  );
  await walk(1.6);
  await who(0);

  await set({});
  await page.evaluate(() => {
    lab.needs.bladder = 1;
    lab.needs.due = 5;
  });
  await stand(6.15, 9.75, 0, [5.55, 9.797, 0.42]);
  s = await is();
  check(
    'steps are short and slow when it is urgent',
    s.load === 0.8 &&
      s.short < 0.7 &&
      s.winded &&
      (await page.evaluate(
        () => !document.getElementById('go').hidden || (lab.panel.tick(1, true), !document.getElementById('go').hidden),
      )),
    JSON.stringify(s),
  );
  check('one can sit on the toilet', /Sit on the toilet/.test(await prompt()), await prompt());
  await page.keyboard.press('KeyE');
  await wait(6);
  s = await is();
  check('that helps', s.seat === 'half-bath-toilet/seat#0' && !s.bath && s.short === 1, JSON.stringify(s));
  await shot('toilet');
  await walk(1.6);
  await hall();
  let line = '';
  for (let i = 0; i < 40 && !/flush/i.test(line); i++) {
    await wait(0.5);
    line = (await is()).line;
  }
  check('somebody notices who does not flush', /flush/i.test(line), line);

  await set({ fed: 0, hydrated: 0, clean: 0, rested: 0, relaxed: 0 });
  await page.evaluate(() => {
    lab.needs.bladder = 1;
    lab.needs.due = 5;
    lab.player.halt();
    Object.defineProperty(lab.race, 'on', { value: true, configurable: true });
  });
  await wait(9);
  s = await is();
  check(
    'during a game only the smudges stay',
    (s.shown & 3) === 1 && !s.line && s.load === 1 && !s.winded && !s.flies,
    JSON.stringify(s),
  );
  await page.evaluate(() => {
    delete lab.race.on;
    Object.defineProperty(lab.race, 'on', { get: () => false, configurable: true });
    const c = lab.cards;
    window.kept = c.told;
    c.told = { ...c.told, phase: 'on', seats: [{ who: lab.world.who, level: 2, away: true, stand: false, cubes: 0 }] };
    lab.step(1);
  });
  check(
    'whoever left the card game in the middle still has needs',
    await page.evaluate(
      () => lab.cards.on && lab.world.carry && document.getElementById('ail').className !== '' && lab.player.load < 0.7,
    ),
    await page.evaluate(() => `${lab.cards.on} ${lab.player.load}`),
  );
  await shot('empty');
  await set({ fed: 0 });
  await page.evaluate(() => {
    lab.cards.told = kept;
    lab.woes.starved = 119.5;
    lab.step(4);
  });
  check(
    'with nothing in the stomach they faint',
    await page.evaluate(() => lab.woes.fainted && document.getElementById('slumber').textContent === 'You fainted'),
  );
  await shot('faint');
  await wait(11);
  check(
    'and get up again',
    await page.evaluate(
      () =>
        !lab.woes.fainted &&
        !lab.player.posture &&
        lab.needs.level.fed > 0.1 &&
        document.getElementById('slumber').style.opacity === '0',
    ),
    await page.evaluate(() => `${lab.player.posture} ${lab.needs.level.fed}`),
  );
  await wait(1);
  await shot('after');
  await page.evaluate(() => {
    lab.chores.tour = true;
    lab.step(0.1);
  });
  check('the tour has none of it', (await is()).shown === 0);
} catch (e) {
  check('the test runs', false, String(e.stack ?? e).slice(0, 600));
} finally {
  await close();
  await server.close();
  process.exit(bad ? 1 : 0);
}
