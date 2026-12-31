// Walks the whole blockout like a visitor: every room, every doorway, every seat, everything that opens,
// and a lot of pushing against walls to find gaps. Rooms, doors, and seats come from the blockout itself, so it fits any house.
//   node tools/blockout-walk.mjs [--webgl] [--page file.html]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
/** Level railings: nobody may get over them or through them. */
const RAILS = JSON.parse(readFileSync(new URL('../../house/house.json', import.meta.url), 'utf8')).railings.filter(
  r => !r.skip && r.path.length === 2 && r.foot[0] === r.foot[1],
);
const webgl = process.argv.includes('--webgl');
const at = process.argv.indexOf('--page');
const file = at < 0 ? '' : pathToFileURL(process.argv[at + 1]).href;
const server = file ? null : await createServer({ server: { port: 0 }, logLevel: 'error' });
await server?.listen();
const { page, close } = await launch({ width: 1280, height: 720, webgpu: !webgl });
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, typeof info === 'string' ? info : JSON.stringify(info));
};
page.on('pageerror', e => check('page error', false, String(e)));
try {
  await page.goto(
    (file || `http://localhost:${server.httpServer.address().port}/blockout.html`) + (webgl ? '?webgl' : ''),
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 45000 });
  const err = await page.evaluate(() => window.labError);
  if (err) throw new Error(err);
  console.log(await page.evaluate(() => lab.renderer.backend.constructor.name));
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    lab.controls.steer = () => {};
    lab.pause(true);
    const { player: p, house: h, toThree } = lab;
    const dt = 1 / 60;
    window.where = () => [p.feet.x, -p.feet.z, p.feet.y].map(v => +v.toFixed(2));
    window.stand = (at, look) => {
      p.move.set(0, 0);
      p.place(toThree([at[0], at[1], at[2] + 1.65]), toThree(look));
    };
    window.tick = s => {
      for (let t = 0; t < s; t += dt) {
        p.update(dt);
        h.update(dt);
      }
    };
    window.doors = (t, only) => {
      for (const m of h.movers.values())
        if (!only || only.includes(m.id)) {
          m.t = m.target = t;
          m.set(t);
        }
    };
    /** Doors to the outside, and those that slide, by their movers. */
    window.OUTER = lab.data.doors.filter(d => d.rooms.includes('outside')).flatMap(d => d.movers);
    window.SMALL = /fridge|range|closet|pantry|shower/;
    window.within = (poly, x, y) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++)
        if (
          poly[i][1] > y !== poly[j][1] > y &&
          x < ((poly[j][0] - poly[i][0]) * (y - poly[i][1])) / (poly[j][1] - poly[i][1]) + poly[i][0]
        )
          c = !c;
      return c;
    };
    /** Whether somebody who started at that place has left the house or the property. */
    window.lost = place => {
      const [x, y, z] = where();
      if (z < -6 || z > 4) return true;
      if (place.floor === 'Outside') return !within(lab.data.edge, x, y);
      if (lab.data.doors.some(d => Math.hypot(d.center[0] - x, d.center[1] - y) < 0.35)) return false;
      const spots = [
        [x, y],
        ...[0, 1, 2, 3, 4, 5, 6, 7]
          .map(k => (k * Math.PI) / 4)
          .map(a => [x + Math.cos(a) * 0.25, y + Math.sin(a) * 0.25]),
      ];
      if (spots.some(([a, b]) => [0, 0.5, 1, -0.5].some(k => h.room(a, b, z - k)))) return false; // on the floor, on furniture, or in the air
      return !lab.data.rooms.some(r => /stairs|hall|foyer/.test(r.id) && within(r.floor, x, y)); // between two floors
    };
    /** Runs against every level railing from both sides and returns where somebody came through or over. */
    window.rails = (all, turns, before, go) => {
      const out = [];
      for (const r of all) {
        const [a, b] = r.path;
        const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const u = [(b[0] - a[0]) / long, (b[1] - a[1]) / long];
        const side = () => {
          const [x, y] = [p.feet.x - a[0], -p.feet.z - a[1]];
          return [x * u[0] + y * u[1], x * -u[1] + y * u[0]];
        };
        for (const s of [-1, 1])
          for (let t = 0.15; t < long - 0.1; t += 0.12)
            for (const turn of turns) {
              const at = [a[0] + u[0] * t - u[1] * s * 0.55, a[1] + u[1] * t + u[0] * s * 0.55, r.foot[0]];
              stand(at, [at[0] + u[1] * s, at[1] - u[0] * s, r.foot[0] + 1.6]);
              if (h.solids.some(q => p.touches(q, -0.03))) continue;
              tick(0.3);
              if (Math.abs(p.feet.y - r.foot[0]) > 0.06) continue; // nobody can stand on this side
              before?.();
              const yaw = p.yaw + turn;
              let bad = false;
              go(yaw, () => {
                const [along, off] = side();
                if (off * s < -0.1 && along > 0.1 && along < long - 0.1 && p.feet.y > r.foot[0] - 0.4) bad = true;
              });
              if (bad) out.push([r.id, s, +t.toFixed(2), turn, ...where()]);
            }
      }
      return out;
    };
    // Heads for a point and returns how far short it stopped.
    window.head = (x, y, limit = 12) => {
      let best = 1e9;
      let stuck = 0;
      for (let t = 0; t < limit; t += dt) {
        const dx = x - p.feet.x;
        const dz = -y - p.feet.z;
        const d = Math.hypot(dx, dz);
        if (d < 0.06) {
          p.move.set(0, 0);
          return 0;
        }
        if (d < best - 0.002) {
          best = d;
          stuck = 0;
        } else if ((stuck += dt) > 0.8) break;
        p.yaw = Math.atan2(-dx, -dz);
        p.pitch = 0;
        p.move.set(0, Math.min(1, d * 4 + 0.1));
        p.update(dt);
        h.update(dt);
      }
      p.move.set(0, 0);
      return +best.toFixed(2);
    };
  });
  await page.click('#enter');
  await page.waitForTimeout(200);

  // Every room in one walk, with the doors open.
  const tour = await page.evaluate(() => {
    const out = [];
    doors(1);
    /** A closet with two doors is a way through. */
    const passage = id => {
      const d = lab.data.doors.find(d => d.movers.includes(id));
      return d?.rooms.some(r => /closet/.test(r) && lab.data.doors.filter(e => e.rooms.includes(r)).length > 1);
    };
    for (const m of lab.house.movers.values())
      if (SMALL.test(m.id) && !passage(m.id)) {
        m.t = m.target = 0;
        m.set(0);
      }
    // Of two sliding panels only one can be out of the way
    const pairs = lab.data.doors
      .filter(d => d.movers.length > 1 && lab.data.movers.some(m => m.slide && m.id === d.movers[0]))
      .map(d => d.movers);
    let half = 0;
    const slide = () => {
      half = 1 - half;
      for (const [a, b] of pairs) {
        doors(half, [a]);
        doors(1 - half, [b]);
      }
    };
    slide();
    lab.go('front');
    tick(0.5);
    for (const leg of lab.data.tour) {
      let miss = 0;
      let step = 0;
      const from = out.length && lab.data.places.find(p => p.id === out.at(-1)[0]);
      if (from && !out.at(-1)[1]) stand(from.at, from.look); // the leg before went wrong, and this one should not suffer from it
      for (const [x, y] of leg.path) {
        step++;
        let d = head(x, y);
        if (d > 0.12) {
          slide();
          d = head(x, y);
        }
        if (d > 0.12 && !miss) miss = [step, x, y, d, where()];
      }
      const want = lab.data.places.find(p => p.id === leg.to).at;
      const got = where();
      out.push([
        leg.to,
        !miss && Math.abs(got[2] - want[2]) < 0.05 && Math.hypot(got[0] - want[0], got[1] - want[1]) < 0.2,
        miss || 'the path does not end at the place, see tour in pipeline/blockout.py',
        got,
      ]);
    }
    return out;
  });
  for (const [to, ok, miss, got] of tour) check(`walk to ${to}`, ok, ok ? '' : { miss, got });

  // Every door from both sides: it stops people when closed, opens, and lets them through.
  const through = await page.evaluate(() =>
    lab.data.doors.map(d => {
      const a = (d.turn * Math.PI) / 180;
      const n = [-Math.sin(a), Math.cos(a)];
      const [x, y, z] = d.center;
      const out = [];
      const closet = d.rooms.some(r => /closet|pantry|shower/.test(r));
      const along = [Math.cos(a), Math.sin(a)];
      // A sliding panel leaves only its own half open
      const panel = lab.data.movers.find(m => m.id === d.movers[0] && m.slide);
      const m = panel && (panel.turn * Math.PI) / 180;
      const mid = panel && [
        panel.at[0] + Math.cos(m) * panel.parts[0][0],
        panel.at[1] + Math.sin(m) * panel.parts[0][0],
      ];
      const shift = !panel ? 0 : Math.sign((mid[0] - x) * along[0] + (mid[1] - y) * along[1]) * (d.width / 4);
      for (const s of [-1, 1]) {
        doors(0);
        const stop = 0.55;
        const from = [x + along[0] * shift - s * n[0] * stop, y + along[1] * shift - s * n[1] * stop];
        const to = [x + along[0] * shift + s * n[0] * 0.5, y + along[1] * shift + s * n[1] * 0.5];
        const r = lab.house.room(from[0], from[1], z);
        const zz = r ? r.z : z;
        const inCloset = closet && r && /closet|pantry|shower/.test(r.id);
        if (inCloset || (closet && !r)) continue;
        stand([from[0], from[1], zz], [to[0], to[1], zz + 1.65]);
        const passed = ((lab.player.feet.x - x) * n[0] + (-lab.player.feet.z - y) * n[1]) * s > 0.12;
        if (passed) out.push(`side ${s}: closed door lets people through ${where()}`);
        stand([from[0], from[1], zz], [to[0], to[1], zz + 1.0]);
        doors(1, panel ? [panel.id] : d.movers);
        if (closet && d.width < 0.6) continue;
        const left = head(to[0], to[1], 4);
        if (left > (closet ? 0.65 : 0.1)) out.push(`side ${s}: open doorway stops people ${left} short, at ${where()}`);
      }
      return [d.id, out];
    }),
  );
  for (const [id, out] of through) check(`door ${id}`, !out.length, out.join('; '));

  // Opening with the prompt, for everything that opens.
  const opens = await page.evaluate(() => {
    const out = [];
    const { house: h, player: p, THREE, camera } = lab;
    const box = new THREE.Box3();
    const mid = new THREE.Vector3();
    const ray = new THREE.Ray();
    for (const m of h.movers.values()) {
      doors(0);
      for (const k of h.movers.values())
        if (!SMALL.test(k.id) && !OUTER.includes(k.id)) {
          k.t = k.target = 1;
          k.set(1);
        }
      m.t = m.target = 0;
      m.set(0);
      box.setFromObject(m.group);
      box.getCenter(mid);
      let found = '';
      for (let ring = 0; ring < 3 && !found; ring++)
        for (let a = 0; a < 16 && !found; a++) {
          const r = 0.6 + ring * 0.25;
          const x = mid.x + Math.cos((a * Math.PI) / 8) * r;
          const z = mid.z + Math.sin((a * Math.PI) / 8) * r;
          const room = h.room(x, -z, box.min.y + 0.05) ?? h.room(x, -z, box.min.y - 1.2);
          if (!OUTER.includes(m.id) && (!room || /closet|pantry|shower/.test(room.id))) continue;
          stand([x, -z, room ? room.z : box.min.y - 0.02], [mid.x, -mid.z, mid.y]);
          if (h.solids.some(s => p.touches(s, -0.02))) continue;
          for (const dy of [0, 0.25, -0.3]) {
            const look = mid.clone();
            look.y += dy;
            p.place(camera.position.clone(), look);
            lab.camera.updateMatrixWorld();
            ray.origin.copy(camera.position);
            ray.direction.copy(look).sub(camera.position).normalize();
            const t = h.aim(ray, 2.1);
            if (t?.use && /^Open/.test(t.action)) {
              const before = m.target;
              t.use();
              if (m.target !== before) {
                found = t.action;
                break;
              }
              t.use();
            }
          }
        }
      if (found) tick(1.2);
      const held = m.t;
      if (found && m.t < 1) {
        p.place(new THREE.Vector3(0, 50, 0), new THREE.Vector3(0, 50, 1));
        lab.player.update = () => {};
        tick(1.5);
        delete lab.player.update;
      }
      out.push([m.id, found, m.t === 1, held < 1]);
    }
    return out;
  });
  for (const [id, found, open, waited] of opens)
    check(`use ${id}`, !!found && open, `${found}${waited ? ' (waits for the visitor)' : ''}`);

  // Every seat.
  const seats = await page.evaluate(() => {
    const out = [];
    const { house: h, player: p, camera } = lab;
    doors(1);
    for (const it of lab.data.items)
      it.seats.forEach((s, k) => {
        stand(s.stand, s.eye);
        tick(0.1);
        h.sit(it, lab.toThree(s.eye));
        tick(1.2);
        const e = camera.position;
        const off = Math.hypot(e.x - s.eye[0], e.z + s.eye[1], e.y - s.eye[2]);
        const sat = p.seated;
        let hidden = 0;
        const ray = new lab.THREE.Ray(camera.position.clone(), new lab.THREE.Vector3(...[s.way[0], 0, -s.way[1]]));
        const front = h.aim(ray, 0.25);
        if (front) hidden = 1;
        p.move.set(0, 1);
        tick(0.05);
        p.move.set(0, 0);
        tick(1.2);
        const up = where();
        const clear = !h.solids.some(q => p.touches(q, -0.03));
        p.yaw += 0.3;
        p.move.set(0, 1);
        tick(0.5);
        p.move.set(0, 0);
        tick(0.1);
        out.push([
          `${it.id} ${k + 1}`,
          sat && off < 0.02 && !p.seated && clear && !hidden && Math.abs(up[2] - s.stand[2]) < 0.06,
          { off: +off.toFixed(2), clear, hidden, up, want: s.stand },
        ]);
      });
    return out;
  });
  for (const [id, ok, info] of seats) check(`seat ${id}`, ok, ok ? '' : info);

  // Every ceiling fan starts and stops at the wall switch of its room.
  const fans = await page.evaluate(() => {
    const { house: h, data, camera, toThree, THREE } = lab;
    const out = [];
    doors(1);
    for (const f of data.fans)
      for (const s of data.switches.filter(s => s.room === f.room && s.fan)) {
        const fan = h.fans.get(f.room);
        const mid = [s.at[0], s.at[1], s.at[2] + 0.06];
        let use = null;
        let said = '';
        for (let a = 0; a < 16 && !use; a++) {
          const x = mid[0] + Math.cos((a * Math.PI) / 8) * 0.8;
          const y = mid[1] + Math.sin((a * Math.PI) / 8) * 0.8;
          const r = data.rooms.find(r => r.id === f.room);
          if (h.room(x, y, r.z)?.id !== f.room) continue;
          stand([x, y, r.z], mid);
          camera.updateMatrixWorld();
          const t = h.aim(new THREE.Ray(camera.position.clone(), toThree(mid).sub(camera.position).normalize()), 2.1);
          if (/ceiling fan/.test(t?.action ?? '')) {
            use = t.use;
            said = t.action;
          }
        }
        const at = fan.group.rotation.y;
        use?.();
        tick(3);
        const spins = fan.group.rotation.y - at;
        use?.();
        tick(12);
        const end = fan.group.rotation.y;
        tick(1);
        out.push([
          s.id,
          spins > 3 && fan.group.rotation.y === end,
          `${said}, ${spins.toFixed(1)} radians in 3 seconds`,
        ]);
      }
    return [out, data.fans.length, new Set(data.switches.filter(s => s.fan).map(s => s.room)).size];
  });
  for (const [id, ok, info] of fans[0]) check(`fan switch ${id}`, ok, info);
  check('every ceiling fan has a switch', fans[1] === fans[2], `${fans[1]} fans`);

  // Pushing against everything. Doors to the outside are shut, so nobody may leave the house, fall, or cross the fence.
  const leaks = await page.evaluate(() => {
    const out = [];
    const { data } = lab;
    let n = 0;
    const push = a => {
      lab.player.yaw = a;
      lab.player.pitch = 0;
      lab.player.move.set(0, 1);
      tick(1.6);
      lab.player.move.set(0, 0);
    };
    doors(1);
    doors(0, OUTER);
    for (const p of data.places)
      for (let i = 0; i < 20; i++) {
        stand(p.at, p.look);
        push((i * Math.PI) / 10);
        push((i * Math.PI) / 10 + 1.2);
        push((i * Math.PI) / 10 + 2.6);
        n++;
        if (lost(p)) out.push([p.id, i, ...where()]);
      }
    return [n, out];
  });
  check(`nobody gets out through walls (${leaks[0]} walks)`, !leaks[1].length, leaks[1].slice(0, 12));

  // Jumping: how high, what it clears, what it does not, and that it opens no way out.
  const jump = await page.evaluate(RAILS => {
    const { player: p, house: h, data } = lab;
    const dt = 1 / 60;
    const res = {};
    doors(1);
    doors(0, OUTER);
    let head = 0;
    const flat = data.places.find(q => q.id === 'garage') ?? data.places.find(q => q.floor !== 'Outside');
    stand(flat.at, flat.look);
    tick(0.5);
    const z0 = p.feet.y;
    p.jump();
    let top = z0;
    let time = 0;
    do {
      p.update(dt);
      top = Math.max(top, p.feet.y);
      time += dt;
    } while (p.jumping && time < 3);
    tick(0.3);
    res.height = [+(top - z0).toFixed(2), +time.toFixed(2), Math.abs(p.feet.y - z0) < 0.03];
    res.rail = rails(RAILS, [-0.7, -0.3, 0, 0.3, 0.7], null, (yaw, watch) => {
      p.yaw = yaw;
      p.move.set(0, 1);
      p.fast = true;
      for (let k = 0; k < 75; k++) {
        p.jump();
        p.update(dt);
        watch();
      }
      p.fast = false;
      p.move.set(0, 0);
    });
    /** The highest ceiling within 3 cm, because right on the edge between two ceilings rounding decides which one a ray meets. */
    const ceiling = () => {
      const over = (x, z) => {
        const from = p.feet.clone().add(new lab.THREE.Vector3(x, 1.2, z));
        const ray = new lab.THREE.Ray(from, new lab.THREE.Vector3(0, 1, 0));
        let y = 99;
        for (const s of h.solids)
          if (!s.object) {
            const q = s.bvh.raycastFirst(ray, lab.THREE.DoubleSide);
            if (q) y = Math.min(y, q.point.y);
          }
        return y;
      };
      return Math.max(over(0, 0.03), over(0, -0.03), over(0.03, 0), over(-0.03, 0));
    };
    let n = 0;
    res.out = [];
    for (const q of data.places)
      for (let i = 0; i < 12; i++) {
        stand(q.at, q.look);
        p.fast = i % 2 === 1;
        for (const turn of [0, 1.2, 2.6]) {
          p.yaw = (i * Math.PI) / 6 + turn;
          p.move.set(0, 1);
          for (let k = 0; k < 84; k++) {
            p.jump();
            p.update(dt);
            if (k % 6 === 0) {
              const c = ceiling();
              if (p.feet.y + p.tall + p.over > c + 0.09) {
                // the engine allows 8 cm, and the eyes are 10 cm lower
                head++;
                res.low ??= [q.id, ...where(), +c.toFixed(2)];
              }
            }
          }
          p.move.set(0, 0);
        }
        p.fast = false;
        tick(0.8);
        n++;
        if (lost(q)) res.out.push([q.id, i, ...where()]);
      }
    res.n = n;
    res.head = head;
    return res;
  }, RAILS);
  check(
    'a jump lifts the feet half a meter and lands again',
    Math.abs(jump.height[0] - 0.5) < 0.04 && jump.height[1] < 0.8 && jump.height[2],
    jump.height,
  );
  check('nobody jumps over a railing', !jump.rail.length, jump.rail.slice(0, 8));
  check('heads stay under the ceilings', !jump.head, `${jump.head} times, first ${jump.low}`);
  check(`nobody gets out by jumping (${jump.n} runs)`, !jump.out.length, jump.out.slice(0, 12));

  // Ducking: in every room against everything, with nobody getting out, stuck, or through a table top.
  const duck = await page.evaluate(RAILS => {
    const { player: p, house: h, data, THREE } = lab;
    const dt = 1 / 60;
    const res = { out: [], stuck: [], clip: [], under: [], rail: [], n: 0 };
    const UP = new THREE.Vector3(0, 1, 0);
    doors(1);
    doors(0, OUTER);
    const above = () => {
      const ray = new THREE.Ray(p.feet.clone().setY(p.feet.y + 0.4), UP);
      let y = 99;
      for (const s of h.solids)
        if (!s.object) {
          const q = s.bvh.raycastFirst(ray, THREE.DoubleSide);
          if (q) y = Math.min(y, q.point.y - p.feet.y);
        }
      return y;
    };
    let where0 = '';
    const clear = () => {
      const y = above();
      if (y < p.tall + 0.06) res.clip.push([where0, ...where(), +y.toFixed(2), +p.tall.toFixed(2)]);
      if (y < 1.7) low.add([p.feet.x.toFixed(1), (-p.feet.z).toFixed(1)].join());
    };
    const low = new Set();
    const go = (yaw, s, hop) => {
      p.yaw = yaw;
      p.pitch = 0;
      p.move.set(0, 1);
      for (let k = 0; k < s * 60; k++) {
        if (hop && k % 20 === 0) {
          p.jump();
          p.duck();
        }
        p.update(dt);
        h.update(dt);
        if (k % 6 === 0) clear();
      }
      p.move.set(0, 0);
    };
    const up = () => {
      p.ducks = false;
      tick(0.8);
      if (p.tall === 1.65) return true;
      for (let k = 0; k < 48; k++) {
        go(k * Math.PI * 0.625, 1.8);
        if (p.tall === 1.65) return true;
      }
      return false;
    };
    for (const q of data.places)
      for (let i = 0; i < 16; i++) {
        where0 = q.id;
        stand(q.at, q.look);
        p.fast = i % 2 === 1;
        p.duck();
        tick(0.6);
        for (const turn of [0, 1.2, 2.6, 4]) go((i * Math.PI) / 8 + turn, 1.6, i % 4 === 3);
        p.fast = false;
        tick(0.8);
        clear();
        res.n++;
        if (lost(q)) res.out.push([q.id, i, ...where()]);
        if (!up()) res.stuck.push([q.id, i, ...where(), +p.tall.toFixed(2)]);
      }
    res.rail = rails(
      RAILS,
      [-0.7, 0, 0.7],
      () => {
        p.duck();
        tick(0.5);
      },
      (yaw, watch) => {
        go(yaw, 1.5);
        watch();
      },
    );
    // Every table and desk: where somebody can get under it, they stay down until they come out again
    for (const it of data.items.filter(i => /table|desk|bench$/.test(i.id))) {
      const [cx, cy, cz] = it.at;
      const r = Math.hypot(it.size[0], it.size[1]) / 2 + 0.45;
      let got = false;
      for (let k = 0; k < 24 && !got; k++) {
        const a = (k * Math.PI) / 12;
        const x = cx + Math.cos(a) * r;
        const y = cy + Math.sin(a) * r;
        const room = h.room(x, y, cz + 0.1);
        if (!room) continue;
        stand([x, y, cz], [cx, cy, cz + 0.5]);
        if (h.solids.some(s => p.touches(s, -0.02))) continue;
        where0 = it.id;
        p.duck();
        tick(0.8);
        go(Math.atan2(-(cx - x), cy - y), r / 0.8);
        const y1 = above();
        if (y1 > 1.2) continue;
        got = true;
        p.duck();
        tick(1);
        const kept = p.tall < 0.7;
        const out = up();
        res.under.push([it.id, kept && out, +y1.toFixed(2)]);
      }
      if (!got) res.under.push([it.id, null, 0]);
    }
    res.low = low.size;
    return res;
  }, RAILS);
  check(`nobody gets out by ducking (${duck.n} runs)`, !duck.out.length, duck.out.slice(0, 12));
  check('nobody gets stuck down there', !duck.stuck.length, duck.stuck.slice(0, 12));
  check(`eyes stay under what is above them (${duck.low} spots)`, !duck.clip.length, [
    duck.clip.length,
    ...duck.clip.slice(0, 8),
  ]);
  check('nobody ducks through a railing', !duck.rail.length, duck.rail.slice(0, 8));
  for (const [id, ok, high] of duck.under.filter(u => u[1] !== null)) check(`under ${id}`, ok, `${high} m high`);
  console.log(
    '     chairs or panels are in the way:',
    duck.under
      .filter(u => u[1] === null)
      .map(u => u[0])
      .join(', '),
  );

  // The real page with real keys.
  await page.evaluate(() => {
    doors(0);
    delete lab.controls.steer;
    lab.pause(false);
    const d = lab.data.doors.find(d => d.id === 'front-door');
    stand([d.center[0], d.center[1] - 1.1, 0], [d.center[0], d.center[1], 1.1]);
  });
  await page.waitForTimeout(400);
  const prompt = () => page.evaluate(() => document.getElementById('prompt').textContent);
  check('prompt at the front door', /Open front door/.test(await prompt()), await prompt());
  await page.keyboard.press('KeyE');
  await page.waitForTimeout(1300);
  check('E opens it', await page.evaluate(() => lab.house.movers.get('front-door').t === 1));
  const low = await page.evaluate(() => lab.player.feet.y);
  await page.keyboard.press('Space');
  await page.waitForTimeout(250);
  check('Space jumps', await page.evaluate(y => lab.player.feet.y > y + 0.2, low));
  await page.waitForTimeout(700);
  await page.keyboard.press('KeyM');
  await page.waitForTimeout(100);
  check('M opens the room list', await page.isVisible('#rooms'));
  /** The place with the most furniture around it. */
  const full = await page.evaluate(() => {
    const { places, rooms, items } = lab.data;
    const many = id => items.filter(i => i.room === id).length;
    const [id] = places
      .map(p => p.id)
      .filter(id => rooms.some(r => r.id === id))
      .sort((a, b) => many(b) - many(a));
    return { id, name: rooms.find(r => r.id === id).name, many: many(id) };
  });
  await page.click(`[data-place=${full.id}]`);
  await page.waitForTimeout(400);
  const here = await page.evaluate(() => document.getElementById('here').textContent);
  check(`jump to ${full.id}`, here.startsWith(full.name), here);
  const shown = await page.evaluate(() => document.querySelectorAll('#tags span:not([hidden])').length);
  check('names are shown', shown > Math.min(5, full.many / 4), `${shown}`);
  await page.keyboard.press('KeyL');
  await page.waitForTimeout(100);
  check('L hides them', await page.evaluate(() => !document.querySelectorAll('#tags span:not([hidden])').length));
  await page.keyboard.press('KeyL');
  const fps = await page.evaluate(async () => {
    const t = [];
    let a = performance.now();
    for (let i = 0; i < 90; i++) {
      await new Promise(r => requestAnimationFrame(r));
      const b = performance.now();
      t.push(b - a);
      a = b;
    }
    return 1000 / (t.reduce((x, y) => x + y) / t.length);
  });
  check('smooth', fps > 50, `${fps.toFixed(0)} frames per second`);
} catch (e) {
  bad++;
  console.log('FAILED', String(e).slice(0, 1500));
}
await close();
await server?.close();
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
