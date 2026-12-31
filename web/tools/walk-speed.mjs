// Is the walk smooth? Goes from the front lawn through every room and the yard at walking speed, looking around, right after the house opens,
// and tells which frames took too long, where, and what the processor was doing then. Averages hide such hitches, visitors do not.
//   node tools/walk-speed.mjs [--webgl] [--slow 4] [--twice] [--events] [--net 100] [--start] [--built] [--query '&quality=fast'] [--route go-front,yard-right]      --events: doors, lamps, times of day, and jumps from room to room instead. --net: megabits a second. --start: only how long the start takes. --built: the finished site instead of the development server. --slow: slows the processor down so many times. --route: only these places. --twice: walks again, with everything loaded
import { launch } from './browser.mjs';
import { build, createServer } from 'vite';
import { createServer as plain } from 'node:http';
import { readFile } from 'node:fs/promises';
import { writeFileSync } from 'node:fs';
const args = process.argv.slice(2);
const opt = (n, d) => {
  const i = args.indexOf(`--${n}`);
  return i < 0 ? d : args[i + 1];
};
const webgl = args.includes('--webgl');
const slow = Number(opt('slow', 1));
let server;
if (args.includes('--built')) {
  // as visitors get it: joined files, and nothing from the development server in the way
  const out = '../build/tmp/built';
  await build({ publicDir: false, logLevel: 'error', build: { outDir: out, emptyOutDir: true } });
  const kinds = {
    html: 'text/html',
    js: 'text/javascript',
    css: 'text/css',
    json: 'application/json',
    wasm: 'application/wasm',
    webp: 'image/webp',
  };
  const http = plain(async (q, r) => {
    const path = decodeURIComponent(new URL(q.url, 'http://x').pathname);
    try {
      const b = await readFile(
        path.startsWith('/data/') ? `public${path}` : `${out}${path === '/' ? '/index.html' : path}`,
      );
      r.writeHead(200, {
        'content-type': kinds[path === '/' ? 'html' : path.split('.').at(-1)] ?? 'application/octet-stream',
        'cache-control': 'max-age=600',
      });
      r.end(b);
    } catch {
      r.writeHead(404);
      r.end();
    }
  });
  await new Promise(ok => http.listen(0, ok));
  server = { httpServer: http, close: async () => http.close() };
} else {
  server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
  await server.listen();
}
const { page, context, close } = await launch({ width: 1920, height: 1080, webgpu: !webgl, args: ['--mute-audio'] });
page.on('pageerror', e => console.log('error', e.message));
page.on('console', m => {
  if (m.type() === 'error') console.log('console', m.text().slice(0, 300));
});
const cdp = await context.newCDPSession(page);
await cdp.send('Profiler.enable');
await cdp.send('Profiler.setSamplingInterval', { interval: 500 });
if (slow > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: slow });
if (opt('net', '')) {
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', {
    offline: false,
    latency: 20,
    downloadThroughput: Number(opt('net', '')) * 125000,
    uploadThroughput: 5e6,
  });
}
await page.goto(
  `http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}${opt('query', '')}`,
);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
const bad = await page.evaluate(() => window.labError);
if (bad) {
  console.log(bad);
  await close();
  process.exit(1);
}
const marks = await page.evaluate(() => performance.getEntriesByType('mark').map(m => [m.name, m.startTime]));
console.log(
  (webgl ? 'WebGL' : 'WebGPU') + '. After opening the page:',
  marks.map(([n, t]) => `${n} ${(t / 1000).toFixed(1)} s`).join(', '),
);
if (args.includes('--start')) {
  await close();
  await server.close();
  process.exit(0);
}
if (args.includes('--events')) {
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    document.getElementById('enter').click();
    return lab.rest;
  });
  for (const [say, camera, what, long] of [
    [
      'front door opens',
      'go-front',
      `world.openings.filter(o => o.name === 'front-doors').forEach(o => { o.target = 1; });`,
      2,
    ],
    [
      'fridge opens',
      'go-kitchen',
      `world.openings.filter(o => /fridge/.test(o.cfg.id)).forEach(o => { o.target = 1; });`,
      2,
    ],
    ['garage door opens', 'go-garage', `world.openings.find(o => o.cfg.returns).target = 1;`, 8],
    ['garage door closes', 'go-front', `world.openings.find(o => o.cfg.returns).target = 0;`, 8],
    ['lamp', 'go-living', `world.day.setLamp('living-fan', true);`, 1],
    ['all lamps off', 'go-living', `for (const l of world.day.lit) world.day.setLamp(l, false);`, 1],
    ['daytime', 'go-living', `world.day.setTime('day');`, 5],
    ['night', 'go-front', `world.day.setTime('night');`, 5],
    ['early', 'go-foyer', `world.day.setTime('early');`, 5],
    ['fan', 'go-office', `for (const f of world.day.fans?.values() ?? []) f.on = true;`, 2],
    ...['go-primary-bedroom', 'go-hall-bath', 'go-garage', 'go-backyard', 'go-nook'].map(c => [
      `jump to ${c}`,
      'go-living',
      `lab.view('${c}');`,
      2,
    ]),
  ]) {
    const r = await page.evaluate(
      async ([camera, what, long]) => {
        const { world } = lab;
        const next = () => new Promise(r => requestAnimationFrame(r));
        lab.view(camera);
        for (let i = 0; i < 120; i++) await next();
        let last = await next();
        const gaps = [];
        const end = last + long * 1000;
        await new Function('world', 'lab', what)(world, lab);
        while (last < end) {
          const t = await next();
          gaps.push(t - last);
          last = t;
        }
        return gaps;
      },
      [camera, what, long],
    );
    const sorted = [...r].sort((a, b) => b - a);
    console.log(
      say.padEnd(26),
      `${((1000 * r.length) / r.reduce((a, b) => a + b, 0)).toFixed(0)} fps, longest ${sorted
        .slice(0, 4)
        .map(g => g.toFixed(0))
        .join(' ')} ms`,
    );
  }
  await close();
  await server.close();
  process.exit(0);
}
for (let round = 0; round < (args.includes('--twice') ? 2 : 1); round++) {
  if (round) await page.evaluate(() => lab.rest);
  await cdp.send('Profiler.start');
  const began = await page.evaluate(() => performance.now());
  const beats = await page.evaluate(
    async only => {
      HTMLCanvasElement.prototype.requestPointerLock = async () => {};
      document.getElementById('enter').click();
      const { world, player, THREE } = lab;
      player.solids = [];
      const { cfg } = world;
      const three = p => new THREE.Vector3(p[0], p[2], -p[1]);
      const zoneOf = p => world.plan.roomAt(p)?.name ?? 'outside';
      const doors = cfg.gaps.filter(g => {
        const z = g.corners.map(c => c[2]);
        const lo = Math.min(...z);
        return Math.max(...z) - lo > 1.85 && [0, 0.812, 2.639, -0.18].some(l => Math.abs(l - lo) < 0.12);
      });
      const way = (a, b) => {
        const from = new Map([[a, null]]);
        const line = [a];
        for (const z of line)
          for (const d of doors)
            for (const [x, y] of [
              [d.a, d.b],
              [d.b, d.a],
            ])
              if (x === z && !from.has(y) && !/closet|pantry/.test(y)) {
                from.set(y, [z, d]);
                line.push(y);
              }
        const out = [];
        for (let z = b; from.get(z); z = from.get(z)[0]) out.unshift(from.get(z)[1]);
        return out;
      };
      const route = [
        'go-front',
        'go-foyer',
        'go-dining',
        'go-kitchen',
        'go-nook',
        'go-laundry',
        'go-half-bath',
        'go-family-room',
        'go-foyer',
        'go-garage',
        'go-foyer',
        'go-living',
        'go-loft',
        'go-hall-bath',
        'go-primary-bedroom',
        'go-primary-bath',
        'go-primary-bedroom',
        'go-office',
        'go-bedroom-a',
        'go-bedroom-b',
        'go-loft',
        'go-family-room',
        'go-deck',
        'go-backyard',
        'go-shed',
        'yard-left',
        'yard-right',
      ];
      Object.assign(cfg.cameras, { 'yard-left': { eye: [-28, 10, 0.75] }, 'yard-right': { eye: [30, -8, 0.75] } }); // the neighbors' yards, across the lawn in front
      if (only) route.splice(0, 99, ...only.split(','));
      const beats = [];
      let where = 'start';
      let at = three(cfg.cameras[route[0]].eye);
      let last = performance.now();
      let turn = 0;
      let dir = new THREE.Vector3(0, 0, -1);
      const go = to =>
        new Promise(done => {
          const step = now => {
            const dt = Math.min(0.1, (now - last) / 1000);
            beats.push([now, now - last, where]);
            last = now;
            const way = to.clone().sub(at);
            const far = way.length();
            const k = Math.min(far, dt * 2.6);
            if (far > 0.01) {
              way.normalize();
              at.addScaledVector(way, k);
              if (Math.hypot(way.x, way.z) > 0.2) dir.lerp(way, 1 - Math.exp(-4 * dt));
            }
            turn += dt;
            const d = dir.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), Math.sin(turn * 1.3) * 0.9);
            player.place(at, at.clone().add(d));
            if (far - k < 0.02) done();
            else requestAnimationFrame(step);
          };
          requestAnimationFrame(step);
        });
      for (let i = 1; i < route.length; i++) {
        const to = three(cfg.cameras[route[i]].eye);
        where = route[i].replace('go-', '');
        let zone = zoneOf(at);
        const goal = zoneOf(to);
        for (const d of way(zone, goal)) {
          for (const o of world.openings)
            if (!o.target && (o.cfg.door === d.id || o.cfg.id === d.id || o.name === d.id)) o.target = 1;
          const c = d.corners.reduce((s, p) => s.add(three(p).multiplyScalar(0.25)), new THREE.Vector3());
          c.y = Math.min(...d.corners.map(p => p[2])) + 1.65;
          await go(c);
        }
        await go(to);
      }
      return beats;
    },
    opt('route', ''),
  );
  const { profile } = await cdp.send('Profiler.stop');
  if (opt('file', '')) writeFileSync(opt('file', ''), JSON.stringify(profile));
  const all = beats.slice(2);
  const gaps = all.map(b => b[1]).sort((a, b) => b - a);
  const sum = gaps.reduce((a, b) => a + b, 0);
  const over = n => gaps.filter(g => g > n).length;
  console.log(
    `walk ${round + 1}: ${(sum / 1000).toFixed(0)} s, ${((all.length / sum) * 1000).toFixed(1)} fps, longest frames ${gaps
      .slice(0, 8)
      .map(g => g.toFixed(0))
      .join(
        ' ',
      )} ms. Over 25 ms: ${over(25)}, over 40: ${over(40)}, over 100: ${over(100)}. In the slowest hundredth: ${gaps[Math.floor(gaps.length / 100)].toFixed(0)} ms`,
  );
  // What ran during the longest frames, and all the time.
  const node = new Map(profile.nodes.map(n => [n.id, n]));
  const up = new Map();
  for (const n of profile.nodes) for (const c of n.children ?? []) up.set(c, n.id);
  const name = n =>
    `${n.callFrame.functionName || '-'} ${n.callFrame.url.split('/').pop().split('?')[0]}:${n.callFrame.lineNumber + 1}`;
  let t = profile.startTime;
  const times = profile.timeDeltas.map(d => (t += d));
  const shift = profile.startTime / 1000 - began; // page clock and profiler clock run alike
  {
    const own = new Map();
    const deep = new Map();
    profile.samples.forEach((id, i) => {
      const dt = profile.timeDeltas[i] / 1000;
      const k = name(node.get(id));
      own.set(k, (own.get(k) ?? 0) + dt);
      const seen = new Set();
      for (let q = id; q; q = up.get(q)) {
        const m = name(node.get(q));
        if (!seen.has(m)) {
          seen.add(m);
          deep.set(m, (deep.get(m) ?? 0) + dt);
        }
      }
    });
    const list = (m, n) =>
      [...m]
        .sort((a, b) => b[1] - a[1])
        .slice(0, n)
        .map(([k, v]) => `${k} ${(v / all.length).toFixed(2)}`)
        .join(', ');
    console.log('  ms per frame, own:', list(own, 24));
    console.log('  with everything they call:', list(deep, 50));
    const rooms = new Map();
    for (const [, g, w] of all) rooms.set(w, [...(rooms.get(w) ?? []), g]);
    console.log(
      '  ' +
        [...rooms].map(([w, g]) => `${w} ${((1000 * g.length) / g.reduce((a, b) => a + b, 0)).toFixed(0)}`).join(', '),
    );
  }
  for (const [now, gap, where] of all
    .filter(b => b[1] > 25)
    .sort((a, b) => b[1] - a[1])
    .slice(0, Number(opt('show', 14)))) {
    const own = new Map();
    const deep = new Map();
    profile.samples.forEach((id, i) => {
      const at = times[i] / 1000 - shift;
      if (at < now - gap || at > now) return;
      const dt = profile.timeDeltas[i] / 1000;
      const k = name(node.get(id));
      own.set(k, (own.get(k) ?? 0) + dt);
      const seen = new Set();
      for (let q = id; q; q = up.get(q)) {
        const m = name(node.get(q));
        if (!seen.has(m)) {
          seen.add(m);
          deep.set(m, (deep.get(m) ?? 0) + dt);
        }
      }
    });
    const top = (m, n) =>
      [...m]
        .filter(([k]) => !/^\((root|program|idle)|tick|loop|step/.test(k))
        .sort((a, b) => b[1] - a[1])
        .slice(0, n)
        .map(([k, v]) => `${k} ${v.toFixed(0)}`)
        .join(', ');
    const idle = [...own]
      .filter(([k]) => /^\((idle|program|garbage)/.test(k))
      .map(([k, v]) => `${k.split(' ')[0]} ${v.toFixed(0)}`)
      .join(' ');
    console.log(
      `  ${gap.toFixed(0).padStart(4)} ms at ${(now / 1000).toFixed(1)} s, to ${where}. ${idle} | own: ${top(own, 4)} | in: ${top(deep, 9)}`,
    );
  }
}
await close();
await server.close();
process.exit(0);
