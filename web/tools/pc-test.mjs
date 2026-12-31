// Uses the PCs with real keys, a real mouse, or fingers: sits down, switches one on, plays, wins or loses, leaves, and gets up again.
//   node tools/pc-test.mjs [--webgl] [--phone] [--upright] [--only=desktop,solitaire,snake,mowing,gnomes,orbital,snack,laps,minefield,epoch] [picture folder]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const upright = args.includes('--upright');
const phone = upright || args.includes('--phone');
const dir = args.find(a => !a.startsWith('--'));
const only = args
  .find(a => a.startsWith('--only='))
  ?.slice(7)
  .split(',');
const [width, height] = upright ? [390, 844] : phone ? [844, 390] : [1600, 900];
const wants = n => !only || only.includes(n);
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, context, close } = await launch({
  width,
  height,
  webgpu: !webgl,
  phone,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
page.setDefaultTimeout(20000);
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, typeof info === 'string' ? info : JSON.stringify(info));
  return ok;
};
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 500)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
const asked = [];
page.on('request', r => asked.push(new URL(r.url()).pathname));
const step = s => page.evaluate(t => lab.step(t), s);
const rest = ms => page.waitForTimeout(ms);
const pc = f => page.evaluate(f);
const shot = async n => {
  if (dir) {
    await pc(() => {
      lab.frame(0.001);
    });
    await page.screenshot({
      path: `${dir}/${webgl ? 'gl-' : ''}${upright ? 'up-' : phone ? 'phone-' : ''}${n}.png`,
      scale: 'css',
      timeout: 120000,
    });
  }
};
const says = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.innerText.replace(/\s+/g, ' ') : '';
  });
const key = async (k, s = 0.1) => {
  await page.keyboard.press(k);
  await step(s);
};
const busy = () => pc(() => lab.world.desks.busy?.cfg.id ?? '');
const text = id =>
  page.evaluate(id => {
    const b = document.getElementById(id);
    return b && getComputedStyle(b).display !== 'none' ? b.textContent : '';
  }, id);
const push = (id, what = 'pointerdown') =>
  page
    .locator(`#${id}`)
    .dispatchEvent(what, { pointerId: 7 })
    .catch(() => {});
const SEATS = {
  'family-room': 'family-office-chair',
  office: 'office-chair-front',
  'bedroom-b': 'bedroom-b-gaming-chair',
  'bedroom-a': 'bedroom-a-gaming-chair',
};
/** Where something on the screen of the PC is for the visitor, in pixels of the page. */
const place = (x, y) =>
  page.evaluate(
    ([x, y]) => {
      const d = lab.world.desks.busy;
      const p = d.mesh.geometry.getAttribute('position');
      const u = d.mesh.geometry.getAttribute('uv');
      const U = x / d.canvas.width;
      const V = 1 - y / d.canvas.height;
      let a = null;
      let b = null;
      let V3 = lab.THREE.Vector3;
      const at = new V3();
      for (const edge of [0, 1]) {
        const col = [];
        for (let i = 0; i < p.count; i++)
          if (Math.abs(u.getY(i) - edge) < 0.01) col.push([u.getX(i), new V3().fromBufferAttribute(p, i)]);
        col.sort((q, r) => q[0] - r[0]);
        let k = col.findIndex(c => c[0] >= U);
        k = Math.max(1, k < 0 ? col.length - 1 : k);
        while (k < col.length - 1 && col[k][0] - col[k - 1][0] < 1e-4) k++;
        const [q, r] = [col[k - 1], col[k]];
        const s = r[0] - q[0] > 1e-4 ? (U - q[0]) / (r[0] - q[0]) : 0;
        const w = q[1].clone().lerp(r[1], s);
        if (edge) b = w;
        else a = w;
      }
      at.copy(a).lerp(b, V).applyMatrix4(d.mesh.matrixWorld).project(lab.camera);
      return [((at.x + 1) / 2) * innerWidth, ((1 - at.y) / 2) * innerHeight];
    },
    [x, y],
  );
