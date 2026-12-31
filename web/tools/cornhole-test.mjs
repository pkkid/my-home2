// Cornhole on the lawn of the real house: one visitor with keys and one with a finger, through the real service on this computer. The rules and the bags alone are in server/corn.test.mjs.
//   node tools/cornhole-test.mjs [--webgl] [folder for pictures]
import { check, nap, run, service, until, visitor as open } from './stage.mjs';

const SHED = [-10.95, 1.31, -15.55];
const BOARD = [-10.15, 0, -15.65]; // in the shed, and the boards that lean on its wall
/** The house in a browser of its own, and what this test does there. */
async function visitor(name, how) {
  const v = await open(name, how);
  const { page, phone } = v;
  await v.page.evaluate(() => {
    window.C = lab.world.corn;
  });
  const own = {
    told: () => page.evaluate(() => C.told),
    /** Beside the board at this end, looking at the hole of the other one. off: how far beside it, in degrees. */
    stand: (off = 0) =>
      page.evaluate(off => {
        const t = C.told;
        const V = lab.THREE.Vector3;
        const side = C.side === 1 ? 0.75 : -0.75;
        const p = C.toWorld(t.end * 4.3, side, 0);
        const y = lab.player.room(p.clone().setY(p.y + 0.3)) ?? p.y;
        const a = C.toWorld(-t.end * 5.05, 0, 0.3);
        const e = new V(p.x, y + 1.65, p.z);
        const d = a.sub(e).applyAxisAngle(new V(0, 1, 0), (off * Math.PI) / 180);
        lab.player.place(e, e.clone().add(d));
      }, off),
    calm: () => until(() => page.evaluate(() => C.ready && C.game?.owns && C.game.calm), 12),
    /** Holds the key until the bar is so far up. */
    swing: async power => {
      const how = phone
        ? await page.evaluate(() => {
            const r = document.getElementById('throw').getBoundingClientRect();
            return [r.x + r.width / 2, r.y + r.height / 2];
          })
        : null;
      await page.evaluate(p => {
        window.swung = false;
        const g = C.game;
        const look = () => {
          if (g.charge / 1.25 >= p) {
            window.swung = true;
            return;
          }
          requestAnimationFrame(look);
        };
        look();
      }, power);
      if (phone)
        await page
          .evaluate(([x, y]) => {
            document.getElementById('throw').dispatchEvent(
              new PointerEvent('pointerdown', {
                pointerId: 1,
                clientX: x,
                clientY: y,
                bubbles: true,
                cancelable: true,
              }),
            );
          }, how)
          .catch(() => {});
      else await page.keyboard.down('KeyE');
      await page.waitForFunction(() => window.swung, undefined, { timeout: 9000 });
      if (phone)
        await page.evaluate(() =>
          document
            .getElementById('throw')
            .dispatchEvent(new PointerEvent('pointerup', { pointerId: 1, bubbles: true })),
        );
      else await page.keyboard.up('KeyE');
    },
  };
  return Object.assign(v, own);
}
/** Where the bags are, as somebody sees them, in the axes of the court. */
const lie = v =>
  v.page.evaluate(() =>
    C.bags
      .map(b =>
        C.toCourt(b.root.position)
          .map(q => Math.round(q * 50) / 50)
          .join(),
      )
      .join(' '),
  );
