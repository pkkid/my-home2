// The games at the dart board in the real house, with real keys: 301, Around the Clock, High score, and Cricket, alone and with two real browsers in one house, through the real service on this computer.
//   node tools/darts-match-test.mjs [--webgl] [--only=alone,together,phone] [folder for pictures]
import { check, nap, run, service, until, visitor as open } from './stage.mjs';
const only = process.argv.find(a => a.startsWith('--only='))?.slice(7);
const want = n => !only || only.split(',').includes(n);

/** Opens the house in a browser of its own and stands at the open board. */
async function visitor(name, together, person, phone = false) {
  const v = await open(name, { together, person, phone });
  const { page } = v;
  await page.evaluate(() => {
    const d = lab.world.cfg.darts[0];
    const T = lab.THREE;
    const t = p => new T.Vector3(p[0], p[2], -p[1]);
    const face = t(d.face);
    const way = t([d.way[0], d.way[1], 0]);
    window.D = lab.world.dartroom.darts;
    window.spot = (away, x = 0, y = 0) => {
      const to = new T.Vector3(x, y, 0).applyMatrix4(D.fromBoard);
      const at = face.clone().addScaledVector(way, away);
      at.y = d.floor + 1.65;
      to.y -= lab.player.high - 1.65;
      lab.player.place(at, to);
    }; // the eyes of this character are higher than 1.65 m, and the view goes along
    window.ring = (n, r) => {
      const i = ([20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5].indexOf(n) * Math.PI) / 10;
      return n === 50 ? [0, 0] : n === 0 ? [0, 0.2] : [Math.sin(i) * r, Math.cos(i) * r];
    };
  });
  const own = {
    chalk: () =>
      page.evaluate(() => {
        const s = D.contest.chalk.said;
        return s ? JSON.parse(s) : null;
      }),
    state: () => page.evaluate(() => D.contest.match?.state ?? null),
    near: async () => {
      await page.evaluate(() => spot(1.3));
      await nap(250);
    },
    line: async () => {
      await page.evaluate(() => spot(2.45));
      await nap(250);
    },
    /** Throws with E, exactly at a number: n, or [n, 'double' or 'triple']. */
    hit: async (...all) => {
      for (const h of all) {
        const [n, r] = Array.isArray(h) ? [h[0], h[1] === 'double' ? 0.166 : 0.103] : [h, 0.13];
        const had = await page.evaluate(() => D.landed.length);
        await page.evaluate(
          ([n, r]) => {
            D.sight = () => [0, 0];
            spot(2.45, ...ring(n, r));
          },
          [n, r],
        );
        await v.says(/Throw/);
        await page.keyboard.press('KeyE');
        if (!(await until(() => page.evaluate(h => D.landed.length > h, had), 8)))
          check(`${name}: a dart lands`, false, await v.prompt());
        await nap(60);
      }
    },
    honest: () =>
      page.evaluate(() => {
        delete D.sight;
      }),
    open: async () => {
      await v.near();
      if (!(await page.evaluate(() => D.place.isOpen()))) {
        await v.says(/Open the dart board/);
        await v.key('KeyE');
        await until(() => page.evaluate(() => D.place.isOpen()));
        await nap(900);
      }
    },
  };
  return Object.assign(v, own);
}
/** Throws from beside the line and says how many pixels the dart is away from the middle of the dot. */
const page_ = async (v, away, side, x, y) => {
  await v.page.evaluate(
    ([away, side, x, y]) => {
      const V = lab.THREE.Vector3;
      const at = new V(side, 0, away).applyMatrix4(D.fromBoard);
      const to = new V(x, y, 0).applyMatrix4(D.fromBoard);
      at.y = D.ground + 1.65;
      to.y -= lab.player.high - 1.65;
      lab.player.place(at, to);
    },
    [away, side, x, y],
  );
  await nap(1500);
  return v.page.evaluate(
    () =>
      new Promise(done =>
        requestAnimationFrame(() => {
          const r = document.getElementById('dot').getBoundingClientRect();
          D.throw();
          const p = D.flight.to.clone().project(lab.camera);
          done(
            Math.hypot(
              ((p.x + 1) / 2) * innerWidth - r.x - r.width / 2,
              ((1 - p.y) / 2) * innerHeight - r.y - r.height / 2,
            ),
          );
        }),
      ),
  );
};
if (want('together')) await service(8793);
await run(async () => {
  if (want('alone')) {
    const v = await visitor('alone', false);
    await v.open();
    let p = await v.says(/Take the darts.*Free practice/);
    check('starts as free practice', ...p);
    check('the slate is empty', (await v.chalk()) === null);
    await v.shot('1-open');
    await v.key('KeyE');
    await v.line();
    p = await v.says(/Throw/);
    check('practice: throw as before', p[0] && !/round|to go/i.test(p[1]), p[1]);
    {
      const off = [];
      for (const [away, side, x, y] of [
        [2.45, 0, 0.05, 0.03],
        [2.7, 0.9, -0.06, 0.08],
        [2.6, -1.0, 0, -0.1],
      ])
        off.push(await page_(v, away, side, x, y));
      check(
        'a dart lands where the moving dot was, from any side',
        off.every(d => d < 2.5),
        `${off.map(d => d.toFixed(1))} pixels`,
      );
      await v.page.evaluate(() => {
        D.rest();
        D.take();
      });
    }
    await v.near();
    await v.key('KeyQ');
    check('Q puts them back', await v.page.evaluate(() => D.state === 'rest' && D.darts.every(d => d.visible)));
    // 301
    await v.key('KeyF');
    check('F offers 301', ...(await v.says(/301/)));
    check('its head stands on the slate', (await v.chalk())?.head.join(' ') === '301 GAME');
    check(
      'and the chalk is really drawn',
      await v.page.evaluate(() => {
        const { g, canvas: c } = D.contest.chalk;
        const d = g.getImageData(0, 0, c.width, c.height).data;
        let n = 0;
        for (let i = 3; i < d.length; i += 4) n += d[i] > 80;
        return n > 3000;
      }),
    );
    await v.shot('2-301');
    await v.key('KeyE');
    await v.line();
    check('301 to go', ...(await v.says(/301 to go. 3 darts left/)));
    const before = await v.page.evaluate(() => D.landed.length);
    await v.key('KeyE');
    await until(() => v.page.evaluate(n => D.landed.length > n, before));
    const first = await v.page.evaluate(() => D.landed[0].points);
    check('a throw with drift and stray counts too', (await v.state())[3] === 301 - first, String(first));
    await v.near();
    await v.key('KeyQ');
    check('putting them back ends it', (await v.state()) === null);
    await v.key('KeyE');
    await v.hit([20, 'triple'], [20, 'triple'], [20, 'triple']);
    check('180 taken off', (await v.state())[3] === 121, await v.state());
    check('says so at the line', ...(await v.says(/You scored 180, 121 to go.*Walk up/)));
    await v.shot('3-301-line');
    await v.near();
    await v.says(/Pick up/);
    await v.shot('4-301-near');
    await v.key('KeyE');
    await v.hit([20, 'triple'], [20, 'triple'], 20);
    let s = await v.state();
    check('too many: the turn does not count', s[3] === 121 && s[7] === 8, s);
    check('and says so', ...(await v.says(/does not count/)));
    await v.near();
    await v.key('KeyE');
    await v.hit([20, 'triple'], [20, 'triple']);
    check('one to go', (await v.state())[3] === 1);
    await v.hit(1);
    check('done', ...(await v.says(/Done in 3 rounds/)));
    s = await v.chalk();
    check(
      'the slate has every score',
      s.columns[0].scores.join() === '301,121,1,0' || s.columns[0].scores.join() === '301,121,0',
      s,
    );
    check('and a ring around the last', s.columns[0].won);
    await v.near();
    await v.shot('5-301-done');
    // Around the Clock
    check('F for another game', ...(await v.says(/Play again.*Another game/)));
    await v.key('KeyF');
    check('Around the Clock', ...(await v.says(/Around the Clock/)));
    await v.key('KeyE');
    await v.line();
    check('begins with 1', ...(await v.says(/Hit the 1\./)));
    await v.hit(1, [2, 'double'], 20);
    check('1 and a double 2 count, 20 does not', (await v.state())[3] === 3, await v.state());
    await v.near();
    await v.shot('6-clock');
    await v.key('KeyE');
    for (let n = 3; n <= 20; n += 3) {
      await v.hit(...[n, n + 1, n + 2].filter(q => q <= 20));
      if (n < 18) {
        await v.near();
        await v.key('KeyE');
      }
    }
    check('done after 20', ...(await v.says(/Done in 7 rounds/)));
    await v.near();
    await v.shot('7-clock-done');
    // High score
    await v.key('KeyF');
    check('High score', ...(await v.says(/High score/)));
    await v.key('KeyE');
    for (let r = 1; r <= 5; r++) {
      await v.line();
      check(`round ${r}`, ...(await v.says(new RegExp(`Round ${r} of 5`))));
      await v.hit(20, r === 3 ? 50 : [19, 'triple'], 0);
      if (r < 5) {
        await v.near();
        await v.key('KeyE');
      }
    }
    const sum = 5 * 20 + 4 * 57 + 50;
    check('all added up', ...(await v.says(new RegExp(`${sum} points in 5 rounds`))));
    await v.near();
    await v.shot('8-high-done');
    // Cricket
    await v.key('KeyF');
    check('Cricket', ...(await v.says(/Cricket/)));
    await v.key('KeyE');
    await v.hit([20, 'triple'], [19, 'double'], 50);
    s = await v.chalk();
    check('Cricket: marks stand on the slate', s.marks[0].join() === '3,2,0,0,0,0,2', s);
    check('and what is still open is said', ...(await v.says(/Still open: 19, 18, 17, 16, 15, bull/)));
    await v.shot('9-cricket');
    await v.near();
    await v.shot('10-cricket-near');
    await v.key('KeyE');
    await v.near();
    await v.key('KeyQ');
    await v.key('KeyF');
    check('and back to free practice', ...(await v.says(/Free practice/)));
    check('with a clean slate', (await v.chalk()) === null);
    // Leaving the room, and frame times
    await v.key('KeyF');
    await v.key('KeyE');
    const times = await v.page.evaluate(
      () =>
        new Promise(ok => {
          spot(2.45);
          const t = [];
          let last = performance.now();
          const f = now => {
            t.push(now - last);
            last = now;
            t.length < 240 ? requestAnimationFrame(f) : ok(t.slice(20).sort((a, b) => a - b));
          };
          requestAnimationFrame(f);
        }),
    );
    check(
      'runs smoothly',
      times[Math.floor(times.length * 0.98)] < 34,
      `middle ${times[times.length >> 1].toFixed(1)} ms, longest ${times.at(-1).toFixed(1)} ms`,
    );
    await v.page.evaluate(() => {
      const V = lab.THREE.Vector3;
      lab.player.place(new V(0, 1.65, 6), new V(0, 1.6, 0));
    });
    await nap(500);
    check('leaving the garage ends the game', await v.page.evaluate(() => D.state === 'rest' && !D.contest.match));
    await v.close();
  }
  if (want('phone')) {
    const v = await visitor('phone', false, 0, true);
    const middle = () => v.page.touchscreen.tap(195, 422);
    const more = () =>
      v.page.evaluate(() => {
        const b = document.getElementById('more');
        return b.hidden ? '' : b.textContent;
      });
    await v.open();
    check('a button for another game', await until(async () => (await more()) === 'Another game'), await more());
    await v.page.tap('#more');
    check('it changes the game', ...(await v.says(/301/)));
    await v.shot('p1-301');
    await middle();
    check('a tap takes the darts', await until(() => v.page.evaluate(() => D.holding)));
    await v.line();
    await v.says(/301 to go/);
    await middle();
    check('a tap throws', await until(() => v.page.evaluate(() => D.landed.length === 1)), await v.prompt());
    await nap(300);
    await v.shot('p2-thrown');
    await v.close();
  }
  if (want('together')) {
    const [a, b] = await Promise.all([visitor('a', true, 1), visitor('b', true, 3)]);
    const stands = (v, away, side) =>
      v.page.evaluate(
        ([w, s]) => {
          spot(w);
          const q = lab.player.camera.position;
          const V = lab.THREE.Vector3;
          const off = new V(s, 0, 0).transformDirection(D.fromBoard).multiplyScalar(Math.abs(s));
          const at = q.clone().add(off);
          lab.player.place(at, new V(0, 0, 0).applyMatrix4(D.fromBoard));
        },
        [away, side],
      );
    await a.open();
    check('the board opens for both', await until(() => b.page.evaluate(() => D.place.isOpen())));
    await stands(b, 1.5, 0.7);
    await a.key('KeyF');
    check('b sees the choice', await until(async () => (await b.chalk())?.head[0] === '301'));
    await a.key('KeyE');
    check(
      'b sees that somebody has the darts',
      await until(() => b.page.evaluate(() => D.contest.holder === 0 && D.darts.every(d => !d.visible))),
    );
    await a.hit(20);
    check(
      'the dart shows for b, in the same place',
      await until(() => b.page.evaluate(() => D.darts[0].visible && !D.contest.flying.length)),
    );
    const where = v =>
      v.page.evaluate(() => {
        const p = D.darts[0].getWorldPosition(new lab.THREE.Vector3()).applyMatrix4(D.toBoard);
        return [p.x, p.y, p.z];
      });
    const [pa, pb] = [await where(a), await where(b)];
    check('within 2 mm', Math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < 0.002 && Math.abs(pa[2] - pb[2]) < 0.02, [pa, pb]);
    await b.near();
    check('b can join', ...(await b.says(/Join in.*starts over for two/)));
    await b.shot('t1-join');
    await b.key('KeyE');
    check(
      'both are in it',
      await until(
        async () =>
          (await a.state())?.slice(0, 5).join() === '1,0,2,281,301' &&
          (await b.state())?.join() === (await a.state()).join(),
      ),
      await a.state(),
    );
    await stands(b, 2.2, 0.9);
    await b.shot('t2-watching');
    await a.hit(20, 20);
    check('the turn ends', ...(await a.says(/You scored 60, 241 to go/)));
    check('b is told', ...(await b.says(/Your turn/, 3)));
    await b.near();
    await b.key('KeyE');
    check(
      'b takes them from the board',
      await until(
        async () =>
          (await b.page.evaluate(() => D.holding)) &&
          (await a.page.evaluate(() => D.state === 'rest' && D.contest.holder === 2)),
      ),
    );
    await a.near();
    check('a waits', ...(await a.says(/It is their turn/)));
    await stands(a, 1.8, -0.8);
    await b.hit([20, 'triple'], 0, 0);
    check('b scores', await until(async () => (await a.state())[4] === 241), await a.state());
    await b.near();
    await b.key('KeyE');
    check(
      'b hands them back',
      await until(() =>
        a.page.evaluate(() => D.contest.holder === -1 && D.state === 'rest' && D.contest.match.now === 0),
      ),
    );
    await stands(b, 2, 0.8);
    await a.near();
    await a.shot('t3-slate');
    check('a goes on', ...(await a.says(/Take the darts.*Your turn/)));
    await a.key('KeyE');
    await a.hit([20, 'triple'], [20, 'triple'], [20, 'triple']);
    await b.near();
    await b.key('KeyE');
    await until(() => b.page.evaluate(() => D.holding));
    await stands(a, 2, -0.8);
    await b.hit(1, 1, 1);
    await a.near();
    await a.key('KeyE');
    await until(() => a.page.evaluate(() => D.holding));
    await a.hit([20, 'triple'], 1);
    check('a wins', ...(await a.says(/You won/)));
    await b.near();
    check('b hears it', ...(await b.says(/They won/)));
    const slate = await b.chalk();
    check(
      'names as each one sees them',
      slate.columns.map(c => c.name).join() === 'THEM,YOU' &&
        (await a.chalk()).columns.map(c => c.name).join() === 'YOU,THEM',
      slate,
    );
    await b.shot('t4-won');
    await b.key('KeyE');
    check(
      'again, for two, and b begins',
      await until(async () => {
        const s = await a.state();
        return s && s.slice(0, 6).join() === '1,0,2,301,301,1' && (await b.page.evaluate(() => D.holding));
      }),
      await a.state(),
    );
    // Somebody leaves in the middle
    await b.hit(5);
    const t = Date.now();
    await b.close();
    check(
      'the game ends when b is gone',
      await until(async () => (await a.state())?.[7] >= 100, 30),
      `after ${((Date.now() - t) / 1000).toFixed(1)} s`,
    );
    await a.near();
    check('a reads why', ...(await a.says(/left. The game is over/, 8)));
    await a.shot('t5-left');
    check(
      'the darts are back in the rack',
      await until(() =>
        a.page.evaluate(() => D.contest.holder === -1 && D.darts.every(d => d.visible && d.parent.parent)),
      ),
    );
    await a.key('KeyE');
    check(
      'and a plays on alone',
      await until(async () => (await a.state())?.slice(0, 3).join() === '1,0,-1'),
      await a.state(),
    );
  }
});
