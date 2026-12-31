// Listens to the house: walks over every kind of floor with real keys, and checks which sound was asked for, and how loud it really is.
//   node tools/sound-test.mjs [--webgl] [--every] [--only floors,jump,doors,chairs,near,outdoors,mower,guests,mute,first] [--list]      --list: which material counts as which floor
import { createServer } from 'vite';
import { launch } from './browser.mjs';
const args = process.argv.slice(2);
const opt = n => {
  const i = args.indexOf(`--${n}`);
  return i < 0 ? '' : args[i + 1];
};
const webgl = args.includes('--webgl');
const only = opt('only') || (args.includes('--every') ? '' : 'floors,doors,outdoors,mute');
const want = n => !only || only.split(',').includes(n);
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1280, height: 720, webgpu: !webgl, args: ['--mute-audio'] });
const nap = ms => new Promise(r => setTimeout(r, ms));
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
page.on('pageerror', e => check('page error', false, String(e?.stack ?? e).slice(0, 400)));
page.on('console', m => {
  if (m.type() === 'error') console.log('     browser says:', m.text().slice(0, 200));
});
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    const { world, THREE } = lab;
    const { sounds } = world;
    window.V = (x, y, z) => new THREE.Vector3(x, z, -y);
    window.asked = [];
    sounds.told = (name, at, loud, veil) =>
      asked.push({
        name,
        t: performance.now(),
        at: at?.toArray(),
        loud,
        veil: { ...veil },
        far: at ? at.distanceTo(lab.camera.position) : 0,
      });
    window.frames = [];
    window.all = [];
    let last = 0;
    const beat = t => {
      if (last) {
        frames.push(t - last);
        all.push([t - last, spent, begun]);
      }
      spent = begun = 0;
      last = t;
      requestAnimationFrame(beat);
    };
    requestAnimationFrame(beat);
    // How long the sound code itself takes in every frame, and in which frames a sound begins
    let spent = 0;
    let begun = 0;
    let deep = 0;
    window.slowest = { ms: 0, what: '' };
    const timed = (o, names) => {
      for (const n of names) {
        const f = o[n];
        if (!f) continue;
        o[n] = function (...a) {
          if (n === 'play') begun++;
          const t = performance.now();
          deep++;
          try {
            return f.apply(this, a);
          } finally {
            if (!--deep && !window.unreal) {
              const ms = performance.now() - t;
              spent += ms;
              if (ms > slowest.ms)
                slowest = { ms, what: `${n} ${typeof a[0] === 'string' ? a[0] : ''}, ${world.foley?.floor}` };
            }
          }
        };
      }
    };
    timed(sounds, ['play', 'hold', 'tune', 'cover', 'hear', 'keep']);
    if (world.foley) {
      timed(world.foley, ['step', 'land', 'door', 'chair']);
      timed(world, ['listen']);
    }
    /** The loudest moment of what really goes to the speakers, in decibels, and the average. */
    window.ear = async (ms = 700) => {
      const { ctx, out } = sounds;
      window.meter ??= (() => {
        const a = ctx.createAnalyser();
        a.fftSize = 2048;
        out.connect(a);
        return a;
      })();
      const b = new Float32Array(2048);
      let top = 0;
      let sum = 0;
      let n = 0;
      const end = performance.now() + ms;
      while (performance.now() < end) {
        meter.getFloatTimeDomainData(b);
        let e = 0;
        for (const v of b) e += v * v;
        e /= b.length;
        top = Math.max(top, e);
        sum += e;
        n++;
        await new Promise(r => setTimeout(r, 25));
      }
      const dB = v => Math.round(100 * Math.log10(v + 1e-12)) / 10;
      return { top: dB(top), mean: dB(sum / n) };
    };
    window.alone = (on = true) => {
      if (on) {
        world.outdoors.tick2 = world.outdoors.tick;
        world.outdoors.tick = () => {};
        sounds.hold('breeze', 'breeze', null, false);
        sounds.hold('crickets', 'crickets', null, false);
      } else delete world.outdoors.tick;
    }; // the yard keeps quiet while single sounds are measured
  });
  const says = say =>
    page.evaluate(s => {
      const l = asked.filter(a => new RegExp(s).test(a.name));
      return l;
    }, say);
  const clear = () =>
    page.evaluate(() => {
      asked.length = 0;
    });

  if (want('first') || !only) {
    // what the first sound costs: the click that starts the walk, and the frames after it
    check('silent before the first key', await page.evaluate(() => !lab.world.sounds.awake));
    const longest = async (what, act) => {
      await page.evaluate(() => {
        frames.length = 0;
      });
      await act();
      await nap(1500);
      console.log(
        `     longest frames ${what}:`,
        (
          await page.evaluate(() =>
            frames
              .slice()
              .sort((a, b) => b - a)
              .slice(0, 4)
              .map(v => Math.round(v)),
          )
        ).join(' '),
        'ms',
      );
    };
    await longest('before anything', () => {});
    await longest('after the click that starts the walk', () => page.click('#enter'));
    await longest('after the first key', () => page.keyboard.press('KeyW'));
    await longest('later', () => page.keyboard.press('KeyW'));
  } else await page.click('#enter');
  await page.evaluate(() => lab.rest);
  await page.waitForFunction(
    () =>
      lab.world.sounds.awake &&
      ['wood', 'robin', 'engine', 'breeze', 'cheer', 'flush'].every(n => lab.world.sounds.has(n)),
    null,
    { timeout: 30000 },
  );
  check('sounds are there', true, await page.evaluate(() => `${lab.world.sounds.made.size} pieces`));
  await page.evaluate(() => {
    alone();
    frames.length = 0;
  });

  if (args.includes('--list'))
    console.log(
      await page.evaluate(() => {
        const { world, THREE } = lab;
        const seen = {};
        const note = (x, y, z, zone) => {
          const p = V(x, y, z);
          const s = world.picker.aim(new THREE.Ray(p.clone().setY(p.y + 0.12), new THREE.Vector3(0, -1, 0)), 1);
          const id = s?.object.material.userData.id ?? 'nothing';
          const k = `${world.foley.under(p)} < ${id} (${zone})`;
          seen[k] = (seen[k] ?? 0) + 1;
        };
        for (const [n, q] of Object.entries(world.cfg.zones))
          for (const f of q.floors ?? []) {
            const xs = f.plan.map(p => p[0]);
            const ys = f.plan.map(p => p[1]);
            for (const c of world.chunks.values()) c.group.visible = true;
            for (let x = Math.min(...xs); x < Math.max(...xs); x += 0.2)
              for (let y = Math.min(...ys); y < Math.max(...ys); y += 0.2)
                if (world.plan.zoneAt(V(x, y, f.low + 0.5)) === n) note(x, y, f.low, n);
          }
        for (let x = -30; x < 30; x += 0.5)
          for (let y = -16; y < 34; y += 0.5) {
            if (world.plan.zoneAt(V(x, y, 0.5))) continue;
            const h = world.picker.aim(new THREE.Ray(V(x, y, 1.6), new THREE.Vector3(0, -1, 0)), 6);
            if (h) note(x, y, h.point.y, 'outside');
          }
        return Object.entries(seen)
          .sort((a, b) => b[1] - a[1])
          .map(([k, v]) => `${v} ${k}`)
          .join('\n');
      }),
    );

  /** Finds a straight stretch of a floor where nothing is in the way. */
  const stretch = kind =>
    page.evaluate(kind => {
      const { world, player, THREE } = lab;
      const { foley } = world;
      const was = [...world.chunks.values()].map(c => [c, c.group.visible]);
      for (const [c] of was) c.group.visible = c.state === 'here';
      const spots = [];
      for (const q of Object.values(world.cfg.zones))
        for (const f of q.floors ?? []) {
          if (q.closet) continue;
          const xs = f.plan.map(p => p[0]);
          const ys = f.plan.map(p => p[1]);
          for (let x = Math.min(...xs); x < Math.max(...xs); x += 0.3)
            for (let y = Math.min(...ys); y < Math.max(...ys); y += 0.3) spots.push([x, y, f.low]);
        }
      if (['grass', 'gravel', 'paver', 'asphalt', 'deck'].includes(kind)) spots.length = 0;
      if (!['wood', 'tile', 'concrete', 'rug', 'hollow'].includes(kind))
        for (let x = -26; x < 24; x += 0.4)
          for (let y = -13; y < 26; y += 0.4) {
            if (world.plan.zoneAt(V(x, y, 0.5))) continue;
            const h = world.picker.aim(new THREE.Ray(V(x, y, 1.6), new THREE.Vector3(0, -1, 0)), 5);
            if (h) spots.push([x, y, h.point.y]);
          }
      let best = null;
      for (const [x, y, z] of spots) {
        if (foley.under(V(x, y, z)) !== kind) continue;
        for (const [dx, dy] of [
          [1, 0],
          [0, 1],
          [-1, 0],
          [0, -1],
        ]) {
          let k = 0;
          let h = z;
          for (; k < 10; k++) {
            const p = V(x + dx * k * 0.25, y + dy * k * 0.25, h);
            if (player.room(p) === null || foley.under(p) !== kind) break;
          }
          if (k > (best?.k ?? 3)) best = { k, x, y, z, dx, dy };
          if (k === 10) break;
        }
        if (best?.k === 10) break;
      }
      for (const [c, v] of was) c.group.visible = v;
      return best;
    }, kind);
  const walk = async (s, ms, fast) => {
    await page.evaluate(s => {
      lab.player.place(V(s.x, s.y, s.z + 1.65), V(s.x + s.dx, s.y + s.dy, s.z + 1.5));
      lab.world.view.look(lab.camera.position);
    }, s);
    await nap(120);
    await clear();
    if (fast) await page.keyboard.down('ShiftLeft');
    await page.keyboard.down('KeyW');
    const e = await page.evaluate(ms => ear(ms), ms);
    await page.keyboard.up('KeyW');
    if (fast) await page.keyboard.up('ShiftLeft');
    return e;
  };
  const ALL = ['wood', 'tile', 'concrete', 'rug', 'grass', 'gravel', 'paver', 'asphalt', 'deck', 'hollow'];
  const FLOORS = args.includes('--every') ? ALL : ['wood', 'tile', 'rug', 'grass', 'deck'];

  if (want('floors')) {
    const levels = {};
    for (const kind of FLOORS) {
      const s = await stretch(kind);
      if (!s) {
        check(`steps on ${kind}`, false, 'found no clear stretch');
        continue;
      }
      const e = await walk(s, Math.min(850, s.k * 100));
      const all = (await says('.')).filter(a => ALL.concat('stairs', 'roof').includes(a.name));
      levels[kind] = e.top;
      check(
        `steps on ${kind}`,
        all.length > 0 && all.filter(a => a.name === kind).length >= all.length / 2,
        `${all.map(a => a.name).join(' ')}, ${e.top} dB at most, at ${s.x.toFixed(1)}, ${s.y.toFixed(1)}`,
      );
    }
    const v = Object.values(levels);
    check(
      'all floors are quiet, and none stands out',
      Math.max(...v) < -24 && Math.min(...v) > -52,
      `${Math.min(...v)} to ${Math.max(...v)} dB`,
    );
    // In time with the pace
    const s = (await stretch('asphalt')) ?? (await stretch('grass'));
    await page.evaluate(() => {
      lab.world.setDoor(false);
    }, s);
    for (const [fast, pace] of [
      [false, 2.4],
      [true, 4.3],
    ]) {
      const w = { ...s };
      await walk({ ...w, x: -5, y: -4, z: -0.35, dx: 0, dy: -1 }, 1500, fast);
      const t = await page.evaluate(() => asked.filter(a => a.far < 2).map(a => a.t));
      const gaps = t
        .slice(1)
        .map((v, i) => v - t[i])
        .slice(1);
      const mean = gaps.reduce((a, b) => a + b, 0) / gaps.length;
      const due = (1000 * 0.78 * Math.sqrt(Math.max(1, pace / 2.4))) / pace;
      check(
        `${fast ? 'hurrying' : 'walking'} steps keep time with the head`,
        Math.abs(mean - due) < due * 0.13,
        `every ${mean.toFixed(0)} ms, ${due.toFixed(0)} expected`,
      );
    }
    // On the stairs
    await page.evaluate(() => {
      const st = lab.world.cfg.cameras['go-living'];
      lab.player.place(V(...st.eye), V(...st.target));
    });
    const stairs = await page.evaluate(() => {
      const out = [];
      for (let x = -1.6; x < 1.3; x += 0.1)
        for (let y = 5.3; y < 6.25; y += 0.15)
          for (let z = 0.2; z < 2.6; z += 0.2) {
            const h = lab.player.room(V(x, y, z));
            if (h !== null && h > 0.95 && h < 2.4) out.push([x, y, h]);
          }
      return out[Math.floor(out.length / 2)] ?? null;
    });
    if (stairs) {
      let heard = [];
      for (const dx of [1, -1]) {
        await walk({ x: stairs[0], y: stairs[1], z: stairs[2], dx, dy: 0 }, 900);
        heard.push(...(await says('.')).filter(a => a.far < 2).map(a => a.name));
      }
      check('steps on the stairs', heard.includes('stairs'), heard.join(' '));
    } else check('steps on the stairs', false, 'not found');
    await page.evaluate(() => {
      const c = lab.world.cfg.cameras['go-dining'];
      lab.player.place(V(...c.eye), V(20, c.eye[1], 1.65));
      return 1;
    });
    await page.keyboard.down('KeyW');
    await nap(2200);
    await clear();
    await nap(900);
    await page.keyboard.up('KeyW');
    const push = (await says('.')).length;
    check('nobody steps against a wall', push < 2, `${push} steps`);
  }
  if (want('floors')) {
    const r = await page.evaluate(() => {
      const { world, THREE } = lab;
      const hits = [];
      for (const c of world.chunks.values()) c.group.visible = c.state === 'here';
      for (let x = -8; x < 9; x += 0.5)
        for (let y = 0; y < 11; y += 0.5) {
          const h = world.picker.aim(new THREE.Ray(V(x, y, 12), new THREE.Vector3(0, -1, 0)), 14);
          if (h && h.point.y > 2.4) hits.push(world.foley.under(h.point));
        }
      return [...new Set(hits)].map(k => [k, hits.filter(h => h === k).length]);
    });
    check(
      'the roofs sound like roofs',
      r.some(([k, n]) => k === 'roof' && n > 100),
      r.map(q => q.join(' ')).join(', '),
    );
  }

  if (want('jump')) {
    const s = await stretch('wood');
    await page.evaluate(s => lab.player.place(V(s.x, s.y, s.z + 1.65), V(s.x + s.dx, s.y + s.dy, s.z + 1.6)), s);
    await nap(200);
    await clear();
    await page.keyboard.press('Space');
    await nap(1100);
    const l = await says('wood');
    check('a jump ends with both feet', l.length === 2, l.map(a => `${a.name} ${a.loud.toFixed(2)}`).join(', '));
  }

  if (want('doors')) {
    const door = async (id, eye, names, wait = 1100) => {
      await page.evaluate(
        ([id, eye]) => {
          const o = lab.world.openings.find(o => o.cfg.id === id);
          o.target = o.t = 0;
          o.place();
          lab.world.stir();
          lab.player.place(V(...eye), V(...eye.with(1, eye[1] + 0.1)));
        },
        [id, eye],
      );
      await nap(250);
      const got = [];
      for (const to of [1, 0]) {
        await clear();
        await page.evaluate(
          ([id, to]) => {
            lab.world.openings.find(o => o.cfg.id === id).target = to;
          },
          [id, to],
        );
        const e = await page.evaluate(ms => ear(ms), wait);
        got.push([...(await page.evaluate(() => asked.map(a => a.name))), e.top]);
      }
      check(
        `${id}`,
        got[0].includes(names[0]) && got[1].includes(names[1]),
        `opens: ${got[0].join(' ')} dB, closes: ${got[1].join(' ')} dB`,
      );
      return got;
    };
    await door('front-door-0', [0.6, 1.6, 1.65], ['unlatch', 'latch']);
    await door('closet-foyer-right-door', [0.2, 1.8, 1.65], ['unlatch', 'latch']);
    const a = await door('family-slider/sliding door', [2.8, 9.2, 1.65], ['glide', 'glide']);
    const b = await door('closet-office-doors/closet', [1.6, 2.2, 4.289], ['roll', 'roll']);
    check('closet panels are quieter than the sliding door', b[0].at(-1) < a[0].at(-1));
  }

  if (want('chairs')) {
    await page.evaluate(() => {
      lab.world.view.look(lab.camera.position);
      lab.player.place(V(2.15, 2.75, 1.65), V(4, 1.7, 0.6));
    });
    await nap(200);
    for (const [id, name] of [
      ['dining-chair-back-1#0', 'scrape'],
      ['office-chair-back#0', 'roll'],
    ])
      for (const on of [true, false]) {
        await clear();
        await page.evaluate(([id, on]) => lab.world.holds.get(id)(on), [id, on]);
        await nap(900);
        const l = await says('scrape|roll');
        check(
          `${id} slides ${on ? 'out' : 'in'}`,
          l.length === 1 && l[0].name === name,
          l
            .map(
              a => `${a.name} ${a.loud.toFixed(2)} from ${a.far.toFixed(1)} m, ${a.veil.loud.toFixed(2)} gets through`,
            )
            .join(),
        );
      }
  }

  if (want('near'))
    for (const [what, id, at, way] of await page.evaluate(() => {
      const { world } = lab;
      const all = world.shoals.map(s => [s.item, `${s.item} filter`, [s.at.x, -s.at.z, s.at.y]]);
      const f = world.cfg.placed['kitchen-fridge'];
      all.push(['fridge', 'fridge', [f[0], f[1], f[2] + 0.4]]);
      return all.map(q => {
        let best = null;
        for (let k = 0; k < 24; k++) {
          const a = (k * Math.PI) / 12;
          const d = [Math.cos(a), Math.sin(a)];
          const z = Math.round(q[2][2] - 0.9) > 2 ? 2.639 : 0;
          let far = 0;
          for (let r = 0.5; r < 6; r += 0.25)
            if (lab.player.room(V(q[2][0] + d[0] * r, q[2][1] + d[1] * r, z)) !== null) far = r;
            else if (far) break;
          const near = V(q[2][0] + d[0] * 2, q[2][1] + d[1] * 2, z + 1.65);
          if (world.plan.zoneAt(near) !== world.plan.zoneAt(V(...q[2])))
            far = Math.min(far, 0.5); /* in the next room it is meant to be gone */
          if (far > (best?.far ?? 0)) best = { d, far, z };
        }
        return [...q, best];
      });
    })) {
      const got = [];
      for (const r of [0.9, 2, 4]) {
        await page.evaluate(
          ([at, w, r]) =>
            lab.player.place(V(at[0] + w.d[0] * r, at[1] + w.d[1] * r, w.z + 1.65), V(at[0], at[1], w.z + 1.5)),
          [at, way, r],
        );
        await nap(1100);
        await page.evaluate(id => {
          for (const [k, p] of lab.world.sounds.loops) if (k !== id) p.gain.disconnect();
        }, id);
        got.push([
          await page.evaluate(id => lab.world.sounds.holds(id), id),
          (await page.evaluate(() => ear(800))).mean,
          await page.evaluate(at => lab.camera.position.distanceTo(V(...at)), at),
        ]);
      }
      const fall = 20 * Math.log10((0.55 + 2.2 * (got[1][2] - 0.55)) / (0.55 + 2.2 * (got[0][2] - 0.55))); // furniture may keep the visitor farther away than asked
      check(
        `${what} hums only up close`,
        got[0][0] &&
          !got[2][0] &&
          Math.abs(got[0][1] - got[1][1] - fall) < 2.5 &&
          got[0][1] > got[1][1] + 1 &&
          got[2][1] < -70,
        got.map(([on, l, far]) => `${far.toFixed(1)} m: ${on ? l + ' dB' : 'off'}`).join(', '),
      );
    }

  const doors = (open, which) =>
    page.evaluate(([open, which]) => lab.world.setDoor(open, which ? new RegExp(which) : undefined), [open, which]);
  const stand = c =>
    page.evaluate(c => {
      const q = Array.isArray(c) ? c : lab.world.cfg.cameras[c].eye;
      lab.player.place(V(...q), V(q[0], q[1] + 1, q[2]));
    }, c);
  if (want('outdoors')) {
    await page.evaluate(() => {
      alone(false);
      lab.world.day.setTime('night', true);
    });
    await doors(false);
    const levels = {};
    const at = async (name, where) => {
      await stand(where);
      await nap(1700);
      levels[name] = (await page.evaluate(() => ear(1500))).mean;
    };
    await page.waitForFunction(() => lab.world.day.timeName === 'night' && !lab.world.day.time.next, null, {
      timeout: 20000,
    });
    await page.evaluate(() => {
      const o = lab.world.outdoors;
      o.chirp = () => {};
      o.swell = o.to = 1;
      o.turn = 1e9;
    });
    await at('yard', 'go-backyard');
    await at('closed', [3, 9.4, 1.65]);
    await doors(true, '^family-slider');
    await at('open', [3, 9.4, 1.65]);
    await doors(false);
    await at('deep', 'go-primary-bath');
    check(
      'crickets are muffled indoors, and clearer with the sliding door open',
      levels.yard > levels.open + 1 &&
        levels.open > levels.closed + 4 &&
        Math.max(levels.closed, levels.deep) < levels.yard - 7,
      JSON.stringify(levels),
    );
    // Birds, in fast motion. Never the same rhythm twice.
    const bird = await page.evaluate(() => {
      const { world } = lab;
      const o = world.outdoors;
      const s = world.sounds;
      const play = s.play;
      const got = {};
      window.unreal = true; /* half an hour in one frame */
      const ear = V(-3.5, 19.5, 0.7);
      delete o.chirp;
      o.turn = 0;
      for (const when of ['early', 'day', 'night']) {
        const list = [];
        let t = 0;
        s.play = (name, at, rate, loud, veil) => {
          list.push([t, name, at.distanceTo(ear)]);
        };
        for (; t < 1800; t += 0.2) o.tick(0.2, ear, { loud: 1, clear: 1, far: 0 }, when, false);
        got[when] = list;
      }
      s.play = play;
      window.unreal = false;
      return got;
    });
    const per = n => bird[n].filter(b => b[1] !== 'cricket').length / 30;
    const kinds = new Set(bird.early.map(b => b[1]));
    const gaps = bird.early.slice(1).map((b, i) => b[0] - bird.early[i][0]);
    check(
      'birds call now and then',
      per('early') > per('day') * 1.3 && per('early') < 9 && per('day') > 0.8 && per('night') === 0,
      `${per('early').toFixed(1)} a minute early, ${per('day').toFixed(1)} by day, none at night`,
    );
    check(
      'birds are never in step',
      kinds.size >= 6 && new Set(gaps.map(g => Math.round(g))).size > 12,
      `${[...kinds].join(' ')}, ${Math.min(...gaps).toFixed(0)} to ${Math.max(...gaps).toFixed(0)} s between calls`,
    );
    check(
      'birds sit at a distance',
      bird.early.every(b => b[2] > 8 && b[2] < 42),
    );
    check(
      'crickets at night only',
      bird.night.length > 200 && !bird.early.some(b => b[1] === 'cricket'),
      `${(bird.night.length / 30).toFixed(0)} chirps a minute`,
    );
    await page.evaluate(() => {
      lab.world.day.setTime('early', true);
      alone();
    });
  }

  if (want('mower')) {
    await page.evaluate(() => {
      alone();
      lab.world.mower.hear = () => {};
      lab.world.sounds.hold('test mower', 'engine', V(-3, 24, 0.3), true);
      for (const c of lab.world.coolers) c.at.set(500, 0, 0);
    });
    await doors(false);
    const levels = {};
    const at = async (name, where) => {
      await stand(where);
      await nap(1000);
      levels[name] = (await page.evaluate(() => ear(500))).mean;
    };
    await at('yard', 'go-backyard');
    await at('far', 'go-front');
    await at('living', 'go-living');
    await at('family closed', [3, 9.4, 1.65]);
    await doors(true, '^family-slider');
    await at('family open', [3, 9.4, 1.65]);
    await at('living open', 'go-living');
    await doors(false);
    check(
      'a mower outside is heard in the living room',
      levels.living > -62 && levels.living < levels.yard - 10,
      JSON.stringify(levels),
    );
    check(
      'and clearer with an open door',
      levels['family open'] > levels['family closed'] + 3 && levels['living open'] >= levels.living,
    );
    await page.evaluate(() => lab.world.sounds.hold('test mower', 'engine', V(0, 0, 0), false));
  }

  if (want('guests')) {
    const s = await stretch('wood');
    await page.evaluate(() => {
      alone();
      lab.world.view.look(lab.camera.position);
    });
    const walkBy = far =>
      page.evaluate(
        async ([s, far]) => {
          const { world, player } = lab;
          const { crowd } = world;
          const was = crowd.update.bind(crowd);
          player.place(V(s.x - s.dy * far, s.y + s.dx * far, s.z + 1.65), V(s.x, s.y, s.z + 1));
          let t = 0;
          asked.length = 0;
          crowd.update = (dt, me, held) => {
            t += dt;
            const d = Math.min(t * 1.2, 3);
            const feet = V(s.x + s.dx * d, s.y + s.dy * d, s.z);
            was(
              dt,
              me,
              held,
              new Map([
                [
                  2,
                  {
                    feet,
                    yaw: Math.atan2(-s.dx, s.dy),
                    pitch: 0,
                    ahead: d < 3 ? 1.2 : 0,
                    side: 0,
                    pose: 'stand',
                    eye: 1.65,
                    held: '',
                    using: false,
                  },
                ],
              ]),
            );
          };
          const end = performance.now() + 6000;
          while (performance.now() < end && t < 2.6) {
            if (!crowd.others.get(2)?.person) t = 0;
            await new Promise(r => setTimeout(r, 30));
          }
          crowd.update = was;
          return asked.filter(a => /wood|rug|stairs/.test(a.name)).map(a => ({ ...a }));
        },
        [s, far],
      );
    const near = await walkBy(1.6);
    const away = await walkBy(30);
    check(
      'steps of another visitor',
      near.length >= 2 && near.length <= 9,
      `${near.length} steps in 2.6 s, ${near.map(a => a.name).join(' ')}`,
    );
    check('not from far away', away.length === 0, `${away.length}`);
  }

  if (want('mute')) {
    await page.evaluate(() => {
      alone(false);
      lab.world.sounds.hold('test', 'engine', lab.camera.position.clone(), true);
    });
    await nap(500);
    const on = (await page.evaluate(() => ear(300))).mean;
    await page.keyboard.press('KeyM');
    await nap(400);
    const off = (await page.evaluate(() => ear(500))).top;
    await page.keyboard.press('KeyM');
    await nap(400);
    const again = (await page.evaluate(() => ear(300))).mean;
    check('M silences everything', on > -40 && off < -100 && again > -40, `${on} dB, ${off} dB, ${again} dB`);
    await page.evaluate(() => lab.world.sounds.hold('test', 'engine', V(0, 0, 0), false));
    const most = await page.evaluate(async () => {
      const { sounds } = lab.world;
      let most = 0;
      alone();
      window.unreal = true;
      while (sounds.once.size) await new Promise(r => setTimeout(r, 50));
      for (let i = 0; i < 60; i++) {
        sounds.play('gravel', lab.camera.position);
        most = Math.max(most, sounds.once.size);
      }
      window.unreal = false;
      await new Promise(r => setTimeout(r, 900));
      return [most, sounds.once.size];
    });
    check('never more than 16 at a time, and all of them end', most[0] === 16 && most[1] === 0, most.join(', then '));
  }
} catch (e) {
  check('the test ran to its end', false, String(e.stack ?? e).slice(0, 700));
}
await close();
await server.close();
console.log(bad ? `${bad} checks failed` : 'all good');
process.exit(bad ? 1 : 0);
