// Pictures of the blockout.   node tools/blockout-shots.mjs <out dir> [--webgl] [--names] place | x,y,eye>x,y,z[@fov] ...
// "eye" is the height of the eyes, both points in house meters. "all" takes every place in the menu.
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const names = args.includes('--names');
let [out, ...shots] = args.filter(a => !a.startsWith('--'));
mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0 }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1600, height: 900, webgpu: !webgl });
const seen = new Set();
page.on('console', m => {
  if (['error', 'warning'].includes(m.type()) && !seen.has(m.text())) {
    seen.add(m.text());
    console.log(`[${m.type()}]`, m.text().slice(0, 500));
  }
});
page.on('pageerror', e => console.log('[page]', String(e).slice(0, 500)));
let failed = false;
try {
  await page.goto(`http://localhost:${server.httpServer.address().port}/blockout.html${webgl ? '?webgl' : ''}`);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 45000 });
  const err = await page.evaluate(() => window.labError);
  if (err) throw new Error(err);
  await page.evaluate(names => {
    document.body.classList.add('shot');
    lab.names(names);
    lab.pause(true);
  }, names);
  if (shots.includes('all')) shots = await page.evaluate(() => lab.data.places.map(p => p.id));
  for (const [i, s] of shots.entries()) {
    await page.evaluate(async s => {
      const [view, fov] = s.split('@');
      lab.camera.fov = +(fov || 70);
      lab.camera.updateProjectionMatrix();
      if (view.includes('>')) {
        const [a, b] = view.split('>').map(p => p.split(',').map(Number));
        lab.player.place(lab.toThree(a), lab.toThree(b));
      } else lab.go(view);
      const { camera: c } = lab;
      const at = c.position.clone();
      const turn = c.rotation.clone();
      for (let k = 0; k < 8; k++) {
        lab.player.update = () => {
          c.position.copy(at);
          c.rotation.copy(turn);
        };
        lab.frame(0.001);
        await new Promise(r => requestAnimationFrame(r));
      }
      delete lab.player.update;
    }, s);
    await page.screenshot({ path: `${out}/${s.includes('>') ? `view-${i}` : s}.png` });
  }
} catch (e) {
  failed = true;
  console.log('FAILED', String(e).slice(0, 1500));
}
await close();
await server.close();
process.exit(failed ? 1 : 0);