const tap = async (x, y) => {
  const [a, b] = await place(x, y);
  await page.touchscreen.tap(a, b);
  await step(0.1);
};
/** Real fingers on the page, held for some seconds: on the stick, pushed some way, and on buttons, all at the same time. */
const fingers = async (s, ...where) => {
  const p = [];
  for (const w of where) {
    const b = await page.locator(w.id ?? '#stick').boundingBox();
    p.push({
      x: b.x + b.width / 2,
      y: b.y + b.height / 2,
      id: p.length + 1,
      to: w.way ? [w.way[0] * 48, -w.way[1] * 48] : [0, 0],
    });
  }
  const cdp = (games.cdp ??= await context.newCDPSession(page));
  const send = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
  await send(
    'touchStart',
    p.map(({ x, y, id }) => ({ x, y, id })),
  );
  await send(
    'touchMove',
    p.map(({ x, y, id, to }) => ({ x: x + to[0], y: y + to[1], id })),
  );
  await step(s);
  await send('touchEnd', []);
};
const AWAY = { left: [-1, 0], right: [1, 0], up: [0, 1], down: [0, -1] };
/** Sits down at a desk by hand and looks at what is offered. */
const sit = async id => {
  await page.evaluate(async seat => {
    const w = lab.world;
    const s = w.cfg.seats.find(s => s.item === seat);
    const V = p => new lab.THREE.Vector3(p[0], p[2], -p[1]);
    const stand = V(s.stand);
    await w.loading.visit(stand);
    lab.player.place(
      stand.clone().setY(stand.y + 1.65),
      w.objects
        .get(s.parts[0])
        .getWorldPosition(new lab.THREE.Vector3())
        .setY(stand.y + 0.7),
    );
    lab.step(0.3);
    const at = lab.world.anchors.find(a => a.item === seat);
    lab.seatOf = at.points[0];
  }, SEATS[id]);
  let t = await says();
  if (!/Sit on/.test(t)) {
    await page.evaluate(seat => {
      const b = new lab.THREE.Box3().setFromObject(
        lab.world.objects.get(lab.world.cfg.seats.find(s => s.item === seat).parts[0]),
      );
      const e = lab.camera.position.clone();
      for (let k = 0; k < 40; k++) {
        const p = new lab.THREE.Vector3().lerpVectors(b.min, b.max, 0.5);
        p.y = b.min.y + ((b.max.y - b.min.y) * k) / 40;
        lab.player.place(e, p);
        lab.step(0.05);
        if (/Sit on/.test(document.getElementById('prompt').textContent)) break;
      }
    }, SEATS[id]);
    t = await says();
  }
  check(`${id}: offers the chair`, /Sit on/.test(t), t);
  if (phone) {
    await page.touchscreen.tap(width * 0.6, height * 0.4);
    await step(0.1);
  } else await key('KeyE');
  await step(1.6);
  t = await says();
  return check(`${id}: offers the PC`, /(Switch on|Use) the PC/.test(t), t);
};
const enter = async () => {
  if (phone) await page.touchscreen.tap(width * 0.6, height * 0.4);
  else await page.keyboard.press('KeyE');
  await step(0.2);
  for (let i = 0; i < 100 && !(await pc(() => lab.world.desks.busy?.pc)); i++) await rest(50);
  await step(2.5);
};
const start = async name => {
  const at = await page.evaluate(n => {
    const p = lab.world.desks.busy.pc;
    const i = p.items.findIndex(t => t.id === n);
    const t = p.items[i];
    return [i, t.x + t.w / 2, t.y + t.h / 2];
  }, name);
  if (phone) await tap(at[1], at[2]);
  else {
    for (let i = 0; i < 4; i++) await key('ArrowLeft', 0.03);
    for (let i = 0; i < at[0]; i++) await key('ArrowRight', 0.03);
    await key('KeyE');
  }
  for (let i = 0; i < 100 && !(await pc(() => lab.world.desks.busy?.pc.playing)); i++) await rest(50);
  await step(0.2);
  return check(`${name} starts`, await pc(() => lab.world.desks.busy.pc.playing));
};
const quit = async () => {
  if (phone) {
    await push('pcback');
    await step(0.2);
  } else await key('KeyQ');
  check('one step back to the desktop', await pc(() => !!lab.world.desks.busy && !lab.world.desks.busy.pc.playing));
};
const up = async id => {
  if (phone) {
    await push('pcback');
    await step(1);
    const b = await page.locator('#stick').boundingBox();
    const x = b.x + b.width / 2;
    const y = b.y + b.height / 2;
    const cdp = await context.newCDPSession(page);
    const t = (type, ...p) =>
      cdp.send('Input.dispatchTouchEvent', { type, touchPoints: p.map(([x, y]) => ({ x, y, id: 1 })) });
    await t('touchStart', [x, y]);
    await t('touchMove', [x, y - 45]);
    await step(0.2);
    await t('touchEnd');
  } else {
    await page.keyboard.down('KeyS');
    await step(0.1);
    await page.keyboard.up('KeyS');
  }
  await step(1.5);
  const s = await pc(() => ({
    seated: lab.player.seated,
    busy: !!lab.world.desks.busy,
    fov: lab.camera.fov,
    high: lab.camera.position.y - lab.player.feet.y - lab.player.tall,
    cls: document.body.className,
  }));
  check(
    `${id}: stands up`,
    !s.seated && !s.busy && Math.abs(s.fov - (upright ? 82 : 65)) < 0.5 && Math.abs(s.high) < 0.05 && !/pc/.test(s.cls),
    s,
  );
};
/** What one frame of the PC itself costs. */
const cost = name =>
  page
    .evaluate(() => {
      const d = lab.world.desks.busy;
      const t = performance.now();
      for (let i = 0; i < 120; i++) {
        d.pc.tick(1 / 60);
        d.pc.draw();
      }
      return (performance.now() - t) / 120;
    })
    .then(ms => check(`${name} costs little`, ms < 4, `${ms.toFixed(2)} ms a frame`));

