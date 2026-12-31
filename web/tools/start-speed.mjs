// What a visitor feels right after the page opens: frames per second for every second, and what keeps the processor busy.
//   node tools/start-speed.mjs [--webgl] [--seconds 40] [--profile file] [--settled camera:time]      --settled: measures the finished picture from there instead
//   ... --tour      goes from room to room, two seconds each, looking around, and tells how smooth each one was
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { writeFileSync } from 'node:fs';
const args = process.argv.slice(2);
const opt = (n, d) => {
  const i = args.indexOf(`--${n}`);
  return i < 0 ? d : args[i + 1];
};
const webgl = args.includes('--webgl');
const seconds = Number(opt('seconds', 40));
const file = opt('profile', '');
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, context, close } = await launch({ width: 1920, height: 1080, webgpu: !webgl, args: ['--mute-audio'] });
const cdp = await context.newCDPSession(page);
await cdp.send('Profiler.enable');
await cdp.send('Profiler.setSamplingInterval', { interval: 1000 });
await page.addInitScript(() => {
  window.beats = [];
  const f = () => {
    beats.push(performance.now());
    requestAnimationFrame(f);
  };
  requestAnimationFrame(f);
});
const t0 = Date.now();
await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
console.log('can walk after', ((Date.now() - t0) / 1000).toFixed(1), 's');
const spot = opt('settled', '');
if (spot)
  await page.evaluate(async s => {
    const [c, t] = s.split(':');
    await lab.shot(c, t, []);
    lab.play();
  }, spot);
await cdp.send('Profiler.start');
await page.evaluate(() => {
  window.began = performance.now();
  HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  document.getElementById('enter').click();
  lab.world.loading.arrived().then(() => {
    window.settled = performance.now() - began;
  });
});
if (args.includes('--tour')) {
  await page.waitForTimeout(8000);
  for (const c of [
    'go-front',
    'go-foyer',
    'go-dining',
    'go-kitchen',
    'go-nook',
    'go-deck',
    'go-family-room',
    'go-living',
    'go-loft',
    'go-office',
    'go-bedroom-a',
    'go-bedroom-b',
    'go-primary-bedroom',
    'go-foyer',
  ]) {
    const q = await page.evaluate(async c => {
      const { eye, target } = lab.world.cfg.cameras[c];
      const V = p => new lab.THREE.Vector3(p[0], p[2], -p[1]);
      lab.player.place(V(eye), V(target));
      const t0 = performance.now();
      const n = beats.length;
      while (performance.now() - t0 < 2200) {
        lab.player.turn(0.012, 0);
        await new Promise(r => requestAnimationFrame(r));
      }
      const b = beats.slice(n);
      const gaps = b
        .slice(1)
        .map((t, i) => t - b[i])
        .sort((x, y) => y - x);
      return [Math.round(b.length / 2.2), Math.round(gaps[0]), Math.round(gaps[3])];
    }, c);
    console.log(c.padEnd(20), q[0], 'fps, longest frame', q[1], 'ms, fourth longest', q[2], 'ms');
  }
} else await page.waitForTimeout(seconds * 1000);
const { profile } = await cdp.send('Profiler.stop');
const r = await page.evaluate(() => {
  const b = beats.filter(t => t >= began).map(t => t - began);
  const per = [];
  for (const t of b) per[Math.floor(t / 1000)] = (per[Math.floor(t / 1000)] ?? 0) + 1;
  let long = 0;
  for (let i = 1; i < b.length; i++) long = Math.max(long, b[i] - b[i - 1]);
  return {
    per: Array.from(per, v => v ?? 0),
    long,
    settled: window.settled,
    gpu: lab.renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL',
  };
});
console.log(r.gpu, 'frames in every second:', r.per.join(' '));
console.log(
  'longest frame',
  r.long.toFixed(0),
  'ms. Everything around has arrived after',
  r.settled ? (r.settled / 1000).toFixed(1) + ' s' : 'more than ' + seconds + ' s',
);
// Self time by function, and total time by function.
const node = new Map(profile.nodes.map(n => [n.id, n]));
const own = new Map();
const all = new Map();
const up = new Map();
for (const n of profile.nodes) for (const c of n.children ?? []) up.set(c, n.id);
const name = n =>
  `${n.callFrame.functionName || '(nameless)'} ${n.callFrame.url.split('/').pop().split('?')[0]}:${n.callFrame.lineNumber + 1}`;
profile.samples.forEach((id, i) => {
  const dt = profile.timeDeltas[i] / 1000;
  const n = node.get(id);
  const k = name(n);
  own.set(k, (own.get(k) ?? 0) + dt);
  const seen = new Set();
  for (let q = id; q; q = up.get(q)) {
    const m = name(node.get(q));
    if (!seen.has(m)) {
      seen.add(m);
      all.set(m, (all.get(m) ?? 0) + dt);
    }
  }
});
const show = (t, m, n) => {
  console.log(t);
  for (const [k, v] of [...m].sort((a, b) => b[1] - a[1]).slice(0, n))
    console.log('  ', v.toFixed(0).padStart(6), 'ms', k);
};
show('own time', own, 22);
show('with everything it calls', all, 45);
if (file) writeFileSync(file, JSON.stringify(profile));
await close();
await server.close();
process.exit(0);
