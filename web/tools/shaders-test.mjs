// Materials of the same kind share one shader (lend.ts). This goes through the house twice, with shared shaders and with one for each material, and checks
// that every thing gets the same text both times. The text is only written, never built by the graphics card, because building took most of the time.   node tools/shaders-test.mjs [--webgl]
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const webgl = process.argv.includes('--webgl');
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'silent' });
await server.listen();
const { page, close } = await launch({ width: 640, height: 360, webgpu: !webgl, args: ['--mute-audio'] });
page.on('pageerror', e => console.log('ERR', e.message));
const t0 = Date.now();
const all = [];
for (const extra of ['', '&alone']) {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/?nostream&scene=house${webgl ? '&webgl' : ''}${extra}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 60000 });
  await page.evaluate(() => lab.rest);
  all.push(
    await page.evaluate(async () => {
      const { world: w, renderer: r, camera } = lab;
      const level = s =>
        s.replace(/(?:^[ \t]*(?:\w+ )?nodeUniform\d+\b[^(=\n]*\n)+/gm, list =>
          list
            .split('\n')
            .map(l => l.trim().replace(/,$/, ''))
            .sort()
            .join('\n'),
        ) /* the order in the list of numbers depends on what loads first, and means nothing */;
      const time = Object.keys(w.cfg.times)[0];
      const hash = s => {
        let h = 0;
        for (let i = 0; i < s.length; i++) h = (Math.imul(h, 31) + s.charCodeAt(i)) | 0;
        return h;
      };
      const out = {};
      const texts = new Set();
      const seen = new WeakSet();
      const done = new Set();
      const direct = r._renderObjectDirect;
      w.view.whole = true;
      r._handleObjectFunction = r._renderObjectDirect = (...a) => {
        if (a[2] !== w.scene) return direct.apply(r, a);
        const it = r._objects.get(a[0], a[1], a[2], a[3], a[4], r._currentRenderContext, a[6], a[7]);
        const o = a[0];
        if (seen.has(it)) return;
        seen.add(it);
        done.add((r._currentSourceMaterial ?? a[1]).name);
        let p = o;
        let path = '';
        for (let k = 0; p && k < 4; k++, p = p.parent) path += `/${p.name}`;
        const s = it.getNodeBuilderState();
        const t = hash(level(s.vertexShader + s.fragmentShader));
        texts.add(t);
        (out[`${path} ${(r._currentSourceMaterial ?? a[1]).name}${r._currentSourceMaterial ? ' shadow' : ''}`] ??=
          new Set()).add(t);
      };
      // w.view.whole draws what is behind walls too, so a few views see nearly everything
      for (const name of ['front', 'backyard', 'living', 'kitchen', 'garage', 'basement', 'loft', 'primary-bath'].map(
        n => `go-${n}`,
      )) {
        await lab.shot(name, time, []);
        w.update(0.01, camera);
        lab.frame(0.01);
      }
      const every = new Set();
      w.scene.traverseVisible(o => {
        for (const m of [o.material ?? []].flat()) every.add(m.name);
      });
      return {
        missed: [...every].filter(n => !done.has(n)),
        materials: done.size,
        out: Object.fromEntries(Object.entries(out).map(([k, v]) => [k, [...v].sort().join()])),
        texts: texts.size,
        shaders: r._nodes.nodeBuilderCache.size,
      };
    }),
  );
  console.log(`${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
// The bucket under the leak stands in another room every time, with the light of that room.
const [a, b] = all;
const both = Object.keys(a.out).filter(k => k in b.out && !k.includes('leak-bucket'));
const bad = both.filter(k => a.out[k] !== b.out[k]);
console.log(
  `${both.length} things compared, ${a.texts} different shaders. Written: ${a.shaders} shared, ${b.shaders} alone. ${a.materials} materials, not seen: ${a.missed.join(', ') || 'none'}`,
);
for (const k of bad.slice(0, 20)) console.log('DIFFERS', k);
console.log(bad.length ? `${bad.length} problems` : 'all good');
await close();
await server.close();
process.exit(bad.length || both.length < 500 ? 1 : 0);
