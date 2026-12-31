// Visitors together: one real browser and four made-up visitors in the same house, through the real service on this computer.
//   node tools/together-test.mjs [--webgl] [picture folder]
import { address, args, browse, check, nap, run, service, stranger, until } from './stage.mjs';
import { readFileSync } from 'node:fs';
// a copy of the service that gives up a lost connection after 5 seconds instead of 20
const quit = await service(8794, { change: { 'visitors.ts': [['AWAY = 20_000', 'AWAY = 5_000']] } });
const cfg = JSON.parse(readFileSync('public/data/house/scene.json', 'utf8'));
const opening = cfg.opens.find(o => /shed/.test(o.id));
const other = cfg.opens.find(o => o !== opening && o.start === 0);
const seat = `${cfg.seats[0].item}#0`;
const free = `${cfg.seats.find(s => s.item !== cfg.seats[0].item && !s.lying).item}#0`;
const { page } = await browse('together', {
  haste: 4,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
const shot = async n => {
  if (args.dir) await page.screenshot({ path: `${args.dir}/${n}.png` });
};
const count = async () =>
  page.evaluate(() => ({ others: lab.link.others.size, who: lab.link.who, mown: lab.world.materials.cut.mown }));
await run(async () => {
  // Somebody was here before: a door is open, a seat is taken, and some grass is cut
  const a = await stranger('a');
  await nap(200);
  a.say('be', 0);
  a.say('set', opening.id, [1]);
  a.say('sit', seat);
  a.say('mow', -2, 14, 0, 1, -2, 14.5, 0, 0, -2, 15, 0, 0, -2, 15.5, 0, 0);
  a.say('at', 0, 0, -300, 0, 0, 0, 0, 0, 82, 0, 0);
  await page.goto(await address('&together'));
  await page.waitForSelector('#people:not([hidden])', { timeout: 60000 });
  check(
    'a character somebody is cannot be chosen',
    (await page.evaluate(() => [...document.querySelectorAll('#people button')].map(b => b.disabled).join())) ===
      'true,false,false,false',
  );
  await shot('choose');
  await page.click('#people button:nth-child(3)');
  check(
    'chosen while the house still loads',
    await until(() => a.last('taken')?.[1].includes(2)),
    JSON.stringify(a.last('taken')),
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => lab.rest);
  await page.waitForSelector('#enter:not([hidden])');
  await shot('ready');
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await nap(1500);
  check(
    'the door stands open',
    (await page.evaluate(id => lab.world.openings.find(o => o.cfg.id === id).t, opening.id)) === 1,
    opening.id,
  );
  check('the seat is taken', await page.evaluate(s => lab.world.taken(s), seat), seat);
  let c = await count();
  check('the grass is cut', c.mown > 0.5, c.mown?.toFixed(2));
  check('sees one other', c.others === 1);
  a.say('voice', 3, 'pageofa');
  await nap(400);
  check(
    'no voices without a relay: nothing about them shows, and nobody is asked for a microphone',
    a.last('voices')?.[1] === null &&
      (await page.evaluate(() => {
        const { can, mic, asking, does } = lab.voice.facts;
        return !can && !mic && !asking && !does && document.getElementById('voicerow').hidden;
      })),
  );
  const n = a.of('at').length;
  await page.keyboard.down('KeyW');
  await nap(1500);
  await page.keyboard.up('KeyW');
  await nap(300);
  const at = a.of('at');
  const rate = (at.length - n) / 1.8;
  check(
    'walking is told',
    at.length > n + 5 && rate < 11.5 * 4,
    `${rate.toFixed(1)} a second, ${JSON.stringify(at.at(-1))}`,
  );
  await nap(400);
  const still = a.of('at').length;
  await nap(1500);
  check('nothing is sent while standing still', a.of('at').length === still);
  a.say('set', other.id, [1]);
  check(
    'a door opened by somebody else opens here',
    await until(() => page.evaluate(id => lab.world.openings.find(o => o.cfg.id === id).t === 1, other.id)),
    other.id,
  );
  check('and is not sent back', !a.of('set').some(m => m[1] === other.id));
  await page.evaluate(id => {
    lab.world.openings.find(o => o.cfg.id === id).target = 0;
  }, other.id);
  check(
    'a door closed here closes there',
    await until(() => a.of('set').some(m => m[1] === other.id && m[2][0] === 0)),
  );
  const shade = cfg.opens.find(o => o.cover);
  if (shade) {
    a.say('set', shade.id, [1]);
    check(
      'a shade lowered by somebody else comes down here',
      await until(() => page.evaluate(id => lab.world.openings.find(o => o.cfg.id === id).t === 1, shade.id)),
      shade.id,
    );
    await page.evaluate(id => {
      lab.world.openings.find(o => o.cfg.id === id).target = 0;
    }, shade.id);
    check('a shade raised here is told', await until(() => a.of('set').some(m => m[1] === shade.id && m[2][0] === 0)));
  }
  // An overhead door that somebody else closes goes back up above the visitor here, and they hear about it
  const lift = cfg.opens.find(o => o.returns);
  const spot = await page.evaluate(() => [lab.camera.position.toArray(), lab.player.yaw]);
  a.say('set', lift.id, [1]);
  check(
    'a garage door opened by somebody else runs up here',
    await until(() => page.evaluate(id => lab.world.openings.find(o => o.cfg.id === id).t === 1, lift.id), 30),
    lift.id,
  );
  await page.evaluate(id => {
    const { x } = lab.world.objects
      .get(lab.world.cfg.opens.find(o => o.id === id).parts[0].object)
      .getWorldPosition(new lab.THREE.Vector3());
    const V = lab.THREE.Vector3;
    lab.player.place(new V(x, 1.47, 0.05), new V(x, 1.4, -4));
  }, lift.id);
  const told = a.of('set').length;
  a.say('set', lift.id, [0]);
  check(
    'and goes back up above a visitor, for everybody',
    await until(
      () =>
        a
          .of('set')
          .slice(told)
          .some(m => m[1] === lift.id && m[2][0] === 1),
      30,
    ),
  );
  await page.evaluate(([p, yaw]) => {
    const V = lab.THREE.Vector3;
    const v = new V(...p);
    lab.player.place(v, v.clone().add(new V(-Math.sin(yaw), 0, -Math.cos(yaw))));
  }, spot);
  a.say('set', lift.id, [0]);
  await page.evaluate(id => {
    const [item] = id.split('#');
    const s = lab.world.cfg.seats.find(q => q.item === item);
    const T = lab.THREE;
    const t = p => new T.Vector3(p[0], p[2], -p[1]);
    window.hold = lab.world.holds.get(id);
    window.hold(true);
    lab.world.sit({ id, eye: t(s.eye), way: t([...s.way, 0]), stand: t(s.stand), lying: s.lying }, () =>
      window.hold(false),
    );
  }, free);
  check('sitting down is told', await until(() => a.last('sit')?.[2] === free), JSON.stringify(a.last('sit')));
  a.say('sit', free);
  check('nobody else gets that seat', await until(() => a.last('no')?.[1] === 'sit'));
  await until(() => page.evaluate(() => lab.player.settled), 20);
  await page.keyboard.down('KeyW');
  await until(() => page.evaluate(() => !lab.player.seated), 20);
  await page.keyboard.up('KeyW');
  check(
    'getting up is told',
    await until(() => a.last('sit')?.[2] === ''),
    JSON.stringify(
      await page.evaluate(() => [lab.link.on, lab.link.who, lab.link.tries, lab.player.seated, lab.player.settled]),
    ),
  );
  // A swing that somebody else is on swings here too, with them on it. Then this visitor swings, and the others hear about it once in a while
  {
    const q = cfg.seats.find(s => /swing-belt/.test(s.item));
    const id = `${q.item}#0`;
    const name = `swing:${q.swing}`;
    const at = [q.eye[0], q.stand[2], -q.eye[1]].map(v => Math.round(v * 100));
    const yaw = Math.round(Math.atan2(-q.way[0], q.way[1]) * 500);
    a.say('sit', id);
    a.say('at', ...at, yaw, 0, 0, 0, 4, 62, 0, 0);
    await nap(1500);
    a.say('set', name, [0, 0, 2, 0]);
    const far = () =>
      page.evaluate(n => {
        const s = lab.world.swings.all.find(s => s.name === n);
        const p = lab.world.crowd.everybody().find(p => p.root.name.endsWith('-a'))?.root;
        const low = lab.THREE.Vector3;
        if (!p) return null;
        const hips = p.getObjectByName('hips').getWorldPosition(new low());
        const rest = hips.clone().applyMatrix4(s.motion.clone().invert());
        const e = s.seats[0].seat.eye;
        return [s.high * 57.3, hips.distanceTo(rest), Math.hypot(rest.x - e.x, rest.z - e.z)];
      }, q.swing);
    let most = [0, 0, 0];
    check(
      'somebody else swings here too, and stays on the seat',
      (await until(async () => {
        const v = await far();
        if (v) most = most.map((m, i) => Math.max(m, v[i]));
        return most[0] > 30 && most[1] > 0.4;
      }, 8)) && most[2] < 0.3,
      most.map(v => v.toFixed(2)).join(' '),
    );
    a.say('sit', '');
    a.say('at', 0, 0, -300, 0, 0, 0, 0, 0, 82, 0, 0);
    const mine = cfg.seats.find(s => /swing-plank/.test(s.item));
    const told = () => a.of('set').filter(m => m[1] === `swing:${mine.swing}`);
    await page.evaluate(n => {
      const w = lab.world;
      const s = w.swings.all.find(s => s.name === n);
      w.sit(s.seats[0].seat);
    }, mine.swing);
    await until(() => page.evaluate(() => lab.player.settled), 20);
    await page.keyboard.down('KeyW');
    await nap(1200);
    await page.keyboard.up('KeyW');
    await nap(400);
    check(
      'swinging is told, but seldom',
      told().length >= 3 && told().length < 14 && (await page.evaluate(() => lab.player.seated)),
      `${told().length} messages, ${JSON.stringify(told().at(-1))}`,
    );
    await page.keyboard.press('KeyQ');
    check('Q gets off', await until(() => page.evaluate(() => !lab.player.seated && !lab.world.swings.on), 20));
  }
  // The mower, driven by somebody else and then here
  const pose = await page.evaluate(() => lab.world.mower.pose);
  a.say('sit', cfg.mower.item);
  const moved = [...pose];
  moved[0] = -3;
  moved[2] = -15;
  for (let i = 0; i < 6; i++) {
    moved[2] -= 0.2;
    a.say('set', 'mower', moved);
    await nap(100);
  }
  await until(() => page.evaluate(() => Math.abs(lab.world.mower.pose[2] + 16.2) < 0.1), 20);
  check(
    'the mower drives by',
    await page.evaluate(() => {
      const p = lab.world.mower.pose;
      return Math.hypot(p[0] + 3, p[2] + 16.2) < 0.3 && lab.world.mower.driven;
    }),
    JSON.stringify(
      await page.evaluate(() => [
        lab.world.mower.pose.map(v => +v.toFixed(2)),
        lab.world.mower.driven,
        [...lab.share.sitting],
        lab.world.holds.has(lab.world.cfg.mower.item),
      ]),
    ) + JSON.stringify(a.of('no')),
  );
  a.say('sit', '');
  await until(() => page.evaluate(() => !lab.world.mower.driven));
  await page.evaluate(() => {
    const m = lab.world.mower;
    m.mount();
    lab.world.sit(m.seat, () => m.dismount());
  });
  await until(() => page.evaluate(() => lab.player.settled && lab.world.mower.since > 1), 20);
  await page.keyboard.down('KeyW');
  await until(() => page.evaluate(() => lab.world.materials.cut.mown > 6), 40);
  await page.keyboard.up('KeyW');
  await nap(400);
  check(
    'driving is told',
    a.last('sit')?.[2] === cfg.mower.item && a.of('set').filter(m => m[1] === 'mower').length > 10,
    `${a.of('set').filter(m => m[1] === 'mower').length} messages`,
  );
  check('mowing is told', a.of('mow').length > 3, `${a.of('mow').length} messages`);
  await shot('mower');
  await page.keyboard.press('KeyE');
  await nap(1500);
  // Things in the hand and on tables are the same for everybody
  const things = await page.evaluate(() => {
    const t = lab.world.carry.things;
    const d = t.filter(t => t.cfg.kind === 'drink');
    const r = t.find(t => t.cfg.kind === 'remote');
    return { remote: r.cfg.item, can: d[0].cfg.item, second: d[1].cfg.item };
  });
  const word = id =>
    a
      .of('set')
      .filter(m => m[1] === `thing:${id}`)
      .at(-1)?.[2];
  const thing = id =>
    page.evaluate(id => {
      const { carry } = lab.world;
      const t = carry.things.find(t => t.cfg.item === id);
      const p = t.root.getWorldPosition(new lab.THREE.Vector3());
      return {
        at: p.toArray(),
        holder: t.holder,
        home: !t.put && t.holder < 0 && t !== carry.held,
        visible: t.root.visible,
        zones: t.meshes[0].userData.spot?.zones,
      };
    }, id);
  await page.evaluate(id => {
    const { carry } = lab.world;
    carry.take(carry.things.find(t => t.cfg.item === id));
  }, things.remote);
  check(
    'taking a remote is told',
    await until(() => word(things.remote)?.[0] === 2),
    JSON.stringify(word(things.remote)),
  );
  const table = await page.evaluate(() => {
    const { world: w, THREE } = lab;
    const s = w.cfg.seats.find(s => /dining-chair/.test(s.item)) ?? w.cfg.seats[0];
    const ray = new THREE.Ray();
    const out = [];
    for (let r = 0.3; r < 1.4; r += 0.1) {
      ray.origin.set(s.eye[0] + s.way[0] * r, 1.6, -(s.eye[1] + s.way[1] * r));
      ray.direction.set(0, -1, 0);
      const h = w.picker.aim(ray, 1.2);
      if (h && h.point.y > 0.6 && h.point.y < 0.9) out.push(h.point.toArray());
    }
    return out[out.length >> 1];
  });
  await page.evaluate(p => {
    const { world: w, THREE } = lab;
    const at = new THREE.Vector3(...p);
    w.carry.put({ point: at, yaw: 0.4, parent: w.putting.holder(at) });
  }, table);
  check(
    'and where it is put down',
    await until(() => {
      const v = word(things.remote);
      return v?.[0] === 1 && Math.hypot(v[1] - table[0], v[3] - table[2]) < 0.01;
    }),
    JSON.stringify(word(things.remote)),
  );
  a.say('set', `thing:${things.can}`, [1, table[0] + 0.2, table[1], table[2], 0, 0, 0]);
  check(
    'a can that somebody put down stands there',
    await until(async () => {
      const t = await thing(things.can);
      return (
        Math.hypot(t.at[0] - table[0] - 0.2, t.at[2] - table[2]) < 0.05 &&
        t.visible &&
        !/kitchen|outside/.test(t.zones?.join())
      );
    }),
    JSON.stringify(await thing(things.can)),
  );
  a.say('set', `thing:${things.can}`, [0, 0, 0, 0, 0, 0, 0]);
  check('and goes back when they put it back', await until(async () => (await thing(things.can)).home));
  // Fires, the grill, and what is on the tray are the same for everybody
  for (const n of ['family-fire', 'deck-fire-pit']) {
    const on = () => page.evaluate(n => lab.world.day.lamps.get(n).on, n);
    a.say('set', `fire:${n}`, [1]);
    check(`${n} lit by somebody burns here`, await until(on));
    await page.evaluate(n => lab.world.day.choose(n, false), n);
    check(
      'and put out here goes out there',
      await until(() => a.of('set').some(m => m[1] === `fire:${n}` && m[2][0] === 0)),
    );
  }
  {
    const patty = () =>
      page.evaluate(() => {
        const t = lab.world.carry.things.find(t => t.cfg.kind === 'patty');
        return [t.state, t.parts.some(p => p.object.visible)];
      });
    a.say('set', 'grill', [1, 0]);
    check(
      'a patty somebody put on the grill lies there',
      await until(async () => (await patty()).join() === '1,true'),
      JSON.stringify(await patty()),
    );
    a.say('set', 'grill', [0, 0]);
    check('and is gone again', await until(async () => !(await patty())[1]));
    const pack = await page.evaluate(() => lab.world.carry.things.find(t => t.cfg.kind === 'pack').cfg.item);
    a.say('set', `thing:${pack}`, [5, 0, 0, 0, 0, 0, 0, 0]);
    check(
      'food lies on the tray',
      await until(() =>
        page.evaluate(i => lab.world.carry.things.find(t => t.cfg.item === i).on?.cfg.kind === 'tray', pack),
      ),
    );
    a.say('set', `thing:${pack}`, [0, 0, 0, 0, 0, 0, 0, 0]);
    check(
      'and is put back',
      await until(() => page.evaluate(i => !lab.world.carry.things.find(t => t.cfg.item === i).on, pack)),
    );
    const burger = await page.evaluate(() => lab.world.carry.things.find(t => t.cfg.kind === 'burger').cfg.item);
    const seen = () =>
      page.evaluate(i => {
        const t = lab.world.carry.things.find(t => t.cfg.item === i);
        return [t.root.visible, t.used, t.state];
      }, burger);
    a.say('set', `thing:${burger}`, [1, table[0] + 0.2, table[1], table[2], 0, 2, 0, 1]);
    check(
      'a bitten burger that somebody put down is seen',
      await until(async () => (await seen()).join() === 'true,2,1'),
      JSON.stringify(await seen()),
    );
    a.say('set', `thing:${burger}`, [0, 0, 0, 0, 0, 0, 0, 0]);
    check('and it is gone when eaten', await until(async () => !(await seen())[0]));
  }
  {
    const n = a.of('set').filter(m => m[1] === 'mower').length;
    const p = await page.evaluate(() => {
      const m = lab.world.mower;
      m.pull();
      return [m.towed, m.pose];
    });
    await nap(2600);
    const all = a.of('set').filter(m => m[1] === 'mower');
    const q = all.at(-1)[2];
    const here = await page.evaluate(() => lab.world.mower.pose);
    check(
      'pulling the mower free is told',
      p[0] && all.length > n + 5 && Math.hypot(q[0] - here[0], q[2] - here[2]) < 0.05,
      `${all.length - n} messages`,
    );
  }
  // The vacuum in somebody else's hands, the clean strip they leave, and then in ours
  {
    const tool = () =>
      page.evaluate(() => {
        const t = lab.world.tools.find(t => t.cfg.kind === 'vacuum');
        const p = t.meshes[0].getWorldPosition(new lab.THREE.Vector3());
        return { holder: t.holder, x: p.x, z: p.z, clean: lab.world.grime.cuts.floors.mown };
      });
    const was = await tool();
    const HELD = 15;
    a.say('set', 'tool:vacuum', [1, 0, 1]);
    for (let i = 0; i < 8; i++) {
      a.say('at', -150, 81, -750 - i * 10, 0, -90, 0, 0, 0, 82, HELD, 0);
      await nap(100);
    }
    a.say('strip', 'floors', -1.5, 8.6, 3.14, 1, -1.5, 9, 3.14, 0, -1.5, 9.4, 3.14, 0);
    check(
      'a vacuum that somebody took goes along with them',
      await until(async () => {
        const t = await tool();
        return t.holder === 0 && Math.hypot(t.x + 1.5, t.z + 9.2) < 1;
      }),
      JSON.stringify(await tool()),
    );
    check('and the floor behind it is clean', await until(async () => (await tool()).clean > was.clean + 0.1));
    a.say('set', 'tool:vacuum', [0]);
    check(
      'it goes back to its stand',
      await until(async () => {
        const t = await tool();
        return t.holder < 0 && Math.hypot(t.x - was.x, t.z - was.z) < 0.05;
      }),
    );
    await page.evaluate(() => {
      const V = lab.THREE.Vector3;
      const t = lab.world.tools.find(t => t.cfg.kind === 'vacuum');
      lab.player.place(new V(-2.5, 2.462, -7), new V(-2.5, 1.2, -9));
      t.take();
    });
    check(
      'taking it is told',
      await until(() => {
        const m = a
          .of('set')
          .filter(m => m[1] === 'tool:vacuum')
          .at(-1);
        return m?.[2][0] === 1 && m[2][1] === 2;
      }),
    );
    await page.keyboard.down('KeyW');
    await until(() => a.of('strip').length > 1);
    await page.keyboard.up('KeyW');
    check(
      'and so is what gets clean',
      a.of('strip').some(m => m[1] === 'floors' && m.length > 5),
      JSON.stringify(a.last('strip')),
    );
    await page.keyboard.press('KeyQ');
    check(
      'Q lays it down right there',
      await until(
        () =>
          a
            .of('set')
            .filter(m => m[1] === 'tool:vacuum')
            .at(-1)?.[2][0] === 2,
      ),
    );
  }
  // The pressure washer: wheeled along by somebody else, set up, and back in the shed when they leave it
  {
    const tool = () =>
      page.evaluate(() => {
        const t = lab.world.tools.find(t => t.cfg.kind === 'washer');
        const p = t.unit.g.position;
        return { holder: t.holder, x: p.x, z: p.z, hose: t.hose.mesh.visible };
      });
    const was = await tool();
    const go = (x, z, yaw) => a.say('at', x, -36, z, yaw, -60, 0, 0, 0, 82, 16, 0);
    const near = (t, x, z) => Math.hypot(t.x - x, t.z - z) < 0.3;
    a.say('set', 'tool:washer', [1, 0, 0]);
    for (let i = 0; i < 6; i++) {
      go(-600, 300 + i * 20, 1571);
      await nap(100);
    }
    check(
      'a pressure washer is wheeled ahead of whoever has it',
      await until(async () => {
        const t = await tool();
        return t.holder === 0 && near(t, -6, 4.8);
      }),
      JSON.stringify(await tool()),
    );
    a.say('set', 'tool:washer', [1, 0, 1, 1, -6, -4, -0.35, 0]);
    go(-450, 700, 1571);
    check(
      'it stays where they set it up, with the hose',
      await until(async () => {
        const t = await tool();
        return t.hose && near(t, -6, 4);
      }),
      JSON.stringify(await tool()),
    );
    a.say('set', 'tool:washer', [0]);
    check(
      'and it goes back to the shed',
      await until(async () => {
        const t = await tool();
        return t.holder < 0 && !t.hose && near(t, was.x, was.z);
      }),
      JSON.stringify(await tool()),
    );
  }
  // The ladder: carried, put up, and climbed by somebody else, and then taken here
  {
    const ladder = cfg.ladder.item;
    const go = (x, y, z, yaw, pose = 0, held = 0, ahead = 0) =>
      a.say('at', ...[x, y, z, yaw].map(v => Math.round(v * 100)), 0, Math.round(ahead * 100), 0, pose, 165, held, 0);
    const up = [2, -6.9, -0.253, 1.206, 0, 0.253, 0.915];
    const look = (at, to) =>
      page.evaluate(
        ([p, q]) => {
          const V = lab.THREE.Vector3;
          lab.player.place(new V(...p), new V(...q));
        },
        [at, to],
      );
    const says = () => page.evaluate(() => document.getElementById('prompt').textContent);
    const state = () =>
      page.evaluate(() => {
        const l = lab.world.ladder;
        const p = l.root.position;
        return { mode: l.mode, holder: l.holder, at: [p.x, p.y, p.z], busy: l.busy, crowded: l.crowded };
      });
    a.say('set', 'ladder', [1, 0]);
    go(-6.5, -0.3, 5.5, 0, 0, 13);
    await look([-4.6, 1.4, 3.4], [-6.5, 0.8, 5]);
    check(
      'a ladder that somebody carries goes along',
      await until(async () => {
        const l = await state();
        return l.holder === 0 && Math.hypot(l.at[0] + 6.1, l.at[2] - 5.5) < 2.2;
      }),
      JSON.stringify(await state()),
    );
    for (let i = 0; i < 12; i++) {
      go(-6.5, -0.3, 5.5 - i * 0.12, 0, 0, 4, 1.2);
      await nap(100);
    }
    go(-6.5, -0.3, 4.1, 0, 0, 4);
    await nap(500);
    await shot('ladder-carried');
    a.say('set', 'ladder', up);
    go(-6.9, -0.27, 2.1, 0);
    check(
      'and stands where they lean it',
      await until(async () => {
        const l = await state();
        return l.mode === 2 && Math.hypot(l.at[0] + 6.9, l.at[2] - 1.206) < 0.01;
      }),
      JSON.stringify(await state()),
    );
    a.say('sit', ladder);
    await look([-5.4, 1.4, 3], [-6.9, 1.4, 1]);
    for (let i = 0; i <= 14; i++) {
      go(-6.9, 0.05 + i * 0.085, 1.35 - i * 0.022, 0, 6);
      await nap(100);
      if (i === 7) await shot('ladder-climbing-1');
    }
    await nap(300);
    await shot('ladder-climbing-2');
    await look([-6.9, 1.4, 2.7], [-6.9, 1.2, 1.2]);
    check(
      'nobody else climbs at the same time',
      await until(async () => /Somebody is on the ladder/.test(await says())),
      await says(),
    );
    a.say('sit', '');
    go(-6.9, 3.05, -1.2, 0);
    check(
      'while somebody is on the roof the ladder stays',
      await until(async () => {
        const t = await says();
        return /Climb up/.test(t) && !/Take the ladder/.test(t);
      }),
      await says(),
    );
    await look([-6.4, 1.4, 5.5], [-6.9, 2.6, 0]);
    await nap(500);
    await shot('ladder-roof');
    go(-6.5, -0.3, 5, 0);
    await look([-6.9, 1.4, 2.7], [-6.9, 1.2, 1.2]);
    check('then it can be taken', await until(async () => /Take the ladder/.test(await says())), await says());
    await page.keyboard.press('KeyF');
    check(
      'taking it is told',
      await until(() => {
        const m = a
          .of('set')
          .filter(m => m[1] === 'ladder')
          .at(-1)?.[2];
        return m?.[0] === 1 && m[1] === 2;
      }),
      JSON.stringify(
        a
          .of('set')
          .filter(m => m[1] === 'ladder')
          .at(-1),
      ),
    );
    await nap(600);
    await page.keyboard.press('KeyQ');
    check(
      'and laying it down',
      await until(
        () =>
          a
            .of('set')
            .filter(m => m[1] === 'ladder')
            .at(-1)?.[2][0] === 3,
      ),
      JSON.stringify(
        a
          .of('set')
          .filter(m => m[1] === 'ladder')
          .at(-1),
      ),
    );
  }
  // The piano, played by somebody else and then here
  {
    await page.evaluate(
      async p => {
        const T = lab.THREE;
        const s = lab.world.cfg.seats.find(q => q.item === 'piano-bench');
        const eye = new T.Vector3(s.eye[0], s.eye[2], -s.eye[1]);
        const way = new T.Vector3(s.way[0], 0, -s.way[1]);
        await lab.world.loading.visit(eye);
        const at = eye.clone().addScaledVector(way, -0.9);
        at.x += way.z * 0.9;
        at.z -= way.x * 0.9;
        at.y = p + 1.65;
        const to = eye.clone().addScaledVector(way, 0.4);
        to.y -= 0.35;
        lab.player.place(at, to);
        window.bench = { eye: eye.toArray(), way: [way.x, way.z] };
      },
      cfg.seats.find(q => q.item === 'piano-bench').stand[2],
    );
    const { eye, way } = await page.evaluate(() => window.bench);
    const floor = cfg.seats.find(q => q.item === 'piano-bench').stand[2];
    const yaw = Math.round(Math.atan2(-way[0], -way[1]) * 100);
    a.say('sit', 'piano-bench#0');
    a.say(
      'at',
      Math.round(eye[0] * 100),
      Math.round(floor * 100),
      Math.round(eye[2] * 100),
      yaw,
      0,
      0,
      0,
      1,
      Math.round((eye[1] - floor) * 100),
      0,
      0,
    );
    a.say('set', 'piano', [1, 1, 20]);
    check(
      'the piano plays when somebody else plays it',
      await until(
        () =>
          page.evaluate(() => {
            const p = lab.world.recital.piano;
            return !!p && p.playing && p.state.song === 1 && p.time > 21 && p.state.there === 0;
          }),
        15,
      ),
      JSON.stringify(
        await page.evaluate(
          () => lab.world.recital.piano && [lab.world.recital.piano.playing, lab.world.recital.piano.time],
        ),
      ),
    );
    await nap(1500);
    await shot('piano');
    check(
      'and their hands are at the keys',
      await page.evaluate(() => {
        const w = lab.world.recital.piano.wrists();
        return w?.length === 2 && w.every(v => v.y > 0.7);
      }),
      JSON.stringify(
        await page.evaluate(() => lab.world.recital.piano.wrists()?.map(v => v.toArray().map(n => +n.toFixed(2)))),
      ),
    );
    a.say('sit', '');
    check('and stops when they get up', await until(() => page.evaluate(() => !lab.world.recital.piano.playing)));
    await page.evaluate(() => {
      const T = lab.THREE;
      const s = lab.world.cfg.seats.find(q => q.item === 'piano-bench');
      const t = p => new T.Vector3(p[0], p[2], -p[1]);
      const id = 'piano-bench#0';
      const hold = lab.world.holds.get(id);
      hold(true);
      lab.world.sit({ id, eye: t(s.eye), way: t([...s.way, 0]), stand: t(s.stand), lying: false }, () => hold(false));
    });
    await until(() => page.evaluate(() => lab.player.settled && lab.world.recital.piano.mine), 20);
    await page.evaluate(() => lab.world.recital.piano.action.use());
    check(
      'playing here is told',
      await until(() => a.of('set').some(m => m[1] === 'piano' && m[2][0] === 1 && m[2][1] === 1)),
    );
    await nap(2500);
    check(
      'but not often',
      a.of('set').filter(m => m[1] === 'piano').length <= 4,
      `${a.of('set').filter(m => m[1] === 'piano').length} messages`,
    );
    await page.keyboard.down('KeyS');
    await until(() => page.evaluate(() => !lab.player.seated), 20);
    await page.keyboard.up('KeyS');
    check(
      'and stopping too',
      await until(
        () =>
          a
            .of('set')
            .filter(m => m[1] === 'piano')
            .at(-1)?.[2][1] === 0,
      ),
      JSON.stringify(
        a
          .of('set')
          .filter(m => m[1] === 'piano')
          .at(-1),
      ),
    );
  }
  // A full house and the line
  const rest = [];
  for (const k of [1, 3]) {
    const v = await stranger(`r${k}`);
    await nap(150);
    v.say('be', k);
    rest.push(v);
  }
  const late = await stranger('late');
  await nap(300);
  check('the fifth waits', JSON.stringify(late.last('line')) === '["line",1]');
  rest[1].say('be', 2);
  check('one character, one person', await until(() => rest[1].last('no')?.[1] === 'be'));
  await page.evaluate(() => lab.door.warn(60));
  await shot('warned');
  check('asks who does nothing', await page.evaluate(() => !document.getElementById('still').hidden));
  await page.mouse.move(300, 300);
  await page.mouse.move(320, 310);
  check('and is glad about any sign', await page.evaluate(() => document.getElementById('still').hidden));
  await page.evaluate(() => lab.door.line(2));
  await page.evaluate(() => document.getElementById('start').classList.remove('gone'));
  await nap(700);
  await shot('line');
  check('who waits can look around alone', await page.isVisible('#tour'));
  await page.evaluate(() => {
    lab.door.in([0, 1, 3], 2);
    document.getElementById('start').classList.add('gone');
  });
  rest[0].say('at', 0, 0, -300, 0, 0, 0, 0, 0, 82, 1, 0);
  rest[0].say('set', `thing:${things.second}`, [2, 1, 0, 0, 0, 0, 0]);
  check(
    'somebody has a can',
    await until(async () => (await thing(things.second)).holder === 1),
    JSON.stringify(await thing(things.second)),
  );
  rest[0].close();
  check('somebody left, and the next gets in', await until(() => late.last('in'), 25));
  check('everyone hears who left', await until(() => page.evaluate(() => !lab.link.others.has(1))));
  check(
    'and what they held is back in its place',
    await until(async () => (await thing(things.second)).home, 12),
    JSON.stringify(await thing(things.second)),
  );
  await quit();
  await nap(1500);
  check(
    'goes on alone without the service',
    await page.evaluate(() => !lab.link.on && lab.link.others.size === 0 && !lab.world.mower.driven),
  );
  await page.keyboard.down('KeyS');
  await nap(500);
  await page.keyboard.up('KeyS');
  await page.evaluate(() => lab.door.out('idle'));
  await nap(700);
  await shot('out');
});