async function play() {
  const [a, b] = await Promise.all([
    visitor('keys', { together: true, person: 1 }),
    visitor('finger', { together: true, person: 2, phone: true }),
  ]);
  await a.place(SHED, BOARD);
  check('the boards say what they are for', ...(await a.says(/Set up cornhole on the lawn/)));
  check('nothing of the game is loaded yet', await a.page.evaluate(() => C.game === null));
  {
    const back = await a.page.evaluate(() => {
      const m = lab.world.mower;
      const was = m.at.clone();
      m.at.copy(C.toWorld(4.6, 0, 0));
      return was.toArray();
    });
    check('not while the mower stands there', ...(await a.says(/The mower stands where the boards go/)));
    await a.page.evaluate(p => {
      lab.world.mower.at.set(...p);
    }, back);
  }
  await a.says(/Set up/);
  await a.key('KeyE');
  check('both see the boards come', (await a.calm()) && (await b.calm()));
  check(
    'visitors and the mower bump into them',
    await a.page.evaluate(() => {
      const m = lab.world.mower;
      const was = m.at.clone();
      const solid = C.boards.every(b => lab.world.solids.includes(b.solid));
      m.at.copy(C.toWorld(4.7, 0.6, 0));
      const hit = m.touches(C.boards[1].high) && m.fences.includes(C.boards[1].high);
      m.at.copy(was);
      return solid && hit;
    }),
  );
  const at = async v =>
    v.place(
      await v.page.evaluate(() => C.toWorld(-4.7, 1.6, 1.65).toArray()),
      await v.page.evaluate(() => C.boards[0].root.position.toArray()),
    );
  await at(a);
  await a.says(/Play cornhole/);
  await a.key('KeyE');
  await a.stand();
  await at(b);
  check('the other one can join', ...(await b.says(/Play along/)));
  await b.page.touchscreen.tap(190, 300);
  check(
    'and they begin at zero',
    await until(() =>
      a.page.evaluate(
        () =>
          /You0/.test(document.getElementById('cornscore').textContent) &&
          /They0/.test(document.getElementById('cornscore').textContent),
      ),
    ),
  );
  await b.stand();
  for (const v of [a, b])
    await v.page.evaluate(() => {
      const g = C.game;
      g.sight = () => [0, 0];
      const toss = g.toss.bind(g);
      g.toss = yaw => toss(yaw, window.exact);
    });
  for (let n = 0; n < 8; n++) {
    const v = n % 2 ? b : a;
    const o = n % 2 ? a : b;
    await v.stand(((n % 3) - 1) * 0.6);
    await until(() => v.page.evaluate(() => C.game.holding), 8);
    await v.page.evaluate(
      s => {
        window.exact = s;
      },
      n % 2 ? 8.6 : 9.2 + n * 0.05,
    );
    await v.swing(0.4);
    if (!(await until(async () => (await o.told()).thrown === n + 1))) check(`bag ${n + 1} counts for both`, false);
    await a.calm();
    await b.calm();
  }
  const t = await a.told();
  check('the bags lie in the same places', t.thrown === 8 && (await lie(a)) === (await lie(b)));
  check(
    'everybody reads the score',
    await until(() =>
      b.page.evaluate(
        ([me, they]) => {
          const c = document.getElementById('cornscore');
          const n = [...c.querySelectorAll('b')].map(e => +e.textContent);
          return !c.hidden && n[1] === me && n[0] === they;
        },
        [t.scores[1], t.scores[0]],
      ),
    ),
  );
  await b.shot('round');
  await a.place(
    await a.page.evaluate(() => C.toWorld(3.5, -1.3, 1.65).toArray()),
    await a.page.evaluate(() => C.toWorld(4.9, 0, 0.2).toArray()),
  );
  await a.says(/Pick up the bags/);
  await nap(400);
  await a.shot('board');
  await a.key('KeyE');
  check(
    'the next round begins at the other board',
    await until(async () => {
      const t = await b.told();
      return t.end === 1 && t.thrown === 0;
    }),
  );
  await b.page.evaluate(() => C.ask('stop'));
  check('whoever stops has lost', ...(await a.says(/You win|Play again/)));
  await a.place(
    await a.page.evaluate(() => C.toWorld(4.6, -1.7, 1.65).toArray()),
    await a.page.evaluate(() => C.boards[1].root.position.toArray()),
  );
  await a.says(/Put cornhole away/);
  await a.key('KeyF');
  check(
    'everything goes back into the shed',
    await until(
      () =>
        a.page.evaluate(
          () => !C.up && !C.moving && [...C.boards, ...C.bags].every(b => b.root.position.distanceTo(b.home.p) < 1e-3),
        ),
      12,
    ),
  );
}

await service(8803);
await run(play);
