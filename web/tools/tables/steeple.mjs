// the tile game at the real dining table: setting it up, a turn with the mouse, the computers, and a finger on a phone. The rules alone are in server/steeple*.test.mjs.
// Part of ../tables-test.mjs. phone: with a finger instead of the mouse.
import { check, nap, until } from '../stage.mjs';

export async function play({ page, phone, press, shot }) {
  await page.evaluate(() => {
    window.T = lab.tiles;
  });
  const told = () => page.evaluate(() => T.told);
  const button = async what => {
    const b = page
      .locator(`#tiles [data-do="${what}"], #tilesbar [data-do="${what}"], #tileshelp [data-do="${what}"]`)
      .first();
    const r = await b.boundingBox();
    await press(r.x + r.width / 2, r.y + r.height / 2);
  };
  await page.evaluate(() => {
    const V = lab.THREE.Vector3;
    lab.player.place(new V(3.37, 1.65, -0.62), new V(3.37, 0.76, -1.55));
  });
  await nap(500);
  await page.evaluate(() => {
    T.ask('up');
    T.open();
  });
  check(
    'the game is on the table',
    await until(() => page.evaluate(() => T.told.up && T.game?.busy && T.game.near === 1)),
  );
  await nap(400);
  await shot('set');
  await button('add 2');
  await button('add 2');
  check('two computers join', (await told()).seats.length === 3);
  await button('start');
  check('it begins', await until(async () => (await told()).phase === 'on'));
  const mine = () => until(() => page.evaluate(() => T.game.mine && T.game.near === 1), 30);
  check('computers play until it is my turn', await mine());
  await nap(1500);
  await shot('turn');
  const where = await page.evaluate(() => {
    const g = T.game;
    const all = g.places.map(p => {
      const s = g.onScreen(g.local(p.x, p.y, 0.002));
      return [p.x, p.y, ...s];
    });
    return (
      all.find(([, , x, y]) => x > 60 && x < innerWidth - 60 && y > 330 && y < innerHeight - 160) ??
      all.find(([, , x, y]) => x > 60 && x < innerWidth * 0.72 && y > 60 && y < innerHeight - 90)
    );
  });
  const before = (await told()).laid.length;
  await press(where[2], where[3]);
  check(
    'the tile lies where the pointer was',
    await page.evaluate(([x, y]) => T.game.put?.x === x && T.game.put?.y === y, where),
  );
  const spot = await page.evaluate(() => {
    const g = T.game;
    return g.onScreen(g.onTile(g.put.x, g.put.y, g.told.hand, g.put.turn, g.spots[0]));
  });
  await press(...spot);
  check('a meeple is chosen', await page.evaluate(() => T.game.part >= 0));
  await nap(300);
  await shot('put');
  if (phone) await button('done');
  else await page.keyboard.press('KeyE');
  check('the turn counts', await until(async () => (await told()).laid.length > before));
  check('and the computers go on', await mine());
  await nap(1200);
  await shot('later');
  if (!phone) {
    await page.keyboard.press('KeyF');
    await nap(250);
    await shot('help');
    await page.keyboard.press('KeyF');
  }
  // House rule: the table ends, and a tile that would hang over its edge cannot be laid
  check(
    'nothing hangs over the edge of the table',
    await page.evaluate(async () => {
      const { REACH } = await import('/server/steeple.ts');
      const g = T.game;
      const was = g.m;
      const m = g.m.copy();
      for (let x = 1; m.lay(0, 0, { x, y: 0, turn: 1, part: -1 }) && x < 99; x++);
      const far = Math.max(...m.tiles.map(q => q.x));
      const at = g.local(far, REACH[1]);
      g.m = was;
      return (
        m.places(0).every(p => Math.abs(p.x) <= REACH[0] && Math.abs(p.y) <= REACH[1]) &&
        at.x + g.size / 2 < 0.68 &&
        Math.abs(at.z) + g.size / 2 < 0.51
      );
    }),
  );
  // The rest of the game, by the same mind that the computers have, without waiting for it
  if (!phone)
    check(
      'a whole game ends with a count',
      await page.evaluate(async () => {
        const { think } = await import('/src/tiles/mind.ts');
        const { unseen } = await import('/server/steeple-table.ts');
        const g = T.game;
        g.think = () => {};
        for (let i = 0; i < 75 && T.told.phase === 'on'; i++) {
          const t = T.told;
          const m = think(g.m, t.turn, t.hand, unseen(t), 2).move;
          const table = g.table;
          table.lay([m.x, m.y, m.turn, m.part], Date.now());
          T.hear(table.told(Date.now()));
          if (i % 9 === 8) await new Promise(r => setTimeout(r));
        }
        return T.told.phase === 'over';
      }),
    );
  if (!phone) {
    await nap(3500);
    await shot('over');
    await page.keyboard.press('KeyQ');
    await nap(1300);
    await shot('room');
  }
  await page.evaluate(() => T.ask('down'));
  await nap(300);
  check('it goes back into its box', await page.evaluate(() => !T.told.up && !T.game.pieces.root.visible));
}
