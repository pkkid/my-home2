// Hide and seek through the real service on this computer: a real browser plays two rounds with made-up visitors, once seeking and once hiding, and one of them leaves. The service is a copy with shorter waits.
//   node tools/hide-test.mjs [--webgl] [--phone] [picture folder]
import { address, args, browse, check, nap, run, service, stranger, until } from './stage.mjs';
const { webgl, phone } = args;
// a copy with shorter waits
const quit = await service(8795, {
  change: {
    'game.ts': [
      ['CALL = 20_000', 'CALL = 3_000'],
      ['HIDE = 30_000', 'HIDE = 6_000'],
    ],
  },
});
const visitor = async who => {
  const v = await stranger(who);
  v.say('be', who);
  v.at = (x, y, z, yaw = 0, eye = 1.65, ahead = 0) =>
    v.say('at', ...[x * 100, y * 100, z * 100, yaw * 500, 0, ahead * 20, 0, 0, eye * 50, 0, 0].map(Math.round));
  return Object.defineProperties(v, { who: { value: who }, game: { get: () => v.last('game')?.[1] ?? null } });
};
const { page } = await browse('hide', { haste: 4, phone, ...(phone && { width: 844, height: 390 }) });
const shot = async n => {
  if (args.dir)
    await page.screenshot({
      path: `${args.dir}/hide-${phone ? 'phone-' : ''}${webgl ? 'gl-' : ''}${n}.png`,
      scale: 'css',
    });
};
const hud = () =>
  page.evaluate(() => {
    const e = document.getElementById('game');
    return e.hidden ? '' : e.innerText.replace(/\s+/g, ' ');
  });
const prompt = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.textContent : '';
  });
const press = async (key, button) => {
  if (phone) await page.locator(button ?? '#game button').dispatchEvent('pointerdown');
  else await page.keyboard.press(key);
};
const place = (at, to) =>
  page.evaluate(
    ([a, b]) => {
      const V = lab.THREE.Vector3;
      lab.player.place(new V(...a), new V(...b));
    },
    [at, to],
  );
