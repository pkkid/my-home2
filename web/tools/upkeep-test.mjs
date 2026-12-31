// The small chores: lint, grill, porch, drinks fridge, bulb, hinge, and aquariums, and what only does the visitor good: coffee, teeth, the elliptical, and the 3D printer. Each is done once, the way a visitor does it.
//   node tools/test.mjs upkeep     PARTS=lint,grill,... does only these, PICTURES=<folder> takes pictures on the way
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const only = process.env.PARTS?.split(',');
const dir = process.env.PICTURES;
if (dir) mkdirSync(dir, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({
  width: 1280,
  height: 720,
  webgpu: !webgl,
  args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'],
});
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
  return ok;
};
page.on('pageerror', e => check('page error', false, String(e.stack || e.message || e.name || e).slice(0, 500)));
page.on('console', m => {
  if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 300));
});
const wait = s => page.evaluate(t => lab.step(t), s);
const prompt = () =>
  page.evaluate(() => {
    const p = document.getElementById('prompt');
    return p.classList.contains('on') ? p.textContent : '';
  });
const shot = async n => {
  if (!dir) return;
  await page.evaluate(() => {
    for (let i = 0; i < 4; i++) lab.step(0.001);
  });
  await page.screenshot({ path: `${dir}/${n}.png` });
};
/** Puts the visitor on the floor at a spot, in house coordinates, looking at another. */
const stand = (x, y, z, to) =>
  page.evaluate(
    ([x, y, z, to]) => {
      const V = (x, y, z) => new lab.THREE.Vector3(x, z, -y);
      lab.player.place(V(x, y, z + 1.65), V(...to));
      lab.step(0.3);
      lab.player.place(lab.player.camera.position.clone(), V(...to));
      lab.step(0.05);
    },
    [x, y, z, to],
  );
const press = async (fits, name) => {
  const t = await prompt();
  check(name, fits.test(t), `"${t}"`);
  await page.keyboard.press('KeyE');
};
const set = told =>
  page.evaluate(t => {
    lab.chores.hear(t);
    lab.step(0.1);
  }, told);
const done = async id => {
  const s = await page.evaluate(i => lab.chores.state(i), id);
  check(`${id} is done`, s[1] === 2 && s[0] === 1, s.join());
};
const take = item =>
  page.evaluate(i => {
    const { carry } = lab.world;
    if (carry.held) carry.put(null);
    const t = carry.things.find(t => t.cfg.item === i);
    carry.take(t);
    lab.step(0.5);
    return t.cfg.kind;
  }, item);
const drop = () =>
  page.evaluate(() => {
    lab.world.carry.put(null);
    lab.step(0.1);
  });
const door = (id, on) =>
  page.evaluate(
    ([i, on]) => {
      lab.world.openings.find(o => o.cfg.id === i).target = on;
      lab.step(1.2);
    },
    [id, on],
  );

