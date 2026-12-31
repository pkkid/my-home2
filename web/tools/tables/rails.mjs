// The train game at the real dining table: setting it up, tickets, cards and a line with the mouse, the computers, and a finger on a phone. The rules alone are in server/rails.test.mjs.
// Part of ../tables-test.mjs. phone: with a finger instead of the mouse.
import { check, nap, until } from '../stage.mjs';

export async function play({ page, phone, press, shot }) {
  await page.evaluate(() => {
    window.T = lab.rails;
  });
  const told = () => page.evaluate(() => T.told);
  const button = async what => {
    const r = await page
      .locator(`:is(#rails, #railstray, #railschoice, #railshelp, #railsbar) [data-do="${what}"]`)
      .first()
      .boundingBox();
    await press(r.x + r.width / 2, r.y + r.height / 2);
  };
  await page.evaluate(() => {
    const V = lab.THREE.Vector3;
    lab.player.place(new V(3.37, 1.65, -2.45), new V(3.37, 0.76, -1.55));
  });
  await nap(500);
  // The other game lies on the table and has to make room
  await page.evaluate(async () => {
    lab.tiles.ask('up');
    for (let i = 0; i < 80 && !lab.tiles.told.up; i++) await new Promise(r => setTimeout(r, 100));
    const { other } = await import('/src/dining/guests.ts');
    other(T)?.ask('down');
    T.ask('up');
    T.open();
  });
  check(
    'the game is on the table, and the other one is not',
    await until(() => page.evaluate(() => T.told.up && !lab.tiles.told.up && T.game?.busy && T.game.near === 1), 15),
  );
  await nap(400);
  await shot('set');
  await button('add 2');
  await button('add 2');
  await button('start');
  check(
    'it begins with tickets',
    await until(async () => (await told()).phase === 'pick' && (await told()).mine.offer.length === 3),
  );
  await nap(300);
  await shot('tickets');
  const offer = (await told()).mine.offer;
  await button(`keeps ${offer[0]}`);
  await button(`keeps ${offer[1]}`);
  await button('keep');
  check(
    'two tickets are kept',
    await until(async () => {
      const t = await told();
      return t.phase === 'on' && t.mine.tickets.length === 2;
    }),
  );
  const mine = () => until(() => page.evaluate(() => T.game.mine || T.told.phase === 'over'), 30);
  check('computers play until it is my turn', await mine());
  await nap(900);
  await shot('turn');
  const before = await told();
  const sum = t => t.mine.hand.reduce((a, b) => a + b, 0);
  await button('card -1');
  check(
    'one card from the pile',
    await until(async () => {
      const t = await told();
      return t.drawn && sum(t) === sum(before) + 1;
    }),
  );
  await button('card -1');
  check(
    'and a second one ends the turn',
    await until(async () => {
      const t = await told();
      return (
        (sum(t) === sum(before) + 2 && t.did.who !== t.seats.findIndex(s => s.who === 0)) || t.turn !== before.turn
      );
    }),
  );
  await mine();
  // A line that can be paid for, with a hand full of cards
  await page.evaluate(() => {
    const g = T.game;
    g.table.save().hands[g.me].cards = [4, 4, 4, 4, 4, 4, 4, 4, 3];
    g.tell(Date.now());
  });
  await nap(300);
  const line = await page.evaluate(async () => {
    const { middle } = await import('/src/rails/layout.ts');
    const g = T.game;
    for (let r = 0; r < T.told.owner.length; r++) {
      const p = g.onScreen(g.at3(...middle(r)));
      if (
        g.payable(r).length &&
        p &&
        p[0] > 40 &&
        p[0] < innerWidth - 40 &&
        !document.elementFromPoint(...p)?.closest('#rails, #railstray button, .market, .hand')
      )
        return [r, ...p];
    }
  });
  await press(line[1], line[2]);
  check('the line below the pointer is chosen', await page.evaluate(r => T.game.route === r, line[0]), line);
  await nap(350);
  await shot('pay');
  if (phone) await button('build');
  else await page.keyboard.press('KeyE');
  check('and built', await until(async () => (await told()).owner[line[0]] === (await page.evaluate(() => T.place))));
  await nap(1400);
  await shot('built');
  if (!phone) {
    await page.keyboard.press('KeyF');
    await nap(250);
    await shot('help');
    await page.keyboard.press('KeyF');
  }
  // The rest of the game, by the same mind that the computers have, without waiting for it
  if (!phone)
    check(
      'a whole game ends with a count',
      await page.evaluate(async () => {
        const g = T.game;
        const table = g.table;
        table.save().seats[g.me].level = 2;
        for (let i = 0; i < 900 && T.told.phase === 'on'; i++) {
          table.play(table.save().turn, Date.now());
          g.tell(Date.now());
          if (i === 60) window.half = true;
          if (i % 25 === 24) await new Promise(r => setTimeout(r));
        }
        return T.told.phase === 'over' && T.told.end.length === 3;
      }),
    );
  if (!phone) {
    await nap(2500);
    await shot('over');
    await page.keyboard.press('KeyQ');
    await nap(1300);
    await shot('room');
  }
  await page.evaluate(() => T.ask('down'));
  await nap(300);
  check('it goes back into its box', await page.evaluate(() => !T.told.up && !T.game.pieces.root.visible));
}
