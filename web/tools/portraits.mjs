// Takes the pictures of the characters for the first screen, from web/lab/people.html.
//   node tools/portraits.mjs      writes assets/people/portraits/<id>.webp, which pipeline/people.py packs
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { execFileSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
const out = '../assets/people/portraits';
mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 944, height: 1344, webgpu: true });
await page.goto(`http://localhost:${server.httpServer.address().port}/lab/people.html?bare`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
const bad = await page.evaluate(() => window.labError);
if (bad) throw new Error(bad);
for (const id of await page.evaluate(() => lab.cast.map(c => c.p.id))) {
  await page.evaluate(async id => {
    lab.stop();
    lab.light('window');
    lab.set({ look: 12 });
    const c = lab.cast.find(q => q.p.id === id);
    for (const q of lab.cast) q.p.root.visible = q === c;
    for (let i = 0; i < 90; i++) lab.tick(1 / 60);
    lab.scene.traverse(o => {
      if (o.isMesh && !o.isSkinnedMesh && o.geometry.boundingBox === null) o.geometry.computeBoundingBox();
      if (o.isMesh && !o.isSkinnedMesh && o.geometry.boundingBox.max.x > 5) o.visible = false;
    });
    let head = null;
    c.p.root.updateMatrixWorld(true);
    c.p.root.traverse(o => {
      if (o.isBone && /^head$/i.test(o.name)) head = o;
    });
    const h = head.getWorldPosition(new lab.THREE.Vector3());
    lab.view.free = true;
    lab.camera.fov = 15.5;
    lab.camera.updateProjectionMatrix();
    lab.camera.position.set(h.x + 0.62, h.y + 0.1, h.z + 1.75);
    lab.camera.lookAt(h.x + 0.005, h.y - 0.014, h.z);
    for (let i = 0; i < 3; i++) {
      lab.frame();
      await new Promise(r => requestAnimationFrame(r));
    }
  }, id);
  await page.screenshot({ path: `${out}/${id}.png` });
  execFileSync('magick', [`${out}/${id}.png`, '-strip', '-resize', '354x504', '-quality', '86', `${out}/${id}.webp`]);
  rmSync(`${out}/${id}.png`);
}
await close();
await server.close();
process.exit(0);
