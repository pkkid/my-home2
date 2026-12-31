// Chess in the real house: one visitor with the mouse and one with a finger, through the real service on this computer. The rules alone are in chess.test.mjs.
//   node tools/chess-test.mjs [--webgl] [folder for pictures]
import { check, nap, run, service, until, visitor as open } from './stage.mjs';

const SOFA = [-1.55, 2.462, -8.244];
const TV = [-4.0, 2.462, -8.244]; // both sides of the coffee table, and the eyes of somebody who stands there
/** The house in a browser of its own, and what this test does there. */
async function visitor(name, how) {
  const v = await open(name, how);
  const { page, phone } = v;
  await v.page.evaluate(() => {
    window.C = lab.world.chess;
  });
  const own = {
    told: () => page.evaluate(() => C.told),
    place: (eye, to = [-2.787, 1.26, -8.244]) =>
      page.evaluate(
        ([e, t]) => {
          const V = lab.THREE.Vector3;
          lab.player.place(new V(...e), new V(...t));
        },
        [eye, to],
      ),
    many: async (n, s = 6) => until(async () => (await v.told()).moves.length >= n, s),
    /** Where a square is on the screen. high: how far above the board, to touch a piece and not the square behind it. */
    square: (s, high = 0) =>
      page.evaluate(
        ([s, high]) => {
          const set = C.game.set;
          const [x, z] = set.middle(s);
          const p = set.root.localToWorld(new lab.THREE.Vector3(x, 0.02 + high, z)).project(lab.camera);
          return [((p.x + 1) / 2) * innerWidth, ((1 - p.y) / 2) * innerHeight];
        },
        ['abcdefgh'.indexOf(s[0]) + (s[1] - 1) * 8, high],
      ),
    ready: () => until(() => page.evaluate(() => C.game?.busy && C.game.near === 1 && C.game.set.still), 8),
    /** Plays a move the way a visitor would: with the mouse, or with a finger. */
    move: async s => {
      for (const [q, high] of [
        [s.slice(0, 2), 0.02],
        [s.slice(2, 4), 0],
      ]) {
        await v.ready();
        const [x, y] = await v.square(q, high);
        if (phone) await page.touchscreen.tap(x, y);
        else {
          await page.mouse.move(x, y);
          await page.mouse.down();
          await page.mouse.up();
        }
        await nap(140);
      }
    },
  };
  return Object.assign(v, own);
}
/** The square a piece really stands on, as somebody sees it. */
const stands = v =>
  v.page.evaluate(() =>
    C.game.set.pieces
      .map(p => {
        const q = p.mesh.position;
        return [p.kind, p.at, Math.round(q.x * 1000), Math.round(q.z * 1000)].join();
      })
      .sort()
      .join(' '),
  );
async function play() {
  const [a, b] = await Promise.all([
    visitor('mouse', { together: true, person: 1 }),
    visitor('finger', { together: true, person: 2, phone: true }),
  ]);
  await a.place(SOFA);
  await b.place(TV);
  await a.says(/Play chess/);
  check('nothing of the game is loaded yet', await a.page.evaluate(() => C.game === null));
  await a.place(SOFA, [-2.787, 1.262, -8.64]);
  await a.says(/Clock: off.*Computer: 1000/);
  await a.key('KeyE');
  check('aimed at, the clock is set', await until(async () => (await a.told()).clock === 3));
  await a.key('KeyF');
  check('and the strength of the computer', await until(async () => (await a.told()).level === 1200));
  await a.shot('clock');
  for (let i = 0; i < 4; i++) await a.key('KeyE');
  await until(async () => (await a.told()).clock === 0);
  await a.place(SOFA);
  await a.says(/Play chess/);
  await a.key('KeyE');
  check('E begins a game', await a.ready());
  await a.move('d2d4');
  check('the mouse moves a piece', await a.many(1));
  // The computer has answered by now, or a visitor takes its place before that
  await b.says(/Join/);
  await b.page.touchscreen.tap(190, 520);
  check('the other one joins', await until(async () => (await b.told()).players.join() === '0,1'));
  await b.ready();
  if ((await b.told()).moves.length === 1) await b.move('d7d5');
  check('and a finger moves a piece', await a.many(2));
  check(
    'the whole board is on the phone',
    await b.page.evaluate(() =>
      [0, 7, 56, 63].every(s => {
        const set = C.game.set;
        const [x, z] = set.middle(s);
        const p = set.root.localToWorld(new lab.THREE.Vector3(x, 0.02, z)).project(lab.camera);
        return Math.abs(p.x) < 0.95 && Math.abs(p.y) < 0.95;
      }),
    ),
  );
  await a.ready();
  await a.move('c2c4');
  await b.many(3);
  await b.ready();
  await a.ready();
  check('both see the same board', (await stands(a)) === (await stands(b)));
  {
    const [x, y] = await a.square('b1', 0.03);
    await a.page.mouse.move(x, y);
    await a.page.mouse.down();
    await a.page.mouse.up();
    await nap(200);
    check('nobody moves out of turn', await a.page.evaluate(() => C.game.chosen === -1));
  }
  await a.shot('both');
  await quit();
  check('without the service the computer takes over', await a.many(4, 15));
  await a.ready();
  // A pawn that becomes a queen, and what was taken
  await a.page.evaluate(
    m => {
      C.game.think = () => {};
      const now = { ...C.told, moves: m, over: null };
      C.game.table = null;
      C.told = now;
      C.game.shown = null;
      C.hear(now);
      C.game.alone(null);
    },
    'a2a4 b7b5 a4b5 a7a6 b5a6 c8b7 a6b7 h7h6'.split(' ').map(s => {
      const q = i => 'abcdefgh'.indexOf(s[i]) + (s[i + 1] - 1) * 8;
      return q(0) + q(2) * 64;
    }),
  );
  await a.ready();
  await a.move('b7a8');
  const asks = await a.says(/become/);
  const queen = await a.page.evaluate(() => {
    const b = [...document.querySelectorAll('.choices button')].find(b => b.textContent === 'Queen');
    const r = b?.getBoundingClientRect();
    return r ? [r.x + r.width / 2, r.y + r.height / 2] : null;
  });
  check('asks what the pawn becomes', asks[0] && !!queen, asks[1]);
  await a.page.mouse.click(...queen);
  await a.many(9);
  await a.ready();
  check(
    'a second queen, and five pieces beside the board',
    await a.page.evaluate(() => {
      const p = C.game.set.pieces;
      return (
        p.filter(p => p.kind === 5 && p.at >= 0).length === 2 &&
        p.filter(p => p.at < 0 && Math.abs(p.mesh.position.x) > 0.264).length === 5
      );
    }),
  );
  await a.shot('queen');
  await a.key('KeyQ');
  await until(() => a.page.evaluate(() => C.game.near === 0));
  await a.place(SOFA);
  await a.says(/Give up/);
  await a.key('KeyF');
  await a.says(/Yes, give up/);
  await a.key('KeyF');
  await a.says(/Put the pieces back/);
  await a.key('KeyF');
  check('the pieces go back', await until(() => a.page.evaluate(() => !C.game.set.out)));
}

const quit = await service(8801);
await run(play);
