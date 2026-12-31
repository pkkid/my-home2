// Records the breeze as evenly spaced frames, for checking movement.
//   node tools/film.mjs <out dir> <seconds> <fps> eye,x,y,z:tx,ty,tz:time
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
const [out, seconds, fps, spec] = process.argv.slice(2);
const [eye, to, time] = spec.split(':');
mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0 }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1280, height: 720, webgpu: true });
page.on('pageerror', e => console.log('[page]', String(e).slice(0, 500)));
await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house&quality=best`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
await page.evaluate(
  ([e, t, time]) => {
    lab.world.cfg.cameras.film = { eye: e, target: t, fov: 50, out: true };
    return lab.shot('film', time, []);
  },
  [eye.split(',').map(Number), to.split(',').map(Number), time],
);
for (let i = 0; i < seconds * fps; i++) {
  await page.evaluate(
    async n => {
      for (let k = 0; k < n; k++) lab.world.update(1 / 60, lab.camera);
      lab.world.place();
      lab.output.render();
      await new Promise(r => requestAnimationFrame(r));
    },
    Math.round(60 / fps),
  );
  await page.screenshot({ path: `${out}/${String(i).padStart(4, '0')}.jpg`, quality: 88, type: 'jpeg' });
}
await close();
await server.close();
process.exit(0);