const ground = await (async () => -0.3)(); // the front lawn beside the walkway, about
await run(async () => {
  await page.goto(await address('&together'));
  await page.waitForSelector('#people:not([hidden])', { timeout: 60000 });
  await page.click('#people button:nth-child(3)');
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.waitForSelector('#enter:not([hidden])');
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await nap(700);
  await page.evaluate(() => {
    lab.world.day.setTime('day', true);
  });
  if (!phone) {
    await page.keyboard.press('KeyH');
    check('alone, there is nobody to play with', await until(async () => /Nobody else/.test(await hud())), await hud());
    await nap(3700);
  }
  check('nothing is shown without a game', (await hud()) === '', await hud());
  const a = await visitor(0);
  const b = await visitor(1);
  let y = ground;
  const spot = await page.evaluate(() => {
    const f = lab.player.feet;
    return [f.x, f.y, f.z];
  });
  y = spot[1];
  a.at(spot[0] + 1, y, spot[2] - 3);
  b.at(spot[0] - 1, y, spot[2] - 3);
  await until(() => page.evaluate(() => lab.link.others.size === 2));
  // Somebody asks. Whoever does not answer sees one line for a while, and nothing else
  a.say('play', 1);
  check('a call is one small line', await until(async () => /Hide and seek\?/.test(await hud())), await hud());
  await shot('call');
  await press('KeyH');
  check('joining is told', await until(() => a.game?.players.includes(2)), JSON.stringify(a.game));
  check('and says so', await until(async () => /Waiting/.test(await hud())), await hud());
  b.say('play', 1);
  check('with everybody in, it starts at once', await until(() => a.game?.phase === 'hide'), JSON.stringify(a.game));
  const all = { 0: a, 1: b };
  const roles = [];
  let gone = null;
  for (let round = 1; round <= 2; round++) {
    const { seeker } = a.game;
    roles.push(seeker === 2 ? 'seeks' : 'hides');
    console.log(`-- round ${round}: the page ${roles.at(-1)}`);
    if (seeker === 2) {
      check(
        'the seeker sees nothing but the count',
        await until(() =>
          page.evaluate(() => {
            const d = document.getElementById('dark');
            return !d.hidden && Number(d.querySelector('b').textContent) > 3;
          }),
        ),
      );
      await shot('count');
      const from = await page.evaluate(() => lab.player.feet.toArray());
      if (phone) await page.locator('#jump').dispatchEvent('pointerdown');
      else {
        await page.keyboard.down('KeyW');
        await page.keyboard.press('Space');
        await nap(800);
        await page.keyboard.up('KeyW');
        await page.keyboard.press('KeyC');
      }
      await nap(300);
      const to = await page.evaluate(() => lab.player.feet.toArray());
      check(
        'and does not move',
        Math.hypot(...to.map((v, i) => v - from[i])) < 0.02 && (await page.evaluate(() => !lab.player.ducks)),
        JSON.stringify(to.map((v, i) => +(v - from[i]).toFixed(2))),
      );
      const x = spot[0];
      const z = spot[2];
      a.at(x, y, z - 5, 0, 0.58);
      b.at(x + 6, y, z, 0, 1.65);
      check('the count ends', await until(() => a.game.phase === 'seek', 34));
      check(
        'then the seeker sees again',
        await until(() => page.evaluate(() => document.getElementById('dark').hidden && !lab.player.frozen)),
      );
      check('the line says how many', await until(async () => /^2 to find [45]:/.test(await hud())), await hud());
      await place([x, y + 1.65, z - 1.6], [x, y + 0.4, z - 5]);
      await nap(700);
      check('from far away there is no prompt', !/Found/.test(await prompt()), await prompt());
      await place([x, y + 1.65, z - 3.4], [x, y + 0.42, z - 4.95]);
      await nap(700);
      check('close by there is', /Found you/.test(await prompt()), await prompt());
      await shot('found');
      await page.evaluate(() => {
        lab.player.pitch = 0.2;
      });
      await nap(300);
      check('but only while looking at them', !/Found/.test(await prompt()), await prompt());
      a.at(-0.45, 0, -0.55, Math.PI, 1.65);
      await place([-0.45, 1.6, 1.0], [-0.45, 1.2, -0.55]);
      await nap(900);
      check('a closed door is in the way', !/Found/.test(await prompt()), await prompt());
      await shot('door');
      a.at(x, y, z - 5, 0, 0.58);
      await place([x, y + 1.65, z - 3.4], [x, y + 0.42, z - 4.95]);
      await nap(700);
      if (phone) await page.touchscreen.tap(500, 150);
      else await page.keyboard.press('KeyE');
      check('finding is told to everybody', await until(() => b.game.found.join() === '0'), JSON.stringify(b.game));
      check('one is left', await until(async () => /^1 to find/.test(await hud())), await hud());
      await shot('one-left');
      if (round === 2) {
        b.close();
        gone = b;
        check(
          'somebody leaves, and the round ends',
          await until(() => a.game?.phase === 'over', 25),
          JSON.stringify(a.game),
        );
        check('the last one found wins', a.game.won.join() === '0');
        check('and it is shown', await until(async () => /The winner/.test(await hud())), await hud());
        await shot('over');
      } else {
        b.at(x + 1, y, z - 4.5, 0, 1.65);
        await place([x, y + 1.65, z - 3.4], [x + 1, y + 1.2, z - 4.5]);
        await nap(700);
        if (phone) await page.touchscreen.tap(500, 150);
        else await page.keyboard.press('KeyE');
        check(
          'the last one found wins',
          await until(() => a.game.phase === 'over' && a.game.won.join() === '1'),
          JSON.stringify(a.game),
        );
        await shot('over');
      }
    } else {
      const s = all[seeker];
      const h = all[1 - seeker];
      check('the line says to hide', await until(async () => /^Hide! \d/.test(await hud())), await hud());
      await shot('hide');
      await press('KeyC', '#duck');
      check(
        'ducking is told',
        await until(() => a.last('at')?.[1] === 2 && a.last('at')[10] < 50),
        JSON.stringify(a.last('at')),
      );
      s.say('tag', 2);
      await nap(200);
      check('nobody is found before the search', a.game.phase === 'hide' && !a.game.found.length);
      check('the search begins', await until(() => a.game.phase === 'seek', 34));
      check('stay hidden', await until(async () => /^Stay hidden/.test(await hud())), await hud());
      await shot('hidden');
      s.at(spot[0] + 30, y, spot[2]);
      s.say('tag', 2);
      h.say('tag', 2);
      await nap(300);
      check('nobody is found from far away, or by another hider', !a.game.found.length);
      const me = await page.evaluate(() => lab.player.feet.toArray());
      s.at(me[0] + 1, y, me[2] + 1);
      s.say('tag', 2);
      check('found', await until(async () => /You were found/.test(await hud())), await hud());
      await nap(3700);
      check('and then only watches', /^Found\. 1 still hidden/.test(await hud()), await hud());
      if (round === 1) {
        h.at(me[0], y, me[2]);
        s.say('tag', h.who);
        check(
          'the last one found wins',
          await until(() => a.game.phase === 'over' && a.game.won.join() === `${h.who}`),
          JSON.stringify(a.game),
        );
        await shot('over');
      } else {
        s.close();
        gone = s;
        check(
          'the seeker leaves, and the round ends',
          await until(() => h.game?.phase === 'over', 25),
          JSON.stringify(h.game),
        );
        check(
          'without a winner',
          !h.game.won.length && (await until(async () => /The round is over/.test(await hud()))),
          await hud(),
        );
        await shot('over');
      }
      await press('KeyC', '#duck');
    }
    if (round === 1) {
      await nap(400);
      const first = a.game.found[0];
      await press('KeyH');
      a.say('play', 1);
      b.say('play', 1);
      check(
        'another round, and who was found first seeks',
        await until(() => a.game?.phase === 'hide' && a.game.seeker === first),
        JSON.stringify(a.game),
      );
    }
  }
  check('played both sides', new Set(roles).size === 2, roles.join(', '));
  // The others play without this visitor: one line, and then nothing
  const left = gone === a ? b : a;
  const third = await visitor(3);
  await nap(500);
  for (const v of [left, third]) v.say('play', 1);
  check('asked once', await until(async () => /join/i.test(await hud())), await hud());
  check(
    'the others start without this visitor',
    await until(() => third.game?.phase === 'hide', 25),
    JSON.stringify(third.game),
  );
  await nap(500);
  check(
    'and nothing of it is seen',
    (await hud()) === '' && (await page.evaluate(() => document.getElementById('dark').hidden && !lab.player.frozen)),
    await hud(),
  );
  if (!phone) {
    await page.keyboard.press('KeyH');
    check('H says to wait', await until(async () => /next round/.test(await hud())), await hud());
  }
  await quit();
  await nap(1500);
  check(
    'without the service the game is gone',
    await until(async () => (await hud()) === '' && !(await page.evaluate(() => lab.player.frozen)), 8),
    await hud(),
  );
});
