// Uses the house like somebody with a phone: a small screen, fingers on the stick and the picture, no keys.
//   node tools/phone-test.mjs [--webgl] [--upright] [picture folder]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const upright = args.includes('--upright');
const dir = args.find(a => !a.startsWith('--'));
const [width, height] = upright ? [390, 844] : [844, 390];
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, context, close } = await launch({
  haste: 4,
  width,
  height,
  webgpu: !webgl,
  phone: true,
  args: ['--mute-audio'],
});
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
page.on('pageerror', e => check('page error', false, String(e.stack ?? e).slice(0, 500)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
let bytes = 0;
page.on('response', async r => {
  bytes += Number(r.headers()['content-length'] ?? 0);
});
const shot = async n => {
  if (dir)
    await page.screenshot({
      path: `${dir}/phone-${upright ? 'up-' : ''}${webgl ? 'gl-' : ''}${n}.png`,
      timeout: 120000,
      scale: 'css',
    });
};
const rest = ms => page.waitForTimeout(ms > 100 ? Math.max(100, ms / 4) : ms / 4);
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  console.log(`${(bytes / 1e6).toFixed(1)} MB before walking`);
  check('counts as a phone', await page.evaluate(() => matchMedia('(pointer: coarse)').matches));
  await rest(1500);
  await shot('start');
  const fits = await page.evaluate(() => {
    const s = document.getElementById('start');
    const b = document.getElementById('enter').getBoundingClientRect();
    return { high: s.scrollHeight - s.clientHeight, button: b.bottom <= innerHeight && b.top >= 0 };
  });
  check('first screen fits', fits.button, `${fits.high} px to scroll`);
  await page.locator('#enter').tap();
  await rest(1200);
  await shot('walk');
  const cdp = await context.newCDPSession(page);
  const touch = (type, ...pts) =>
    cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id })) });
  const me = () =>
    page.evaluate(() => ({
      x: lab.player.feet.x,
      y: lab.player.feet.y,
      z: lab.player.feet.z,
      yaw: lab.player.yaw,
      pitch: lab.player.pitch,
      held: !!lab.world.carry?.held,
    }));
  const box = await page.locator('#stick').boundingBox();
  const sx = box.x + box.width / 2;
  const sy = box.y + box.height / 2;
  let a = await me();
  // One thumb walks while the other looks around, both at the same time.
  await touch('touchStart', [sx, sy, 1]);
  await touch('touchMove', [sx, sy - 50, 1]);
  let b = a;
  for (let i = 0; i < 20 && Math.hypot(b.x - a.x, b.z - a.z) <= 1; i++) {
    await rest(300);
    b = await me();
  }
  check('stick walks', Math.hypot(b.x - a.x, b.z - a.z) > 1, `${Math.hypot(b.x - a.x, b.z - a.z).toFixed(2)} m`);
  const px = width * 0.7;
  const py = height * 0.5;
  await touch('touchStart', [sx, sy - 50, 1], [px, py, 2]);
  for (let i = 1; i <= 8; i++) {
    await touch('touchMove', [sx, sy - 50, 1], [px + i * 10, py + i, 2]);
    await rest(16);
  }
  let c = await me();
  check('other thumb looks the way it moves', c.yaw - b.yaw < -0.2, (c.yaw - b.yaw).toFixed(2));
  await touch('touchEnd', [sx, sy - 50, 1]);
  await rest(300);
  let d = await me();
  check('stick goes on', Math.hypot(d.x - c.x, d.z - c.z) > 0.2);
  await touch('touchEnd');
  await rest(400);
  a = await me();
  await rest(300);
  b = await me();
  check('stops when let go', Math.hypot(b.x - a.x, b.z - a.z) < 0.01);
  let top = 0;
  const y0 = b.y;
  await page.locator('#jump').dispatchEvent('pointerdown');
  for (let i = 0; i < 12; i++) {
    await rest(40);
    top = Math.max(top, (await me()).y - y0);
  }
  check('jumps', top > 0.3, `${top.toFixed(2)} m`);
  await rest(500);
  await page.locator('#duck').tap();
  await rest(1800);
  check('a button ducks', await page.evaluate(() => lab.player.tall < 1.1), await page.evaluate(() => lab.player.tall));
  await shot('duck');
  await page.locator('#duck').tap();
  await rest(1500);
  check('and stands up again', await page.evaluate(() => lab.player.tall > 1.3));
  // The Menu button opens the screen that Esc opens elsewhere, all of it can be reached, and a tap leads back
  await page.locator('#rest').tap();
  await rest(700);
  const rests = await page.evaluate(() => {
    const s = document.getElementById('start');
    document.getElementById('other').hidden = false;
    return {
      open: s.matches('.again:not(.gone)'),
      off: [...s.querySelectorAll('button')]
        .filter(b => b.offsetParent)
        .filter(b => {
          const r = b.getBoundingClientRect();
          return r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight;
        })
        .map(b => b.textContent)
        .join(', '),
    };
  });
  check('the Menu button opens the menu', rests.open);
  check('all its buttons are on the screen', !rests.off, rests.off);
  await shot('menu');
  await page.locator('#enter').tap();
  await rest(500);
  check(
    'and Back to it leads back',
    await page.evaluate(() => document.getElementById('start').classList.contains('gone')),
  );
  // The front door, by tapping.
  await page.evaluate(() => {
    const { player, THREE } = lab;
    player.place(new THREE.Vector3(-0.45, 1.65, 1.35), new THREE.Vector3(-0.45, 1.1, 0));
  });
  await rest(700);
  const says = () =>
    page.evaluate(() => {
      const p = document.getElementById('prompt');
      return p.classList.contains('on') ? p.textContent : '';
    });
  let t = await says();
  check('says what a tap does', /^Open the/.test(t), t);
  await shot('door');
  await page.touchscreen.tap(width * 0.6, height * 0.45);
  await rest(1500);
  check(
    'tap opens the door',
    /^Close/.test(await says()) ||
      (await page.evaluate(() => lab.world.openings.some(o => o.t > 0.9 && /front/.test(o.cfg.id)))),
    await says(),
  );
  await shot('open');
  // Every button in the bar, and the time of day.
  const small = await page.evaluate(() =>
    [...document.querySelectorAll('#bar button')]
      .filter(b => b.offsetParent)
      .map(b => {
        const r = b.getBoundingClientRect();
        return { t: b.textContent, w: r.width, h: r.height, off: r.left < 0 || r.right > innerWidth };
      }),
  );
  check(
    'bar button is big enough for a finger',
    small.every(q => q.h >= 36 && !q.off),
    small
      .filter(q => q.h < 36 || q.off)
      .map(q => `${q.t} ${q.w.toFixed(0)}x${q.h.toFixed(0)}${q.off ? ' off the screen' : ''}`)
      .join(', '),
  );
  const overlaps = () =>
    page.evaluate(() => {
      const ids = [
        'bar',
        'stick',
        'jump',
        'duck',
        'daytime',
        'wave',
        'rest',
        'prompt',
        'putdown',
        'more',
        'getoff',
      ].filter(i => document.getElementById(i)?.getBoundingClientRect().width);
      const r = ids.map(i => document.getElementById(i).getBoundingClientRect());
      const out = [];
      r.forEach((p, i) =>
        r.forEach((q, k) => {
          if (k > i && p.left < q.right && q.left < p.right && p.top < q.bottom && q.top < p.bottom)
            out.push(`${ids[i]} and ${ids[k]}`);
        }),
      );
      return out;
    });
  const over = await overlaps();
  check('nothing overlaps', !over.length, over.join(', '));
  // The needs and the note open one at a time, line up, and keep clear of every button
  {
    const seen = () =>
      page.evaluate(() => {
        const box = i => {
          const e = document.getElementById(i);
          const r = e?.getBoundingClientRect();
          return r?.width && getComputedStyle(e).visibility === 'visible' && r;
        };
        const own = ['needs', 'note'].filter(box);
        const r = own.map(box)[0];
        return {
          own: own.join(),
          left: r?.left,
          right: r?.right,
          hits: ['stick', 'jump', 'duck', 'daytime', 'wave', 'rest', 'game', 'mown', 'more', 'putdown']
            .filter(i => {
              const q = box(i);
              return r && q && q.left < r.right && r.left < q.right && q.top < r.bottom && r.top < q.bottom;
            })
            .join(),
        };
      });
    const settled = own =>
      page
        .waitForFunction(
          own =>
            ['needs', 'note']
              .filter(i => getComputedStyle(document.getElementById(i)).visibility === 'visible')
              .join() === own,
          own,
          { timeout: 5000 },
        )
        .catch(() => {});
    const a = await seen();
    await page.locator('#needsbutton').tap();
    await settled('needs');
    const b = await seen();
    await page.locator('#todobutton').tap();
    await settled('note');
    const c = await seen();
    await shot('note');
    await page.locator('#todobutton').tap();
    await settled('');
    check(
      'needs and note open one at a time, in line, and hide nothing',
      !a.own &&
        b.own === 'needs' &&
        c.own === 'note' &&
        b.left === c.left &&
        b.right === c.right &&
        !b.hits &&
        !c.hits &&
        !(await seen()).own,
      JSON.stringify([a, b, c]),
    );
  }
  await page.locator('#daytime').dispatchEvent('pointerdown');
  await rest(400);
  check(
    'the button goes to the next time of day',
    await page.evaluate(() => lab.world.day.timeName !== 'early' || lab.world.day.time.next === 'day'),
  );
  await page.evaluate(async () => {
    const { eye, target } = lab.world.cfg.cameras['go-kitchen'];
    const V = p => new lab.THREE.Vector3(p[0], p[2], -p[1]);
    await lab.world.loading.visit(V(eye));
    lab.player.place(V(eye), V(target));
  });
  await rest(4000);
  await shot('kitchen');
  // Buttons for what is in the hand: over a table it says that it lands here, elsewhere that it goes back. A lying remote can be taken with the other button.
  const button = id =>
    page.evaluate(id => {
      const b = document.getElementById(id);
      return b && !b.hidden && b.getBoundingClientRect().width ? b.textContent : '';
    }, id);
  await page.evaluate(() => {
    const { world: w, player, THREE } = lab;
    const t = w.carry.things.find(t => t.cfg.item === 'tv-remote-living');
    const at = t.root.getWorldPosition(new THREE.Vector3());
    for (let k = 0; k < 24; k++) {
      const a = (k * Math.PI) / 12;
      const p = new THREE.Vector3(at.x + Math.sin(a) * 0.95, at.y, at.z + Math.cos(a) * 0.95);
      for (const low of w.cfg.zones.living.floors.map(f => f.low)) {
        const h = player.room(p.setY(low));
        if (h === null) continue;
        player.place(p.setY(h + 1.65), at);
        player.update(1 / 60);
        const s = w.picker.aim(
          new THREE.Ray(player.camera.position.clone(), at.clone().sub(player.camera.position).normalize()),
          2,
        );
        if (s && s.point.distanceTo(at) < 0.05) return;
      }
    }
  });
  await rest(900);
  t = await button('more');
  check('a button takes the remote', /^Take the/.test(t), t || (await says()));
  await shot('take');
  let bumps = await overlaps();
  check('and overlaps nothing', !bumps.length, bumps.join(', '));
  await page.locator('#more').dispatchEvent('pointerdown');
  await rest(900);
  check('it is in the hand', (await me()).held);
  t = await button('putdown');
  check('the other one says where it goes', /^Put it (here|back)$/.test(t), t);
  await shot('hold');
  bumps = await overlaps();
  check('still nothing overlaps', !bumps.length, bumps.join(', '));
  await page.evaluate(() => {
    lab.player.pitch = 0.7;
  });
  await rest(700);
  t = await button('putdown');
  check('away from a table it goes back', t === 'Put it back', t);
  await page.locator('#putdown').dispatchEvent('pointerdown');
  await rest(400);
  check('and does', !(await me()).held && (await button('putdown')) === '');
  // A drink from the bar and a fire need nothing but taps and the two buttons
  await page.evaluate(async () => {
    const d = lab.world.cfg.does.find(d => d.what === 'bar');
    const [x, y, z] = d.at;
    const at = new lab.THREE.Vector3(x + 0.75, 1.65, -y);
    await lab.world.loading.visit(at);
    lab.player.place(at, new lab.THREE.Vector3(x + 0.2, z + 0.055, -y));
  });
  await rest(1500);
  const first = await says();
  check('the bar offers a drink', /^Make /.test(first), first);
  t = await button('more');
  check('a button offers another one', t === 'Something else', t);
  await page.locator('#more').dispatchEvent('pointerdown');
  await rest(500);
  check('and it does', (await says()) !== first, await says());
  await shot('bar');
  bumps = await overlaps();
  check('nothing overlaps at the bar', !bumps.length, bumps.join(', '));
  await page.touchscreen.tap(width * 0.55, height * 0.45);
  for (let i = 0; i < 40 && !(await page.evaluate(() => lab.world.carry.held?.state > 0 && !lab.world.carry.busy)); i++)
    await rest(400);
  check('a tap makes the drink', await page.evaluate(() => lab.world.carry.held?.cfg.kind === 'glass'));
  await rest(700);
  await page.evaluate(() => {
    lab.player.yaw += 2.4;
    lab.player.pitch = 0;
  });
  await rest(500);
  await shot('drink');
  await page.touchscreen.tap(width * 0.55, height * 0.45);
  await rest(2600);
  check('and a tap takes a sip', await page.evaluate(() => lab.world.carry.held?.used === 1));
  await page.evaluate(() => lab.world.carry.put(null));
  // The ladder with fingers only: take it, lean it, climb with the stick, come down again, take it with the other button, and lay it down.
  {
    const L = (f, a) => page.evaluate(f, a);
    const tap = async () => {
      await page.touchscreen.tap(width * 0.6, height * 0.4);
      await rest(1300);
    };
    const put = (at, to) =>
      L(
        ([a, b]) => {
          const V = lab.THREE.Vector3;
          lab.player.place(new V(a[0], a[2] + 1.65, -a[1]), new V(b[0], b[2], -b[1]));
        },
        [at, to],
      );
    const stick = async up => {
      await touch('touchStart', [sx, sy, 1]);
      await touch('touchMove', [sx, sy - up * 50, 1]);
      for (let i = 0; i < 60 && (await L(() => lab.world.ladder.climbing)); i++) await rest(200);
      await touch('touchEnd');
      await rest(800);
    };
    await L(() => {
      lab.world.day.setTime('day', true);
      lab.world.setDoor(true, /shed/);
    });
    await put([-11.5, 15, -0.13], [-11.5, 16.5, 0.5]);
    await rest(1500);
    check('the ladder can be tapped', /^Take the ladder/.test(await says()), await says());
    await tap();
    check('it is carried', await L(() => lab.world.ladder.mine));
    check('a button lays it down', (await button('putdown')) === 'Lay it down', await button('putdown'));
    await L(() => {
      const l = lab.world.ladder;
      lab.player.place(new lab.THREE.Vector3(-6.9, 1.4, 2.6), new lab.THREE.Vector3(-6.9, 1.6, 0));
      l.last.copy(lab.player.feet);
    });
    await rest(900);
    check('a tap leans it', /^Lean the ladder here/.test(await says()), await says());
    await shot('ladder-lean');
    bumps = await overlaps();
    check('nothing overlaps while carrying it', !bumps.length, bumps.join(', '));
    await tap();
    await put([-6.9, -1.75, -0.27], [-6.9, -1.2, 1.1]);
    await rest(500);
    check('a tap climbs', /^Climb up/.test(await says()), await says());
    check('a button takes it', (await button('more')) === 'Take the ladder', await button('more'));
    await tap();
    check('says how', /Push the stick/.test(await says()), await says());
    await shot('ladder-climb');
    await stick(1);
    check('the stick climbs onto the roof', await L(() => lab.world.ladder.aloft(lab.player.feet)));
    await L(() => {
      const { player, world } = lab;
      const top = world.ladder.stand.high.clone();
      top.y += 1.65;
      player.place(top, top);
      player.yaw = Math.PI;
      player.pitch = -0.3;
    }); // the stick may have been held a moment longer than the climb took
    await rest(500);
    check('and down', /^Climb down/.test(await says()), await says());
    await shot('ladder-roof');
    await tap();
    await stick(-1);
    check('is down', (await me()).y < 0.3);
    await L(() => {
      lab.player.yaw = 0;
    });
    await rest(500);
    await page.locator('#more').dispatchEvent('pointerdown');
    await rest(900);
    await page.locator('#putdown').dispatchEvent('pointerdown');
    await rest(900);
    check('it lies on the ground', (await L(() => lab.world.ladder.mode)) === 3);
    await L(() => lab.world.ladder.hear([0], 0, true));
  }
} catch (e) {
  check('run', false, String(e.stack ?? e).slice(0, 600));
}
console.log(bad ? `${bad} PROBLEMS` : 'all good');
await close();
await server.close();
process.exit(bad ? 1 : 0);
