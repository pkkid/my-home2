// Takes the small pictures in the closets, from web/lab/people.html. No test: it only makes files.
//   node tools/outfit-pictures.mjs      writes assets/people/outfits/<id>-<n>.webp. Run pipeline/people.py before it, and once more afterwards
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { execFileSync } from 'node:child_process';
import { readFileSync, rmSync } from 'node:fs';
const out = '../assets/people/outfits';
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 672, height: 1344, webgpu: true });
await page.goto(`http://localhost:${server.httpServer.address().port}/lab/people.html?bare`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
const bad = await page.evaluate(() => window.labError);
if (bad) throw new Error(bad);
for (const [id, all] of Object.entries(JSON.parse(readFileSync(`${out}/outfits.json`, 'utf8'))))
  for (let n = 0; n < all.length; n++) {
    if (all[n].for) continue; // not in the closets
    await page.evaluate(
      async ([id, n]) => {
        lab.stop();
        lab.light('studio');
        const c = lab.cast.find(q => q.p.id === id);
        for (const q of lab.cast) q.p.root.visible = q === c;
        await lab.people.wear(c.p, n);
        if (!n) for (let i = 0; i < 90; i++) lab.tick(1 / 60);
        const h = c.p.facts.height;
        const a = 0.32;
        const far = 9;
        lab.view.free = true;
        lab.camera.fov = (2 * Math.atan((h * 0.56) / far) * 180) / Math.PI;
        lab.camera.updateProjectionMatrix();
        lab.camera.position.set(c.at.x + Math.sin(a) * far, h * 0.62, c.at.z + Math.cos(a) * far);
        lab.camera.lookAt(c.at.x, h * 0.5, c.at.z);
        for (let i = 0; i < 4; i++) {
          lab.frame();
          await new Promise(r => requestAnimationFrame(r));
        }
      },
      [id, n],
    );
    await page.screenshot({ path: `${out}/x.png` });
    execFileSync('magick', [
      `${out}/x.png`,
      '-strip',
      '-resize',
      '132x264',
      '-quality',
      '82',
      `${out}/${id}-${n}.webp`,
    ]);
    rmSync(`${out}/x.png`);
  }
await close();
await server.close();
process.exit(0);
