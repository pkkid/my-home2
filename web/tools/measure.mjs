// Measures GPU time, triangles, and draw calls with everything moving.
//   node tools/measure.mjs [--webgl] [--scene house] [--size 1920x1080] [--js "setup code"] camera:time:lamps[:open] ...
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const pageAt = process.argv.indexOf('--page');
const path = pageAt < 0 ? '' : process.argv.splice(pageAt, 2)[1];
const args = process.argv.slice(2);
const take = f => {
  const i = args.indexOf(f);
  return i < 0 ? '' : args.splice(i, 2)[1];
};
const js = take('--js');
const scene = take('--scene') || 'house';
const [width, height] = (take('--size') || '1920x1080').split('x').map(Number);
const webgl = args.includes('--webgl');
const server = await createServer({ server: { port: 0 }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width, height, webgpu: !webgl });
page.on('pageerror', e => console.log('[page]', String(e).slice(0, 500)));
const t0 = Date.now();
await page.goto(
  `http://localhost:${server.httpServer.address().port}/${path}?stats&scene=${scene}${webgl ? '&webgl' : ''}`,
);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
console.log('ready in', ((Date.now() - t0) / 1000).toFixed(1), 's');
if (js) await page.evaluate(js);
for (const s of args.filter(a => a !== '--webgl')) {
  const [cam, time, lamps, open] = s.split(':');
  const r = await page.evaluate(
    async ([c, t, l, o]) => {
      await lab.shot(c, t, l, o);
      lab.play();
      lab.renderer.info.autoReset = false;
      const R = lab.renderer;
      const T = new lab.THREE.GPUTimer(R);
      const gpu = [];
      const cpu = [];
      let n = 0;
      let t1 = 0;
      await new Promise(done => {
        const f = async () => {
          const a = performance.now();
          T.begin();
          lab.frame(0.0166);
          const p = T.end();
          cpu.push(performance.now() - a);
          p.then(v => {
            if (n > 15 && v?.delta) gpu.push(v.delta);
          });
          if (n === 15) {
            t1 = performance.now();
            R.info.reset();
          }
          if (++n < 90) requestAnimationFrame(f);
          else done();
        };
        R.setAnimationLoop(null);
        requestAnimationFrame(f);
      });
      const shown = { calls: (R.info.render.drawCalls ?? 0) / 74, tris: R.info.render.triangles / 74 };
      await new Promise(r => setTimeout(r, 200));
      const mid = a => a.sort((x, y) => x - y)[a.length >> 1];
      const hi = a => a[Math.floor(a.length * 0.95)];
      // Back to back, without waiting for the screen: what the computer could really do.
      const q = R.backend.device?.queue;
      let full = NaN;
      if (q) {
        await q.onSubmittedWorkDone();
        const a = performance.now();
        for (let i = 0; i < 80; i++) {
          lab.frame(0.0166);
          if (i % 4 === 3) await q.onSubmittedWorkDone();
        }
        await q.onSubmittedWorkDone();
        full = (performance.now() - a) / 80;
      }
      return {
        full,
        gpu: mid(gpu),
        worst: hi(gpu),
        cpu: mid(cpu),
        fps: 74000 / (performance.now() - t1),
        calls: Math.round(shown.calls),
        tris: shown.tris,
        plants: lab.world.plants?.triangles,
        grass: lab.world.grass?.triangles,
      };
    },
    [cam, time, lamps.split('+').filter(x => x !== 'off'), !!open],
  );
  console.log(
    s.padEnd(28),
    `full speed ${r.full.toFixed(1)} ms/frame  GPU span ${r.gpu?.toFixed(2)} ms (95%: ${r.worst?.toFixed(2)})  CPU ${r.cpu.toFixed(1)} ms  ${r.fps.toFixed(0)} fps  draws ${r.calls}  triangles ${(r.tris / 1e3).toFixed(0)}k  plants ${(r.plants / 1e3).toFixed(0)}k  grass ${(r.grass / 1e3).toFixed(0)}k`,
  );
}
await close();
await server.close();
process.exit(0);
