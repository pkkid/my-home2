// Walks the whole blockout like a visitor: every room, every doorway, every seat, everything that opens,
// and a lot of pushing against walls to find gaps.   node tools/blockout-walk.mjs [--webgl] [--page file.html]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { pathToFileURL } from 'node:url';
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
    for (const m of lab.house.movers.values())
      if (/fridge|range|closet|pantry|shower|under-stairs/.test(m.id)) {
        m.t = m.target = 0;
        m.set(0);
      }
    lab.go('front');
    tick(0.5);
    for (const leg of lab.data.tour) {
      if (leg.to === 'basement')
        for (const m of lab.house.movers.values())
          if (m.id.startsWith('under-stairs')) {
            m.t = m.target = 1;
            m.set(1);
          } // it stands in the passage when open
      let miss = 0;
      let step = 0;
      for (const [x, y] of leg.path) {
        step++;
        const d = head(x, y);
        if (d > 0.12 && !miss) miss = [step, x, y, d, where()];
      }
      const want = lab.data.places.find(p => p.id === leg.to).at;
      const got = where();
      out.push([
        leg.to,
        !miss && Math.abs(got[2] - want[2]) < 0.05 && Math.hypot(got[0] - want[0], got[1] - want[1]) < 0.2,
        miss,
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
      const shift =
        d.movers.length > 1 && !/doors-0|front/.test(d.movers[0])
          ? d.width / 4
          : /closet-.*doors|slider|shower/.test(d.id)
            ? ((d.id === 'family-slider' ? -1 : 1) * d.width) / 4
            : 0;
      for (const s of [-1, 1]) {
        doors(0);
        const stop = 0.55;
        const from = [x + along[0] * shift - s * n[0] * stop, y + along[1] * shift - s * n[1] * stop];
        const to = [x + along[0] * shift + s * n[0] * 0.5, y + along[1] * shift + s * n[1] * 0.5];
        const r = lab.house.room(from[0], from[1], z);
        const zz = d.id === 'under-stairs-door' && s < 0 ? -0.55 : r ? r.z : z;
        const inCloset = closet && r && /closet|pantry|shower/.test(r.id);
        if (inCloset || (closet && !r)) continue;
        stand([from[0], from[1], zz], [to[0], to[1], zz + 1.65]);
        const passed = ((lab.player.feet.x - x) * n[0] + (-lab.player.feet.z - y) * n[1]) * s > 0.12;
        if (passed) out.push(`side ${s}: closed door lets people through ${where()}`);
        stand([from[0], from[1], zz], [to[0], to[1], zz + 1.0]);
        if (d.movers.length > 1 && (d.id.includes('slider') || d.id.includes('closet') || d.id.includes('shower')))
          doors(1, [d.movers[shift < 0 ? 0 : 1]]);
        else doors(1, d.movers);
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
        if (!/fridge|range|closet|pantry|shower|front|slider|nook|garage|shed/.test(k.id)) {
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
          if (/front|nook|slider|shed/.test(m.id) ? false : !room || /closet|pantry|shower/.test(room.id)) continue;
          stand([x, -z, room ? room.z : box.min.y - (/front/.test(m.id) ? 0.2 : 0.02)], [mid.x, -mid.z, mid.y]);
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

  const extra = await page.evaluate(() => {
    const at = (a, b) => {
      stand(a, b);
      lab.camera.updateMatrixWorld();
      const r = new lab.THREE.Ray(lab.camera.position.clone(), lab.toThree(b).sub(lab.camera.position).normalize());
      return lab.house.aim(r, 2.1)?.action ?? '';
    };
    doors(0);
    const i = id => lab.data.items.find(k => k.id === id);
    const up = (k, z) => [k.at[0], k.at[1], k.at[2] + z];
    const range = i('kitchen-range');
    const pillow = i('sofa-1-pillow-left');
    return [
      at([range.at[0], range.at[1] + 1, 0], up(range, 0.91)),
      at([pillow.at[0], pillow.at[1] - 1.1, 0.812], up(pillow, 0.3)),
    ];
  });
  check(
    'the stove top offers the oven, a pillow offers the sofa',
    /oven/.test(extra[0]) && /^Sit/.test(extra[1]),
    extra,
  );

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
  check('every ceiling fan has a switch', fans[1] === fans[2] && fans[1] === 6, `${fans[1]} fans`);

  // Pushing against everything. Doors to the outside are shut, so nobody may leave the house, fall, or cross the fence.
  const leaks = await page.evaluate(() => {
    const out = [];
    const { house: h, data } = lab;
    const inside = (poly, x, y) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++)
        if (
          poly[i][1] > y !== poly[j][1] > y &&
          x < ((poly[j][0] - poly[i][0]) * (y - poly[i][1])) / (poly[j][1] - poly[i][1]) + poly[i][0]
        )
          c = !c;
      return c;
    };
    let n = 0;
    const push = a => {
      lab.player.yaw = a;
      lab.player.pitch = 0;
      lab.player.move.set(0, 1);
      tick(1.6);
      lab.player.move.set(0, 0);
    };
    doors(1);
    doors(0, ['front-doors-0', 'front-doors-1', 'nook-deck-door', 'family-slider-0', 'family-slider-1']);
    for (const p of data.places)
      for (let i = 0; i < 20; i++) {
        stand(p.at, p.look);
        push((i * Math.PI) / 10);
        push((i * Math.PI) / 10 + 1.2);
        push((i * Math.PI) / 10 + 2.6);
        n++;
        const [x, y, z] = where();
        const out0 = p.floor === 'Outside';
        const r =
          h.room(x, y, z) ||
          [0, 1, 2, 3, 4, 5, 6, 7].some(k =>
            h.room(x + Math.cos((k * Math.PI) / 4) * 0.25, y + Math.sin((k * Math.PI) / 4) * 0.25, z),
          );
        if (
          z < -4 ||
          z > 3 ||
          (out0
            ? !inside(data.edge, x, y) || (r && r.id !== 'shed')
            : !r && !(z > 0.1 && z < 2.7 && x > -1.8 && x < 1.3 && y > 4.3 && y < 6.4))
        ) {
          const near = data.doors.some(d => Math.hypot(d.center[0] - x, d.center[1] - y) < 0.35);
          if (!near) out.push([p.id, i, x, y, z]);
        }
      }
    return [n, out];
  });
  check(`nobody gets out through walls (${leaks[0]} walks)`, !leaks[1].length, leaks[1].slice(0, 12));

  // Onto the deck and off again, from every side without a railing.
  const deck = await page.evaluate(() => {
    const out = [];
    for (const [name, a, b] of [
      ['left opening', [0.1, 12.75], [2.0, 12.75]],
      ['next to the grill', [9.2, 11.6], [9.2, 10.1]],
      ['back of the side deck', [7.2, 15.8], [7.2, 14.2]],
      ['bed side', [8.75, 13.8], [7.4, 13.8]],
    ]) {
      const go = (p, q) => {
        stand([p[0], p[1], 0.05], [q[0], q[1], 1.2]);
        tick(0.6);
        const from = where()[2];
        const short = head(q[0], q[1], 4);
        return [short < 0.1, +from.toFixed(2), where()[2]];
      };
      out.push([name, go(a, b), go(b, a)]);
    }
    return out;
  });
  for (const [name, up, down] of deck)
    check(`deck, ${name}`, up[0] && up[2] > -0.05 && up[1] < -0.15 && down[0] && down[2] < -0.15, [up, down]);

  // Jumping: how high, what it clears, what it does not, and that it opens no way out.
  const jump = await page.evaluate(() => {
    const { player: p, house: h, data } = lab;
    const dt = 1 / 60;
    const it = id => data.items.find(i => i.id === id);
    const res = {};
    doors(1);
    doors(0, ['front-doors-0', 'front-doors-1', 'nook-deck-door', 'family-slider-0', 'family-slider-1']);
    const inside = (poly, x, y) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++)
        if (
          poly[i][1] > y !== poly[j][1] > y &&
          x < ((poly[j][0] - poly[i][0]) * (y - poly[i][1])) / (poly[j][1] - poly[i][1]) + poly[i][0]
        )
          c = !c;
      return c;
    };
    let head = 0;
    const run = (yaw, time, hop = true) => {
      let top = -9;
      p.yaw = yaw;
      p.pitch = 0;
      p.move.set(0, 1);
      for (let t = 0; t < time; t += dt) {
        if (hop) p.jump();
        p.update(dt);
        h.update(dt);
        top = Math.max(top, p.feet.y);
      }
      p.move.set(0, 0);
      tick(0.8);
      return top;
    };
    const to = (x, y) => {
      const [a, b] = where();
      return Math.atan2(-(x - a), y - b);
    };
    stand([-3.5, 19.5, -0.9], [0, 19.5, 0]);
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
    const bed = it('raised-2');
    const over = hop => {
      stand([bed.at[0], bed.at[1] + 1.6, bed.at[2]], [bed.at[0], 11, 0.5]);
      tick(0.3);
      run(0, 0.01, false);
      p.yaw = Math.PI;
      run(Math.PI, 0.9, hop);
      return where();
    };
    res.bed = [over(false), over(true)];
    const t = it('coffee-table');
    stand([t.at[0] + 1.1, t.at[1], 0.812], [t.at[0], t.at[1], 1.2]);
    tick(0.2);
    run(to(t.at[0], t.at[1]), 0.42);
    res.table = [where(), +(t.at[2] + t.size[2]).toFixed(2)];
    res.rail = [];
    for (let x = -1.55; x < 0.9; x += 0.12)
      for (const turn of [-0.7, -0.3, 0, 0.3, 0.7]) {
        stand([x, 4.2, 2.639], [x, 6, 3.5]);
        if (h.solids.some(s => p.touches(s, -0.03))) continue;
        let low = 9;
        p.yaw = turn;
        p.move.set(0, 1);
        p.fast = true;
        for (let k = 0; k < 75; k++) {
          p.jump();
          p.update(dt);
          low = Math.min(low, p.feet.y);
        }
        p.fast = false;
        p.move.set(0, 0);
        const [a, b, z] = where();
        if (a < 0.5 && (low < 2.55 || b > 4.75)) res.rail.push([+x.toFixed(2), turn, a, b, z]);
      }
    const ceiling = () => {
      const ray = new lab.THREE.Ray(p.feet.clone().setY(p.feet.y + 1.2), new lab.THREE.Vector3(0, 1, 0));
      let y = 99;
      for (const s of h.solids)
        if (!s.object) {
          const q = s.bvh.raycastFirst(ray, lab.THREE.DoubleSide);
          if (q) y = Math.min(y, q.point.y);
        }
      return y;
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
              if (p.feet.y + 1.7 > c) head++;
            }
          }
          p.move.set(0, 0);
        }
        p.fast = false;
        tick(0.8);
        n++;
        const [x, y, z] = where();
        const out0 = q.floor === 'Outside';
        const near = data.doors.some(d => Math.hypot(d.center[0] - x, d.center[1] - y) < 0.35);
        const up = z > 2.5 ? 2.639 : z;
        const r =
          [0, 0.5, 1].some(k => h.room(x, y, up - k)) ||
          [0, 1, 2, 3, 4, 5, 6, 7].some(k =>
            [0, 0.5, 1].some(j =>
              h.room(x + Math.cos((k * Math.PI) / 4) * 0.25, y + Math.sin((k * Math.PI) / 4) * 0.25, up - j),
            ),
          );
        if (
          z < -4 ||
          z > 4 ||
          (out0
            ? !inside(data.edge, x, y)
            : !r && !near && !(z > 0.1 && z < 2.7 && x > -1.8 && x < 1.3 && y > 4.3 && y < 6.4))
        )
          res.out.push([q.id, i, x, y, z]);
      }
    res.n = n;
    res.head = head;
    return res;
  });
  check(
    'a jump lifts the feet half a meter and lands again',
    Math.abs(jump.height[0] - 0.5) < 0.04 && jump.height[1] < 0.8 && jump.height[2],
    jump.height,
  );
  check(
    'a raised garden bed stops walking, a jump gets over or onto it',
    jump.bed[0][1] > 13.5 && jump.bed[1][1] < jump.bed[0][1] - 0.6,
    jump.bed,
  );
  check(
    'a jump lands on the coffee table, or on the chess set',
    jump.table[0][2] > jump.table[1] - 0.02 && jump.table[0][2] < jump.table[1] + 0.2,
    jump.table,
  );
  check('nobody jumps over the loft railing', !jump.rail.length, jump.rail.slice(0, 8));
  check('heads stay under the ceilings', !jump.head, `${jump.head} times`);
  check(`nobody gets out by jumping (${jump.n} runs)`, !jump.out.length, jump.out.slice(0, 12));

  // Ducking: in every room against everything, with nobody getting out, stuck, or through a table top.
  const duck = await page.evaluate(() => {
    const { player: p, house: h, data, THREE } = lab;
    const dt = 1 / 60;
    const res = { out: [], stuck: [], clip: [], under: [], rail: [], n: 0 };
    const UP = new THREE.Vector3(0, 1, 0);
    doors(1);
    doors(0, ['front-doors-0', 'front-doors-1', 'nook-deck-door', 'family-slider-0', 'family-slider-1']);
    const inside = (poly, x, y) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++)
        if (
          poly[i][1] > y !== poly[j][1] > y &&
          x < ((poly[j][0] - poly[i][0]) * (y - poly[i][1])) / (poly[j][1] - poly[i][1]) + poly[i][0]
        )
          c = !c;
      return c;
    };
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
        const [x, y, z] = where();
        const out0 = q.floor === 'Outside';
        const near = data.doors.some(d => Math.hypot(d.center[0] - x, d.center[1] - y) < 0.35);
        const r =
          h.room(x, y, z) ||
          [0, 1, 2, 3, 4, 5, 6, 7].some(k =>
            h.room(x + Math.cos((k * Math.PI) / 4) * 0.25, y + Math.sin((k * Math.PI) / 4) * 0.25, z),
          ) ||
          [0.5, 0.9, -0.5].some(k => h.room(x, y, z - k)); // on furniture, or on stairs
        if (
          z < -4 ||
          z > 4 ||
          (out0
            ? !inside(data.edge, x, y)
            : !r && !near && !(z > 0.1 && z < 2.7 && x > -1.8 && x < 1.3 && y > 4.3 && y < 6.4))
        )
          res.out.push([q.id, i, x, y, z]);
        if (!up()) res.stuck.push([q.id, i, ...where(), +p.tall.toFixed(2)]);
      }
    for (let x = -1.55; x < 0.4; x += 0.12)
      for (const turn of [-0.7, 0, 0.7]) {
        stand([x, 4.2, 2.639], [x, 6, 3.5]);
        p.duck();
        tick(0.5);
        go(turn, 1.5);
        const [a, b, z] = where();
        if (a < 0.5 && (z < 2.55 || b > 4.75)) res.rail.push([+x.toFixed(2), turn, a, b, z]);
      }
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
  });
  check(`nobody gets out by ducking (${duck.n} runs)`, !duck.out.length, duck.out.slice(0, 12));
  check('nobody gets stuck down there', !duck.stuck.length, duck.stuck.slice(0, 12));
  check(`eyes stay under what is above them (${duck.low} spots)`, !duck.clip.length, [
    duck.clip.length,
    ...duck.clip.slice(0, 8),
  ]);
  check('nobody ducks through the loft railing', !duck.rail.length, duck.rail.slice(0, 8));
  for (const [id, ok, high] of duck.under.filter(u => u[1] !== null)) check(`under ${id}`, ok, `${high} m high`);
  check(
    'the desk in the family room can be crawled under',
    duck.under.some(u => u[0] === 'family-desk' && u[1]),
  );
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
    stand([0, -1.2, -0.2], [0.2, 0.05, 1.1]);
  });
  await page.waitForTimeout(400);
  const prompt = () => page.evaluate(() => document.getElementById('prompt').textContent);
  check('prompt at the front door', /Open front door/.test(await prompt()), await prompt());
  await page.keyboard.press('KeyE');
  await page.waitForTimeout(1300);
  check(
    'E opens it',
    await page.evaluate(() => ['front-doors-0', 'front-doors-1'].some(d => lab.house.movers.get(d).t === 1)),
  );
  const low = await page.evaluate(() => lab.player.feet.y);
  await page.keyboard.press('Space');
  await page.waitForTimeout(250);
  check('Space jumps', await page.evaluate(y => lab.player.feet.y > y + 0.2, low));
  await page.waitForTimeout(700);
  await page.keyboard.press('KeyM');
  await page.waitForTimeout(100);
  check('M opens the room list', await page.isVisible('#rooms'));
  await page.click('[data-place=living]');
  await page.waitForTimeout(400);
  check(
    'jump to the living room',
    /Living room/.test(await page.evaluate(() => document.getElementById('here').textContent)),
  );
  const shown = await page.evaluate(() => document.querySelectorAll('#tags span:not([hidden])').length);
  check('names are shown', shown > 5, `${shown}`);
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
