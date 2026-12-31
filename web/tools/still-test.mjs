// Things that stand still are set up once and then left alone (still.ts). This changes the light in many ways, and checks that the picture is the same as when everything is set up again.
//   node tools/still-test.mjs [--webgl] [dir]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync, writeFileSync } from 'node:fs';
const args = process.argv.slice(2);
const webgl = args.includes('--webgl');
const dir = args.find(a => !a.startsWith('--'));
if (dir) mkdirSync(dir, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 960, height: 540, webgpu: !webgl, rush: false, args: ['--mute-audio'] });
page.on('pageerror', e => console.log('error', e.message));
const base = `http://localhost:${server.httpServer.address().port}`;
await page.goto(`${base}/?nostream&scene=house${webgl ? '&webgl' : ''}`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
let bad = 0;
const look = async (camera, what, change) => {
  const [off, big, a, b] = await page.evaluate(
    async ([camera, change, base, keep]) => {
      const { stir } = await import(`${base}/src/engine/still.ts`);
      const { world, renderer } = lab;
      const next = () => new Promise(r => requestAnimationFrame(r));
      world.still();
      document.body.classList.add('shot');
      lab.view(camera);
      await world.loading.visit(lab.camera.position);
      lab.play();
      document.body.classList.add('shot');
      for (let i = 0; i < 40; i++) await next();
      await new Function('world', 'lab', `return (async () => { ${change} })()`)(world, lab);
      for (let i = 0; i < 90; i++) await next();
      const take = () => {
        lab.draw();
        const c = document.createElement('canvas');
        c.width = 960;
        c.height = 540;
        const x = c.getContext('2d', { willReadFrequently: true });
        x.drawImage(renderer.domElement, 0, 0, 960, 540);
        return [x.getImageData(0, 0, 960, 540).data, keep ? c.toDataURL('image/png') : ''];
      };
      lab.hold(true);
      lab.pace && 0;
      const one = take();
      stir(20);
      for (let i = 0; i < 6; i++) lab.draw();
      const two = take();
      lab.hold(false);
      let sum = 0;
      let big = 0;
      for (let i = 0; i < one[0].length; i++) {
        const d = Math.abs(one[0][i] - two[0][i]);
        sum += d;
        if (d > 12) big++;
      }
      return [sum / one[0].length, (big / one[0].length) * 4, one[1], two[1]];
    },
    [camera, change, base, !!dir],
  );
  const ok = big < 0.0005;
  if (!ok) bad++;
  console.log(
    ok ? 'good' : 'BAD ',
    camera,
    what,
    `mean difference ${off.toFixed(3)}, ${(big * 100).toFixed(2)}% of the picture differs`,
  );
  if (dir)
    for (const [n, d] of [
      ['a', a],
      ['b', b],
    ])
      writeFileSync(`${dir}/${camera}-${what.replace(/\W+/g, '-')}-${n}.png`, Buffer.from(d.split(',')[1], 'base64'));
};
await look(
  'go-foyer',
  'front door open',
  `world.openings.filter(o => o.cfg.door === 'front-doors' || o.name === 'front-doors').forEach(o => { o.target = 1; });`,
);
await look(
  'go-garage',
  'garage door open',
  `const o = world.openings.find(o => o.cfg.returns); o.target = 1; while (o.moving) await new Promise(r => requestAnimationFrame(r));`,
);
await look(
  'go-living',
  'all lamps on',
  `for (const l of Object.keys(world.cfg.lamps)) if (!world.cfg.lamps[l].tv) world.day.setLamp(l, true);`,
);
await look(
  'go-kitchen',
  'night',
  `world.day.setTime('night'); while (world.day.timeName !== 'night') await new Promise(r => setTimeout(r, 100));`,
);
await look('go-kitchen', 'lamps off', `for (const l of Object.keys(world.cfg.lamps)) world.day.setLamp(l, false);`);
await look('go-front', 'early', `world.day.setTime('early');`);
console.log(bad ? `${bad} pictures differ` : 'all good');
await close();
await server.close();
process.exit(bad ? 1 : 0);
