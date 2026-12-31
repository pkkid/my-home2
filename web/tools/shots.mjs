// Takes browser pictures that match the Cycles references.
//   node tools/shots.mjs <out dir> [--webgl | --no-webgpu] camera:time:lamps[:open] ...
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
const pageAt = process.argv.indexOf('--page');
const path = pageAt < 0 ? '' : process.argv.splice(pageAt, 2)[1];
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const plain = args.includes('--no-webgpu');
// camera: a name, or any spot in house coordinates and what it looks at, as x,y,z/x,y,z.
// lamps: names joined by +, off, or start for the ones that are on when a visitor arrives at that time.
// --webgl asks the app for WebGL. --no-webgpu gives it a browser without WebGPU and lets it find out.
// --scene calibration shows the lighting test room.
// --js "code" runs in the page after each view is set up, for experiments.
const sc = args.indexOf('--scene');
const scene = sc < 0 ? 'house' : args.splice(sc, 2)[1];
// --eyes takes them with the exposure of a visitor who has got used to the room.
const eyes = args.includes('--eyes') && !!args.splice(args.indexOf('--eyes'), 1);
const at = args.indexOf('--js');
const js = at < 0 ? '' : args.splice(at, 2)[1];
const [out, ...shots] = args.filter(a => a !== '--webgl' && a !== '--no-webgpu');
mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0 }, logLevel: 'error' });
await server.listen();
const url = `http://localhost:${server.httpServer.address().port}/${path}?quality=best&scene=${scene}${webgl ? '&webgl' : ''}`;
const { page, close } = await launch({ width: 1600, height: 900, webgpu: !webgl && !plain });
if (plain) await page.addInitScript(() => Object.defineProperty(Navigator.prototype, 'gpu', { get: () => undefined }));
const seen = new Set();
page.on('console', m => {
  if (['error', 'warning'].includes(m.type()) && !seen.has(m.text())) {
    seen.add(m.text());
    console.log(`[${m.type()}]`, m.text().slice(0, 700));
  }
});
page.on('pageerror', e => console.log('[page]', String(e).slice(0, 700)));
let failed = false;
try {
  await page.goto(url);
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
  const err = await page.evaluate(() => window.labError);
  if (err) throw new Error(err);
  console.log('backend', await page.evaluate(() => lab.renderer.backend.constructor.name));
  for (const s of shots) {
    const [cam, time, lamps, open] = s.split(':');
    if (cam.includes('/'))
      await page.evaluate(c => {
        const [eye, target] = c.split('/').map(q => q.split(',').map(Number));
        lab.world.cfg.cameras[c] = {
          eye,
          target,
          fov: 65,
          out: !lab.world.plan.zoneAt(new lab.THREE.Vector3(eye[0], eye[2], -eye[1])),
        };
      }, cam);
    await page.evaluate(
      ([c, t, l, o, e]) =>
        lab.shot(
          c,
          t,
          l[0] === 'start'
            ? Object.entries(lab.world.cfg.lamps)
                .filter(([, q]) => q.on_at?.includes(t))
                .map(([n]) => n)
            : l,
          o,
          e,
        ),
      [cam, time, lamps.split('+').filter(x => x !== 'off'), !!open, eyes],
    );
    if (js) {
      const r = await page.evaluate(js);
      if (r !== undefined) console.log(JSON.stringify(r));
      await page.waitForTimeout(400);
    }
    await page.screenshot({ path: `${out}/${s.replaceAll(':', '_').replaceAll('/', '~')}${js ? '-test' : ''}.png` });
  }
} catch (e) {
  failed = true;
  console.log('FAILED', String(e).slice(0, 1500));
}
await close();
await server.close();
process.exit(failed ? 1 : 0);