const games = {
  async desktop() {
    for (const id of Object.keys(SEATS)) {
      check(
        `${id}: is off at first`,
        await page.evaluate(id => {
          const d = lab.world.desks.all.find(d => d.cfg.id === id);
          return !d.on && !d.mesh.visible && !d.pc;
        }, id),
      );
      if (id === 'family-room') check('nothing of a PC is loaded before', !asked.some(p => /src\/pc\//.test(p)));
      await sit(id);
      await shot(`${id}-seat`);
      const near = await pc(() => lab.camera.position.toArray());
      await enter();
      check(`${id}: has the keys`, (await busy()) === id, await says());
      await shot(`${id}-desktop`);
      const fits = await page.evaluate(() => {
        const d = lab.world.desks.busy;
        const p = d.mesh.geometry.getAttribute('position');
        const v = new lab.THREE.Vector3();
        let x = 0;
        let y = 0;
        for (let i = 0; i < p.count; i++) {
          v.fromBufferAttribute(p, i).applyMatrix4(d.mesh.matrixWorld).project(lab.camera);
          x = Math.max(x, Math.abs(v.x));
          y = Math.max(y, Math.abs(v.y));
        }
        return [x, y, d.wide / d.high, d.canvas.width / d.canvas.height];
      });
      check(
        `${id}: the screen fills most of the picture`,
        Math.max(fits[0], fits[1]) > 0.62 && Math.max(fits[0], fits[1]) <= 0.97 && Math.abs(fits[2] - fits[3]) < 0.02,
        fits.map(v => v.toFixed(2)).join(' '),
      );
      if (phone) check('the button leads back', (await text('pcback')) === 'Look up', await text('pcback'));
      else {
        await key('KeyQ', 1);
        check(
          `${id}: Q looks up`,
          (await busy()) === '' && (await pc(() => lab.player.seated && lab.world.desks.all.some(d => d.on))),
        );
        const back = await pc(() => lab.camera.position.toArray());
        check('the eyes are back', Math.hypot(...back.map((v, i) => v - near[i])) < 0.02);
        let t = await says();
        check('offers it again, and to switch it off', /Use the PC.*Switch it off/.test(t), t);
        await key('KeyF', 0.3);
        check('F switches it off', await page.evaluate(id => !lab.world.desks.all.find(d => d.cfg.id === id).on, id));
        await enter();
      }
      await up(id);
      check(
        `${id}: stays on`,
        await page.evaluate(id => {
          const d = lab.world.desks.all.find(d => d.cfg.id === id);
          return d.on && d.mesh.visible;
        }, id),
      );
      await shot(`${id}-after`);
      check(
        'the others hear only that',
        await page.evaluate(id => {
          const v = lab.world.shared.get(`pc:${id}`).news();
          return v.length === 1 && v[0] === 1;
        }, id),
      );
      await sit(id);
      await enter();
      const off = await pc(() => {
        const t = lab.world.desks.busy.pc.items.at(-1);
        return [t.x + t.w / 2, t.y + t.h / 2];
      });
      if (phone) await tap(...off);
      else {
        await key('ArrowDown');
        check('says so', /Switch off/.test(await says()), await says());
        await key('Enter');
      }
      check(
        `${id}: can be switched off from its own screen`,
        (await busy()) === '' && (await page.evaluate(id => !lab.world.desks.all.find(d => d.cfg.id === id).on, id)),
      );
      await up(id);
      check(
        'somebody else switches it on',
        await page.evaluate(id => {
          const s = lab.world.shared.get(`pc:${id}`);
          const d = lab.world.desks.all.find(d => d.cfg.id === id);
          s.hear([1]);
          const on = d.on && d.mesh.visible;
          s.hear([0]);
          return on && !d.on && !d.mesh.visible;
        }, id),
      );
    }
    if (!phone) {
      // Esc shows the first page, as everywhere, and the way back leads to the same place
      await sit('office');
      await enter();
      await key('Escape', 0.2);
      check(
        'Esc shows the first page',
        await pc(() => !document.getElementById('start').classList.contains('gone') && lab.controls.held),
      );
      await rest(400);
      await page.click('#enter');
      await step(0.3);
      check('and back to the PC', (await busy()) === 'office');
      await key('KeyM');
      check('M still mutes', await pc(() => lab.world.sounds.mute));
      await key('KeyM');
      await up('office');
      // The mouse: an arrow on the screen
      await sit('office');
      await enter();
      await pc(() => {
        const { pc } = lab.world.desks.busy;
        const t = pc.items.at(-1);
        lab.world.desks.slide((t.x + 40 - pc.arrow.x) / 1.15, (t.y + 12 - pc.arrow.y) / 1.15);
        lab.step(0.1);
      });
      await shot('office-arrow');
      await pc(() => {
        lab.world.desks.press(true);
        lab.world.desks.press(false);
        lab.step(0.3);
      });
      check(
        'a click switches it off',
        (await busy()) === '' && (await pc(() => !lab.world.desks.all.find(d => d.cfg.id === 'office').on)),
      );
      await up('office');
      // A drink goes back where it was, because both hands are needed
      await pc(() => {
        const { carry } = lab.world;
        carry.take(carry.things.find(t => t.cfg.kind === 'remote'));
        lab.step(1);
      });
      await sit('office').catch(() => {});
      let t = await says();
      check('with something in the hand it is still offered', /the PC/.test(t), t);
      await pc(() => {
        lab.world.carry.put(null);
        lab.step(1);
      });
      await up('office');
    }
  },
  async solitaire() {
    await sit('family-room');
    await enter();
    await shot('family-room-games');
    if (!(await start('solitaire'))) return;
    await step(1.5);
    await shot('solitaire-start');
    check('nothing of the other games is loaded', !asked.some(p => /pc\/(snake|mowing|orbital|snack|laps)/.test(p)));
    const run = f => page.evaluate(f);
    const hand = () =>
      run(() => {
        const h = lab.world.desks.busy.pc.running.hand;
        return {
          stock: h.stock.length,
          waste: h.waste.length,
          moves: h.moves,
          goals: h.goals.reduce((n, g) => n + g.length, 0),
          won: h.won,
        };
      });
    // Where to press for a move, and playing it with a mouse or a finger
    const act = async (x, y) => {
      if (phone) await tap(x, y);
      else
        await page.evaluate(
          ([x, y]) => {
            const d = lab.world.desks;
            const { pc } = d.busy;
            d.slide((x - pc.arrow.x) / 1.15, (y - pc.arrow.y) / 1.15);
            d.press(true);
            d.press(false);
            lab.step(0.02);
          },
          [x, y],
        );
    };
    const stock = await run(() => {
      const s = lab.world.desks.busy.pc.running.places().stock;
      return [s[0] + 40, s[1] + 60];
    });
    let was = await hand();
    await act(...stock);
    let now = await hand();
    check('the pile turns over a card', now.stock === was.stock - 1 && now.waste === was.waste + 1, now);
    const button = async id => {
      const [x, y] = await page.evaluate(id => {
        const b = lab.world.desks.busy.pc.running.buttons.find(b => b.id === id);
        return [b.x + b.w / 2, b.y + b.h / 2];
      }, id);
      await act(x, y);
    };
    await button('undo');
    check('Undo', (await hand()).stock === was.stock);
    await button('hint');
    await step(0.1);
    check('a hint shines', await run(() => !!lab.world.desks.busy.pc.running.shine));
    await shot('solitaire-hint');
    await step(3);
    if (!phone) {
      await key('ArrowUp');
      for (let i = 0; i < 9; i++) await key('ArrowLeft', 0.02);
      await key('ArrowUp');
      was = await hand();
      await key('KeyE');
      now = await hand();
      check('arrow keys and E turn over a card', now.stock === was.stock - 1, now);
      await key('KeyU');
      check('U takes it back', (await hand()).stock === was.stock);
    }
    // The whole hand, move by move, dragging what can be dragged. A new deal is one that can be won, and the hints know how.
    await button('new');
    await step(1.5);
    let drags = 0;
    let refused = 0;
    for (let i = 0; i < 400; i++) {
      const m = await run(() => {
        const g = lab.world.desks.busy.pc.running;
        const h = g.hand;
        if (h.won || h.clear) return null;
        const m = h.hint(true);
        if (!m) return null;
        if (m.from === 'stock') return { stock: true };
        const c = h.cards(m.from, m.count)[0];
        const a = g.spotsOf[c];
        const at = g.places();
        const to =
          m.to[0] === 'g'
            ? at.goal(+m.to[1])
            : [at.x(+m.to[1]), h.up[+m.to[1]].length ? g.spotsOf[h.up[+m.to[1]].at(-1)].y : 158];
        return { from: [a.x + 30, a.y + 9], to: [to[0] + 30, to[1] + 22] };
      });
      if (!m) break;
      const n = (await hand()).moves;
      if (m.stock) await act(...stock);
      else {
        drags++;
        if (phone) {
          const a = await place(...m.from);
          const b = await place(...m.to);
          const cdp = (games.cdp ??= await context.newCDPSession(page));
          const t = (type, ...p) =>
            cdp.send('Input.dispatchTouchEvent', { type, touchPoints: p.map(([x, y]) => ({ x, y, id: 1 })) });
          await t('touchStart', a);
          await t('touchMove', [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 8]);
          await t('touchMove', b);
          if (drags === 3) {
            await step(0.05);
            await shot('solitaire-drag');
          }
          await t('touchEnd');
          await step(0.05);
        } else {
          await page.evaluate(({ from, to }) => {
            const d = lab.world.desks;
            const { pc } = d.busy;
            d.slide((from[0] - pc.arrow.x) / 1.15, (from[1] - pc.arrow.y) / 1.15);
            d.press(true);
            d.slide((to[0] - from[0]) / 2.3, (to[1] - from[1]) / 2.3);
            d.slide((to[0] - from[0]) / 2.3, (to[1] - from[1]) / 2.3);
            lab.step(0.03);
          }, m);
          if (drags === 6) await shot('solitaire-drag');
          await run(() => {
            lab.world.desks.press(false);
            lab.step(0.03);
          });
        }
      }
      if ((await hand()).moves <= n) {
        refused++;
        console.log(
          '     refused:',
          JSON.stringify(m),
          JSON.stringify(
            await run(() => {
              const g = lab.world.desks.busy.pc.running;
              const h = g.hand;
              return { waste: h.waste.at(-1), up: h.up, goals: h.goals.map(g => g.length), hold: !!g.hold };
            }),
          ),
        );
        if (refused > 2) break;
      }
      if (i === 60) {
        await step(1);
        await shot('solitaire-middle');
      }
    }
    check('every drag did what it should', !refused && drags > 20, `${drags} drags`);
    for (let i = 0; i < 80 && !(await hand()).won; i++) await step(0.25);
    now = await hand();
    check('the hand is won', now.won, now);
    await step(1.5);
    await shot('solitaire-won');
    await cost('Solitaire');
    await quit();
    await step(0.3);
    check('the best time stands on the desktop', await run(() => !lab.world.desks.busy.pc.playing));
    await shot('family-room-best');
    await up('family-room');
    await sit('family-room');
    await up('family-room');
  },
  async snake() {
    await sit('family-room');
    await enter();
    if (!(await start('snake'))) return;
    await step(0.5);
    await shot('snake-start');
    const run = f => page.evaluate(f);
    const look = () =>
      run(() => {
        const g = lab.world.desks.busy.pc.running;
        return {
          x: g.body[0].x,
          y: g.body[0].y,
          n: g.body.length,
          score: g.score,
          over: g.over,
          started: g.started,
          speed: g.speed,
        };
      });
    const a = await look();
    await step(1);
    check('waits for the first turn', !(await look()).started);
    const turn = async way => {
      if (!phone) {
        await key({ left: 'ArrowLeft', right: 'KeyD', up: 'ArrowUp', down: 'KeyS' }[way], 0);
        return;
      }
      await page.evaluate(way => {
        const d = lab.world.desks;
        const [x, y] = { left: [-1, 0], right: [1, 0], up: [0, 1], down: [0, -1] }[way];
        d.stick(0, 0);
        d.stick(x, y);
      }, way);
    };
    if (phone) check('the stick is there', await page.locator('#stick').isVisible());
    await turn('up');
    await step(0.5);
    const b = await look();
    check('turns up and goes', b.started && b.y < a.y && !(await run(() => lab.world.desks.busy === null)), b);
    // A simple player: the shortest way to the food that does not end in a wall
    let steps = 0;
    for (; steps < 3000; steps++) {
      const w = await run(() => {
        const g = lab.world.desks.busy.pc.running;
        if (g.over || g.score >= 12) return 'end';
        lab.world.desks.tick(1 / 30);
        const key = g.body[0].x + ',' + g.body[0].y;
        if (g.lastKey === key) return '';
        g.lastKey = key;
        const seen = new Map([[key, null]]);
        const list = [g.body[0]];
        let goal = null;
        while (list.length && !goal) {
          const c = list.shift();
          for (const [n, x, y] of [
            ['left', -1, 0],
            ['right', 1, 0],
            ['up', 0, -1],
            ['down', 0, 1],
          ]) {
            const q = { x: c.x + x, y: c.y + y, from: c, way: n };
            const k = q.x + ',' + q.y;
            if (
              q.x < 0 ||
              q.y < 0 ||
              q.x > 25 ||
              q.y > 12 ||
              seen.has(k) ||
              g.body.some(b => b.x === q.x && b.y === q.y)
            )
              continue;
            if (c === g.body[0] && g.way.x === -x && g.way.y === -y) continue;
            seen.set(k, q);
            list.push(q);
            if (q.x === g.food.x && q.y === g.food.y) {
              goal = q;
              break;
            }
          }
        }
        if (!goal) return '';
        while (goal.from !== g.body[0]) goal = goal.from;
        return goal.way;
      });
      if (w === 'end') break;
      if (w) await turn(w);
    }
    const c = await look();
    check('eats and grows', c.score >= 8 && c.n > a.n + 10 && c.speed > 7.5, c);
    await step(0.02);
    await shot('snake-play');
    await cost('Snake');
    for (let i = 0; i < 60 && !(await look()).over; i++) {
      await turn('up');
      await step(0.4);
    }
    check('a wall ends it', (await look()).over);
    await step(1);
    await shot('snake-over');
    if (phone) {
      check('a button for another try', (await text('pcgo')) === 'Again', await text('pcgo'));
      await fingers(0.1, { id: '#pcgo' });
    } else await key('KeyE');
    check('and it starts again', !(await look()).over && (await look()).score === 0);
    await quit();
    await up('family-room');
  },
  async mowing() {
    await sit('office');
    await enter();
    if (!(await start('mowing'))) return;
    await step(0.3);
    await shot('mowing-start');
    const look = () =>
      pc(() => {
        const g = lab.world.desks.busy.pc.running;
        return { x: g.x, y: g.y, left: g.lawn.left, total: g.lawn.total, time: g.time, done: g.done };
      });
    const a = await look();
    check('nearly all the grass is long', a.left > a.total * 0.98 && a.time === 0, a);
    const drive = async (way, s) => {
      if (phone) await fingers(s, { way: AWAY[way] });
      else {
        const k = { left: 'ArrowLeft', right: 'KeyD', up: 'KeyW', down: 'ArrowDown' }[way];
        await page.keyboard.down(k);
        await step(s);
        await page.keyboard.up(k);
      }
    };
    await drive('down', 1.5);
    const b = await look();
    check('drives and cuts', b.y > a.y + 40 && b.left < a.left - 400 && b.time > 1, b);
    await drive('right', 0.4);
    await drive('up', 3);
    await drive('left', 1);
    await shot('mowing-drive');
    check('sits still at the desk meanwhile', await pc(() => lab.player.seated && !!lab.world.desks.busy));
    await drive('right', 6);
    const c = await look();
    check('stays on the lawn', await page.evaluate(({ x, y }) => lab.world.desks.busy.pc.running.lawn.fits(x, y), c));
    await cost('Mow My Lawn');
    // Looking up and coming back goes on with the same lawn
    await quit();
    await start('mowing');
    const d = await look();
    check('the lawn is as it was left', Math.abs(d.left - c.left) < 800 && d.time >= c.time - 1, d);
    // Everything but one strip behind the garden, which is mown by hand
    await pc(() => {
      const g = lab.world.desks.busy.pc.running;
      const l = g.lawn;
      const [x0, y0] = l.cell([-8, 20]);
      const [x1] = l.cell([4, 20]);
      for (let y = 0; y < l.h; y++)
        for (let x = 0; x < l.w; x++)
          if (l.open[y * l.w + x] && !(x > x0 - 7 && x < x1 + 7 && Math.abs(y - y0) < 9))
            l.mow(x, y, 1, q => g.paint(q));
      g.x = x0 - 8;
      g.y = y0;
      g.fell = 1;
      lab.step(0.6);
    });
    const e = await look();
    check('a strip is left', e.left > 100 && e.done < 0, e.left);
    await shot('mowing-last');
    await drive('right', 2.3);
    await step(1.5);
    const f = await look();
    check('done when all of it is mown', f.left === 0 && f.done > 0, f);
    await shot('mowing-done');
    if (phone) {
      check('a button for another try', (await text('pcgo')) === 'Again', await text('pcgo'));
      await fingers(0.1, { id: '#pcgo' });
    } else await key('KeyE');
    const g = await look();
    check('it grows back', g.left > g.total * 0.98 && g.time < 0.3, g);
    await quit();
    await shot('office-best');
    await up('office');
  },
  async orbital() {
    await sit('bedroom-b');
    await enter();
    if (!(await start('orbital'))) return;
    await step(0.3);
    await shot('orbital-start');
    const look = () =>
      pc(() => {
        const g = lab.world.desks.busy.pc.running;
        return {
          x: Math.round(g.x),
          lives: g.lives,
          score: g.score,
          wave: g.wave,
          over: g.over,
          begun: g.begun,
          foes: g.foes.length,
          shots: g.shots.length,
        };
      });
    await step(1);
    check('waits until somebody begins', !(await look()).begun);
    const a = await look();
    if (phone) {
      check('a button to fire', (await text('pcgo')) === 'Fire', await text('pcgo'));
      await fingers(0.6, { way: AWAY.right }, { id: '#pcgo' });
      check('begins and fires', (await look()).begun && (await look()).shots > 0, await look());
    } else {
      await page.keyboard.down('Space');
      await step(0.6);
      check('begins and fires', (await look()).begun && (await look()).shots > 0, await look());
      await page.keyboard.up('Space');
      await page.keyboard.down('ArrowRight');
      await step(0.6);
      await page.keyboard.up('ArrowRight');
    }
    check('moves', (await look()).x > a.x + 40, await look());
    await step(2);
    await shot('orbital-in');
    // A fair player: follows the nearest bug, steps aside for what falls, and holds the fire button
    const dives = await pc(() => {
      const D = lab.world.desks;
      const g = D.busy.pc.running;
      let solo = 0;
      let pair = 0;
      D.key('Space', true);
      for (let i = 0; i < 60 * 150 && g.wave < 2 && !g.over; i++) {
        const out = g.foes.filter(f => f.mood === 'dive').length;
        if (out === 1) solo++;
        if (out === 2) pair++;
        const h = g.h - 24;
        const bad = [...g.drops, ...g.foes.filter(f => f.mood === 'dive')].find(
          d => Math.abs(d.x - g.x) < 15 && d.y > h - 55 && d.y < h + 8,
        );
        const aim = g.foes
          .filter(f => f.mood !== 'wait' && f.x > 5 && f.x < g.w - 5)
          .sort((p, q) => Math.abs(p.x - g.x) - Math.abs(q.x - g.x))[0];
        let way = bad ? (bad.x > g.x ? -1 : 1) : aim && Math.abs(aim.x - g.x) > 3 ? Math.sign(aim.x - g.x) : 0;
        if (bad && g.x < 22) way = 1;
        if (bad && g.x > g.w - 22) way = -1;
        D.key('ArrowLeft', way < 0);
        D.key('ArrowRight', way > 0);
        D.tick(1 / 60);
      }
      for (const k of ['Space', 'ArrowLeft', 'ArrowRight']) D.key(k, false);
      return { solo, pair };
    });
    const b = await look();
    check('a wave can be won', b.wave === 2 && b.score > 1000, { ...b, ...dives });
    await step(6);
    await shot('orbital-wave');
    await cost('Orbital Defense');
    await pc(() => {
      const D = lab.world.desks;
      const g = D.busy.pc.running;
      for (let i = 0; i < 60 * 240 && !g.over; i++) {
        const d = g.foes.find(f => f.mood === 'dive');
        if (d) D.key(d.x < g.x ? 'ArrowLeft' : 'ArrowRight', true);
        D.key(d && d.x < g.x ? 'ArrowRight' : 'ArrowLeft', false);
        D.tick(1 / 60);
      }
      for (const k of ['ArrowLeft', 'ArrowRight']) D.key(k, false);
    });
    check('and lost', (await look()).over, await look());
    await step(1.5);
    await shot('orbital-over');
    if (phone) {
      check('a button for another try', (await text('pcgo')) === 'Again', await text('pcgo'));
      await fingers(0.1, { id: '#pcgo' });
    } else await key('KeyE');
    const c = await look();
    check('starts again', !c.over && c.lives === 3 && c.score === 0 && c.wave === 1, c);
    await quit();
    await shot('bedroom-b-best');
    await up('bedroom-b');
  },
  async snack() {
    await sit('bedroom-b');
    await enter();
    if (!(await start('snack'))) return;
    await step(0.3);
    await shot('snack-start');
    const look = () =>
      pc(() => {
        const g = lab.world.desks.busy.pc.running;
        return {
          x: g.me.x,
          y: g.me.y,
          lives: g.lives,
          score: g.score,
          level: g.level,
          over: g.over,
          begun: g.begun,
          crumbs: g.crumbs.size,
          quiet: g.quiet > 0,
        };
      });
    const a = await look();
    await step(1);
    check('waits for the first step', !(await look()).begun);
    if (phone) await fingers(0.8, { way: AWAY.left });
    else {
      await key('ArrowLeft', 0.8);
    }
    const b = await look();
    check('runs and eats', b.begun && b.x < a.x && b.crumbs < a.crumbs && b.score > 0, b);
    await step(0.4);
    await shot('snack-run');
    // A fair player: to the nearest crumb by the way that stays clear of the vacuums
    const seen = await pc(() => {
      const D = lab.world.desks;
      const g = D.busy.pc.running;
      const W = 29;
      const dirs = { ArrowUp: -W, ArrowDown: W, ArrowLeft: -1, ArrowRight: 1 };
      let quiet = 0;
      let last = '';
      let first = g.level;
      for (let i = 0; i < 60 * 240 && g.level === first && !g.over; i++) {
        if (g.quiet > 0) quiet++;
        const me = g.me.p > 0.5 && g.me.way ? (g.me.y + g.me.way.y) * W + g.me.x + g.me.way.x : g.me.y * W + g.me.x;
        const near = new Set();
        if (g.quiet <= 0.5)
          for (const v of g.vacs)
            if (v.wait <= 0.5)
              for (let y = -2; y <= 2; y++)
                for (let x = -2; x <= 2; x++) if (Math.abs(x) + Math.abs(y) < 4) near.add((v.y + y) * W + v.x + x);
        const from = new Map([[me, null]]);
        const list = [me];
        let goal = -1;
        while (list.length) {
          const q = list.shift();
          if (q !== me && (g.crumbs.has(q) || g.plugs.has(q))) {
            goal = q;
            break;
          }
          for (const [k, d] of Object.entries(dirs)) {
            const n = q + d;
            if (g.wall[n] || from.has(n) || near.has(n)) continue;
            from.set(n, [q, k]);
            list.push(n);
          }
        }
        let way = '';
        if (goal >= 0) for (let q = goal; from.get(q); q = from.get(q)[0]) way = from.get(q)[1];
        else {
          let far = -1;
          for (const [k, d] of Object.entries(dirs)) {
            if (g.wall[me + d]) continue;
            const m = Math.min(...g.vacs.map(v => Math.hypot(v.x - ((me + d) % W), v.y - Math.floor((me + d) / W))));
            if (m > far) {
              far = m;
              way = k;
            }
          }
        }
        if (way && way !== last) {
          if (last) D.key(last, false);
          D.key(way, true);
          last = way;
        }
        D.tick(1 / 60);
      }
      if (last) D.key(last, false);
      return { quiet };
    });
    const c = await look();
    check('a kitchen can be eaten empty', c.level === 2 || c.score > 2000, { ...c, ...seen });
    check('a plug stops the vacuums for a while', seen.quiet > 60, seen.quiet);
    await step(3);
    await cost('Snack Attack');
    await pc(() => {
      const D = lab.world.desks;
      const ways = ['ArrowLeft', 'ArrowUp', 'ArrowRight', 'ArrowDown'];
      // A mouse that never moves can sit where no vacuum comes by
      for (let i = 0; i < 60 * 300 && !D.busy.pc.running.over; i++) {
        const k = ways[Math.floor(i / 300) % 4];
        if (i % 300 === 0) D.key(k, true);
        if (i % 300 === 60) D.key(k, false);
        D.tick(1 / 60);
      }
      for (const k of ways) D.key(k, false);
    });
    check('and lost', (await look()).over, await look());
    await step(1.5);
    await shot('snack-over');
    if (phone) {
      check('a button for another try', (await text('pcgo')) === 'Again', await text('pcgo'));
      await fingers(0.1, { id: '#pcgo' });
    } else await key('KeyE');
    const d = await look();
    check('starts again', !d.over && d.lives === 3 && d.score === 0, d);
    await quit();
    await shot('bedroom-b-best');
    await up('bedroom-b');
  },
  async epoch() {
    await sit('bedroom-a');
    await enter();
    await shot('bedroom-a-games');
    if (!(await start('epoch'))) return;
    await step(0.5);
    await shot('epoch-start');
    const look = () =>
      pc(() => {
        const g = lab.world.desks.busy.pc.running;
        const f = g.flight;
        return {
          x: f.x,
          y: f.y,
          hull: f.hull,
          score: f.score,
          level: f.level,
          wave: f.wave,
          state: f.state,
          begun: g.begun,
          over: g.over,
          shots: f.shots.length,
          drawn: g.age,
        };
      });
    const a = await look();
    check('waits until somebody launches', !a.begun);
    if (phone) {
      check('a button to launch', (await text('pcgo')) === 'Launch', await text('pcgo'));
      await fingers(0.1, { id: '#pcgo' });
    } else await key('KeyE');
    const fly = async (way, s) => {
      if (phone) await fingers(s, { way: AWAY[way] });
      else {
        const k = { left: 'KeyA', right: 'ArrowRight', up: 'KeyW', down: 'ArrowDown' }[way];
        await page.keyboard.down(k);
        await step(s);
        await page.keyboard.up(k);
      }
    };
    await fly('right', 0.6);
    const b = await look();
    check('flies to the right, and the guns fire by themselves', b.begun && b.x > 3 && b.shots > 0, b);
    await fly('up', 0.5);
    const c = await look();
    check('flies ahead', c.y > b.y + 2 && (await pc(() => lab.player.seated)), c);
    await fly('left', 0.9);
    check('and back', (await look()).x < c.x - 4);
    await step(1.5);
    await shot('epoch-wave');
    // The whole first level, with a hull that holds: the ship stays under whoever is nearest
    await pc(() => {
      const D = lab.world.desks;
      const g = D.busy.pc.running;
      const f = g.flight;
      for (let i = 0; i < 60 * 200 && f.level < 2 && f.state !== 'lost'; i++) {
        f.safe = 1.44;
        const t = f.drops[0] ?? f.foes.filter(q => q.age > 0).sort((p, q) => p.y - q.y)[0];
        const way = t && Math.abs(t.x - f.x) > 0.4 ? Math.sign(t.x - f.x) : 0;
        D.key('ArrowLeft', way < 0);
        D.key('ArrowRight', way > 0);
        D.tick(1 / 60);
        if (!lab.guardian && f.bosses[0]?.plan) {
          lab.guardian = true;
          break;
        }
      }
      for (const k of ['ArrowLeft', 'ArrowRight']) D.key(k, false);
    });
    check('the guardian comes', await pc(() => lab.world.desks.busy.pc.running.flight.bosses.length === 1));
    await step(0.5);
    await shot('epoch-guardian');
    await cost('Epoch 95');
    await pc(() => {
      const D = lab.world.desks;
      const f = D.busy.pc.running.flight;
      for (let i = 0; i < 60 * 90 && f.level < 2 && f.state !== 'lost'; i++) {
        f.safe = 1.44;
        const t = f.foes[0];
        const way = t && Math.abs(t.x - f.x) > 0.4 ? Math.sign(t.x - f.x) : 0;
        D.key('ArrowLeft', way < 0);
        D.key('ArrowRight', way > 0);
        D.tick(1 / 60);
      }
      for (const k of ['ArrowLeft', 'ArrowRight']) D.key(k, false);
    });
    check('and falls, and the next level begins', (await look()).level === 2, await look());
    await pc(() => {
      const D = lab.world.desks;
      for (let i = 0; i < 60 * 300 && !D.busy.pc.running.over; i++) D.tick(1 / 60);
    });
    check('and lost', (await look()).over, await look());
    await step(1.5);
    await shot('epoch-over');
    if (phone) {
      check('a button for another try', (await text('pcgo')) === 'Again', await text('pcgo'));
      await fingers(0.1, { id: '#pcgo' });
    } else await key('KeyE');
    const d = await look();
    check('starts again', !d.over && d.hull === 3 && d.score === 0 && d.level === 1, d);
    await quit();
    await shot('bedroom-a-best');
    await up('bedroom-a');
  },
  async gnomes() {
    await sit('office');
    await enter();
    await shot('office-games');
    if (!(await start('gnomes'))) return;
    await shot('gnomes-start');
    const look = () =>
      pc(() => {
        const g = lab.world.desks.busy.pc.running;
        const { d } = g;
        return {
          towers: d.towers.length,
          money: d.money,
          n: d.n,
          gnomes: d.gnomes.length,
          paused: g.paused,
          speed: g.speed,
          over: g.over,
          level: g.chosen?.level ?? -1,
        };
      });
    const act = async (x, y) => {
      if (phone) await tap(x, y);
      else
        await page.evaluate(
          ([x, y]) => {
            const d = lab.world.desks;
            const { pc } = d.busy;
            d.slide((x - pc.arrow.x) / 1.15, (y - pc.arrow.y) / 1.15);
            d.press(true);
            d.press(false);
            lab.step(0.02);
          },
          [x, y],
        );
    };
    const cell = async (i, j) =>
      act(...(await page.evaluate(q => lab.world.desks.busy.pc.running.spots()[q], j * 21 + i)));
    const button = async id =>
      act(
        ...(await page.evaluate(id => {
          const g = lab.world.desks.busy.pc.running;
          const b = [...g.buttons, ...g.signs].find(b => b.id === id);
          return [b.x + b.w / 2, b.y + b.h / 2];
        }, id)),
      );
    check('asks where first', await pc(() => lab.world.desks.busy.pc.running.menu));
    await button('place0');
    await step(0.1);
    await cell(6, 5);
    check('nothing stands on the path', (await look()).towers === 0);
    await cell(6, 4);
    check('but beside it', (await look()).towers === 1);
    await button('next');
    await step(3);
    await shot('gnomes-garden');
    await button('pause');
    await button('leave');
    check('gives up', (await look()).over);
    await step(1);
    await button('others');
    await button('place3');
    await step(0.1);
    for (let j = 3; j < 8; j++) await cell(6, j);
    let s = await look();
    check('builds where the visitor points', s.towers === 5 && s.money === 25, s);
    await cell(6, 5);
    if (phone) await button('better');
    else await key('KeyU');
    s = await look();
    check('and makes one better', s.level === 1 && s.money === 15, s);
    await cell(6, 5);
    if (phone) await button('next');
    else await key('KeyR');
    await step(5);
    s = await look();
    check('they come', s.n === 1 && s.gnomes > 0, s);
    await shot('gnomes-play');
    if (phone) await button('speed');
    else await key('KeyF');
    if (phone) await button('pause');
    else await key('KeyP');
    s = await look();
    check('faster, and a pause', s.speed === 2 && s.paused, s);
    await cost('Off My Lawn');
    await quit();
    if (!(await start('gnomes'))) return;
    s = await look();
    check('the lawn is as it was left, and waits', s.towers === 5 && s.n === 1 && s.paused, s);
    if (phone) await button('pause');
    else await key('KeyP');
    await pc(() => {
      const { d } = lab.world.desks.busy.pc.running;
      d.lives = 1;
      for (const t of [...d.towers]) d.sell(t);
    });
    await step(25);
    check('lost once they are across', (await look()).over);
    await shot('gnomes-over');
    await button('again');
    s = await look();
    check('and again', !s.over && !s.n && s.money === 50, s);
    await quit();
    await up('office');
  },
  async laps() {
    await sit('bedroom-b');
    await enter();
    if (!(await start('laps'))) return;
    await step(0.5);
    await shot('laps-title');
    const look = () =>
      pc(() => {
        const g = lab.world.desks.busy.pc.running;
        return { state: g.state, time: g.race.time, far: g.race.me.far, tries: g.season.tries, over: g.race.over };
      });
    if (phone) await fingers(0.1, { id: '#pcgo' });
    else await key('Space');
    await step(3.5);
    const a = await look();
    check('the lamps count down, then it begins', a.state === 'race' && a.time > 0, a);
    if (phone) await fingers(1.2, { way: AWAY.left });
    else {
      await page.keyboard.down('KeyW');
      await step(1.2);
      await page.keyboard.up('KeyW');
    }
    const b = await look();
    check('drives', b.far > a.far + 5, { from: a.far, to: b.far });
    await shot('laps-race');
    await cost('Hot Laps');
    // Nobody drives any more: the others finish, wait a moment, and it costs a try
    await pc(() => {
      const D = lab.world.desks;
      for (let i = 0; i < 60 * 150 && D.busy.pc.running.state === 'race'; i++) D.tick(1 / 60);
    });
    await step(1);
    const c = await look();
    check('whoever stands still loses a try', c.state === 'result' && c.tries === 2, c);
    await shot('laps-result');
    const go = async () => {
      if (phone) await fingers(0.1, { id: '#pcgo' });
      else await key('KeyE');
      await step(0.5);
    };
    await go();
    check('then the garage', (await look()).state === 'garage');
    await shot('laps-garage');
    await go();
    check('then the next race', (await look()).state === 'race');
    await quit();
    await up('bedroom-b');
  },
  async minefield() {
    await sit('bedroom-a');
    await shot('bedroom-a-seat');
    await enter();
    await shot('bedroom-a-desktop');
    if (!(await start('minefield'))) return;
    await shot('minefield-start');
    const look = () =>
      pc(() => {
        const { field: f, time } = lab.world.desks.busy.pc.running;
        return { begun: f.begun, left: f.left, flags: f.flags, lost: f.lost >= 0, won: f.won, time };
      });
    const where = q => page.evaluate(q => lab.world.desks.busy.pc.running.spots()[q], q);
    const act = async (x, y) => {
      if (phone) await tap(x, y);
      else
        await page.evaluate(
          ([x, y]) => {
            const d = lab.world.desks;
            const { pc } = d.busy;
            d.slide((x - pc.arrow.x) / 1.15, (y - pc.arrow.y) / 1.15);
            d.press(true);
            d.press(false);
            lab.step(0.02);
          },
          [x, y],
        );
    };
    const button = async id => {
      await act(
        ...(await page.evaluate(id => {
          const b = lab.world.desks.busy.pc.running.buttons.find(b => b.id === id);
          return [b.x + b.w / 2, b.y + b.h / 2];
        }, id)),
      );
      await step(0.05);
    };
    await act(...(await where(88)));
    let s = await look();
    check('the first place opens a clearing', s.begun && !s.lost && s.left < 139, s);
    const mine = () =>
      page.evaluate(() => {
        const f = lab.world.desks.busy.pc.running.field;
        return f.mine.findIndex((m, q) => m && !f.flag[q]);
      });
    const m = await mine();
    if (phone) {
      await button('flag');
      await tap(...(await where(m)));
      check('a tap sets a flag', (await look()).flags === 1);
      await button('flag');
      const [x, y] = await place(...(await where(await mine())));
      const cdp = (games.cdp ??= await context.newCDPSession(page));
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, id: 1 }] });
      await step(0.6);
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      await step(0.05);
      check('a finger that stays sets one, too', (await look()).flags === 2, await look());
    } else {
      await page.evaluate(
        ([x, y]) => {
          const d = lab.world.desks;
          const { pc } = d.busy;
          d.slide((x - pc.arrow.x) / 1.15, (y - pc.arrow.y) / 1.15);
          lab.step(0.02);
        },
        await where(m),
      );
      await key('KeyF');
      check('F sets a flag', (await look()).flags === 1);
      await key('KeyF');
      check('and takes it away', (await look()).flags === 0);
      await key('KeyF');
      await key('KeyE');
      check('nothing goes off under a flag', !(await look()).lost);
      await key('KeyH');
      check('a hint shines', await pc(() => lab.world.desks.busy.pc.running.shine >= 0));
    }
    let moves = 0;
    for (; moves < 200; moves++) {
      const q = await page.evaluate(() => {
        const f = lab.world.desks.busy.pc.running.field;
        return f.over ? -1 : f.hint();
      });
      if (q < 0) break;
      await act(...(await where(q)));
      if (moves === 6) await shot('minefield-middle');
    }
    s = await look();
    check('the field is solved by thinking', s.won, { ...s, moves });
    await step(1);
    await shot('minefield-won');
    await cost('Minefield');
    await button('new');
    s = await look();
    check('a new field', !s.begun && s.time === 0, s);
    await act(...(await where(40)));
    await act(...(await where(await mine())));
    await step(1);
    s = await look();
    check('and lost', s.lost, s);
    await shot('minefield-lost');
    await act(...(await where(80)));
    check('again', !(await look()).begun);
    await quit();
    await step(0.3);
    await shot('bedroom-a-best');
    await up('bedroom-a');
  },
};
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  if (phone) await page.locator('#enter').tap();
  else await page.click('#enter');
  await rest(300);
  await step(0.1);
  check(
    'all four PCs have a screen',
    await pc(() => lab.world.desks.all.length === 4),
    await pc(() => lab.world.desks.all.map(d => [d.cfg.id, +d.wide.toFixed(3), +d.high.toFixed(3)])),
  );
  for (const [n, run] of Object.entries(games))
    if (wants(n) && typeof run === 'function') {
      const t = Date.now();
      await run();
      console.log(`-- ${n}: ${((Date.now() - t) / 1000).toFixed(1)} s`);
    }
} catch (e) {
  check('test ran', false, String(e.stack ?? e).slice(0, 900));
  await shot('failed').catch(() => {});
}
console.log(bad ? `${bad} PROBLEMS` : 'all good');
await close();
await server.close();
process.exit(bad ? 1 : 0);
