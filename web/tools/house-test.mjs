// Uses everything in the house the way a visitor would: finds a clear spot in front of each thing, looks at it, and presses real keys.
// One of each kind is enough: --every, or --room, takes all of them.
//   node web/tools/test.mjs house-1 house-2     by hand: TEST_RUN=yes node tools/house-test.mjs [--webgl] [--every] [--only seats,doors,switches,lamps,water,carry,putdown,tv,bed,darts,shower,basement,shades,garage,bar,fire,cooking,breakfast,ladder] [--room kitchen] [picture folder]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const opt = n => {
  const i = args.indexOf(`--${n}`);
  return i < 0 ? '' : args[i + 1];
};
const webgl = args.includes('--webgl');
const only = opt('only');
const room = opt('room');
const dir = args.find((a, i) => !a.startsWith('--') && !['--only', '--room'].includes(args[i - 1]));
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({
  width: 1280,
  height: 720,
  webgpu: !webgl,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
let bad = 0;
let good = 0;
const check = (name, ok, info = '') => {
  if (ok) good++;
  else bad++;
  if (!ok || args.includes('--all')) console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
page.on('pageerror', e =>
  check('page error', false, String(e?.stack || `${e?.name} ${e?.message}` || e).slice(0, 500)),
);
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => {
    const { player, world, THREE, camera } = lab;
    const V = (x, y, z) => new THREE.Vector3(x, z, -y);
    const under = (o, tops) => {
      for (; o; o = o.parent) if (tops.includes(o)) return true;
      return false;
    };
    /** Finds a spot on the floor near something from where it can be seen and reached, and looks at it. */
    window.approach = (names, near, wide) => {
      let second = null;
      const tops = names.map(n => world.objects.get(n)).filter(Boolean);
      if (!tops.length) return 'not there';
      const all = new THREE.Box3();
      const spots = [];
      const real = [];
      for (const o of tops)
        o.traverse(m => {
          if (m.isMesh && m.visible) {
            const b = new THREE.Box3().setFromObject(m);
            all.union(b);
            spots.push(b.getCenter(new THREE.Vector3()));
            const q = m.geometry.getAttribute('position');
            for (let i = 0; i < 8; i++)
              real.push(
                new THREE.Vector3()
                  .fromBufferAttribute(q, Math.floor(((i + 0.5) / 8) * q.count))
                  .applyMatrix4(m.matrixWorld),
              );
          }
        });
      if (all.isEmpty()) return 'hidden';
      spots.unshift(all.getCenter(new THREE.Vector3()));
      spots.splice(6, Infinity, ...real.filter((_, i) => i % Math.ceil(real.length / 40) === 0));
      const c = spots[0];
      const half = Math.max(all.max.x - all.min.x, all.max.z - all.min.z) / 2;
      for (const zone of near ? [near] : [''])
        for (const r of wide ? [1.35, 1.1, 0.9, 0.7, 0.55] : [0.55, 0.8, 0.35, 1.1, 1.35])
          for (let k = 0; k < 24; k++) {
            const a = (k * Math.PI) / 12;
            const x = c.x + Math.sin(a) * (half + r);
            const z = c.z + Math.cos(a) * (half + r);
            const zones = Object.entries(world.cfg.zones).filter(([, q]) => q.floors);
            for (const [n, q] of zones)
              for (const f of q.floors) {
                if (zone && n !== zone) continue;
                const eye = f.low + 1.65;
                if (Math.abs(eye - c.y) > 2.2) continue;
                const at = new THREE.Vector3(x, eye, z);
                if (world.plan.roomAt(at)?.name !== n) continue;
                player.place(at, c);
                player.move.set(0, 0);
                for (let i = 0; i < 6; i++) player.update(1 / 60);
                world.view.look(camera.position);
                if (Math.hypot(player.feet.x - x, player.feet.z - z) > 0.1 || Math.abs(player.feet.y - f.low) > 0.3)
                  continue;
                for (const s of spots) {
                  const way = s.clone().sub(camera.position);
                  const far = way.length();
                  if (far > 1.85) continue;
                  const hit = world.picker.aim(new THREE.Ray(camera.position.clone(), way.normalize()), 2);
                  if (!hit || !under(hit.object, tops) || hit.distance > 1.85) continue;
                  const steady = [
                    [0.006, 0],
                    [-0.006, 0],
                    [0, 0.006],
                    [0, -0.006],
                  ].filter(([u, w]) => {
                    const h = world.picker.aim(
                      new THREE.Ray(
                        camera.position.clone(),
                        way
                          .clone()
                          .applyAxisAngle(new THREE.Vector3(0, 1, 0), u)
                          .add(new THREE.Vector3(0, w, 0))
                          .normalize(),
                      ),
                      2,
                    );
                    return h && under(h.object, tops);
                  }).length; // nobody aims along the edge of a wall
                  if (steady < 4) {
                    if (steady > (second?.steady ?? 1)) second = { steady, x, z, eye, s };
                    continue;
                  }
                  window.goal = s;
                  player.yaw = Math.atan2(-way.x, -way.z);
                  player.pitch = Math.asin(way.y);
                  lab.step(0.05);
                  return '';
                }
              }
          }
      if (second) {
        player.place(new THREE.Vector3(second.x, second.eye, second.z), second.s);
        for (let i = 0; i < 6; i++) player.update(1 / 60);
        const way = second.s.clone().sub(camera.position).normalize();
        window.goal = second.s;
        player.yaw = Math.atan2(-way.x, -way.z);
        player.pitch = Math.asin(way.y);
        lab.step(0.05);
        return '';
      }
      return 'no spot from where it can be reached';
    };
    window.face = p => {
      const c = V(...p);
      const e = camera.position;
      const dx = c.x - e.x;
      const dy = c.y - e.y;
      const dz = c.z - e.z;
      player.yaw = Math.atan2(-dx, -dz);
      player.pitch = Math.atan2(dy, Math.hypot(dx, dz));
    };
    window.stand = (x, y, z, to) => {
      player.place(V(x, y, z + 1.65), V(...to));
      lab.step(0.05);
    };
  });
  await page.evaluate(() => lab.rest);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  const wait = ms => page.evaluate(s => lab.step(s), ms / 1000);
  const prompt = () =>
    page.evaluate(() => {
      const p = document.getElementById('prompt');
      return p.classList.contains('on') ? p.textContent : '';
    });
  const shot = async n => {
    if (dir) await page.screenshot({ path: `${dir}/${n.replace(/[^\w-]+/g, '-')}.png` });
  };
  const press = async k => {
    await page.keyboard.press(k);
  };
  const cfg = await page.evaluate(() => {
    const { opens, seats, switches, water, carry, tvs, beds, darts, lamps, zone_of, times, does = [] } = lab.world.cfg;
    return { does, opens, seats, switches, water, carry, tvs, beds, darts, lamps, zone_of, times };
  });
  // Seats, beds, and lamps are tried in a house without chores. With them, a bed offers to be made first, and an aquarium asks for food.
  const TIDY = ['seats', 'switches', 'lamps', 'bed'];
  const tidy = n =>
    page.evaluate(on => {
      lab.chores.tour = on;
      lab.step(0.3);
    }, TIDY.includes(n));
  let part = '';
  let since = Date.now();
  const told = n => {
    if (part) console.log(`     ${part}: ${Math.round((Date.now() - since) / 1000)} s`);
    part = n;
    since = Date.now();
  };
  const want = n => {
    const yes = !only || only.split(',').includes(n);
    if (yes) told(n);
    return yes;
  };
  const here = q => !room || q.room === room;
  const every = room || args.includes('--every');
  const some = (list, key) =>
    every ? list : [...new Map([...list].reverse().map(q => [key(q), q])).values()].reverse();
  const go = (names, near, wide) => page.evaluate(a => approach(...a), [names, near, wide]);
  // Standing close to a wall pushes the visitor a little. A person would aim again.
  const settle = async () => {
    await page.evaluate(() => {
      const g = window.goal;
      const e = lab.camera.position;
      const d = [g.x - e.x, g.y - e.y, g.z - e.z];
      lab.player.yaw = Math.atan2(-d[0], -d[2]);
      lab.player.pitch = Math.atan2(d[1], Math.hypot(d[0], d[2]));
    });
    await wait(120);
  };
  const reach = async (what, names, words, near, wide) => {
    const why = await go(names, near, wide);
    await wait(120);
    let t = why ? '' : await prompt();
    if (!why && !words.test(t)) {
      await settle();
      t = await prompt();
    }
    check(what, !why && words.test(t), why || `says "${t}"`);
    return !why && words.test(t);
  };
  await page.evaluate(() => {
    lab.world.day.setTime('day', true);
    lab.chores.work('smores', 0.4, [
      [0, 1],
      [1, 1],
      [2, 1],
      [3, 1],
    ]);
  }); // the cushions of the deck are out
  console.log(
    `${cfg.opens.length} things to open, ${cfg.seats.length} seats, ${cfg.switches.length} switches, ${cfg.water.length} taps, ${cfg.carry.length} things to take, ${cfg.tvs.length} TVs`,
  );

  if (want('doors'))
    for (const o of some(
      cfg.opens.filter(q => here(q) && !q.cover && (every || !q.seconds) && !/^(grill|umbrella)\//.test(q.id)),
      q => `${q.say} ${/-doors\//.test(q.id)}`,
    )) {
      // those two stand in the yard: --only cooking, and yard-test.mjs
      const state = () =>
        page.evaluate(id => {
          const q = lab.world.openings.find(q => q.cfg.id === id);
          return [q.target, +q.t.toFixed(2)];
        }, o.id);
      const names = o.by ?? o.parts.map(p => p.object);
      /** Where E starts the popcorn or sits down on the toilet, F opens the door or the lid. */
      const opener = async word => (new RegExp(`F${word} the`).test(await prompt()) ? 'KeyF' : 'KeyE');
      const time = 1500 + (o.seconds ?? 0) * 1000;
      const before = await state();
      const first = before[0] ? 'Close' : 'Open';
      if (!(await reach(`${first.toLowerCase()}s ${o.id}`, names, new RegExp(`(^E|F)${first} the`), '', true)))
        continue;
      await press(await opener(first));
      await wait(time);
      const after = await state();
      check(`${o.id} moves`, after[1] === 1 - before[0], after.join(' '));
      await shot(`open-${o.id}`);
      if (
        await reach(
          `${o.id} can be moved back`,
          names,
          new RegExp(`(^E|F)${before[0] ? 'Open' : 'Close'} the`),
          '',
          true,
        )
      ) {
        await press(await opener(before[0] ? 'Open' : 'Close'));
        await wait(time);
        const now = await state();
        check(
          `${o.id} is back`,
          now[1] === before[0],
          `target ${now[0]}, at ${now[1]}, started ${before[0]}, "${await prompt()}"`,
        );
      }
    }

  // The overhead doors: the right box runs the door closest to the foyer. Through an open one goes a visitor and the mower, and it never closes on either.
  if (want('garage') && !room)
    for (const [side, say, x] of some(
      [
        ['right', 'near', -3.72],
        ['left', 'far', -6.44],
      ],
      () => 1,
    )) {
      const id = `garage-overhead-${side}`;
      const lamp = `garage-motor-${side}`;
      const button = [`garage-opener-buttons/button-${side}`];
      const door = () =>
        page.evaluate(d => {
          const o = lab.world.openings.find(o => o.cfg.door === d);
          return { t: o.t, target: o.target };
        }, id);
      const lit = n => page.evaluate(n => lab.world.day.lit.includes(n), n);
      const where = () => page.evaluate(() => -lab.camera.position.z);
      const walk = async (y, to, s) => {
        await page.evaluate(([x, y, to]) => stand(x, y, -0.18, [x, to, 1.4]), [x, y, to]);
        await page.keyboard.down('KeyW');
        await wait(s * 1000);
        await page.keyboard.up('KeyW');
        return where();
      };
      check(`${say} door: starts closed and dark`, (await door()).t === 0 && !(await lit(lamp)));
      let y = await walk(1.3, -5, 2);
      check(`${say} door: closed, it blocks`, y > 0.1, y.toFixed(2));
      await shot(`garage-${say}-closed`);
      await page.evaluate(p => stand(...p), [-2.6, 2.4, -0.18, [-1.86, 2.44, 1.45]]);
      if (!(await reach(`${say} door: its box opens it`, button, new RegExp(`^EOpen the ${say} garage door`))))
        continue;
      await press('KeyE');
      await wait(300);
      check(`${say} door: its motor light comes on`, await lit(lamp));
      check(`${say} door: and only that one`, !(await lit(`garage-motor-${side === 'left' ? 'right' : 'left'}`)));
      await wait(2900);
      let d = await door();
      check(`${say} door: half way after 3 seconds`, d.t > 0.3 && d.t < 0.6, d.t.toFixed(2));
      await page.evaluate(x => stand(x + 0.7, 5.0, -0.18, [x, 0, 1.3]), x);
      await shot(`garage-${say}-half`);
      await wait(4600);
      d = await door();
      check(`${say} door: open after 7`, d.t === 1);
      await shot(`garage-${say}-open`);
      y = await walk(1.6, -5, 2);
      check(`${say} door: a visitor walks out`, y < -1.5, y.toFixed(2));
      await page.evaluate(x => stand(x - 1, -5, -0.4, [x, 0.5, 1.2]), x);
      await shot(`garage-${say}-outside`);
      y = await walk(-1.6, 6, 2);
      check(`${say} door: and back in`, y > 1.5, y.toFixed(2));
      const sends = s =>
        page.evaluate(
          ([d, s]) => {
            lab.world.openings.find(o => o.cfg.door === d).target = s;
          },
          [id, s],
        );
      const lowest = async () => {
        let low = 1;
        for (let k = 0; k < 28; k++) {
          await wait(250);
          low = Math.min(low, (await door()).t);
        }
        return low;
      };
      await page.evaluate(x => stand(x, -0.05, -0.18, [x, 4, 1.4]), x);
      await sends(0);
      let low = await lowest();
      d = await door();
      check(
        `${say} door: comes down to a visitor and goes back up`,
        d.target === 1 && low > 0.1 && low < 0.95,
        `lowest ${low.toFixed(2)}`,
      );
      await wait(7000);
      check(`${say} door: and is open again`, (await door()).t === 1);
      await page.evaluate(x => {
        stand(-5.1, 3.6, -0.18, [-5.1, 0, 1]);
        const m = lab.world.mower;
        window.shed = [...(m.state ? [m.at.x, m.at.y, m.at.z, m.heading] : []), 0, 0, 0, 0];
        m.follow([x, -0.18, 0.1, 0, 0, 0, 0, 0], true);
        lab.step(0.1);
      }, x);
      await sends(0);
      low = await lowest();
      d = await door();
      check(`${say} door: and to the mower`, d.target === 1 && low > 0.1 && low < 0.95, `lowest ${low.toFixed(2)}`);
      await shot(`garage-${say}-mower`);
      await page.evaluate(() => {
        lab.world.mower.follow(window.shed, true);
        lab.step(0.1);
      });
      if (every) {
        await wait(31000);
        check(`${say} door: the motor light goes off again`, !(await lit(lamp)));
      }
      if (await reach(`${say} door: the box closes it`, button, new RegExp(`^EClose the ${say} garage door`))) {
        await press('KeyE');
        await wait(8000);
        check(`${say} door: closed`, (await door()).t === 0);
        if (every) await wait(24000);
      }
    }
  if (want('garage') && !room) {
    // the lantern between them has a switch of its own
    await page.evaluate(() => {
      stand(-5.08, -1.1, -0.4, [-5.08, -0.12, 1.5]);
    });
    await wait(200);
    const t = await prompt();
    const on = () => page.evaluate(() => lab.world.day.lit.includes('ext-garage-lantern'));
    const was = await on();
    check('lantern between the doors: can be used', /Turn (on|off) the lamp/.test(t), t);
    await press('KeyE');
    await wait(400);
    check('lantern: changes', (await on()) !== was);
    await press('KeyE');
    await wait(400);
    check('lantern: and back', (await on()) === was);
    const led = () => page.evaluate(() => lab.world.day.lit.includes('garage-dart-cabinet-inside'));
    const o = cfg.opens.find(o => o.id.startsWith('garage-dart-cabinet'));
    check('dart board light: off while closed', !(await led()));
    if (
      await reach(
        'dart board opens',
        o.parts.map(p => p.object),
        /Open the dart board/,
        '',
        true,
      )
    ) {
      await press('KeyE');
      await wait(1300);
      check('dart board light: on while open', await led());
      await shot('garage-dart-board');
      await page.evaluate(id => {
        lab.world.openings.find(o => o.cfg.id === id).target = 0;
      }, o.id);
      await wait(1300);
      check('dart board light: off again', !(await led()));
    }
  }

  // Shades, blinds, and curtains: down and up with the same key, more than once, and the room gets darker with every one of them.
  if (want('shades')) {
    // A sheer curtain hangs in front of its shades, so those come down first (drop before slide).
    const groups = some(
      [...new Set(cfg.opens.filter(q => here(q) && q.cover?.group && !q.cover.fixed).map(q => q.cover.group))],
      g =>
        [...new Set(cfg.opens.filter(q => q.cover?.group === g && !q.cover.fixed).map(q => q.cover.kind))]
          .sort()
          .join(),
    );
    for (const g of groups) {
      const all = cfg.opens
        .filter(q => q.cover?.group === g && !q.cover.fixed)
        .sort((a, b) => (a.cover.kind < b.cover.kind ? -1 : 1));
      const zone = cfg.zone_of[all[0].room];
      const light = () => page.evaluate(z => lab.world.rooms.get(z).volume.level, zone);
      const seen = [];
      await page.evaluate(() => {
        for (const l of Object.keys(lab.world.cfg.lamps)) lab.world.day.setLamp(l, false, true);
      });
      await go(all[0].cover.parts, '', true);
      for (
        let k = 0;
        k < 150 &&
        !(await page.evaluate(
          z =>
            lab.world.day.time.k === 1 &&
            [...lab.world.chunks.values()].some(
              c => c.zones.includes(z) && c.have.has('day') && c.have.has('day+') && !c.late,
            ),
          zone,
        ));
        k++
      ) {
        await wait(100);
        await page.waitForTimeout(100);
      } // the picture stands still between steps, and light arrives only while it moves
      let last = 0;
      let now = await light();
      do {
        await wait(400);
        last = now;
        now = await light();
      } while (Math.abs(now / last - 1) > 1e-4);
      seen.push(now);
      const low = o =>
        page.evaluate(names => {
          const b = new lab.THREE.Box3();
          const p = new lab.THREE.Vector3();
          for (const n of names)
            lab.world.objects.get(n).traverse(m => {
              const a = m.isMesh && m.geometry.getAttribute('position');
              for (let i = 0; a && i < a.count; i++)
                b.expandByPoint(p.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld));
            });
          return [b.min.y, b.max.x - b.min.x + (b.max.z - b.min.z)];
        }, o.cover.parts);
      const state = id =>
        page.evaluate(id => {
          const q = lab.world.openings.find(q => q.cfg.id === id);
          return [q.target, +q.t.toFixed(2)];
        }, id);
      for (const o of all) {
        const names = await page.evaluate(
          item => [...lab.world.objects.keys()].filter(n => n.startsWith(`${item}/`)),
          o.id.slice(0, o.id.lastIndexOf('/')),
        );
        const [shut, open] = o.cover.kind === 'drop' ? ['Lower', 'Raise'] : ['Close', 'Open'];
        const was = await low(o);
        if (!(await reach(`${shut.toLowerCase()}s ${o.id}`, names, new RegExp(`^E${shut} the ${o.say}`), '', true))) {
          await page.evaluate(id => {
            const q = lab.world.openings.find(q => q.cfg.id === id);
            q.target = 1;
          }, o.id);
          await wait(1500);
          seen.push(await light());
          continue;
        }
        await press('KeyE');
        await wait(400);
        const half = await state(o.id);
        check(`${o.id} takes its time`, half[1] > 0.1 && half[1] < 0.9, half[1]);
        await shot(`half-${o.id}`);
        await wait(1200);
        const now = await low(o);
        check(
          `${o.id} covers the window`,
          (await state(o.id))[1] === 1 && (o.cover.kind === 'drop' ? was[0] - now[0] > 0.6 : now[1] - was[1] > 0.4),
          [...was, ...now].map(v => v.toFixed(2)).join(' '),
        );
        seen.push(await light());
        await shot(`shut-${o.id}`);
        // Turning around once: up, and down again.
        check(
          `${o.id} can be used again`,
          new RegExp(`^E${open} the`).test(await prompt()) ||
            (await reach(`${open} ${o.id}`, names, new RegExp(`^E${open} the`), '', true)),
          await prompt(),
        );
        await press('KeyE');
        await wait(1600);
        check(`${o.id} goes back`, Math.abs((await low(o))[0] - was[0]) < 1e-4 && (await state(o.id))[1] === 0);
        await page.evaluate(id => {
          lab.world.openings.find(q => q.cfg.id === id).target = 1;
        }, o.id);
        await wait(1600);
      }
      const bright = await page.evaluate(([g, z]) => lab.world.cfg.covers[g]?.left?.[z]?.[1] ?? 0, [g, zone]); // the nook stays bright through its arch, skylight, and door
      check(
        `${g}: darker with every one`,
        seen.every(
          (v, i) =>
            !i ||
            v <
              seen[i - 1] *
                (bright > 0.9 ? 1 : all[i - 1].cover.kind === 'slide' && all[0].cover.clear < 0.01 ? 1.001 : 0.99),
        ),
        seen.map(v => v.toExponential(2)).join(' '),
      );
      console.log(`     ${g}: ${((seen.at(-1) / seen[0]) * 100).toFixed(1)}% of the light is left`);
      await shot(`room-${g}`);
      const doors = await page.evaluate(g => Object.keys(lab.world.cfg.covers[g]?.doors ?? {}), g);
      if (doors.length) {
        // blackout shades down, curtains open, door closed: what the eye sees is about as dark as at night
        const spot = await page.evaluate(() => lab.camera.position.toArray());
        const shown = () =>
          page.evaluate(
            ([z, p]) => lab.world.rooms.get(z).volume.level * lab.world.light.exposureAt(new lab.THREE.Vector3(...p)),
            [zone, spot],
          );
        const hang = (now, k) =>
          page.evaluate(
            ([g, doors, now, k]) => {
              for (const q of lab.world.openings)
                if (q.cfg.cover?.group === g && !q.cfg.cover.fixed) q.target = q.cfg.cover.kind === 'drop' ? 1 : 0;
                else if (doors.includes(q.cfg.door)) q.target = k;
              lab.world.day.setTime(now);
            },
            [g, doors, now, k],
          );
        const was = await page.evaluate(() => lab.world.day.time.to);
        await page.evaluate(g => {
          for (const q of lab.world.openings) if (q.cfg.cover?.group === g) q.target = 0;
        }, g);
        await wait(4000);
        const open = await shown();
        await hang(was, 0);
        await wait(2500);
        const dim = await shown();
        await hang('night', 0);
        await wait(6000);
        const night = await shown();
        check(
          `${g}: dark by day`,
          dim < open * 0.1,
          `${((dim / open) * 100).toFixed(1)}% of the open window, ${(dim / night).toFixed(2)} times the night`,
        );
        await hang(was, 1);
        await wait(6000);
      }
      await page.evaluate(g => {
        for (const q of lab.world.openings) if (q.cfg.cover?.group === g) q.target = 0;
      }, g);
      await wait(1700);
      const end = await light();
      check(`${g}: as bright as before`, Math.abs(end / seen[0] - 1) < 0.01, end / seen[0]);
    }
  }

  if (!only || only.split(',').includes('seats')) await tidy('seats');
  if (want('seats'))
    for (const s of some(
      cfg.seats.filter(here),
      s =>
        `${/sofa|settee|chaise|bench|bag|bed|mattress|stool|swing-\w+$|gaming|massage|chair/.exec(s.item)[0]} ${s.lying} ${!!s.slide}`,
    )) {
      // the walk of the blockout reaches all of them
      const seat = [
        s.eye[0] + (s.slide ?? 0) * s.way[0] * 0.5,
        s.eye[1] + (s.slide ?? 0) * s.way[1] * 0.5,
        s.eye[2] - (s.lying ? 0.35 : 0.75),
      ];
      const where = () =>
        page.evaluate(
          names => names.map(n => lab.world.objects.get(n).getWorldPosition(new lab.THREE.Vector3()).toArray()),
          s.parts,
        );
      const before = await where();
      const off = async () => {
        const now = await where();
        return Math.max(...now.map((p, i) => Math.hypot(...p.map((v, k) => v - before[i][k]))));
      };
      await page.evaluate(([a, z, b]) => stand(a[0], a[1], z, b), [s.stand, s.stand[2] ?? 0, seat]);
      await wait(200);
      let t = await prompt();
      if (!/Sit|Lie/.test(t)) {
        await go(s.parts);
        await wait(120);
        t = await prompt();
      }
      // Outdoors the ground is not level, so "approach" may find nothing. A person looks up and down until the seat answers.
      for (let k = 0; k < 24 && !/Sit|Lie/.test(t) && s.swing; k++) {
        if (!k) await page.evaluate(([a, z, b]) => stand(a[0], a[1], z, b), [s.stand, s.stand[2] ?? 0, seat]);
        await page.evaluate(k => {
          lab.player.pitch = -0.2 - k * 0.04;
        }, k);
        await wait(60);
        t = await prompt();
      }
      await press('KeyE');
      await wait(1300);
      const got = await page.evaluate(() => [
        lab.player.seated,
        lab.camera.position.x,
        -lab.camera.position.z,
        lab.camera.position.y,
      ]);
      const far = Math.min(
        ...cfg.seats
          .filter(q => q.item === s.item && (q === s || s.lying))
          .map(q => Math.hypot(got[1] - q.eye[0], got[2] - q.eye[1], got[3] - q.eye[2])),
      ); // on a bed, either side will do
      if (s.slide && got[0]) {
        const d = await off();
        check(`${s.item} slides out`, Math.abs(d - s.slide) < 0.02, d.toFixed(2));
      }
      check(
        `${s.lying ? 'lies' : 'sits'} on ${s.item}`,
        got[0] && far < (s.item.startsWith('swing-set/') ? 0.15 : s.item.startsWith('deck-') ? 0.2 : 0.08),
        `"${t}" ${far.toFixed(2)} m off`,
      );
      await shot(`seat-${s.item}-${cfg.seats.filter(q => q.item === s.item).indexOf(s) + 1}`);
      if (!got[0]) continue;
      // Only Q gets off a swing. In time, W and S make it go higher, and the seat stays right below whoever sits there.
      if (s.swing) {
        const ride = await page.evaluate(name => {
          const { world: w, player: p, THREE: T, controls } = lab;
          const swing = w.swings.all.find(q => q.name === name);
          const k = swing.seats.findIndex(q => q.seat === p.seatNow);
          const low = swing.glides ? swing.object.children[0] : swing.object;
          const at = new T.Vector3();
          const gap = () => {
            low.updateWorldMatrix(true, false);
            return lab.camera.position.clone().applyMatrix4(low.matrixWorld.clone().invert()).distanceTo(at);
          };
          low.updateWorldMatrix(true, false);
          at.copy(lab.camera.position).applyMatrix4(low.matrixWorld.clone().invert());
          let off = 0;
          for (let i = 0; i < 180; i++) {
            const go = swing.speed * swing.seats[k].way > 0 ? 'KeyW' : 'KeyS';
            controls.keys.clear();
            controls.keys.add(go);
            lab.step(0.1);
            off = Math.max(off, gap());
          }
          controls.keys.clear();
          return { high: (swing.high * 180) / Math.PI, off, seated: p.seated };
        }, s.swing);
        check(
          `${s.swing} swings higher and higher, with the visitor on it`,
          ride.seated && ride.high > (/glider/.test(s.swing) ? 12 : 30) && ride.off < 0.02,
          JSON.stringify(ride),
        );
        await shot(`swing-${s.swing}`);
      }
      const leave = s.swing ? 'KeyQ' : 'KeyW';
      await page.keyboard.down(leave);
      await wait(200);
      await page.keyboard.up(leave);
      await wait(1100);
      const up = await page.evaluate(() => [
        lab.player.seated,
        lab.player.feet.x,
        -lab.player.feet.z,
        lab.player.feet.y,
      ]);
      check(
        `stands up from ${s.item}`,
        !up[0] && cfg.seats.some(q => q.item === s.item && Math.hypot(up[1] - q.stand[0], up[2] - q.stand[1]) < 0.6),
        up.map(v => +(+v).toFixed(2)).join(' '),
      );
      // A chair goes back exactly to where it was, also when the visitor stays right beside it.
      if (s.slide) {
        await wait(1000);
        const d = await off();
        check(`${s.item} slides back in`, d < 0.001, `${d.toFixed(3)} m away from where it was`);
      }
    }

  const lit = () => page.evaluate(() => lab.world.day.lit);
  const off = () =>
    page.evaluate(() => {
      for (const l of Object.keys(lab.world.cfg.lamps)) lab.world.day.setLamp(l, false, true);
    });
  if (!only || only.split(',').includes('switches')) await tidy('switches');
  if (want('switches'))
    for (const w of cfg.switches) {
      if (room && !JSON.stringify(w).includes(room)) continue;
      for (const l of w.levers) {
        await off();
        const words = l.fan ? /ceiling fan/ : new RegExp(`Turn (on|off) the ${l.say}`);
        if (w.id === 'basement-switch') {
          await page.evaluate(() => {
            for (const o of lab.world.openings)
              if (o.cfg.id === 'under-stairs-door/basement door') {
                o.target = o.t = 1;
                o.place();
              }
            stand(0.8, 5.72, 0, [0.44, 5.265, 1.2]);
          });
          await wait(200);
          await page.evaluate(() => face([0.44, 5.265, 1.2]));
          await wait(200);
          check('basement switch at the top of the stairs', words.test(await prompt()), await prompt());
        } else if (
          !(await reach(
            `switch ${w.id ?? w.parts[0]}: ${l.fan ? 'fan' : l.say}`,
            [l.part ?? w.parts.find(p => !/(plate|rocker[-\d]*)$/.test(p)) ?? w.parts[0]],
            words,
          ))
        )
          continue;
        await press('KeyE');
        await wait(400);
        if (l.fan) {
          const s = await page.evaluate(f => lab.world.day.fans.get(f).on, l.fan);
          check(`fan of ${w.parts[0]} spins`, s);
          await press('KeyE');
          await wait(100);
          continue;
        }
        const on = await lit();
        check(
          `${w.parts[0]} lights ${l.lamps.join(', ')}`,
          l.lamps.length > 0 && l.lamps.every(n => on.includes(n)) && on.length === l.lamps.length,
          on.join(' '),
        );
        await press('KeyE');
        await wait(400);
        const rest = await lit();
        check(`${w.parts[0]} turns them off`, !rest.length, `${rest.join(' ')} still on, says "${await prompt()}"`);
      }
    }
  if (!only || only.split(',').includes('lamps')) await tidy('lamps');
  if (want('lamps')) {
    await off();
    for (const [n, l] of Object.entries(cfg.lamps)) {
      if (!l.touch?.length || l.tv || (room && l.room !== room) || /-fire(-pit)?$|^ext-garage-lantern$/.test(n))
        continue;
      if (await reach(`lamp ${n}`, l.touch, /Turn on the lamp/)) {
        await press('KeyE');
        await wait(300);
        check(`${n} lights up`, (await lit()).includes(n));
        await shot(`lamp-${n}`);
        await press('KeyE');
        await wait(300);
      }
    }
  }

  await tidy('');
  if (want('water'))
    for (const w of some(
      cfg.water.filter(
        w =>
          here(w) &&
          !cfg.water.some(q => q !== w && q.knob && q.levers.some(l => w.levers.some(k => k.object === l.object))),
      ),
      w => w.id.split('/')[1],
    )) {
      const on = () =>
        page.evaluate(id => {
          const t = lab.world.taps.find(t => t.cfg.id === id);
          return t.on || t.flushing;
        }, w.id);
      const names = w.kind === 'flush' ? w.levers.map(l => l.object) : w.valve?.length ? w.valve : w.parts;
      if (!(await reach(`water ${w.id}`, names, w.kind === 'flush' ? /^E?Flush/i : /Turn on/))) continue;
      await press('KeyE');
      await wait(900);
      check(`${w.id} runs`, await on());
      await shot(`water-${w.id}`);
      if (w.knob && (await reach(`${w.id}: the knob asks`, [w.knob.object], /Pull up for the shower/))) {
        // up: the shower runs and the tub does not. The handle ends both, and the knob drops
        const is = () =>
          page.evaluate(id => {
            const t = lab.world.taps.find(t => t.cfg.id === id);
            return [t.running, t.feeds.on, t.up].join();
          }, w.id);
        await press('KeyE');
        await wait(1200);
        check('the shower runs instead of the tub', (await is()) === 'false,true,true', await is());
        await shot('water-diverted');
        check('the knob can go down again', /Push down/.test(await prompt()), await prompt());
      }
      if (w.kind === 'flush') {
        await wait(9500);
        check(`${w.id} fills up again`, !(await on()));
      } else {
        await reach(`${w.id} can be turned off`, names, /Turn off|Stop/i);
        await press('KeyE');
        await wait(1500);
        check(
          `${w.id} stops`,
          !(await on()) &&
            (!w.knob ||
              (await page.evaluate(id => {
                const t = lab.world.taps.find(t => t.cfg.id === id);
                return !t.feeds.on && !t.up;
              }, w.id))),
        );
      }
    }

  // Soap on the hands, and then water: only both together wash.
  const soap = want('water') && cfg.soaps?.find(s => here(s) && s.pump && s.room === 'half-bath');
  if (soap && (await reach('soap can be taken', soap.parts, /Take some soap/))) {
    const tap = cfg.water.find(w => w.room === soap.room && w.kind === 'stream');
    const clean = () =>
      page.evaluate(() => {
        lab.needs.level.clean = 0.1;
      });
    await clean();
    await press('KeyE');
    await wait(1600);
    const wet = await page.evaluate(() => lab.needs.level.clean);
    await reach('soapy hands can be washed', tap.parts, /Wash your hands/);
    await press('KeyE');
    await wait(2600);
    await shot('washing-hands');
    await wait(3600);
    const now = await page.evaluate(
      id => [lab.needs.level.clean, lab.world.taps.find(t => t.cfg.id === id).on, lab.world.carry.busy],
      tap.id,
    );
    check(
      'washed with soap and water, and the faucet is off again',
      wet < 0.11 && now[0] > 0.3 && !now[1] && !now[2],
      `${wet} ${now}`,
    );
  }

  if (want('carry')) {
    const drinks = cfg.carry.filter(c => c.kind === 'drink' && here(c));
    if (drinks.length) {
      const box = drinks[0];
      await page.evaluate(() => {
        for (const o of lab.world.openings)
          if (/fridge/.test(o.cfg.id)) {
            o.target = o.t = 1;
            o.place();
          }
      });
      await wait(100);
      if (await reach('a can can be taken', box.parts, /Take the/)) {
        await press('KeyE');
        await wait(600);
        check('holds it', await page.evaluate(() => !!lab.world.carry.held));
        await shot('can-held');
        await page.evaluate(() => {
          lab.player.pitch = 0.2;
          lab.player.yaw += 2.2;
        });
        await wait(200);
        await press('KeyE');
        await wait(800);
        check('opens it', await page.evaluate(() => lab.world.carry.held.open === 1));
        await shot('can-open');
        await press('KeyE');
        await wait(950);
        await shot('can-sip');
        await wait(1200);
        for (let i = 0; i < 9; i++) {
          if (i === 8) check('nine sips are not all of it', !(await page.evaluate(() => lab.world.carry.empty)));
          await press('KeyE');
          await wait(2200);
        }
        check('empty after ten sips', await page.evaluate(() => lab.world.carry.empty));
        // The empty can is thrown for fun
        await page.evaluate(() => {
          lab.player.pitch = 0.1;
        });
        await wait(200);
        const t = await prompt();
        check('an empty can can be thrown', /Throw the empty can/.test(t), t);
        await press('KeyE');
        const way = [];
        for (let i = 0; i < 10; i++) {
          await wait(80);
          way.push(
            await page.evaluate(
              i =>
                lab.world.carry.things
                  .find(t => t.cfg.item === i)
                  .root.getWorldPosition(new lab.THREE.Vector3())
                  .toArray(),
              box.item,
            ),
          );
          if (i === 2) await shot('can-flies');
        }
        check(
          'it flies',
          Math.hypot(way[9][0] - way[0][0], way[9][2] - way[0][2]) > 0.3,
          JSON.stringify([way[0], way[9]]),
        );
        await wait(6000);
        const lies = await page.evaluate(i => {
          const { world: w, THREE } = lab;
          const t = w.carry.things.find(t => t.cfg.item === i);
          const p = new THREE.Vector3(0, t.foot.high / 2, 0).applyMatrix4(t.root.matrixWorld);
          w.picker.skip.add(t.root);
          const under = w.picker.aim(new THREE.Ray(p.clone(), new THREE.Vector3(0, -1, 0)), 0.2);
          w.picker.skip.delete(t.root);
          return {
            flying: w.carry.flying,
            state: t.state,
            high: under && under.distance - t.foot.wide / 2,
            at: p.toArray(),
            up: new THREE.Vector3(0, 1, 0).transformDirection(t.root.matrixWorld).y,
          };
        }, box.item);
        check(
          'it comes to rest on its side',
          !lies.flying && lies.state === 1 && Math.abs(lies.high ?? 1) < 0.004 && Math.abs(lies.up) < 0.01,
          JSON.stringify(lies),
        );
        await page.evaluate(p => {
          lab.player.pitch = Math.atan2(
            p[1] - lab.camera.position.y,
            Math.hypot(p[0] - lab.camera.position.x, p[2] - lab.camera.position.z),
          );
          lab.player.yaw = Math.atan2(lab.camera.position.x - p[0], lab.camera.position.z - p[2]);
        }, lies.at);
        await wait(200);
        await shot('can-lies');
      }
    }
    for (const c of some(
      cfg.carry.filter(c => c.kind === 'remote' && here(c)),
      () => 1,
    ))
      if (await reach(`${c.item} can be used or taken`, c.parts, /Take the/)) {
        await press('KeyF');
        await wait(500);
        check(`holds ${c.item}`, await page.evaluate(i => lab.world.carry.held?.cfg.item === i, c.item));
        await shot(`held-${c.item}`);
        await press('KeyQ');
        await wait(400);
      }
  }
  // A small thing of the house comes out of its room, lies on the floor elsewhere, and is a part of its room again after a reset
  if (want('carry') && !room) {
    const id = 'piano-frog-green';
    const r = await page.evaluate(id => {
      const { world: w, player, THREE } = lab;
      const q = w.cfg.small.find(s => s.item === id);
      const at = V2(q.at);
      const looks = () =>
        [...Array(81).keys()].some(k => {
          const s = w.picker.aim(
            new THREE.Ray(
              at.clone().add(new THREE.Vector3(((k % 9) - 4) * 0.02, 0.2, (Math.floor(k / 9) - 4) * 0.02)),
              new THREE.Vector3(0, -1, 0),
            ),
            0.3,
          );
          return !!s && w.small.item(s.object, s.vertex) === id;
        });
      const was = looks();
      const t = w.small.cut(id);
      w.carry.take(t);
      lab.step(0.6);
      const gone = !looks();
      player.place(V2([-2.6, 9.3, 0.812 + 1.65]), V2([-3.6, 8.9, 0.812]));
      lab.step(0.3);
      return { was, gone };
      function V2(p) {
        return new THREE.Vector3(p[0], p[2] + (p === q.at ? q.height / 2 : 0), -p[1]);
      }
    }, id);
    const hint = await prompt();
    await press('KeyQ');
    await wait(300);
    const s = await page.evaluate(id => {
      const { world: w } = lab;
      const t = w.carry.things.find(t => t.cfg.item === id);
      const low = t.put && t.put[2] + t.foot.low - 0.812;
      w.home.reset();
      lab.step(2.2);
      return { low, joined: !w.small.cuts.size && !w.carry.things.includes(t) };
    }, id);
    check(
      'a small thing can be taken, laid on the floor, and goes home',
      r.was && r.gone && /Put it down here/.test(hint) && Math.abs(s.low ?? 9) < 0.02 && s.joined,
      JSON.stringify([r, hint, s]),
    );
  }
  // The massage chair shakes the view hard, and not at all for visitors who asked for less motion
  if (want('seats') && (!room || room === 'living'))
    for (const calm of [false, true]) {
      const far = await page.evaluate(calm => {
        const { player, world, camera, THREE } = lab;
        const s = world.cfg.seats.find(s => /^massage-chair/.test(s.item));
        const T = p => new THREE.Vector3(p[0], p[2], -p[1]);
        const was = player.calm;
        player.calm = calm;
        world.sit({
          id: 'test',
          eye: T(s.eye),
          way: T([...s.way, 0]),
          stand: T(s.stand),
          lying: s.lying,
          kneads: true,
        });
        lab.step(4);
        const at = [];
        const turn = [];
        for (let i = 0; i < 240; i++) {
          lab.step(1 / 60);
          at.push(camera.position.clone());
          turn.push(camera.quaternion.clone());
        }
        const most = Math.max(...at.map(p => p.distanceTo(at[0])));
        const angle = Math.max(...turn.map(q => q.angleTo(turn[0])));
        player.leave();
        lab.step(1.5);
        player.calm = was;
        return [most * 1000, angle * 57.3];
      }, calm);
      check(
        `the massage chair ${calm ? 'keeps still with reduced motion' : 'shakes the view hard'}`,
        calm ? far[0] < 0.01 && far[1] < 0.01 : far[0] > 4 && far[0] < 20 && far[1] > 0.3 && far[1] < 2,
        `${far[0].toFixed(1)} mm, ${far[1].toFixed(2)} degrees`,
      );
    }
  // Every flat top in the house takes the remote and a can, and what lies there is drawn. The tops are found by looking down at the furniture of every room.
  if (want('putdown')) {
    const tops = await page.evaluate(room => {
      const { world: w, THREE } = lab;
      const out = [];
      const moves = new Set(w.picker.groups.flatMap(g => g.moving.map(m => m.mesh)));
      const ray = new THREE.Ray();
      const at = new THREE.Vector3();
      const layout = Object.entries(w.cfg.zones).filter(([n, z]) => z.floors && !z.closet && (!room || n === room));
      for (const [n, z] of layout)
        for (const f of z.floors) {
          const xs = f.plan.map(p => p[0]);
          const ys = f.plan.map(p => p[1]);
          const got = [];
          for (let x = Math.min(...xs) + 0.1; x < Math.max(...xs); x += 0.1)
            for (let y = Math.min(...ys) + 0.1; y < Math.max(...ys); y += 0.1) {
              const top = (a, b) => {
                ray.origin.set(x + a, f.low + 1.5, -(y + b));
                ray.direction.set(0, -1, 0);
                const s = w.picker.aim(ray, 1.4);
                return s &&
                  w.plan.roomAt(at.set(x, f.low + 1.5, -y))?.name === n &&
                  s.point.y - f.low > 0.35 &&
                  s.point.y - f.low < 1.25 &&
                  s.object.userData.role !== 'glass' &&
                  !moves.has(s.object)
                  ? s
                  : null;
              };
              const c = top(0, 0);
              if (!c || !w.putting.bears(c.object, c.point)) continue;
              // Large enough for the thing and its surroundings, and really flat
              if (
                ![
                  [0.09, 0],
                  [-0.09, 0],
                  [0, 0.12],
                  [0, -0.12],
                  [0.08, 0.1],
                  [-0.08, -0.1],
                  [0.08, -0.1],
                  [-0.08, 0.1],
                ].every(([a, b]) => {
                  const s = top(a, b);
                  return s && Math.abs(s.point.y - c.point.y) < 0.004;
                })
              )
                continue;
              const v = [
                x,
                y,
                c.point.y,
                f.low,
                n,
                c.object.userData.item ?? c.object.material.userData?.id ?? c.object.material.name,
              ];
              if (!got.some(q => Math.hypot(q[0] - x, q[1] - y) < 0.55 && Math.abs(q[2] - v[2]) < 0.05)) {
                got.push(v);
                out.push(v);
              }
            }
        }
      return out;
    }, room);
    let tried = 0;
    let done = 0;
    const missed = [];
    for (const [i, [x, y, z, low, zone, name]] of some(tops, t => t[4]).entries()) {
      const spot = await page.evaluate(
        ([x, y, z, low, kind]) => {
          // stands somewhere in reach and looks at it
          const { world: w, player, THREE, camera } = lab;
          const goal = new THREE.Vector3(x, z, -y);
          if (w.carry.held) w.carry.put(null);
          const t = w.carry.things.find(t => t.cfg.kind === kind);
          for (const r of [0.6, 0.8, 1, 0.45, 1.2, 1.4])
            for (let k = 0; k < 16; k++) {
              const a = (k * Math.PI) / 8;
              const p = new THREE.Vector3(x + Math.sin(a) * r, low, -(y + Math.cos(a) * r));
              const h = player.room(p);
              if (h === null || Math.abs(h - low) > 0.05) continue;
              player.place(p.setY(h + 1.65), goal);
              for (let i = 0; i < 4; i++) player.update(1 / 60);
              const way = goal.clone().sub(camera.position);
              const far = way.length();
              if (far > 1.9) continue;
              const s = w.picker.aim(new THREE.Ray(camera.position.clone(), way.normalize()), 2);
              if (!s || s.distance < far - 0.03) continue;
              player.place(camera.position.clone(), goal);
              w.carry.take(t);
              return true;
            }
          return false;
        },
        [x, y, z, low, i % 2 ? 'drink' : 'remote'],
      );
      if (!spot) continue;
      tried++;
      await wait(400);
      const t = await prompt();
      await press('KeyQ');
      await wait(150);
      const r = await page.evaluate(
        async ([x, y, z, i]) => {
          await new Promise(r => requestAnimationFrame(r)); // the house is drawn only once per frame, however often it is asked for
          const { world: w, camera: c, THREE } = lab;
          const t = w.carry.things.find(t => t.cfg.kind === (i % 2 ? 'drink' : 'remote'));
          const p = t.root.getWorldPosition(new THREE.Vector3());
          const room = w.plan.roomAt(p)?.name;
          const seen = new Set();
          const plain = w.view.plain;
          w.view.plain = (o, s, cam, ...r) => {
            if (cam === c) seen.add(o);
            return plain(o, s, cam, ...r);
          };
          lab.draw();
          w.view.plain = plain;
          return {
            held: !!w.carry.held,
            off: Math.hypot(p.x - x, p.z + y),
            high: p.y + t.foot.low - z,
            drawn: t.meshes.filter(m => seen.has(m)).length / t.meshes.length,
            room,
            all: seen.size,
            eye: c.position.toArray().map(v => +v.toFixed(2)),
            from: w.plan.zoneAt(c.position),
            spots: t.meshes.map(m => [
              m.name,
              m.visible,
              m.layers.mask,
              m.userData.spot?.zones.join(),
              m.material.visible,
            ]),
          };
        },
        [x, y, z, i],
      );
      const ok =
        /Q *Put it (down here|back)/.test(t) && !r.held && r.off < 0.3 && Math.abs(r.high) < 0.03 && r.drawn > 0.5;
      if (ok) done++;
      else missed.push(`${zone} ${name} ${x.toFixed(2)} ${y.toFixed(2)} ${z.toFixed(2)}: "${t}" ${JSON.stringify(r)}`);
      if (dir && i % 5 === 0) await shot(`putdown-${zone}-${i}`);
    }
    check(
      `things can be put down on ${tried} flat spots (${tops.length} found)`,
      done > 0 && missed.length === 0,
      `\n     ${missed.join('\n     ')}`,
    );
    await page.evaluate(() => {
      if (lab.world.carry.held) lab.world.carry.put(null);
    });
    // It lands exactly where the outline was, keeps its room, and can be taken again
    if (!room || room === 'hall') {
      const b = cfg.seats.find(s => s.item === 'foyer-bench');
      const T = await page.evaluate(b => {
        const { world: w } = lab;
        const t = w.carry.things.find(t => t.cfg.item === 'tv-remote-living');
        stand(b.stand[0], b.stand[1], 0, [b.eye[0], b.eye[1], 0.5]);
        w.carry.take(t);
        return true;
      }, b);
      await wait(500);
      await press('KeyQ');
      await wait(300);
      const t = await prompt();
      check('away from its TV a remote is taken with E', T && /^ETake the/.test(t), t);
      await shot('putdown-bench');
      await press('KeyE');
      await wait(400);
      check(
        'and it is in the hand again',
        await page.evaluate(() => lab.world.carry.held?.cfg.item === 'tv-remote-living'),
      );
      await page.evaluate(() => {
        lab.player.pitch = 0.6;
      });
      await wait(300);
      const u = await prompt();
      check('away from a table it goes on the floor', /Put it down here/.test(u), u);
      await wait(9000);
      check('and the hint stays', /Put it down here/.test(await prompt()));
      await press('KeyQ');
      await wait(200);
      check(
        'a reset brings it back to its place',
        await page.evaluate(() => {
          lab.world.home.last = -Infinity;
          lab.world.home.reset();
          const t = lab.world.carry.things.find(t => t.cfg.item === 'tv-remote-living');
          return t.root.position.distanceTo(t.home.at) < 1e-6 && t.root.parent === t.home.parent;
        }),
      );
    }
  }
  if (want('tv'))
    for (const t of cfg.tvs.filter(here))
      if (t.remote?.length && (await reach(`remote of ${t.lamp}`, t.remote, /Turn on the TV/))) {
        await press('KeyE');
        await wait(1200);
        check(`${t.lamp} is on`, await page.evaluate(n => lab.world.day.lamps.get(n).on, t.lamp));
        await press('KeyE');
        await wait(300);
      }

  // Showers a visitor walks into: a closed door stops, an open one lets in and out again, and it can be closed from the inside.
  if (want('shower'))
    for (const o of cfg.opens.filter(q => here(q) && /shower-door/.test(q.id))) {
      const place = await page.evaluate(
        ([id, name]) => {
          const q = lab.world.openings.find(q => q.cfg.id === id);
          const b = new lab.THREE.Box3();
          const p = q.cfg.parts[0];
          const leaf = () => b.setFromObject(lab.world.objects.get(p.object));
          q.target = q.t = 1;
          q.place();
          leaf();
          const open = [b.min.x, b.max.x];
          q.target = q.t = 0;
          q.place();
          leaf();
          const x = (Math.max(b.min.x, open[1]) + b.max.x) / 2;
          const y = -(b.min.z + b.max.z) / 2;
          const floor = Math.min(...lab.world.cfg.zones[name].floors.map(f => f.low));
          return { x, y, floor };
        },
        [o.id, o.room],
      );
      const { x, y, floor } = place;
      const at = () =>
        page.evaluate(() => [lab.player.feet.x, -lab.player.feet.z, lab.player.feet.y, lab.camera.position.y]);
      const walk = async ms => {
        await page.keyboard.down('KeyW');
        await wait(ms);
        await page.keyboard.up('KeyW');
        await wait(200);
        return at();
      };
      const turn = to => page.evaluate(p => face(p), to);
      await page.evaluate(([x, y, z]) => stand(x, y - 0.9, z, [x, y + 0.5, z + 1.3]), [x, y, floor]);
      let p = await walk(1200);
      check(`closed ${o.id} stops a visitor`, p[1] < y, p.map(v => v.toFixed(2)).join(' '));
      await page.evaluate(([x, y, z]) => stand(x, y - 0.6, z, [x, y, z + 1.3]), [x, y, floor]);
      await wait(100);
      check('shower door asks', /Open the shower door/.test(await prompt()), await prompt());
      await press('KeyE');
      await wait(1500);
      await turn([x, y + 1, floor + 1.65]);
      p = await walk(1200);
      check('walks into the shower', p[1] > y + 0.2 && p[2] < floor + 0.2, p.map(v => v.toFixed(2)).join(' '));
      await shot('shower-inside');
      await turn([x - 0.8, y, floor + 1.2]);
      await wait(100);
      check('shower door can be closed from inside', /Close the shower door/.test(await prompt()), await prompt());
      await shot('shower-out');
      await press('KeyE');
      await wait(1500);
      await turn([x, y - 1, floor + 1.65]);
      p = await walk(900);
      check('closed again, it keeps a visitor in', p[1] > y, p.map(v => v.toFixed(2)).join(' '));
      await turn([x, y, floor + 1.2]);
      await wait(100);
      await press('KeyE');
      await wait(1500);
      await turn([x, y - 1, floor + 1.65]);
      p = await walk(1200);
      check('walks out of the shower', p[1] < y - 0.2, p.map(v => v.toFixed(2)).join(' '));
    }

  // The tub is too high to step into, but a visitor who jumps gets in, and out again.
  if (want('shower') && (!room || room === 'hall-bath')) {
    const hop = async (from, to) => {
      if (from) await page.evaluate(a => stand(...a), from);
      await page.evaluate(p => face(p), to);
      await wait(100);
      await page.keyboard.down('KeyW');
      await page.keyboard.press('Space');
      await wait(900);
      await page.keyboard.up('KeyW');
      await wait(300);
      return page.evaluate(() => [lab.player.feet.x, -lab.player.feet.z, lab.player.feet.y]);
    };
    let p = await hop([3.95, 5.3, 2.639, [5, 5.3, 4]], [5.4, 5.3, 4.1]);
    check('a jump gets into the tub', p[0] > 4.5 && p[2] < 2.639 + 0.3, p.map(v => v.toFixed(2)).join(' '));
    p = await hop(null, [3, 5.3, 4.1]);
    check('and out again', p[0] < 4.3 && p[2] < 2.7, p.map(v => v.toFixed(2)).join(' '));
  }

  // The ladder: off its hooks, against every eave, up, along the edges of the roof, and down again. Then what happens to whoever walks off somewhere else.
  if (want('ladder') && !room) {
    const L = (f, a) => page.evaluate(f, a);
    const mode = () => L(() => lab.world.ladder.mode);
    const feet = () => L(() => [lab.player.feet.x, -lab.player.feet.z, lab.player.feet.y]);
    const say = p => p.map(v => v.toFixed(2)).join(' ');
    const up = () => L(() => lab.world.ladder.aloft(lab.player.feet));
    const climb = async key => {
      await page.keyboard.down(key);
      for (let k = 0; k < 80 && (await L(() => lab.world.ladder.climbing)); k++) await wait(100);
      await page.keyboard.up(key);
      await wait(400);
    };
    const eaves = await L(() => lab.world.ladder.cfg.eaves);
    await L(() => {
      for (const o of lab.world.openings) if (/shed/.test(o.cfg.id)) o.target = 1;
      stand(-11.5, 15, -0.13, [-11.5, 16.5, 0.5]);
    });
    await wait(1500);
    check('the ladder can be taken off its hooks', /Take the ladder/.test(await prompt()), await prompt());
    await press('KeyE');
    await wait(900);
    check(
      'it is carried, and can go back',
      (await L(() => lab.world.ladder.mine)) && /Hang the ladder back up.*Lay it down/.test(await prompt()),
      await prompt(),
    );
    await shot('ladder-shed');
    await press('KeyE');
    await wait(900);
    check('it hangs on its hooks again', (await mode()) === 0);
    await press('KeyE');
    await wait(700);
    let p = await L(() => {
      face([-9.5, 13.7, 1]);
      return 0;
    });
    await page.keyboard.down('KeyW');
    await wait(1900);
    await page.keyboard.up('KeyW');
    p = await feet();
    check('it fits through the shed doors', p[0] > -8.5 && (await L(() => lab.world.ladder.mine)), say(p));
    await shot('ladder-carried');
    await press('KeyQ');
    await wait(900);
    check('Q lays it on the ground', (await mode()) === 3, String(await L(() => lab.world.ladder.value)));
    await shot('ladder-lies');
    await L(() => {
      const l = lab.world.ladder;
      const v = l.root.localToWorld(new lab.THREE.Vector3(0, 1.35, 0));
      stand(v.x + 0.9, -v.z - 0.9, l.ground(v.x + 0.9, v.z + 0.9, 1.5), [v.x, -v.z, v.y]);
    });
    await wait(200);
    check('it can be picked up', /Pick up the ladder/.test(await prompt()), await prompt());
    await press('KeyE');
    await wait(700);
    await L(() => stand(-3.72, -1.2, -0.25, [-3.72, 0, 1.4]));
    await wait(300);
    check('it is laid down when a visitor jumps to another place', !(await L(() => lab.world.ladder.mine)));
    const hold = () =>
      L(() => {
        const l = lab.world.ladder;
        l.player = lab.player;
        l.last.copy(lab.player.feet);
        l.grab(lab.player);
      });
    await L(() => {
      lab.world.setDoor(true, /^front-door/);
      stand(-0.45, -1.6, -0.2, [-0.45, 3, 1.4]);
    });
    await wait(1200);
    await hold();
    await page.keyboard.down('KeyW');
    await wait(1300);
    await page.keyboard.up('KeyW');
    await wait(300);
    check(
      'it stays outside',
      !(await L(() => lab.world.ladder.mine)) && (await mode()) === 3,
      `${await mode()} ${say(await feet())}`,
    );
    for (const e of some(eaves, e => /porch/.test(e.id))) {
      const got = await L(id => {
        const l = lab.world.ladder;
        const e = l.cfg.eaves.find(q => q.id === id);
        const len = Math.hypot(e.to[0] - e.from[0], e.to[1] - e.from[1]);
        const w = [0, 1].map(k => (e.to[k] - e.from[k]) / len);
        l.player = lab.player;
        l.mine = false;
        l.go([0], true);
        let best = null;
        for (let t = 0.2; t < len; t += 0.3)
          for (const far of [1.4, 2, 2.6]) {
            const [x, y] = [0, 1].map(k => e.from[k] + w[k] * t + e.out[k] * far);
            const z = l.ground(x, -y, 1.6);
            if (z === null || lab.player.room(new lab.THREE.Vector3(x, z, -y)) === null) continue;
            lab.player.place(
              new lab.THREE.Vector3(x, z + 1.65, -y),
              new lab.THREE.Vector3(x - e.out[0], z + 1.65, e.out[1] - y),
            );
            if (l.seek(lab.player) && (!best || Math.abs(t - len / 2) < Math.abs(best.t - len / 2)))
              best = { t, x, y, z };
          }
        return best;
      }, e.id);
      if (/porch/.test(e.id)) {
        check(`${e.id}: the evergreens leave no room for a ladder`, !got);
        continue;
      }
      if (!got) {
        check(`${e.id}: the ladder fits somewhere`, false);
        continue;
      }
      await L(([b, out]) => stand(b.x, b.y, b.z, [b.x - out[0], b.y - out[1], b.z + 1.7]), [got, e.out]);
      await hold();
      await wait(700);
      check(
        `${e.id}: an outline shows where it can lean`,
        /Lean the ladder here/.test(await prompt()) && (await L(() => lab.world.ladder.ghost.visible)),
        await prompt(),
      );
      await press('KeyE');
      await wait(900);
      await shot(`ladder-${e.id}`);
      await L(() => {
        const l = lab.world.ladder;
        const a = l.way(lab.player)?.low;
        if (a) stand(a.x, -a.z, a.y, [l.value[1], -l.value[3], a.y + 1.4]);
      });
      await wait(200);
      check(`${e.id}: asks to climb`, /Climb up.*Take the ladder/.test(await prompt()), await prompt());
      await press('KeyE');
      await wait(1100);
      await climb('KeyW');
      check(`${e.id}: climbs onto the roof`, await up(), say(await feet()));
      await shot(`ladder-${e.id}-up`);
      await L(() => {
        const v = lab.world.ladder.value;
        lab.player.yaw = v[4] + Math.PI;
        lab.player.pitch = -0.3;
      });
      await wait(200);
      check(`${e.id}: asks to climb down`, /Climb down/.test(await prompt()), await prompt());
      await press('KeyE');
      await wait(1100);
      await climb('KeyS');
      p = await feet();
      check(`${e.id}: is down again`, !(await up()) && p[2] < 0.3, say(p));
    }
    // Everywhere on the roofs, eight ways from every spot, half of them jumping. Nobody may end inside a wall, outside the yard, or stuck.
    const walks = await L(
      gap => {
        const { world: w, player: p, THREE } = lab;
        const l = w.ladder;
        const dt = 1 / 40;
        const V = (x, y, z) => new THREE.Vector3(x, z, -y);
        const bad = [];
        const reached = new Set();
        const edge = w.cfg.stops.edge;
        let n = 0;
        let starts = 0;
        l.hear([0], 0, true);
        w.setDoor(false, /^(shed|front)-door/);
        const inside = (x, y) => {
          let c = false;
          for (let i = 0, j = edge.length - 1; i < edge.length; j = i++)
            if (
              edge[i][1] > y !== edge[j][1] > y &&
              x < ((edge[j][0] - edge[i][0]) * (y - edge[i][1])) / (edge[j][1] - edge[i][1]) + edge[i][0]
            )
              c = !c;
          return c;
        };
        const step = () => {
          p.update(dt);
          l.update(dt, p);
        };
        const run = (yaw, time, hop) => {
          p.yaw = yaw;
          p.move.set(0, 1);
          for (let t = 0; t < time; t += dt) {
            if (hop) p.jump();
            step();
          }
          p.move.set(0, 0);
        };
        for (const r of l.cfg.roofs)
          for (let x = r.plan[0] + 0.3; x < r.plan[2] - 0.1; x += gap)
            for (let y = r.plan[1] + 0.3; y < r.plan[3] - 0.1; y += gap) {
              const at = p.room(V(x, y, r.at[2] + r.fall[0] * (x - r.at[0]) + r.fall[1] * (y - r.at[1])));
              if (at === null) continue;
              starts++;
              for (let k = 0; k < 8; k++) {
                p.place(V(x, y, at + 1.65), V(x, y + 1, at + 1.65));
                run((k * Math.PI) / 4 + 0.1, 2.6, k % 2 === starts % 2);
                for (let i = 0; i < 60; i++) step();
                for (let i = 0; i < 100 && l.busyHere; i++) step();
                n++;
                const f = p.feet.clone();
                const zone = w.plan.zoneAt(new THREE.Vector3(f.x, f.y + 1, f.z));
                const name = `${r.id} ${x.toFixed(1)} ${y.toFixed(1)} way ${k} to ${[f.x, -f.z, f.y].map(v => v.toFixed(2))}`;
                if (l.aloft(f)) reached.add(l.slant(f.x, -f.z).r.id);
                if (zone) bad.push(`${name}, in ${zone}`);
                if (!inside(f.x, -f.z)) bad.push(`${name}, outside`);
                let far = 0;
                for (let j = 0; j < 8 && far < 0.4; j++) {
                  p.arrive(f.toArray(), 0, 0);
                  run((j * Math.PI) / 4, 0.7, false);
                  far = Math.max(far, Math.hypot(p.feet.x - f.x, p.feet.z - f.z));
                }
                if (far < 0.4) bad.push(`${name}, stuck`);
              }
            }
        return { n, bad, reached: [...reached] };
      },
      every ? 1.3 : 3,
    );
    check(
      `nobody gets lost on the roofs (${walks.n} walks)`,
      walks.n > (every ? 700 : 100) && !walks.bad.length,
      walks.bad.slice(0, 8).join('; '),
    );
    // The ladder is gone: there is still a way down, at every low eave.
    for (const [id, x, y, to] of [
      ['garage-front', -7, 0, -2],
      ['living', -3.5, 11.4, 14],
      ['back', 1.6, 10.5, 13],
    ]) {
      await L(
        ([x, y, to]) => {
          const l = lab.world.ladder;
          l.hear([0], 0, true);
          stand(x, y, l.ground(x, -y, 6), [x, to, 0]);
        },
        [x, y, to],
      );
      await wait(400);
      check(
        `${id}: a way down without a ladder`,
        /The ladder is gone\. Climb down here/.test(await prompt()),
        await prompt(),
      );
      await press('KeyE');
      await wait(2200);
      p = await feet();
      check(`${id}: is down`, p[2] < 0.3 && !(await L(() => lab.player.seated)), say(p));
    }
    await L(() => lab.world.ladder.hear([0], 0, true));
  }

  // The basement: its door starts closed, and a visitor walks down the stairs and up again without bumping into anything.
  if (want('basement') && (!room || room === 'basement')) {
    const at = () => page.evaluate(() => [lab.player.feet.x, -lab.player.feet.z, lab.player.feet.y]);
    const turn = to => page.evaluate(p => face(p), to);
    const say = p => p.map(v => v.toFixed(2)).join(' ');
    const walk = async (ms, to) => {
      await turn(to);
      await page.keyboard.down('KeyW');
      await wait(ms);
      await page.keyboard.up('KeyW');
      await wait(200);
      return at();
    };
    await page.evaluate(() => {
      stand(1.9, 5.7, 0, [0.76, 5.7, 1.2]);
    });
    await wait(200);
    let p = await walk(1200, [-1, 5.7, 1.65]);
    check('the closed basement door stops a visitor', p[0] > 0.8 && p[2] > -0.05, say(p));
    await page.evaluate(() => stand(1.75, 5.45, 0, [0.76, 5.66, 1.0]));
    await wait(200);
    check('basement door asks', /Open the basement door/.test(await prompt()), await prompt());
    await press('KeyE');
    await wait(1500);
    await shot('basement-door');
    p = await walk(2600, [-3, 5.72, 0]);
    check('walks down the basement stairs', p[0] < -0.9 && p[2] < -1.6, say(p));
    await shot('basement-foot');
    p = await walk(1500, [-1.4, 9, -0.1]);
    check('walks into the basement', p[1] > 7 && p[2] < -1.6, say(p));
    await shot('basement-room');
    await page.evaluate(() => stand(-1.35, 5.75, -1.692, [1, 5.72, 0.5]));
    await wait(200);
    p = await walk(2600, [3, 5.72, 1.5]);
    check('walks up again', p[0] > 0.9 && p[2] > -0.05, say(p));
  }

  if (!only || only.split(',').includes('bed')) await tidy('bed');
  if (want('bed'))
    for (const b of cfg.beds.filter(here)) {
      if (!(await reach(`remote of ${b.item}`, b.remote, /Raise the bed/))) continue;
      await press('KeyE');
      await wait(9500);
      check('the bed is up', await page.evaluate(() => lab.world.beds[0].bed.t === 1));
      const s = cfg.seats.find(s => s.parts.some(n => b.parts.includes(n)));
      await page.evaluate(
        ([a, b, z]) => stand(a[0], a[1], z, b),
        [s.stand, [s.eye[0], s.eye[1], s.eye[2] - 0.35], s.stand[2] ?? 0],
      );
      await wait(200);
      await shot('bed-up');
      await press('KeyE');
      await wait(1300);
      const e = await page.evaluate(() => [lab.player.seated, lab.camera.position.y]);
      check('someone who lies in it is raised too', e[0] && e[1] > s.eye[2] + 0.1, e.join(' '));
      await shot('bed-lying');
      await page.evaluate(() => {
        lab.player.pitch = -0.7;
      });
      await wait(300);
      check('can be lowered from the bed', /Lower the bed/.test(await prompt()), await prompt());
      await press('KeyE');
      await wait(9500);
      await shot('bed-flat');
      await page.keyboard.down('KeyW');
      await wait(200);
      await page.keyboard.up('KeyW');
      await wait(1100);
    }

  await tidy('');
  // Glasses, a bowl of cereal, and the dishwasher, from the cupboards and back again. It asks the house what E would do, so nothing has to be aimed at.
  if (want('breakfast')) {
    for (const [what, ok, more] of await page.evaluate(async () => {
      const { world: w, THREE } = lab;
      const toThree = ([x, y, z]) => new THREE.Vector3(x, z, -y);
      const { carry } = w;
      const out = [];
      const say = (what, ok, more = '') => out.push([what, !!ok, `${more}`]);
      const thing = id => carry.things.find(t => t.cfg.item === id);
      const door = id => w.openings.find(o => o.cfg.id === id);
      const at = t => t.root.localToWorld(new THREE.Vector3(0, t.foot.low + t.foot.high / 2, 0));
      const offer = (t, p) => w.usable(t ? t.root : null, p ?? at(t));
      const told = q => q?.label() ?? '';
      const idle = () => {
        lab.step(0.4);
        for (let i = 0; i < 20 && carry.busy; i++) lab.step(0.3);
        lab.step(0.5);
      };
      const doing = (what, words, q) => {
        const l = told(q);
        say(what, words.test(l), l);
        if (words.test(l)) {
          q.use();
          idle();
        }
      };
      const look = (x, y, to) => stand(x, y, 0, to);
      const glasses = door('kitchen-uppers-back/glass cupboard');
      const plates = door('kitchen-uppers-back/plate cupboard');
      const machine = w.openings.find(o => o.cfg.id.startsWith('kitchen-dishwasher/'));
      const swing = (o, k) => {
        o.target = k;
        lab.step(1.4);
      };
      const glass = thing('cupboard-glass-1');
      const tap = w.taps.find(t => t.cfg.room === 'kitchen' && t.cfg.kind === 'stream');
      const sink = toThree([tap.cfg.at[0], tap.cfg.at[1] - 0.1, tap.cfg.at[2] - 0.3]);
      const table = (x, y) => {
        const point = toThree([x, y, 0.914]);
        return { point, yaw: 0, parent: w.chunks.get('kitchen')?.group ?? glass.home.parent };
      };
      look(3.7, 5.1, [3.7, 6, 1]);
      lab.step(0.5);
      say('nothing shows behind a closed cupboard', !glass.root.visible);
      swing(glasses, 1);
      say('the glasses show once it is open', glass.root.visible);
      carry.take(glass);
      lab.step(0.5);
      doing('a clean glass can be filled with water', /^Fill the glass/, offer(null, sink));
      say('there is water in it', glass.state === 11 && !tap.on, glass.state);
      for (let i = 0; i < 5; i++) {
        carry.action?.use();
        lab.step(2.2);
      }
      say('five sips empty it', glass.state === 7 && !carry.action, `${glass.state} ${carry.empty}`);
      doing('then it is rinsed', /^Rinse the glass/, offer(null, sink));
      swing(machine, 1);
      doing(
        'and put into the machine',
        /into the dishwasher/,
        offer(null, machine.middle ?? toThree([2.9, 5.35, 0.62])),
      );
      say('it stands in the rack', glass.root.userData.stowed && glass.state === 2, glass.state);
      swing(machine, 0);
      lab.step(63);
      say('the machine washes it', glass.state === 4, glass.state);
      swing(machine, 1);
      look(2.9, 4.8, [2.9, 5.5, 0.6]);
      doing('clean dishes are put away', /^Put the clean dishes away/, offer(null, toThree([2.9, 5.35, 0.62])));
      lab.step(0.2);
      say(
        'the glass is back in the cupboard',
        glass.root.position.distanceTo(glass.home.at) < 1e-6 && glass.root.position.y > 1.3,
        glass.root.position.toArray(),
      );
      swing(machine, 0);
      look(3.9, 5.1, [4.2, 6, 1.3]);
      swing(plates, 1);
      const top = thing('cupboard-bowl-3');
      doing('the bowl on top is taken first', /^Take the bowl/, offer(thing('cupboard-bowl-1')));
      say('it is the one on top', carry.held === top, carry.held?.cfg.item);
      carry.put(table(3.1, 5.75));
      lab.step(0.2);
      const milk = thing('fridge-milk');
      const box = thing('cereal-loops');
      look(3.2, 5.0, [3.1, 5.75, 0.95]);
      carry.take(milk);
      lab.step(0.5);
      say('the cereal goes in first', /cereal goes in first/.test(told(offer(top))), told(offer(top)));
      carry.take(box);
      lab.step(0.5);
      doing('cereal is poured', /^Pour Golden Loops/, offer(top));
      carry.take(milk);
      lab.step(0.5);
      doing('milk is poured', /^Pour milk/, offer(top));
      carry.take(top);
      lab.step(0.5);
      say('it cannot be eaten without a spoon', !carry.action && /spoon/.test(carry.empty), carry.empty);
      carry.put(table(3.1, 5.75));
      carry.take(thing('spoon-1'));
      lab.step(0.5);
      doing('the spoon goes in', /^Put the spoon in/, offer(top));
      say('and lies in the drawer again', !thing('spoon-1').put && carry.held === null);
      carry.take(top);
      lab.step(1.5);
      for (let i = 0; i < 8; i++) {
        carry.action?.use();
        lab.step(3);
      }
      say('eight spoonfuls empty it', top.state === 5 && !carry.action, `${top.state} ${top.used} ${carry.empty}`);
      carry.put(null);
      lab.step(0.5);
      say('a dirty bowl goes to the sink', top.root.position.y < 0.8, top.root.position.y);
      return out;
    }))
      check(what, ok, more);
    await shot('breakfast');
  }

  if (want('darts'))
    for (const d of cfg.darts.filter(here)) {
      if (!(await reach('dart board can be opened', d.parts, /Open the dart board/))) continue;
      await press('KeyE');
      await wait(1300);
      await reach('darts can be taken', d.parts, /Take the darts/);
      await shot('darts-open');
      await press('KeyE');
      await wait(300);
      await page.evaluate(d => {
        stand(d.face[0] + d.way[0] * 2.5, d.face[1] + d.way[1] * 2.5, d.floor, d.face);
      }, d);
      await wait(900);
      check('offers a throw at the line', /Throw/.test(await prompt()), await prompt());
      await shot('darts-line');
      for (let i = 0; i < 3; i++) {
        await press('KeyE');
        await wait(900);
      }
      check(
        'three darts thrown',
        await page.evaluate(() => lab.world.dartroom.darts.landed.length === 3),
        JSON.stringify(await page.evaluate(() => lab.world.dartroom.darts.landed)),
      );
      await shot('darts-thrown');
      await press('KeyQ');
      await wait(200);
      check('Q puts them back', await page.evaluate(() => lab.world.dartroom.darts.state === 'rest'));
    }
  // What takes a few steps: a drink at the bar, the two fires, and what is cooked over them. "held" is what the hand holds and how it looks.
  const held = () =>
    page.evaluate(() => {
      const h = lab.world.carry.held;
      return h ? { kind: h.cfg.kind, item: h.cfg.item, state: h.state, used: h.used } : null;
    });
  const thing = kind =>
    page.evaluate(
      k =>
        lab.world.carry.things
          .filter(t => t.cfg.kind === k)
          .map(t => ({
            item: t.cfg.item,
            state: t.state,
            put: !!t.put,
            at: t.root.getWorldPosition(new lab.THREE.Vector3()).toArray(),
          })),
      kind,
    );
  const idle = async () => {
    for (let i = 0; i < 40 && (await page.evaluate(() => lab.world.carry.busy)); i++) await wait(250);
    await wait(300);
  };
  const eats = async (what, bites, over) => {
    for (let i = 0; i < bites; i++) {
      check(`${what}: bite ${i + 1}`, /Take a bite|Eat|bite/i.test(await prompt()), await prompt());
      await press('KeyE');
      if (i === 1) {
        await wait(700);
        await shot(`${what}-bite`);
        await wait(1600);
        await shot(`${what}-bitten`);
      } else await wait(2300);
    }
    check(`${what} is eaten up`, over(await held()), JSON.stringify(await held()));
  };
  // Outdoors there are no rooms to look for a spot in, so it walks around the thing on the deck.
  const yard = async (what, names, words) => {
    if (names.some(n => n.startsWith('grill/')))
      for (const x of [9.35, 9.2, 9.05])
        for (const z of [0.9, 1.0, 0.8]) {
          await page.evaluate(
            ([x, z]) => {
              stand(x, 10.05, -0.035, [10.02, 10.02, z]);
              window.goal = new lab.THREE.Vector3(10.02, z, -10.02);
            },
            [x, z],
          );
          await wait(200);
          if (words.test(await prompt())) {
            check(what, true);
            return true;
          }
        }
    const why = await page.evaluate(
      ([names, words]) => {
        const { player, world, THREE, camera } = lab;
        const tops = names.map(n => world.objects.get(n)).filter(Boolean);
        const all = new THREE.Box3();
        const re = new RegExp(words);
        for (const o of tops) {
          const b = new THREE.Box3().setFromObject(o);
          if (!b.isEmpty()) all.union(b);
        }
        const c = all.getCenter(new THREE.Vector3());
        const half = Math.max(all.max.x - all.min.x, all.max.z - all.min.z) / 2;
        c.y = all.max.y - 0.04;
        for (const r of [0.35, 0.5, 0.7, 0.9])
          for (let k = 0; k < 24; k++) {
            const a = (k * Math.PI) / 12;
            const at = new THREE.Vector3(c.x + Math.sin(a) * (half + r), 0, c.z + Math.cos(a) * (half + r));
            const h = player.room(at);
            if (h === null || Math.abs(h) > 0.12) continue;
            player.place(at.setY(h + 1.65), c);
            lab.step(0.1);
            for (let y = c.y; y > c.y - 0.6; y -= 0.1) {
              const g = c.clone().setY(y);
              const d = g.sub(camera.position);
              player.yaw = Math.atan2(-d.x, -d.z);
              player.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
              window.goal = c.clone().setY(y);
              lab.step(0.05);
              const p = document.getElementById('prompt');
              if (p.classList.contains('on') && re.test(p.textContent)) return '';
            }
          }
        return 'no spot';
      },
      [names, words.source],
    );
    check(what, !why, why || (await prompt()));
    return !why;
  };
  if (want('bar'))
    for (const d of cfg.does.filter(d => d.what === 'bar'))
      for (const who of [0, 2]) {
        await page.evaluate(who => {
          lab.world.who = who;
          lab.world.day.setTime('day', true);
        }, who);
        const names = [];
        for (let k = 0; k < 3; k++) {
          for (const x of [0.75, 0.85, -0.75, -0.85]) {
            await page.evaluate(
              ([x, y, z, dx]) => {
                stand(x + dx, y + 0.1, 0, [x + dx * 0.25, y, z + 0.055]);
                window.goal = new lab.THREE.Vector3(x + dx * 0.25, z + 0.055, -y);
              },
              [...d.at, x],
            );
            await wait(200);
            if (/Make an? /.test(await prompt())) break;
          }
          check(`the bar offers drink ${k + 1}`, /Make an? /.test(await prompt()), await prompt());
          for (let i = 0; i < 3 && names.includes(await prompt()); i++) {
            await press('KeyF');
            await wait(200);
          }
          const t = await prompt();
          check('F offers another drink', !names.includes(t), t);
          names.push(t);
          await press('KeyE');
          await wait(300);
          check('the drink is being made', await page.evaluate(() => lab.world.carry.busy));
          for (let i = 0; i < 16; i++) {
            if (!who || k === 0) await shot(`bar-${who}-${k + 1}-${String(i).padStart(2, '0')}`);
            await wait(400);
          }
          await idle();
          const h = await held();
          check(
            'then the hand holds it',
            h?.kind === 'glass' && h.state === (/ginger/.test(t) ? 1 : /fizz|lime/.test(t) ? 2 : 3) && h.used === 0,
            JSON.stringify(h),
          );
          await page.evaluate(() => {
            lab.player.yaw += 2.4;
            lab.player.pitch = 0;
          });
          await wait(400);
          await shot(`drink-${who}-${k + 1}`);
          if (!who && k) {
            await press('KeyQ');
            await wait(300);
            if (await held()) await page.evaluate(() => lab.world.carry.put(null));
            await page.evaluate(() => {
              for (const t of lab.world.carry.things)
                if (t.cfg.kind === 'glass' && t.state) {
                  t.state = t.used = 0;
                  t.put = null;
                  lab.world.carry.look(t);
                }
            });
            continue;
          }
          for (let i = 0; i < 10; i++) {
            await press('KeyE');
            if (i === 4) {
              await wait(900);
              await shot(`drink-${who}-${k + 1}-sip`);
            }
            await wait(2300);
          }
          const e = await page.evaluate(() => lab.world.carry.empty);
          check('ten sips empty it', e, JSON.stringify(await held()));
          const w = await prompt();
          check('an empty glass is not thrown', !/Throw/.test(w), w);
          await press('KeyQ');
          await wait(500);
          if (await held()) await page.evaluate(() => lab.world.carry.put(null));
          if (who) break;
        }
        const strong = names.filter(n => /whiskey|gin |tequila/i.test(n)).length;
        check(
          who ? 'the younger ones get no alcohol' : 'grown-ups get cocktails',
          names.length > 0 && strong === (who ? 0 : names.length),
          names.join(', '),
        );
      }
  if (want('fire'))
    await page.evaluate(() => {
      lab.world.dry = () => ''; // gas in every tank, whatever is on the list of chores
    });
  if (want('fire'))
    for (const [name, l] of Object.entries(cfg.lamps).filter(([, l]) => l.fire && (!room || l.room === room))) {
      await page.evaluate(() => lab.world.day.setTime('night', true));
      await wait(500);
      const now = () =>
        page.evaluate(n => {
          const w = lab.world;
          const f = w.fires.get(n);
          return {
            on: w.day.lamps.get(n).on,
            seen: f.mesh.visible,
            flicker: f.flicker,
            sounds: [...(w.sounds.held?.keys?.() ?? [])],
          };
        }, name);
      check(`${name} starts off`, !(await now()).on && !(await now()).seen);
      if (
        !(await (l.room === 'deck'
          ? yard(`${name} can be lit`, l.touch, /Light the/)
          : reach(`${name} can be lit`, l.touch, /Light the/, '', true)))
      )
        continue;
      await shot(`${name}-off`);
      await press('KeyE');
      await wait(1800);
      let f = await now();
      check(`${name} burns`, f.on && f.seen, JSON.stringify(f));
      await shot(`${name}-on-1`);
      const many = [];
      for (let i = 0; i < 40; i++) {
        await wait(130);
        many.push((await now()).flicker);
      }
      await shot(`${name}-on-2`);
      check(
        `${name} flickers`,
        Math.max(...many) - Math.min(...many) > 0.1 && Math.min(...many) > 0.3,
        `${Math.min(...many).toFixed(2)} to ${Math.max(...many).toFixed(2)}`,
      );
      const out = l.room === 'deck';
      const near = (what, words) => (out ? yard(what, l.touch, words) : reach(what, l.touch, words, '', true));
      const wall = cfg.switches.filter(s => s.lamps?.includes(name));
      check(`no wall switch runs ${name}`, !wall.length);
      await page.evaluate(() => lab.world.day.setTime('day', true));
      await wait(3500);
      check(`${name} still burns by day`, (await now()).on);
      await shot(`${name}-day`);
      if (await near(`${name} can be turned off`, /Turn off the/)) {
        await press('KeyE');
        await wait(700);
        f = await now();
        check(`${name} is out`, !f.on && !f.seen, JSON.stringify(f));
      }
    }
  if (want('cooking')) {
    // S'mores: sit at the fire pit, toast, burn one, eat one
    for (const [n, seat] of cfg.seats
      .filter(s => /^deck-(settee|chair-\d)$/.test(s.item))
      .filter((s, i, a) => a.findIndex(q => q.item === s.item) === i)
      .entries()) {
      await page.evaluate(
        s => {
          const w = lab.world;
          w.day.setTime(s.n ? 'night' : 'day', true);
          w.day.setLamp('deck-fire-pit', false, true);
          stand(s.stand[0], s.stand[1], s.stand[2] ?? 0, [s.eye[0], s.eye[1], s.eye[2] - 0.75]);
        },
        { ...seat, n },
      );
      await wait(200);
      if (!/Sit/.test(await prompt())) {
        await go([seat.item], '', true);
        await wait(150);
      }
      await press('KeyE');
      await wait(1400);
      check(`sits on ${seat.item}`, await page.evaluate(() => lab.player.seated), await prompt());
      const pit = cfg.lamps['deck-fire-pit'].fire.at;
      await page.evaluate(p => face([p[0], p[1], p[2] + 0.1]), pit);
      await wait(200);
      let t = await prompt();
      check(`${seat.item}: offers to toast`, /Toast a marshmallow/.test(t), t);
      await press('KeyE');
      await wait(1300);
      check(
        'holds the skewer, and the fire burns',
        (await held())?.kind === 'skewer' && (await page.evaluate(() => lab.world.day.lamps.get('deck-fire-pit').on)),
      );
      await shot(`smore-${n}-skewer`);
      t = await prompt();
      check('offers to hold it over the fire', /Hold it over the fire/.test(t), t);
      await press('KeyE');
      await wait(1500);
      await shot(`smore-${n}-over`);
      await wait(n === 1 ? 17000 : 8500);
      const h = await held();
      check(n === 1 ? 'too long burns it' : 'golden after a while', h?.state === (n === 1 ? 4 : 3), JSON.stringify(h));
      await shot(`smore-${n}-done`);
      t = await prompt();
      check('can be taken off', /Take it off the fire/.test(t), t);
      await press('KeyE');
      await wait(1000);
      t = await prompt();
      check("offers to make a s'more", /Make a s'more/.test(t), t);
      await press('KeyE');
      await wait(300);
      await idle();
      await wait(700);
      check(
        "holds the s'more",
        (await held())?.kind === 'smore' && (await held()).state === (n === 1 ? 2 : 1),
        JSON.stringify(await held()),
      );
      await shot(`smore-${n}-made`);
      if (n < 2) await eats(`smore-${n}`, 4, h => !h);
      else {
        await press('KeyQ');
        await wait(300);
        await page.evaluate(() => {
          if (lab.world.carry.held) lab.world.carry.put(null);
        });
      }
      await page.keyboard.down('KeyW');
      await wait(200);
      await page.keyboard.up('KeyW');
      await wait(1200);
    }
    // A burger, with gas in the tank: the tray from the pantry, the three things onto it, and out to the grill
    await page.evaluate(() => {
      lab.world.dry = () => '';
      lab.world.day.setTime('day', true);
      for (const o of lab.world.openings)
        if (/fridge|pantry/.test(o.cfg.id)) {
          o.target = o.t = 1;
          o.place();
        }
    });
    await wait(200);
    const grill = cfg.does.find(d => d.what === 'grill');
    const lid = cfg.opens.filter(o => o.id.startsWith(`${grill.item}/`));
    const packs = cfg.carry.filter(c => c.kind === 'pack');
    const tray = cfg.carry.find(c => c.kind === 'tray');
    let t;
    check(
      'three packages, a tray, and a lid',
      packs.length === 3 && tray && lid.length === 1,
      JSON.stringify([packs.length, !!tray, lid.length]),
    );
    if (await yard('the grill says what is missing', grill.parts, /A burger still needs/)) {
      t = await prompt();
      check(
        'all three are missing',
        packs.every(p => t.includes(p.say)),
        t,
      );
      await shot('grill-missing');
    }
    if (await reach('the tray can be taken', tray.parts, /Take the tray/)) {
      await press('KeyE');
      await wait(600);
      await shot('tray-held');
    }
    for (const p of packs)
      if (await reach(`${p.item} goes onto the tray`, p.parts, /Put the .* on the tray/)) {
        await press('KeyE');
        await wait(500);
        await page.evaluate(() => {
          lab.player.yaw += 2.6;
          lab.player.pitch = -0.25;
        });
        await wait(400);
        await shot(`tray-with-${p.item}`);
      }
    check(
      'all three lie on the tray',
      await page.evaluate(
        () => lab.world.carry.things.filter(t => t.cfg.kind === 'pack' && t.on === lab.world.carry.held).length === 3,
      ),
    );
    const table = [10.05, 9.05, 0.705];
    for (const [a, b] of [
      [-0.75, 0],
      [-0.7, 0.35],
      [-0.7, -0.35],
      [0, 0.8],
      [0, -0.8],
    ]) {
      await page.evaluate(([x, y, z, a, b]) => stand(x + a, y + b, 0, [x, y, z]), [...table, a, b]);
      await wait(400);
      if (/Put it down here/.test(await prompt())) break;
    }
    t = await prompt();
    check('the tray can be put on the side table', /Put it down here/.test(t), t);
    await shot('tray-outline');
    await press('KeyQ');
    await wait(500);
    check('it stands there', !(await held()) && (await thing('tray'))[0].put, JSON.stringify(await thing('tray')));
    await shot('tray-on-table');
    if (await yard('now a burger can be grilled', grill.parts, /Grill a burger/)) {
      const step = async (name, words, ms) => {
        await settle();
        const t = await prompt();
        check(name, words.test(t), t);
        await press('KeyE');
        for (let i = 0; i < 6; i++) {
          await wait(350);
          await shot(`grill-${name.replaceAll(' ', '-')}-${i}`);
        }
        await idle();
        if (ms) await wait(ms);
      };
      const patty = async () => (await thing('patty'))[0].state;
      await step('puts the patty on', /Grill a burger/, 1500);
      check(
        'the lid is open and the patty sizzles',
        (await page.evaluate(i => {
          const o = lab.world.openings.find(o => o.cfg.id.startsWith(`${i}/`));
          return o.t === 1;
        }, grill.item)) && (await patty()) === 1,
        `${await patty()}`,
      );
      check('too early says so', /Give it a moment/.test(await prompt()), await prompt());
      await wait(5000);
      await step('flips it', /Flip the burger(F[OC]|$)/, 5000);
      check('turned', (await patty()) === 3, `${await patty()}`);
      await step('puts the cheese on', /Put the cheese on(F[OC]|$)/, 3500);
      check('the cheese melts', (await patty()) === 5, `${await patty()}`);
      await shot('grill-melted');
      await step('takes it off', /Take it off the grill(F[OC]|$)/);
      const h = await held();
      check('holds the burger', h?.kind === 'burger' && h.state === 1, JSON.stringify(h));
      await page.evaluate(() => {
        lab.player.yaw += 2.4;
        lab.player.pitch = 0;
      });
      await wait(400);
      await shot('burger-held');
      await eats('burger', 5, h => !h);
      if (await yard('and another one', grill.parts, /Grill a burger/)) {
        await press('KeyE');
        await wait(300);
        await idle();
        await wait(28000);
        check(
          'left too long it burns',
          (await patty()) === 6 && /black/.test(await prompt()),
          `${await patty()} ${await prompt()}`,
        );
        await shot('grill-burnt');
        for (let i = 0; i < 3; i++) {
          await settle();
          await press('KeyE');
          await wait(300);
          await idle();
        }
        check('a burnt burger', (await held())?.state === 2, JSON.stringify(await held()));
        await shot('burger-burnt');
      }
    }
  }
  told('');
} catch (e) {
  check('test ran to the end', false, String(e.stack ?? e).slice(0, 700));
} finally {
  await close();
  await server.close();
}
console.log(bad ? `${bad} problems, ${good} fine` : `all good (${good} checks)`);
process.exit(bad ? 1 : 0);
