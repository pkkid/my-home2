// Sealed with Wax at the real dining table: setting it up, a turn with the mouse or a finger, the computers, and the end of a game. The rules alone are in server/letters*.test.mjs.
// Part of ../tables-test.mjs. phone: with a finger instead of the mouse.
import { check, nap, until } from '../stage.mjs';

export async function play({ page, phone, press, shot }) {
  await page.evaluate(() => {
    window.C = lab.cards;
  });
  const told = () => page.evaluate(() => C.told);
  const button = async what => {
    const r = await page
      .locator(`:is(#letters, #lettersown, #lettershelp) [data-do^="${what}"]:not([disabled])`)
      .first()
      .boundingBox();
    const x = r.x + r.width / 2;
    const y = r.y + r.height / 2;
    await press(x, y);
  };
  await page.evaluate(() => {
    const V = lab.THREE.Vector3;
    lab.player.place(new V(3.37, 1.65, -0.5), new V(3.37, 0.76, -1.55));
  });
  await nap(500);
  for (const again of [false, true]) {
    // the way a visitor does it: the pouch in the hand, and then the prompt. Also a second time
    await page.evaluate(() => {
      const { carry, small } = lab.world;
      const item = 'closet-foyer-left-pouch';
      carry.take(carry.things.find(t => t.cfg.item === item) ?? small.cut(item));
    });
    await nap(1100);
    check(
      `the table offers the game${again ? ' again' : ''}`,
      await until(() => page.evaluate(() => /Set up Sealed/.test(document.getElementById('words').innerText))),
    );
    if (phone) await page.touchscreen.tap(195, 422);
    else await page.keyboard.press('KeyE');
    check('and it opens', await until(() => page.evaluate(() => C.told.up && C.game?.busy)));
    if (!again) {
      await page.evaluate(() => C.ask('down'));
      await until(() => page.evaluate(() => !C.told.up));
      await nap(900);
    }
  }
  check(
    'the pouch is emptied onto the table',
    await until(() => page.evaluate(() => C.told.up && C.game?.busy && C.game.near === 1)),
  );
  await nap(500);
  check(
    'the tray made room',
    await page.evaluate(() => {
      const all = [...lab.world.objects].filter(([n]) => n.startsWith('dining-tray/'));
      return all.length > 0 && all.every(([, o]) => !o.visible);
    }),
  );
  await shot('set');
  await button('add 2');
  await button('add 2');
  check('two computers join', (await told()).seats.length === 3);
  await button('start');
  check('it begins', await until(async () => (await told()).phase === 'on'));
  // A round may end before it is my turn, so the next one counts as well
  const mine = () =>
    until(
      () =>
        page.evaluate(() => {
          if (C.told.phase === 'show') C.ask('next');
          return C.game.mine;
        }),
      40,
    );
  check('computers play until it is my turn', await mine());
  await nap(2200);
  await shot('turn');
  const { n, seats, mine: own } = await told();
  check("I see my two cards, and nobody else's", own.hand.length === 2 && (await told()).players.every(p => !p.open));
  check(
    'everybody sits somewhere else',
    await page.evaluate(() => {
      const g = C.game;
      const at = [0, 1, 2].map(i => g.held(i).at);
      return at.every((a, i) => at.every((b, k) => i === k || a.distanceTo(b) > 0.3));
    }),
    `${seats.length}`,
  );
  if (!phone)
    check(
      'a click chooses a card, and letting go keeps it',
      await page.evaluate(() => {
        // as when the game holds the mouse, where the button going down and coming up both arrive
        const g = C.game;
        const r = document.querySelector('#lettersown .card:not([disabled])').getBoundingClientRect();
        g.cursor.set(r.x + r.width / 2, r.y + r.height / 2);
        g.press(true);
        g.press(false);
        const kept = g.pick > 0;
        if (kept) g.choose(g.pick);
        return kept && !g.pick;
      }),
    );
  await button('card');
  await nap(200);
  await shot('chosen');
  for (let i = 0; i < 3 && (await told()).n === n; i++) {
    const next = await page.evaluate(() =>
      ['put', 'guess', 'whom'].find(w => document.querySelector(`#lettersown [data-do^="${w}"]`)),
    );
    if (next) await button(next);
    if (i === 0) await shot('asked');
  }
  check('the card is played', await until(async () => (await told()).n > n));
  await nap(900);
  await shot('played');
  check(
    'and the computers go on',
    await until(async () => {
      const t = await told();
      return t.n > n + 1 || t.phase !== 'on';
    }, 20),
  );
  await nap(1200);
  await shot('later');
  if (!phone) {
    const word = async re => {
      const [x, y] = await page.evaluate(s => {
        const b = [...document.querySelectorAll('.choices button')].find(
          b => new RegExp(s).test(b.textContent) && b.offsetParent !== null,
        );
        const r = b.getBoundingClientRect();
        return [r.x + r.width / 2, r.y + r.height / 2];
      }, re);
      await page.mouse.move(x, y);
      await nap(60);
      await page.mouse.down();
      await page.mouse.up();
      await nap(250);
    };
    await word('How to play');
    check('the mouse opens the rules', await page.evaluate(() => C.game.panel.helping));
    await shot('help');
    await word('Close');
    await word('Leave');
    check('and leaves the table', await page.evaluate(() => !C.game.busy));
    await nap(1200);
    await page.evaluate(() => C.open());
    await nap(1200);
  }
  // Moving and zooming the table, what the others did in words, and the red cross
  if (!phone) {
    const spot = () =>
      page.evaluate(() => {
        const g = C.game;
        const p = g.pieces.root.localToWorld(g.pile.at.clone()).project(g.camera);
        return [((p.x + 1) / 2) * innerWidth, ((1 - p.y) / 2) * innerHeight];
      });
    const a = await spot();
    await page.mouse.move(a[0], a[1]);
    await page.evaluate(([x, y]) => C.game.cursor.set(x, y), a);
    await page.mouse.wheel(0, -600);
    await nap(400);
    const b = await spot();
    check('the wheel goes to where the pointer is', Math.hypot(a[0] - b[0], a[1] - b[1]) < 40, [a, b]);
    await shot('close');
    await page.mouse.down();
    await page.mouse.move(a[0] + 90, a[1] + 60, { steps: 5 });
    await nap(200);
    const c = await spot();
    await page.mouse.up();
    check('and dragging moves the table along', Math.hypot(c[0] - b[0] - 90, c[1] - b[1] - 60) < 45, [b, c]);
    await page.mouse.wheel(0, 2000);
    await nap(300);
    check(
      'the others are told in the middle',
      (await page.evaluate(async () => {
        const { think } = await import('/server/letters-mind.ts');
        const g = C.game;
        const a = g.table;
        let t = Date.now();
        for (let i = 0; i < 6 && C.told.phase === 'on'; i++) {
          t += 60;
          a.play(think(a.save().state, 1), t);
          g.tell(t);
        }
        return C.told.n > 2;
      })) &&
        (await until(
          () =>
            page.evaluate(() => {
              const e = document.querySelector('.tablestory:not([hidden]) p');
              return !!e && /^(You|Red|Blue|Yellow|Purple) /.test(e.textContent);
            }),
          9,
        )),
    );
    await shot('story');
    await page.evaluate(() => {
      const g = C.game;
      const t = C.told;
      const k = t.players.findIndex((_, i) => i !== g.me);
      window.saved = t.players[k];
      t.players[k] = { ...saved, out: true, cards: 0 };
      g.ways.clear();
      g.dirty = true;
      g.panel.draw();
    });
    await nap(300);
    await shot('out');
  }
  // What was played can be seen beside the cards on the page
  if (!phone)
    check(
      'my played cards are not covered',
      await page.evaluate(() => {
        const g = C.game;
        const n = C.told.players[g.me]?.played.length;
        const r = document.querySelector('#lettersown')?.getBoundingClientRect();
        if (!n || !r?.height) return true;
        const p = g.pieces.root.localToWorld(g.laid(g.me, 0).at.clone()).project(g.camera);
        const y = ((1 - p.y) / 2) * innerHeight;
        return y + 20 < r.top;
      }),
    );
  // The rest of the game, by the same mind that the computers have, without waiting for it
  if (!phone)
    check(
      'a whole game ends with a winner',
      await page.evaluate(async () => {
        const { think } = await import('/server/letters-mind.ts');
        const g = C.game;
        const a = g.table;
        let t = Date.now();
        for (let i = 0; i < 400 && C.told.phase !== 'over'; i++) {
          t += 60;
          if (C.told.phase === 'show') a.ask(lab.world.who, '', ['next'], t);
          else a.play(think(a.save().state, 1), t);
          g.tell(t);
          if (i % 5 === 4) await new Promise(r => setTimeout(r));
        }
        return C.told.phase === 'over' && C.told.seats.some(s => s.cubes === C.told.goal);
      }),
    );
  if (!phone) {
    await nap(3000);
    await shot('over');
    await page.keyboard.press('KeyQ');
    await nap(1300);
    await shot('room');
  }
  await page.evaluate(() => C.ask('down'));
  await nap(300);
  check('it goes back into its pouch', await page.evaluate(() => !C.told.up && !C.game.pieces.root.visible));
}
