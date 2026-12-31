// Changes the time of day and measures how bright the picture is all the way through: it must not flare up or go black in between.
//   node tools/fade-test.mjs [--webgl] [--at=go-front,go-living] [picture folder]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { mkdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
const args = process.argv.slice(2);
const out = args.find(a => !a.startsWith('--'));
if (out) mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false }, logLevel: 'error' });
await server.listen();
let bad = 0;
const { page, close } = await launch({ width: 640, height: 360, webgpu: !args.includes('--webgl'), rush: false });
page.on('pageerror', e => {
  bad++;
  console.log('[page]', String(e).slice(0, 300));
});
await page.goto(`http://localhost:${server.httpServer.address().port}/?nostream&scene=house`);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
/** On WebGPU a page here reads its own pictures as black. So this one looks at pictures of the page. */
const webgl = args.includes('--webgl');
const watch = async to => {
  await page.evaluate(async to => {
    await lab.world.loading.prepare(to);
    lab.world.day.setTime(to);
  }, to);
  const all = [];
  const pics = [];
  const ks = [];
  for (let i = 0; i < 260; i += 5) {
    const k = await page.evaluate(async () => {
      for (let n = 0; n < 5; n++) {
        await new Promise(r => requestAnimationFrame(r));
        lab.step(1 / 60);
      }
      return [
        lab.world.day.time.k.toFixed(2),
        lab.world.light.mixed.toFixed(2),
        lab.output.exposure.value.toFixed(1),
      ].join('/');
    });
    const jpg = await page.screenshot({ type: 'jpeg', quality: 80 });
    const url = `data:image/jpeg;base64,${jpg.toString('base64')}`;
    if (i % 20 === 0) ks.push(k);
    if (i % 30 === 0) pics.push(url);
    const v = +execFileSync(
      'magick',
      ['jpg:-', '-resize', '64x36!', '-format', '%[fx:mean.r*0.21+mean.g*0.72+mean.b*0.07]', 'info:'],
      { input: jpg },
    );
    all.push(v, v, v, v, v);
  }
  return { ks, all, pics };
};
const only = args
  .find(a => a.startsWith('--at='))
  ?.slice(5)
  .split(',');
for (const camera of only ?? ['go-front', 'go-living'])
  for (const [from, to] of only
    ? [
        ['day', 'night'],
        ['night', 'early'],
        ['early', 'day'],
        ['day', 'early'],
      ]
    : [
        ['day', 'night'],
        ['night', 'early'],
      ]) {
    await page.evaluate(
      async ([c, t]) => {
        const { cfg } = lab.world;
        await lab.shot(
          c,
          t,
          Object.keys(cfg.lamps).filter(l => cfg.lamps[l].on_at?.includes(t)),
          false,
          true,
        );
      },
      [camera, from],
    );
    const seen = !webgl
      ? await watch(to)
      : await page.evaluate(async to => {
          const canvas = document.createElement('canvas');
          const g = canvas.getContext('2d', { willReadFrequently: true });
          canvas.width = 64;
          canvas.height = 36;
          const all = [];
          const pics = [];
          const ks = [];
          await lab.world.loading.prepare(to);
          lab.world.day.setTime(to);
          for (let i = 0; i < 260; i++) {
            await new Promise(r => requestAnimationFrame(r));
            lab.step(1 / 60);
            if (i % 20 === 0)
              ks.push(
                [
                  lab.world.day.time.k.toFixed(2),
                  lab.world.light.mixed.toFixed(2),
                  lab.output.exposure.value.toFixed(1),
                ].join('/'),
              );
            g.drawImage(lab.renderer.domElement, 0, 0, 64, 36);
            const d = g.getImageData(0, 0, 64, 36).data;
            let s = 0;
            for (let k = 0; k < d.length; k += 4) s += (d[k] * 0.21 + d[k + 1] * 0.72 + d[k + 2] * 0.07) / 255;
            all.push(s / 64 / 36);
            if (i % 30 === 0) pics.push(lab.renderer.domElement.toDataURL('image/jpeg', 0.8));
          }
          return { ks, all, pics, arrived: lab.world.day.timeName };
        }, to);
    const a = seen.all;
    const ends = [a[0], a.at(-1)];
    const top = Math.max(...a);
    const low = Math.min(...a);
    const ok =
      Math.abs(ends[0] - ends[1]) + top - low > 0.002 &&
      top < Math.max(...ends) * 1.25 + 0.03 &&
      low > Math.min(...ends) * 0.6 - 0.02;
    if (!ok) bad++;
    console.log(
      `${ok ? 'ok  ' : 'FAIL'} ${camera} ${from} to ${to}: ${a
        .filter((_, i) => i % 20 === 0)
        .map(v => v.toFixed(2))
        .join(' ')}`,
    );
    if (!ok) console.log('     ', seen.ks.join(' '));
    if (out) {
      const { writeFileSync } = await import('node:fs');
      seen.pics.forEach((p, i) =>
        writeFileSync(`${out}/${camera}-${from}-${to}-${i}.jpg`, Buffer.from(p.split(',')[1], 'base64')),
      );
    }
  }
await close();
await server.close();
console.log(bad ? `${bad} problems` : 'no problems');
process.exit(bad ? 1 : 0);
