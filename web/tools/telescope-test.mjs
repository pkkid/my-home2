// Looks through the living room telescope with real keys, or with fingers on a phone: at the stars, at the yard, and back.
//   node tools/telescope-test.mjs [--webgl] [--phone [--upright]] [--only=sky,yard] [folder for pictures]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const phone = args.includes('--phone');
const only = args.find(a => a.startsWith('--only='))?.slice(7) ?? '';
const want = n => !only || only.split(',').includes(n);
const dir = args.find(a => !a.startsWith('--')) ?? process.env.SHOTS;
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, typeof info === 'string' ? info : JSON.stringify(info));
};
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const size = phone
  ? args.includes('--upright')
    ? { width: 390, height: 844 }
    : { width: 844, height: 390 }
  : { width: 1280, height: 800 };
const { page, context, close } = await launch({ haste: 4, ...size, webgpu: !webgl, phone });
page.setDefaultTimeout(20000);
page.on('pageerror', e => check('page error', false, String(e?.stack ?? e).slice(0, 400)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
const nap = ms => page.waitForTimeout(ms > 100 ? Math.max(100, ms / 4) : ms);
const shot = async n => {
  if (dir) await page.screenshot({ path: `${dir}/${n}.png` });
};
const prompt = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.innerText.replace(/\s+/g, ' ') : '';
  });
const scope = () =>
  page.evaluate(() => {
    const s = lab.world.scope;
    const v = s.views;
    return {
      on: s.on,
      shows: s.shows,
      black: s.black,
      sky: { ...v.sky.now },
      yard: { ...v.yard.now },
      name: s.said,
      feet: lab.player.feet.toArray().map(q => +q.toFixed(2)),
      fov: lab.camera.fov,
      eye: lab.camera.position.toArray().map(q => +q.toFixed(2)),
    };
  });
const until = async (f, ms = 15000) => {
  const t = Date.now();
  while (Date.now() - t < ms) {
    if (f(await scope())) return true;
    await nap(60);
  }
  return false;
};
/** Turns the telescope to a place in the sky, as many moves of the mouse would. */
const look = async (up, side, fov) => {
  await page.evaluate(
    ([up, side, fov]) => {
      Object.assign(lab.world.scope.views.sky.to, { up, side, fov });
      Object.assign(lab.world.scope.views.sky.now, { up, side, fov });
    },
    [up, side, fov],
  );
  await nap(250);
};
const fingers = await context.newCDPSession(page);
const touch = (type, ...points) =>
  fingers.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) });
