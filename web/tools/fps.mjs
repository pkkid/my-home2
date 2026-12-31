// Counts real frames per second with the screen's 60 Hz limit removed, everything moving.
//   node tools/fps.mjs [--size 1920x1080] [--page path] [--scene house] [--webgl] camera:time:lamps[:open] ...
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const take = f => {
  const i = args.indexOf(f);
  return i < 0 ? '' : args.splice(i, 2)[1];
};
const [width, height] = (take('--size') || '1920x1080').split('x').map(Number);
const path = take('--page');
const scene = take('--scene') || 'house';
const webgl = args.includes('--webgl');
const server = await createServer({ server: { port: 0 }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({
  width,
  height,
  webgpu: !webgl,
  args: ['--disable-frame-rate-limit', '--disable-gpu-vsync'],
});
await page.goto(`http://localhost:${server.httpServer.address().port}/${path}?scene=${scene}${webgl ? '&webgl' : ''}`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
const count = f =>
  page.evaluate(async src => {
    const step = src ? () => lab.frame(1 / 120) : () => {};
    let n = 0;
    const times = [];
    await new Promise(done => {
      const t0 = performance.now();
      let last = t0;
      const loop = () => {
        step();
        const t = performance.now();
        if (t - t0 > 1000) {
          n++;
          times.push(t - last);
        }
        last = t;
        t - t0 < 4000 ? requestAnimationFrame(loop) : done();
      };
      requestAnimationFrame(loop);
    });
    times.sort((a, b) => a - b);
    return { fps: n / 3, slow: times[Math.floor(times.length * 0.99)] };
  }, f);
await page.evaluate(() => lab.renderer.setAnimationLoop(null));
const idle = await count(false);
console.log('browser alone'.padEnd(30), idle.fps.toFixed(0), 'fps (it rests when nothing changes)');
for (const s of args.filter(a => a !== '--webgl')) {
  const [c, t, l, o] = s.split(':');
  await page.evaluate(([c, t, l, o]) => lab.shot(c, t, l, o), [c, t, l.split('+').filter(x => x !== 'off'), !!o]);
  await page.evaluate(() => lab.renderer.setAnimationLoop(null));
  const r = await count(true);
  console.log(s.padEnd(30), r.fps.toFixed(0), 'fps, slowest 1% of frames', r.slow.toFixed(1), 'ms');
}
await close();
await server.close();
process.exit(0);
