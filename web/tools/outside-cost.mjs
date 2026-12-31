// What the draws and triangles outdoors are spent on: by picture (the visitor's, each of the sun's four maps, mirrors) and by kind of thing.
//   node tools/outside-cost.mjs [--webgl] [--more 25] [--js "setup code"] [--at name=x,y,z>x,y,z ...]      house coordinates, eye > target. Without --at: the usual spots in the yards
import { launch } from './browser.mjs';
import { createServer } from 'vite';
const args = process.argv.slice(2);
const take = f => {
  const i = args.indexOf(f);
  return i < 0 ? '' : args.splice(i, 2)[1];
};
const more = Number(take('--more') || 14);
const js = take('--js');
const webgl = args.includes('--webgl');
const USUAL = [
  'front=-0.5,-13,1>0,5,1.6',
  'left-yard=-28,10,1>-5,8,1.5',
  'left-back=-24,22,-0.5>8,6,1.5',
  'right-front=12,-10,1>32,6,1.2',
  'right-yard=30,-8,1>5,8,1.5',
  'right-back=26,20,0>-6,10,1',
  'backyard=-1.6,22,0>0,8,1.6',
  'woods=0,18,0.5>0,40,1',
  'deck=5,13.6,1.4>-8,22,0.5',
  'shed=-9,11,0.9>4,20,0.5',
];
const i = args.indexOf('--at');
const spots = (i < 0 ? USUAL : args.slice(i + 1).filter(a => a.includes('='))).map(s => {
  const [name, r] = s.split('=');
  const [eye, to] = r.split('>').map(p => p.split(',').map(Number));
  return { name, eye, to };
});
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const { page, close } = await launch({ width: 1920, height: 1080, webgpu: !webgl, args: ['--mute-audio'] });
page.on('pageerror', e => console.log('[page]', String(e).slice(0, 500)));
await page.goto(
  `http://localhost:${server.httpServer.address().port}/?nostream&scene=house&quality=best${webgl ? '&webgl' : ''}`,
);
await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
if (js) await page.evaluate(js);
const all = [];
for (const s of spots) {
  const r = await page.evaluate(async ({ eye, to }) => {
    const { world, player, THREE, renderer } = lab;
    const three = p => new THREE.Vector3(p[0], p[2], -p[1]);
    const next = () => new Promise(r => requestAnimationFrame(r));
    lab.pace.share = 1;
    player.solids = [];
    player.place(three(eye), three(to));
    lab.hold(true);
    world.shaders.patient = true;
    for (let i = 0; i < 40; i++) {
      player.look();
      world.update(0.016, lab.camera);
      lab.draw();
      await next();
    }
    world.shaders.patient = false;
    const kinds = new Map();
    const sums = new Map();
    const sizes = new Map();
    const groups = new Map();
    const plain = world.view.plain;
    const FRAMES = 120;
    world.view.plain = (o, scene, camera, ...rest) => {
      const pass = camera.userData.sun
        ? `sun ${Math.round(camera.right)} m`
        : camera === lab.camera
          ? 'visitor'
          : 'mirrors';
      const g = o.geometry;
      const n = (g.index ? g.index.count : (g.attributes.position?.count ?? 0)) / 3;
      const range = g.drawRange?.count;
      const tris =
        Math.min(n, (range ?? Infinity) / 3) *
        (g.isInstancedBufferGeometry ? g.instanceCount : o.isInstancedMesh ? o.count : 1);
      let top = o;
      while (top.parent && top.parent !== world.scene) top = top.parent;
      const plant =
        top === world.plants?.group && world.plants.standing.find(t => [t.now, t.next, t.shade, t.wood].includes(o));
      const kind = plant
        ? `plant ${plant.s.info.id}${o === plant.wood ? ' wood' : ''}`
        : top === world.grass?.group
          ? 'grass'
          : o.name === 'shadows'
            ? `joined shadows ${top.name}`
            : o.material?.name && top.name === ''
              ? `cards ${o.material.name}`
              : top.name
                ? `${top.name}: ${o.userData.item ?? o.parent?.userData.item ?? o.userData.name ?? o.name}`
                : `other ${o.type}`;
      const spot = o.userData.spot;
      const room = top.name && top.name !== 'outside' && o.name !== 'shadows';
      if (pass === 'visitor' && room && spot) {
        const v = world.view.eyeOf(camera);
        const px = (spot.size * v.sharp) / Math.max(0.1, spot.box.distanceToPoint(v.eye));
        const b = [6, 12, 25, 50, 100].find(n => px < n) ?? 'more';
        const q = sizes.get(b) ?? [0, 0];
        q[0] += 1 / FRAMES;
        q[1] += tris / FRAMES;
        sizes.set(b, q);
      }
      const add = (m, k) => {
        const q = m.get(k) ?? [0, 0];
        q[0] += 1 / FRAMES;
        q[1] += tris / FRAMES;
        m.set(k, q);
      };
      add(sums, pass);
      add(kinds, `${pass} | ${kind}`);
      if (pass === 'visitor') add(groups, plant ? 'plants' : top.name || kind);
      plain(o, scene, camera, ...rest);
    };
    renderer.info.autoReset = false;
    renderer.info.reset();
    const t = performance.now();
    const each = [];
    for (let i = 0; i < FRAMES; i++) {
      const a = performance.now();
      world.update(0.0166, lab.camera);
      lab.draw();
      each.push(performance.now() - a);
      await next();
    }
    const info = {
      calls: (renderer.info.render.drawCalls ?? renderer.info.render.calls) / FRAMES,
      tris: renderer.info.render.triangles / FRAMES,
      cpu: each.sort((a, b) => a - b)[FRAMES >> 1],
      long: each[Math.floor(FRAMES * 0.95)],
      ms: (performance.now() - t) / FRAMES,
    };
    renderer.info.autoReset = true;
    world.view.plain = plain;
    return { info, sums: [...sums], kinds: [...kinds], sizes: [...sizes], groups: [...groups] };
  }, s);
  all.push([s.name, r.info]);
  const f = ([k, [c, t]]) => `${k}: ${c.toFixed(1)} draws, ${(t / 1e3).toFixed(0)}k`;
  console.log(
    `\n== ${s.name}: ${r.info.calls.toFixed(0)} draws, ${(r.info.tris / 1e6).toFixed(2)} M triangles, ${r.info.cpu.toFixed(1)} ms of processor, ${r.info.long.toFixed(1)} in every twentieth picture`,
  );
  console.log('  ' + r.sums.sort().map(f).join(' | '));
  console.log(
    '  the visitor sees: ' +
      r.groups
        .sort((a, b) => b[1][0] - a[1][0])
        .slice(0, 18)
        .map(f)
        .join(' | '),
  );
  console.log('  things in rooms, by their size in pixels, below: ' + r.sizes.map(f).join(' | '));
  console.log('  most triangles:');
  for (const k of r.kinds.sort((a, b) => b[1][1] - a[1][1]).slice(0, more)) console.log('    ' + f(k));
  const by = new Map();
  for (const [k, [c]] of r.kinds) {
    const n = k.replace(/(: |plant )(.+)/, (_, a, b) => a + (a === ': ' ? b.replace(/[-/].*/, '') : ''));
    by.set(n, (by.get(n) ?? 0) + c);
  }
  console.log(
    '  most draws: ' +
      [...by]
        .sort((a, b) => b[1] - a[1])
        .slice(0, more)
        .map(([k, c]) => `${k} ${c.toFixed(1)}`)
        .join(', '),
  );
}
console.log(
  '\n' +
    all
      .map(
        ([n, i]) =>
          `${n.padEnd(12)} ${i.calls.toFixed(0).padStart(5)} draws ${(i.tris / 1e6).toFixed(2).padStart(6)} M  ${i.cpu.toFixed(1).padStart(5)} ms`,
      )
      .join('\n'),
);
await close();
await server.close();
process.exit(0);