const parts = {
  async lint() {
    await set({ lint: [0, 0] });
    await door('laundry-dryer/dryer', 1);
    await stand(6.55, 7.72, 0, [5.75, 7.697, 0.42]);
    await shot('lint-before');
    await press(/lint screen/, 'the lint screen is offered');
    await wait(1.35);
    await shot('lint-up');
    await wait(0.5);
    await shot('lint-wipe');
    await wait(3.5);
    await done('lint');
    await shot('lint-after');
    await door('laundry-dryer/dryer', 0);
  },
  async grill() {
    await set({ grill: [0, 0] });
    await stand(9.05, 10.1, 0, [10.0, 10.3, 0.7]);
    await shot('grill-brush');
    await take('grill-brush');
    await shot('grill-held');
    await stand(9.2, 10.1, 0, [10.0, 10.08, 0.9]);
    await press(/Scrub/, 'the grate can be scrubbed');
    await wait(2.4);
    // To and fro along the bars, from one side to the other. The first column is far from the last, so the crust there must still lie after a third of it.
    const scrub = columns =>
      page.evaluate(cs => {
        const c = lab.world.closeup;
        for (const x of cs) {
          c.slide((x === cs[0] ? -2 : 0.055) * innerHeight, 0);
          if (x === cs[0]) {
            lab.step(0.2);
            c.slide(x * innerHeight, 0);
          }
          for (let k = 0; k < 4 && c.busy; k++)
            for (let j = 0; j < 6; j++) {
              c.slide(0, (k % 2 ? 1 : -1) * 0.17 * innerHeight);
              lab.step(0.08);
            }
        }
        lab.step(1.6);
      }, columns);
    const range = (a, b) => Array.from({ length: b - a }, (_, i) => (a + i) * 0.055);
    await scrub(range(0, 5));
    const half = await page.evaluate(() => lab.chores.state('grill'));
    check('only where the brush was', half[1] === 1 && half[0] > 0.08 && half[0] < 0.6, half.join());
    await shot('grill-half');
    for (let i = 0; i < 5 && (await page.evaluate(() => lab.world.closeup.busy)); i++) await scrub(range(0, 20));
    await wait(2.5);
    await done('grill');
    await shot('grill-after');
    await drop();
    await door('grill/grill', 0);
  },
  async porch() {
    await set({ porch: [0, 0, 1, 1, 1, 1, 1] });
    await door('closet-foyer-right-door', 1);
    await stand(0.45, 0.75, 0, [1.235, 0.34, 0.75]);
    await wait(1.5);
    await shot('broom-home');
    await door('closet-foyer-right-door', 0);
    await take('broom');
    await stand(-0.1, -0.35, -0.2, [-0.3, -1.6, -0.2]);
    await shot('porch-held');
    await press(/Sweep/, 'the leaves can be swept');
    await wait(1.15);
    await shot('porch-sweep');
    await wait(1.4);
    await shot('porch-sweep-2');
    await wait(3);
    check('one heap is gone', await page.evaluate(() => lab.chores.state('porch')[4] === 0));
    await page.evaluate(() => {
      const c = lab.chores;
      c.hear({ porch: [0.8, 1, 0, 0, 0, 0, 1] });
    });
    await page.waitForTimeout(700);
    await wait(0.3);
    await stand(0.95, -0.7, -0.2, [1.1, -1.7, -0.2]);
    await press(/Sweep/, 'and the last one');
    await wait(5);
    await done('porch');
    await drop();
  },
  async sodas() {
    await page.evaluate(() => {
      for (const t of lab.world.carry.things)
        if (/^soda-\d$/.test(t.cfg.item) && !lab.world.carry.things.some(q => q.cfg.item === 'soda-12'))
          t.cfg.item = { 'soda-1': 'soda-12', 'soda-2': 'soda-9', 'soda-3': 'soda-11' }[t.cfg.item] ?? t.cfg.item;
    });
    await set({ sodas: [0, 0, 10] });
    await stand(-3.88, 4.5, -0.18, [-3.88, 5.6, 0.16]);
    await shot('sodas-case');
    await take('soda-case');
    await shot('sodas-held');
    await door('kitchen-beverage-fridge/beverage fridge', 1);
    await stand(4.95, 4.75, 0, [5.18, 5.8, 0.62]);
    await shot('sodas-missing');
    await press(/Put the cans in/, 'the cans can go in');
    await wait(1.0);
    await shot('sodas-fill');
    await wait(9);
    await done('sodas');
    await shot('sodas-after');
    await drop();
    await door('kitchen-beverage-fridge/beverage fridge', 0);
  },
  async bulb() {
    const lamp = 'living-floor-lamp';
    const level = () => page.evaluate(l => lab.world.day.lamps.get(l).level, lamp);
    await page.evaluate(l => {
      lab.world.day.setLamp(l, true);
      lab.step(11);
    }, lamp);
    await set({ bulb: [0, 0, 0] });
    const seen = [];
    for (let i = 0; i < 24; i++) {
      await wait(0.15);
      seen.push(await level());
    }
    check(
      'the lamp flickers',
      seen.some(v => v < 0.2) && seen.some((v, i) => i && v > seen[i - 1] + 0.3),
      seen.map(v => v.toFixed(1)).join(' '),
    );
    await wait(0.6);
    check('and then stays dark', (await level()) === 0);
    await stand(-2.1, 1.2, -0.18, [-2.2, 0.32, 0.6]);
    await shot('bulb-box');
    await take('light-bulb');
    const at = await page.evaluate(l => {
      const p = lab.world.objects.get(`${l}/bulb`).getWorldPosition(new lab.THREE.Vector3());
      const b = new lab.THREE.Box3().setFromObject(lab.world.objects.get(`${l}/bulb`)).getCenter(p);
      const f = [
        [0.8, 0],
        [-0.8, 0],
        [0, 0.8],
        [0, -0.8],
        [0.6, 0.6],
        [-0.6, 0.6],
        [0.6, -0.6],
        [-0.6, -0.6],
      ]
        .map(([x, z]) => new lab.THREE.Vector3(b.x + x, 0.762, b.z + z))
        .find(p => lab.player.room(p) !== null);
      return { b: [b.x, -b.z, b.y], f: f && [f.x, -f.z, f.y] };
    }, lamp);
    check('one can stand beside the lamp', !!at.f);
    await stand(...at.f, at.b);
    await shot('bulb-dark');
    await press(/Change the bulb/, 'the bulb can be changed');
    await wait(1.2);
    await shot('bulb-twist');
    await wait(7);
    await done('bulb');
    await wait(0.5);
    check('and it is lit again', (await level()) > 0.9);
    await shot('bulb-after');
    await drop();
  },
  async hinge() {
    await set({ hinge: [0, 0, 3] });
    await page.evaluate(() => {
      window.heard = [];
      const s = lab.world.sounds;
      s.wake();
      s.told = name => window.heard.push(name);
    });
    await page.waitForFunction(() => lab.world.sounds.has('creak'), null, { timeout: 60000 });
    const id = 'hall-bath-door';
    const creaks = () => page.evaluate(() => window.heard.splice(0).filter(n => n === 'creak').length);
    await stand(-2.95, 3.1, -0.18, [-2.22, 2.98, 0.8]);
    await shot('hinge-can');
    await take('oil-can');
    const at = await page.evaluate(i => {
      const o = lab.world.openings.find(o => o.cfg.id === i);
      const b = new lab.THREE.Box3().setFromObject(o.parts[0].object).getCenter(new lab.THREE.Vector3());
      const f = [
        [0.8, 0],
        [-0.8, 0],
        [0, 0.8],
        [0, -0.8],
      ]
        .map(([x, z]) => new lab.THREE.Vector3(b.x + x, 2.639, b.z + z))
        .filter(p => lab.player.room(p) !== null);
      return { b: [b.x, -b.z, b.y], f: f.map(f => [f.x, -f.z, f.y]) };
    }, id);
    await door(id, 0);
    check('the door creaks', (await creaks()) > 0);
    await door(id, 1);
    await creaks();
    for (const f of at.f) {
      await stand(...f, at.b);
      if (/Oil/.test(await prompt())) break;
    }
    await shot('hinge-door');
    await press(/Oil the hinges/, 'the hinges can be oiled');
    await wait(1.0);
    await shot('hinge-oil');
    await wait(1.2);
    await shot('hinge-low');
    await wait(6);
    await done('hinge');
    await creaks();
    await door(id, 0);
    check('and then it is quiet', (await creaks()) === 0);
    await door(id, 1);
    await drop();
  },
  async aquarium() {
    const nums = (...a) => [...a, ...Array(9 - a.length).fill(0)];
    const told = (...a) => set({ aquarium: a });
    const state = () => page.evaluate(() => lab.chores.state('aquarium'));
    const front = () => stand(0.05, 3.25, 0, [0.052, 4.6, 0.98]);
    const rub = moves =>
      page.evaluate(m => {
        for (const [x, y] of m) {
          lab.world.closeup.slide(x * innerHeight, y * innerHeight);
          lab.step(0.12);
        }
        lab.step(0.2);
      }, moves);
    const row = (y, d) => [[0, y], ...Array.from({ length: 16 }, () => [d * 0.12, 0])];
    const water = () =>
      page.evaluate(() => {
        const s = lab.world.shoals.find(s => s.item === 'foyer-aquarium').shoal;
        return { top: s.water.max.y, fish: Math.max(...s.fish.map(f => f.object.position.y)) };
      });
    const settle = async () => {
      await page.waitForTimeout(300);
      await wait(4);
    };
    await front();
    await settle();
    await shot('tank-clean');
    const full = (await water()).top;
    await told(0.5, 0, ...nums(0.5, 0.5, 0.5));
    await settle();
    await shot('tank-due');
    await told(0, 0, ...nums(1, 1, 1));
    await settle();
    await shot('tank-old');
    await press(/Clean the glass/, 'the glass can be cleaned');
    await wait(1);
    await rub([...row(-0.6, -1), ...row(0.08, 1), ...row(0.08, -1), [0.5, 0.05]]);
    await shot('tank-half');
    await page.keyboard.press('KeyQ');
    await wait(1);
    const half = await state();
    check(
      'half of it stays wiped, and the rest does not',
      half[1] === 1 && half[2] > 0.9 && half[6] > 0 && half[9] === 0,
      half.join(),
    );
    await shot('tank-half-back');
    await press(/Clean the glass/, 'and somebody goes on');
    await wait(1);
    await rub([[0, -0.9], ...[-1, 1, -1, 1, -1, 1, -1, 1, -1, 1].flatMap((d, i) => row(i ? 0.075 : 0, d))]);
    await wait(4);
    check('the glass is clear', (await state())[2] === 0 && (await page.evaluate(() => !lab.world.closeup.busy)));
    await shot('tank-cloudy');
    await page.evaluate(() => (lab.world.openings.find(o => o.cfg.id === 'closet-foyer-left-door').target = 1));
    await stand(-0.45, 1.3, 0, [-1.44, 1.175, 0.1]);
    await wait(1.5);
    await shot('bucket-home');
    await door('closet-foyer-left-door', 0);
    await take('aquarium-bucket');
    await front();
    await shot('bucket-held');
    await press(/Let some water out/, 'water can be let out');
    await wait(1.3);
    await shot('siphon-hand');
    await wait(6);
    await shot('siphon-half');
    await wait(9);
    const low = await water();
    check(
      'the water is lower, and the fish are in it',
      low.top < full - 0.09 && low.fish < low.top - 0.03,
      JSON.stringify({ full, ...low }),
    );
    await shot('water-low');
    await stand(3.6, 5.1, 0, [3.66, 5.95, 0.95]);
    await press(/Empty the bucket/, 'it is emptied');
    await wait(2.2);
    await shot('sink-empty');
    await wait(2.6);
    await press(/Fill the bucket/, 'and filled');
    await wait(3);
    await shot('sink-fill');
    await wait(4);
    await shot('bucket-clean');
    await front();
    await press(/Pour the water in/, 'and poured in');
    await wait(3.6);
    await shot('pour');
    await wait(6);
    check('the water is back', Math.abs((await water()).top - full) < 0.001);
    await shot('tank-after');
    await drop();
    await stand(-3.0, 5.4, 2.639, [-2.3, 5.445, 3.7]);
    await settle();
    await shot('small-before');
    await press(/Clean the glass/, 'the small one can be cleaned too');
    await wait(1);
    await rub([[0, -0.6], ...row(0, -1), ...row(0.1, 1), [-0.7, 0.1]]);
    await shot('small-half');
    await rub([[0, -0.9], ...[-1, 1, -1, 1, -1, 1, -1, 1, -1].flatMap((d, i) => row(i ? 0.1 : 0, d))]);
    await wait(4);
    await done('aquarium');
    await shot('small-after');
  },
  async coffee() {
    await stand(2.55, 5.1, 0, [2.47, 5.8, 1.02]);
    const before = await page.evaluate(() => {
      lab.needs.level.rested = 0.3;
      return 0.3;
    });
    await press(/Make coffee/, 'coffee can be made');
    await wait(1.2);
    await shot('coffee-put');
    await wait(6);
    await shot('coffee-runs');
    await wait(6);
    await shot('coffee-ready');
    await press(/Take the coffee/, 'the mug can be taken');
    await wait(0.8);
    await shot('coffee-held');
    for (let i = 0; i < 8; i++) {
      await page.evaluate(() => {
        lab.world.carry.action?.use();
        lab.step(0.9);
      });
      if (i === 3) await shot('coffee-sip');
      await wait(1.4);
    }
    const s = await page.evaluate(() => ({ rested: lab.needs.level.rested, used: lab.world.carry.held?.used }));
    check('it wakes one up', s.rested > before + 0.25 && s.used === 8, JSON.stringify(s));
    await drop();
    check(
      'and the empty mug is gone',
      await page.evaluate(() => lab.world.carry.things.filter(t => t.cfg.kind === 'mug').every(t => !t.root.visible)),
    );
  },
  async teeth() {
    await stand(2.87, 5.2, 2.639, [2.865, 6.1, 4.1]);
    await page.evaluate(() => {
      lab.needs.level.clean = 0.4;
    });
    await shot('teeth-before');
    await press(/Brush your teeth/, 'teeth can be brushed');
    await wait(1.9);
    await shot('teeth-water');
    await wait(2.4);
    await shot('teeth-brush');
    await wait(1.6);
    await shot('teeth-brush-2');
    await wait(10);
    check(
      'and are clean',
      await page.evaluate(() => lab.needs.level.clean > 0.5 && !lab.world.carry.held && !lab.world.carry.busy),
    );
  },
  async elliptical() {
    const at = await page.evaluate(() => {
      const [x, y, z] = lab.world.cfg.placed['family-elliptical'];
      const f = Array.from(
        { length: 16 },
        (_, i) =>
          new lab.THREE.Vector3(x + 1.05 * Math.cos((i / 16) * 6.283), z, -y - 1.05 * Math.sin((i / 16) * 6.283)),
      ).filter(p => lab.player.room(p) !== null);
      return { x, y, f: f.map(f => [f.x, -f.z, f.y]) };
    });
    check('one can stand beside the elliptical', at.f.length > 0);
    const f = at.f[0];
    await stand(...f, [at.x, at.y, 0.8]);
    await shot('elliptical-before');
    await press(/Work out/, 'the elliptical can be used');
    await page.evaluate(() => {
      lab.needs.level.clean = 0.9;
    });
    await wait(2);
    await shot('elliptical-on');
    await wait(0.35);
    await page.evaluate(() => {
      lab.player.pitch = -0.85;
    });
    await shot('elliptical-down');
    const parts = await page.evaluate(() =>
      lab.world.kept
        .get('family-room')
        .group.getObjectByName('elliptical')
        .children.filter(g => !g.isMesh)
        .map(g => g.children.length),
    );
    check('its parts move', Array.isArray(parts) && parts.length === 7, JSON.stringify(parts));
    await page.evaluate(() => {
      const { keys } = lab.controls;
      let side = 1;
      for (let t = 0; t < 20; ) {
        side = -side;
        keys.delete('KeyA');
        keys.delete('KeyD');
        keys.add(side < 0 ? 'KeyA' : 'KeyD');
        const n = 1 / (2 * Math.min(1.1, 0.5 + t * 0.06));
        lab.step(n);
        t += n;
      }
      keys.clear();
    });
    check(
      'stepping in turn gets it up to speed',
      await page.evaluate(() => /[3-9]\.\d mph/.test(document.getElementById('prompt').textContent)),
      await page.evaluate(() => document.getElementById('prompt').textContent),
    );
    // The feet stay on the plates through a whole step, the crown and the golden shoes come with the mile, and getting off only pauses the distance
    const far = await page.evaluate(() => {
      const { world: w, THREE } = lab;
      const me = w.crowd.me;
      const e = lab.housework.all.find(q => q?.mount && q?.stride);
      window.walker = e;
      let most = 0;
      for (let i = 0; i < 24; i++) {
        e.stride.speed = 1;
        lab.step(0.05);
        w.trainer.plates().forEach((p, k) => {
          const at = new THREE.Vector3();
          me.bone(k ? 'foot_r' : 'foot_l', at, new THREE.Quaternion());
          most = Math.max(most, at.applyQuaternion(me.root.quaternion).add(me.root.position).distanceTo(p.at));
        });
      }
      return most;
    });
    check('the feet stay on the plates', far < 0.14, far.toFixed(3));
    await page.evaluate(() => {
      walker.stride.miles = 0.9995;
      walker.stride.quarters = 3;
      walker.stride.time = 400;
      lab.mile.time += 500;
      for (let i = 0; i < 40; i++) {
        walker.stride.speed = 1.2;
        lab.step(0.1);
      }
    });
    await page.waitForFunction(
      () => {
        lab.step(0.1);
        return !!lab.world.crowd.me.crown;
      },
      null,
      { timeout: 20000 },
    );
    check(
      'a mile gives a crown, golden shoes, and a faster hurry',
      await page.evaluate(
        () =>
          lab.world.crowd.me.gilded.value === 1 && lab.player.quick > 1.2 && !document.getElementById('praise').hidden,
      ),
      await page.evaluate(() => document.getElementById('praise').textContent),
    );
    await shot('mile');
    check('it makes one sweat', await page.evaluate(() => lab.needs.level.clean < 0.87));
    await page.keyboard.press('KeyQ');
    await wait(1.4);
    await stand(...f, [at.x, at.y, 0.8]);
    await shot('elliptical-slowing');
    await wait(5);
    await shot('elliptical-after');
    check('the distance only pauses', await page.evaluate(() => walker.stride.miles > 1));
    check(
      'and it stands still again',
      await page.evaluate(() => {
        const g = lab.world.kept.get('family-room').group.getObjectByName('elliptical');
        return g.children.every(p => p.children.every(m => !m.visible));
      }),
    );
  },
  async printer() {
    const get = f =>
      page.evaluate(f => {
        const p = lab.housework.all.find(w => w.constructor.name.includes('Printer') || (w.looks && w.things));
        return new Function('p', 'lab', `return ${f}`)(p, lab);
      }, f);
    const front = () => stand(-0.45, 2.1, 2.639, [-0.75, 2.95, 3.6]);
    await front();
    await page.keyboard.press('KeyF');
    await wait(0.1);
    await press(/Print a spinning top/, 'F chooses, and E prints');
    await wait(20);
    check(
      'it grows, and the bed and head move',
      await get('p.works && p.layer > 0 && p.parts.size === 6 && p.grown.visible'),
      await prompt(),
    );
    await wait(41);
    await press(/Take the spinning top/, 'a minute later it can be taken');
    await wait(2);
    check('it is in the hand', (await get('lab.world.carry.held?.cfg.say')) === 'spinning top');
    await stand(-0.1, 2.1, 2.639, [-0.27, 2.8, 3.38]);
    await press(/Spin the top/, 'it can be spun');
    await wait(1);
    check(
      'it spins on the desk',
      await get('p.things[0].state === 12 && Math.abs(p.things[0].root.position.y - 3.38) < 0.02'),
    );
    await wait(14);
    check('until it lies there', await get('p.things[0].state === 2'));
    // Somebody else prints a whistle, leaves, and this page finishes it.
    await page.evaluate(() => lab.world.shared.get('printer').hear([1, 0, 1, 18, 3]));
    await wait(8);
    await front();
    await press(/Take the whistle/, 'what somebody else began gets finished');
    await wait(2);
    await stand(-0.1, 1.6, 2.639, [0.2, 0.6, 4.2]);
    await press(/Blow the whistle/, 'and it can be blown');
    await wait(2);
    check('once', (await get('p.things[1].used')) === 1);
    check('the printer is whole again', await get('!p.out'));
    await drop();
    check('nobody can put it back by accident', await get('p.things[1].state === 0 && !p.things[1].root.visible'));
  },
  // Quick snacks, popsicles, the water dispenser, the globe, toys, a book, and the garden hose.
  async snacks() {
    const before = (item, far, up, floor = 0, side = 0) =>
      page.evaluate(
        ([i, far, up, floor, side]) => {
          const [x, y, z, r] = lab.world.cfg.placed[i];
          const a = (r * Math.PI) / 180;
          const V = (x, y, z) => new lab.THREE.Vector3(x, z, -y);
          const to = V(x, y, z + up);
          const at = V(
            x + Math.sin(a) * far + Math.cos(a) * side,
            y - Math.cos(a) * far + Math.sin(a) * side,
            floor + 1.65,
          );
          lab.player.place(at, to);
          lab.step(0.3);
          lab.player.place(lab.player.camera.position.clone(), to);
          lab.step(0.05);
        },
        [item, far, up, floor, side],
      );
    const held = () =>
      page.evaluate(() => {
        const h = lab.world.carry.held;
        return h ? [h.cfg.item, h.state, h.used] : [];
      });
    const bite = async () => {
      await page.keyboard.press('KeyE');
      await wait(2.2);
    };
    for (const [item, far, up, make, name, secs, half] of [
      ['kitchen-toaster', 0.55, 0.17, /Make toast/, 'toast', 8, 4],
      ['kitchen-microwave', 0.75, 0.2, /Make popcorn/, 'popcorn', 15, 9],
      ['kitchen-toaster-oven', 0.6, 0.15, /Bake a small pizza/, 'pizza', 20, 14],
      ['kitchen-air-fryer', 0.6, 0.2, /Make fries/, 'fries', 15, 8],
    ]) {
      await before(item, far, up);
      await press(make, `${name} can be made`);
      await wait(1.15);
      await shot(`${name}-in`);
      await wait(half);
      await shot(`${name}-cooks`);
      await wait(secs - half + 5);
      await shot(`${name}-done`);
      await press(/^E?Take the/, `${name} can be taken`);
      await wait(2.4);
      check(`${name} is in the hand`, (await held())[0]?.startsWith(name), (await held()).join());
      await shot(`${name}-held`);
      const was = await page.evaluate(() => lab.needs.level.fed);
      await page.evaluate(() => {
        lab.needs.level.fed = 0.3;
      });
      await bite();
      await shot(`${name}-bitten`);
      check(
        `${name} feeds`,
        (await page.evaluate(() => lab.needs.level.fed)) > 0.32 && (await held())[2] === 1,
        (await held()).join() + ' ' + was,
      );
      await drop();
    }
  },
  async cold() {
    const front = async (id, up) => {
      await page.evaluate(
        ([i, up]) => {
          const [x, y, z, r] = lab.world.cfg.placed[i];
          const a = (r * Math.PI) / 180;
          const V = (x, y, z) => new lab.THREE.Vector3(x, z, -y);
          lab.player.place(V(x + Math.sin(a) * 1.35, y - Math.cos(a) * 1.35, z + 1.65), V(x, y, z + up));
          lab.step(0.05);
        },
        [id, up],
      );
    };
    const names = await page.evaluate(() =>
      lab.world.openings.map(o => o.cfg.id).filter(i => /garage-(fridge|freezer)/.test(i)),
    );
    console.log('     opens:', names.join(', '));
    for (const n of names) await door(n, 1);
    await wait(1.5);
    await front('garage-fridge', 0.7);
    await shot('garage-fridge');
    await front('garage-freezer', 0.9);
    await shot('garage-freezer');
    await page.evaluate(() => {
      const b = lab.world.carry.things
        .find(t => t.cfg.item === 'popsicle-2')
        .root.getWorldPosition(new lab.THREE.Vector3());
      lab.player.look?.(b);
      const p = lab.player.camera.position.clone();
      lab.player.place(p, b.setY(b.y + 0.12));
      lab.step(0.05);
    });
    await press(/popsicle/, 'a popsicle can be taken');
    await wait(1);
    await shot('popsicle-held');
    await page.keyboard.press('KeyE');
    await wait(2.2);
    await shot('popsicle-bitten');
    await drop();
    for (const n of names) await door(n, 0);
  },
  async play() {
    const near = (item, far, up, side = 0) =>
      page.evaluate(
        ([i, far, up, side]) => {
          const [x, y, z] = lab.world.cfg.placed[i];
          const V = (x, y, z) => new lab.THREE.Vector3(x, z, -y);
          const room = lab.player;
          const to = V(x, y, z + up);
          for (let k = 0; k < 16; k++) {
            const a = ((side + k * 22.5) * Math.PI) / 180;
            const p = V(x + Math.cos(a) * far, y + Math.sin(a) * far, 0);
            for (const f of [0, 0.762, 2.639]) {
              if (z < f - 0.05 || z > f + 1.9) continue;
              p.y = f;
              if (room.room(p) === null) continue;
              p.y = f + 1.65;
              room.place(p, to);
              lab.step(0.3);
              room.place(room.camera.position.clone(), to);
              lab.step(0.05);
              if (document.getElementById('prompt').classList.contains('on')) return [a, f];
            }
          }
          return null;
        },
        [item, far, up, side],
      );
    if (!process.env.LAST) {
      await near('nook-water-dispenser', 0.8, 0.8);
      await shot('dispenser');
      await press(/cold water/, 'the dispenser gives water');
      await wait(1);
      await shot('dispenser-runs');
      await wait(6.5);
      check(
        'and stops by itself',
        await page.evaluate(() => !lab.world.taps.find(t => t.cfg.item === 'nook-water-dispenser').on),
      );
      await near('globe', 0.85, 0.24);
      await shot('globe');
      await press(/Spin the globe/, 'the globe spins');
      await wait(0.9);
      await shot('globe-spins');
      await wait(0.4);
      await shot('globe-spins-2');
      await press(/Put a finger/, 'a finger stops it');
      await wait(1.4);
      check('and says where it is', /Your finger is/.test(await prompt()), await prompt());
      await shot('globe-stopped');
    }
    const loose = i =>
      page.evaluate(i => {
        lab.world.small.cut(i);
      }, i);
    const stop = async (x, y, z, to) => {
      await stand(x, y, z, to);
      await wait(0.5);
    };
    await stop(-3.6, 0.9, 2.639, [-3.6, 2.2, 3.9]);
    for (const i of ['bedroom-b-dresser-bank', 'bedroom-a-panda-plush', 'bedroom-b-plush-duck']) {
      await loose(i);
      await take(i);
      await wait(0.6);
      await press(/Shake|Squeeze/, `${i} does something`);
      await wait(0.25);
      await shot(i);
      await wait(1.4);
      check(
        'and is as before',
        await page.evaluate(() => !lab.world.doing.busy && Math.abs(lab.world.carry.held.root.scale.x - 1) < 0.01),
      );
      await drop();
    }
    const book = await page.evaluate(() => {
      const c = lab.world.carry;
      const item = Object.keys(lab.world.cfg.placed).find(i => /^coffee.*book|^console.*book/.test(i));
      const t = lab.world.small.cut(item) ?? c.things.find(t => t.cfg.item === item);
      c.take(t);
      lab.step(0.8);
      return t.cfg.item;
    });
    await page.evaluate(() => document.body.classList.remove('shot'));
    await press(/Read/, `${book} can be read`);
    await page.waitForTimeout(900);
    await shot('book');
    check('the pages have text', await page.evaluate(() => document.querySelectorAll('#reader p').length > 5));
    await page.keyboard.press('KeyD');
    await page.waitForTimeout(350);
    await shot('book-2');
    await page.keyboard.press('KeyQ');
    await wait(0.2);
    check('Q closes it', await page.evaluate(() => document.getElementById('reader').hidden && !!lab.world.carry.held));
    await page.evaluate(() => document.body.classList.add('shot'));
    await drop();
  },
  async hose() {
    await set({ garden: [0, 0, 1, 1, 1, ...Array(10).fill(0)] });
    await stand(0.35, 12.3, -0.3, [0.05, 13.05, -0.1]);
    await shot('hose-home');
    await press(/garden hose/, 'the hose can be taken');
    await wait(0.5);
    await take('garden-nozzle');
    await stand(-0.75, 11.2, -0.3, [-0.75, 15.5, 1.4]);
    await shot('hose-held');
    await press(/water on/, 'the water goes on');
    await wait(0.6);
    await shot('hose-on');
    // Over the first bed, wherever the arc comes down for this height
    const watered = await page.evaluate(async () => {
      const V = lab.THREE.Vector3;
      const eye = lab.player.camera.position.clone();
      for (let up = 0.9; up > -0.6; up -= 0.15) {
        lab.player.place(eye.clone(), new V(-0.75, eye.y + up * 2.4, eye.z - 2.4));
        for (let i = 0; i < 28; i++) lab.step(0.1);
        if (lab.chores.state('garden')[2] === 0) return up;
      }
      return null;
    });
    check('it waters a bed', watered !== null, String(watered));
    await shot('hose-bed');
    await page.evaluate(() => {
      const V = lab.THREE.Vector3;
      lab.player.place(new V(2, 1.65, -3), new V(2, 1.5, -5));
      lab.step(0.3);
    });
    check('it stays outside', await page.evaluate(() => !lab.world.carry.held));
  },
};
try {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/?nostream&scene=house&person=1${webgl ? '&webgl' : ''}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await page.click('#enter');
  await page.evaluate(async () => {
    document.body.classList.add('shot');
    await lab.world.loading.prepare('day');
    lab.world.day.setTime('day', true);
    lab.step(0.3);
  });
  for (const [n, run] of Object.entries(parts))
    if (!only || only.includes(n)) {
      console.log(`-- ${n}`);
      try {
        await run();
      } catch (e) {
        check(`${n} ran to the end`, false, String(e.stack ?? e).slice(0, 600));
      }
    }
} catch (e) {
  check('test ran to the end', false, String(e.stack ?? e).slice(0, 600));
} finally {
  await close();
  await server.close();
}
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
