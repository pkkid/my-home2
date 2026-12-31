// What must download before a visitor can walk, from the packed files, without building the site.
//   node tools/first-bytes.mjs [--scene house] [--webgl] [--list file.json]      --list: writes every file with its size and stops there, without the tour through the rooms
import { statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createServer } from 'vite';
import { launch } from './browser.mjs';
const args = process.argv.slice(2);
const sc = args.indexOf('--scene');
const scene = sc < 0 ? 'house' : args[sc + 1];
const webgl = args.includes('--webgl');
const li = args.indexOf('--list');
const list = li < 0 ? '' : args[li + 1];
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1280, height: 720, webgpu: !webgl });
const files = new Map();
const asked = new Map();
page.on('request', r => {
  const p = new URL(r.url()).pathname;
  if (p.startsWith('/data/') && !asked.has(p)) asked.set(p, Date.now());
  if (p.startsWith('/data/'))
    files.set(p, statSync(join('public', decodeURIComponent(p)), { throwIfNoEntry: false })?.size ?? 0);
});
const report = (title, files) => {
  const sum = new Map();
  let all = 0;
  for (const [p, n] of files) {
    const [, , top, a = ''] = p.split('/');
    const kind =
      top === scene ? a.split('.').at(-1) : top === 'materials' && /small|tiny|lite/.test(p) ? 'materials, small' : top;
    sum.set(kind, (sum.get(kind) ?? 0) + n);
    all += n;
  }
  console.log(
    `${title}: ${(all / 1e6).toFixed(1)} MB in ${files.size} files.`,
    [...sum]
      .sort((x, y) => y[1] - x[1])
      .map(([k, n]) => `${k} ${(n / 1e6).toFixed(1)}`)
      .join(', '),
  );
  for (const [p, n] of [...files].sort((x, y) => y[1] - x[1]).slice(0, 14))
    console.log('   ', (n / 1e6).toFixed(2).padStart(6), p);
};
await page.goto(
  `http://localhost:${server.httpServer.address().port}/?nostream&scene=${scene}${webgl ? '&webgl' : ''}`,
);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
const walk = await page.evaluate(() => performance.timeOrigin + performance.getEntriesByName('walk')[0].startTime);
report('before walking', new Map([...files].filter(([p]) => asked.get(p) < walk))); // by the clock: the page does not know what its workers asked for
if (list) {
  writeFileSync(list, JSON.stringify([...files].filter(([p]) => asked.get(p) < walk).sort((x, y) => y[1] - x[1])));
  await close();
  await server.close();
  process.exit(0);
}
await page.evaluate(() => lab.rest);
report('at the start, all around', files);
console.log(
  'sharp pictures in graphics memory',
  await page.evaluate(() => (lab.world.materials.heavy / 1e6).toFixed(0)),
  'MB',
);
for (const c of ['go-foyer', 'go-living', 'go-kitchen', 'go-primary-bedroom', 'go-backyard']) {
  const t = Date.now();
  await page.evaluate(async c => {
    const e = lab.world.cfg.cameras[c].eye;
    await lab.world.loading.visit(new lab.THREE.Vector3(e[0], e[2], -e[1]));
    lab.view(c);
  }, c);
  const wait = Date.now() - t;
  await page.evaluate(() => lab.rest);
  let all = 0;
  for (const n of files.values()) all += n;
  console.log(
    c.padEnd(22),
    `there after ${wait} ms, everything after ${Date.now() - t} ms, ${(all / 1e6).toFixed(0)} MB so far,`,
    await page.evaluate(() => (lab.world.materials.heavy / 1e6).toFixed(0)),
    'MB sharp',
  );
}
await close();
await server.close();
process.exit(0);