try {
  const began = Date.now();
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  console.log(`     loaded in ${((Date.now() - began) / 1000).toFixed(0)} s`);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  if (phone) await page.tap('#enter');
  else await page.click('#enter');
  const files = () =>
    page.evaluate(
      () => performance.getEntriesByType('resource').filter(r => /stars\.bin|moon\b[^/]*\.webp/.test(r.name)).length,
    );
  check('nothing of the sky is loaded before', (await files()) === 0);
  /** Stands beside the telescope and looks at it. */
  const stand = async () => {
    const spots = await page.evaluate(() => {
      const p = lab.world.cfg.placed.telescope;
      const all = [];
      for (const r of [0.75, 0.9, 1.1])
        for (let k = 0; k < 24; k++) {
          const a = (k * Math.PI) / 12;
          const q = [p[0] + Math.sin(a) * r, -p[1] + Math.cos(a) * r];
          const y = lab.player.room(new lab.THREE.Vector3(q[0], p[2], q[1]));
          if (y !== null) all.push([q[0], y + 1.65, q[1]]);
        }
      return all;
    });
    for (const spot of spots) {
      await page.evaluate(spot => {
        const p = lab.world.cfg.placed.telescope;
        lab.player.place(new lab.THREE.Vector3(...spot), new lab.THREE.Vector3(p[0], p[2] + 1.02, -p[1]));
      }, spot);
      await nap(400);
      if (/Look through the telescope/.test(await prompt())) return true;
    }
    return false;
  };
  await page.evaluate(() => lab.world.day.setTime('night', true));
  await nap(2500);
  check('there is a spot to stand', await stand());
  await nap(900);
  check('offers a look', /Look through the telescope/.test(await prompt()), await prompt());
  await shot('1-beside');
  const feet = (await scope()).feet;
  const mid = [size.width / 2, size.height / 2];
  const use = async () => {
    if (phone) {
      await page.touchscreen.tap(...mid);
    } else await page.keyboard.press('KeyE');
  };
  const leave = async () => {
    if (phone) await page.tap('#more');
    else await page.keyboard.press('KeyE');
  };
  await use();
  const t0 = Date.now();
  check('the stars come up', await until(s => s.shows === 'sky' && s.black === 0), `${Date.now() - t0} ms`);
  await shot('2-first');
  check(
    'says how to use it',
    phone ? /Pinch/.test(await prompt()) : /Step back.*look closer/.test(await prompt()),
    await prompt(),
  );
  const names = await page.evaluate(() => lab.world.scope.heaven.known.length);
  check('knows names', names > 40, names);
  let a = await scope();
  let b = a;
  if (want('sky')) {
    // Aiming and looking closer
    if (phone) {
      await touch('touchStart', [mid[0], mid[1]]);
      for (let i = 1; i <= 10; i++) {
        await touch('touchMove', [mid[0] + i * 9, mid[1] - i * 4]);
        await nap(16);
      }
      await touch('touchEnd');
    } else {
      await page.evaluate(() => {});
      await page.mouse.move(...mid);
      await page.mouse.down();
      for (let i = 1; i <= 10; i++) {
        await page.mouse.move(mid[0] + i * 9, mid[1] - i * 4);
        await nap(16);
      }
      await page.mouse.up();
    }
    await nap(900);
    b = await scope();
    check(
      'drag right and up: looks right and up, slowly',
      b.on && b.sky.side > a.sky.side + 2 && b.sky.side < a.sky.side + 30 && b.sky.up > a.sky.up + 1,
      [a.sky, b.sky],
    );
    a = b;
    if (phone) {
      await touch('touchStart', [mid[0] - 40, mid[1]], [mid[0] + 40, mid[1]]);
      for (let i = 1; i <= 12; i++) {
        await touch('touchMove', [mid[0] - 40 - i * 7, mid[1]], [mid[0] + 40 + i * 7, mid[1]]);
        await nap(16);
      }
      await touch('touchEnd');
    } else
      for (let i = 0; i < 6; i++) {
        await page.mouse.wheel(0, -120);
        await nap(30);
      }
    await nap(900);
    b = await scope();
    check(
      phone ? 'two fingers apart: closer' : 'wheel: closer',
      b.on && b.sky.fov < a.sky.fov * 0.6 && Math.abs(b.sky.side - a.sky.side) < 1,
      [a.sky.fov, b.sky.fov],
    );
    const things = await page.evaluate(() => {
      const V = lab.world.scope.heaven.known;
      return Object.fromEntries(
        V.map(({ name, v }) => [
          name,
          [(Math.asin(v.z) * 180) / Math.PI, ((Math.atan2(-v.x, -v.y) * 180) / Math.PI + 360) % 360],
        ]),
      );
    });
    for (const [n, name, fov] of [
      ['dipper', 'The Big Dipper', 34],
      ['beehive', 'The Beehive, a star cluster', 4],
      ['moon', 'The Moon', 0.75],
      ['moon-near', 'The Moon', 0.25],
      ['jupiter', 'Jupiter and its moons', 0.5],
      ['saturn', 'Saturn', 0.2],
      ['globe', 'The Hercules Cluster', 0.6],
    ]) {
      await look(...things[name], fov);
      const s = await scope();
      check(`${n} has its name`, s.name === name || n === 'low', s.name);
      if (!phone || /dipper|moon$/.test(n)) await shot(`3-${n}`);
    }
    // The list on the black: what stays in the middle is found, and its lines stay
    await page.evaluate(() => {
      const f = lab.world.scope.finds;
      f.found.clear();
      f.write();
    });
    await look(...things['The Big Dipper'], 34);
    check(
      'what stays in the middle is found',
      await (async () => {
        for (let i = 0; i < 40; i++) {
          if (
            await page.evaluate(() => /Big Dipper/.test(document.querySelector('#finds .told.on')?.textContent ?? ''))
          )
            return true;
          await nap(100);
        }
        return false;
      })(),
    );
    await nap(1800);
    check(
      'and its lines are in the sky',
      await page.evaluate(
        () =>
          (document.querySelector('#finds path')?.getAttribute('d') ?? '').length > 40 &&
          localStorage.getItem('stars-found')?.includes('Dipper'),
      ),
    );
    await shot('3-found');
    await page.evaluate(() => {
      lab.world.scope.finds.since = 60;
    });
    await look(55, 200, 30);
    await nap(600);
    await shot('3-stuck');
    // The same stars in the same places
    await look(...things['The Hercules Cluster'], 1.2);
    const count = await page.evaluate(() => [
      lab.world.scope.heaven.dots.geo.instanceCount,
      [...lab.world.scope.heaven.dots.place.array.slice(0, 4000)].reduce((s, v) => s + v, 0),
    ]);
    await look(50, 100, 20);
    await look(...things['The Hercules Cluster'], 1.2);
    const again = await page.evaluate(() => [
      lab.world.scope.heaven.dots.geo.instanceCount,
      [...lab.world.scope.heaven.dots.place.array.slice(0, 4000)].reduce((s, v) => s + v, 0),
    ]);
    check('the same stars again', JSON.stringify(count) === JSON.stringify(again), count);
    await look(50, 180, 30);
    check(
      'the walk stands still meanwhile',
      JSON.stringify((await scope()).feet) === JSON.stringify(feet),
      (await scope()).feet,
    );
    check(
      'the hint goes away',
      await (async () => {
        for (let i = 0; i < 60; i++) {
          if (!(await prompt())) return true;
          await nap(100);
        }
        return false;
      })(),
      await prompt(),
    );
    await look(50, 180, 30);
    const clock = () => page.evaluate(() => lab.world.clock.minute);
    const was = await clock();
    await leave();
    check('steps back', await until(s => !s.on && s.black === 0));
    await nap(900);
    b = await scope();
    check(
      'stands where they stood, with the usual view',
      JSON.stringify(b.feet) === JSON.stringify(feet) && b.fov > 60,
      b,
    );
    check('the clocks went on', (await clock()) !== was);
    await shot('4-back');
    await stand();
    await nap(600);
    await use();
    await until(s => s.shows === 'sky' && s.black === 0);
    b = await scope();
    check('it still looks where it was left', Math.abs(b.sky.up - 50) < 0.1 && Math.abs(b.sky.side - 180) < 0.1, b.sky);
  }
  if (want('yard')) {
    // Morning comes while looking
    if (phone) {
      await page.evaluate(() => lab.world.day.setTime('early'));
    } else await page.keyboard.press('KeyN');
    check('the time of day changes: treetops', await until(s => s.shows === 'yard' && s.black === 0));
    await nap(1200);
    await shot('5-early');
    const turn = (dx, dy, n = 40) =>
      page.evaluate(
        async ([dx, dy, n]) => {
          for (let i = 0; i < n; i++) {
            lab.player.turn(dx, dy);
            await new Promise(r => setTimeout(r, 16));
          }
          await new Promise(r => setTimeout(r, 700));
        },
        [dx, dy, n],
      );
    const sun = () =>
      page.evaluate(() => {
        const { world, camera, THREE } = lab;
        return (
          (camera.getWorldDirection(new THREE.Vector3()).angleTo(world.sky.sun.position) * 180) / Math.PI -
          camera.fov / 2
        );
      });
    for (const time of ['early', 'day']) {
      if (time === 'day') {
        await page.evaluate(() => lab.world.day.setTime('day'));
        await nap(400);
        await until(s => s.shows === 'yard' && s.black === 0);
        await nap(1200);
        await shot('5-day');
      }
      let least = 99;
      for (const [n, dx, dy] of [
        ['left', -0.05, 0],
        ['up', 0, -0.05],
        ['right', 0.09, 0],
        ['down', 0, 0.09],
        ['far-left', -0.09, 0],
      ]) {
        await turn(dx, dy);
        least = Math.min(least, await sun());
        if (!phone) await shot(`5-${time}-${n}`);
      }
      check(`${time}: never looks into the sun`, least > 8, least);
      await page.evaluate(() => {
        lab.world.scope.zoom(0.1);
      });
      await nap(1200);
      await shot(`5-${time}-close`);
      await page.evaluate(() => {
        lab.world.scope.zoom(9);
        Object.assign(lab.world.scope.views.yard.to, { up: 9, side: 0 });
      });
      await nap(900);
    }
    if (phone) {
      const s = await page.locator('#stick').boundingBox();
      await touch('touchStart', [s.x + 58, s.y + 100]);
      await nap(300);
      await touch('touchEnd');
    } else {
      await page.keyboard.down('KeyS');
      await nap(250);
      await page.keyboard.up('KeyS');
    }
    check('a walking key leaves', await until(s => !s.on && s.black === 0));
    await nap(1500);
    b = await scope();
    check(
      'back in the room, not in the yard',
      Math.hypot(b.feet[0] - feet[0], b.feet[2] - feet[2]) < 1.2 && Math.abs(b.feet[1] - feet[1]) < 0.05,
      b.feet,
    );
    await shot('6-day-back');
  }
  check('the sky was loaded once', (await files()) <= 4 && (await files()) > 0, await files());
} catch (e) {
  bad++;
  console.log('FAILED', String(e?.stack ?? e).slice(0, 1200));
  await shot('failed');
}
await close();
await server.close();
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
