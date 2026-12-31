// Pictures of the characters for judging their design: all with the same light, camera, and background. Pack them first (pipeline/people.py).
//   node tools/people-mockups.mjs <folder> [person-a,person-c | all] [portrait,turn,poses,arms,house,rest,hide,walk,hiding,lineup] [--webgl]
// Writes <id>-portrait.png, -turn.png (front, three-quarter, side, back), -poses.png, -arms.png (both hands close by), -use.png (what they do in the house), -walk.webm, and lineup.png.
import { launch } from './browser.mjs';
import { createServer } from 'vite';
import { execFileSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
const flags = process.argv.slice(2);
const [out = '../build/people-mockups', only = 'all', what = 'portrait,turn'] = flags.filter(a => !a.startsWith('--'));
const want = what.split(',');
mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const ids = only === 'all' ? ['person-a', 'person-b', 'person-c', 'person-d'] : only.split(',');
const webgl = flags.includes('--webgl');
const { page, close } = await launch({ width: 2000, height: 1000, webgpu: !webgl });
const temp = [];
let made = 0;
try {
  await page.goto(
    `http://localhost:${server.httpServer.address().port}/lab/people.html?bare&who=${ids.join(',')}${webgl ? '&webgl' : ''}`,
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 90000 });
  const bad = await page.evaluate(() => window.labError);
  if (bad) throw new Error(bad);
  const tall = await page.evaluate(() => {
    lab.stop();
    lab.light('studio');
    lab.view.free = true;
    return Object.fromEntries(lab.cast.map(c => [c.p.id, c.p.facts.height]));
  });
  /** Shows some of them doing something for a while, from an angle. turn: how far they are turned away from the camera. Returns the file. */
  const shot = async (crop, o, file = `${out}/.${made++}.png`) => {
    await page.evaluate(
      async ({ ids, turn, at, high, fov, far, gap, act, secs, held, aside }) => {
        const shown = ids.map(id => lab.cast.find(c => c.p.id === id));
        for (const c of lab.cast) c.p.root.visible = shown.includes(c);
        shown.forEach((c, i) => {
          c.at.set((i - (ids.length - 1) / 2) * gap, 0, 0);
          c.way = Math.PI;
        });
        lab.act(act);
        lab.hold(held);
        for (const c of shown) c.p.blink = { next: 1e9, t: 9 };
        for (let i = 0; i < secs * 60; i++) lab.tick(1 / 60);
        const x = ids.length > 1 ? 0 : shown[0].at.x;
        const z = shown[0].at.z;
        const a = (-turn * Math.PI) / 180;
        lab.camera.fov = fov;
        lab.camera.updateProjectionMatrix();
        lab.camera.position.set(x + Math.sin(a) * far, at + high, z + Math.cos(a) * far);
        lab.camera.lookAt(x + Math.cos(a) * aside, at, z - Math.sin(a) * aside);
        for (let i = 0; i < 3; i++) {
          lab.frame();
          await new Promise(r => requestAnimationFrame(r));
        }
      },
      { turn: 0, high: 0.1, gap: 0.8, act: 'stand', secs: 1.4, held: '', aside: 0, ...o },
    );
    await page.screenshot({ path: file, clip: { x: 1000 - crop / 2, y: 0, width: crop, height: 1000 } });
    return file;
  };
  const row = (files, to) => {
    temp.push(...files);
    execFileSync('magick', [...files, '+append', '-strip', to]);
  };
  const whole = h => ({ at: h / 2, fov: (2 * Math.atan((h * 0.54) / 7) * 180) / Math.PI, far: 7, high: 0.25 });
  for (const id of ids) {
    const h = tall[id];
    const base = { ids: [id], ...whole(h) };
    const name = `${out}/${id}`;
    const many = async (list, crop, to) => {
      const f = [];
      for (const o of list) f.push(await shot(crop, { ...base, ...o }));
      row(f, to);
    };
    if (want.includes('portrait'))
      await many(
        [{ turn: 0 }, { turn: 28 }, { turn: 90 }].map(o => ({ at: h - 0.17, fov: 12.5, far: 2.35, high: 0.03, ...o })),
        660,
        `${name}-portrait.png`,
      );
    if (want.includes('turn'))
      await many(
        [0, 40, 90, 180].map(turn => ({ turn })),
        480,
        `${name}-turn.png`,
      );
    if (want.includes('poses'))
      await many(
        [
          { turn: 25 },
          { act: 'walk', secs: 1.02, turn: 50 },
          { act: 'hurry', secs: 0.93, turn: 55 },
          { act: 'sofa', turn: 40 },
          { held: 'drink', turn: 25 },
          { act: 'sip', held: 'drink', secs: 0.95, turn: 35 },
        ],
        640,
        `${name}-poses.png`,
      );
    if (want.includes('arms'))
      await many(
        [0, 45, 90, 180].map(turn => ({
          turn,
          at: h * 0.6,
          fov: (2 * Math.atan((h * 0.26) / 5) * 180) / Math.PI,
          far: 5,
          high: 0.05,
        })),
        480,
        `${name}-arms.png`,
      );
    if (want.includes('house'))
      await many(
        [
          { act: 'mower', turn: 45 },
          { act: 'chair', turn: 90 },
          { act: 'duck', turn: 60 },
          { act: 'use', secs: 0.45, turn: 60 },
          { act: 'jump', secs: 2.35, turn: 60, at: h / 2 + 0.45 },
          { act: 'swing', turn: 45 },
        ],
        640,
        `${name}-use.png`,
      );
    if (want.includes('rest'))
      await many(
        [
          { act: 'bed', turn: 60, high: 1.6, at: 0.75, fov: 20 },
          { act: 'bed', turn: 0, high: 1.2, at: 0.8 },
          { act: 'sofa', held: 'remote', turn: 35 },
          { act: 'use', held: 'remote', secs: 0.45, turn: 35 },
        ],
        720,
        `${name}-rest.png`,
      );
    if (want.includes('hide')) {
      // the poses for hide and seek, and how high the lowest spot of each part of the body is above the floor
      const low = { secs: 2, high: 0.75, at: 0.32, fov: 17 };
      const up = { secs: 2, high: 0.3, at: h / 2 + 0.06, fov: 17 };
      await many(
        [
          { act: 'duck', turn: 40 },
          { act: 'curl', turn: 60 },
          { act: 'tummy', turn: 35 },
          { act: 'supine', turn: 40 },
          { act: 'side', turn: 15 },
          { act: 'ball', turn: 45 },
          { act: 'ball', turn: 110 },
        ].map(o => ({ ...low, ...o })),
        720,
        `${name}-low.png`,
      );
      await many(
        [
          { act: 'wall', turn: 30 },
          { act: 'peek', turn: 10 },
          { act: 'peek', turn: 150 },
          { act: 'count', turn: 125 },
          { act: 'count', turn: 75 },
          { act: 'tree', turn: 15, at: h / 2 + 0.2, fov: 19.5 },
        ].map(o => ({ ...up, ...o })),
        640,
        `${name}-up.png`,
      );
      console.log(
        id,
        await page.evaluate(id => {
          const c = lab.cast.find(q => q.p.id === id);
          const out = {};
          const v = new lab.THREE.Vector3();
          for (const act of ['curl', 'tummy', 'supine', 'side', 'ball', 'wall', 'peek', 'count', 'tree']) {
            lab.act(act);
            for (let i = 0; i < 90; i++) lab.tick(1 / 60);
            c.p.root.updateMatrixWorld(true);
            const part = {};
            for (const m of c.p.meshes) {
              m.skeleton.update();
              const J = m.geometry.attributes.skinIndex;
              const n = J.count;
              for (let i = 0; i < n; i += 3) {
                const b = m.skeleton.bones[J.getX(i)].name;
                const k = b.replace(/[0-9]|_.*/g, '');
                const g = /thumb|index|middle|ring|little|hand/.test(k)
                  ? 'hand'
                  : /spine|chest|hips/.test(k)
                    ? 'trunk'
                    : /fore|arm|clav/.test(k)
                      ? 'arm'
                      : /foot|toe/.test(k)
                        ? 'foot'
                        : /eye|lid|neck|head/.test(k)
                          ? 'head'
                          : k;
                m.getVertexPosition(i, v).applyMatrix4(m.matrixWorld);
                part[g] = Math.min(part[g] ?? 9, v.y);
              }
            }
            out[act] = Object.entries(part)
              .map(([k, y]) => `${k} ${Math.round(y * 100)}`)
              .join(', ');
          }
          return out;
        }, id),
      );
    }
    if (want.includes('walk')) {
      // three seconds of walking beside them
      const n = 66;
      for (let i = 0; i < n; i++)
        await page
          .evaluate(
            async ({ id, i, h }) => {
              const c = lab.cast.find(q => q.p.id === id);
              if (!i) {
                for (const o of lab.cast) o.p.root.visible = o === c;
                c.at.set(0, 0, 0);
                c.way = Math.PI;
                lab.hold('');
                lab.act('walk');
                for (let k = 0; k < 90; k++) lab.tick(1 / 60);
              }
              lab.tick(1 / 30);
              const a = -0.8;
              lab.camera.fov = (2 * Math.atan((h * 0.56) / 7) * 180) / Math.PI;
              lab.camera.updateProjectionMatrix();
              lab.camera.position.set(c.at.x + Math.sin(a) * 7, h / 2 + 0.25, c.at.z + Math.cos(a) * 7);
              lab.camera.lookAt(c.at.x, h / 2, c.at.z);
              lab.frame();
              await new Promise(r => requestAnimationFrame(r));
            },
            { id, i, h },
          )
          .then(() =>
            page.screenshot({
              path: `${out}/.w${String(i).padStart(3, '0')}.jpg`,
              type: 'jpeg',
              quality: 94,
              clip: { x: 700, y: 0, width: 600, height: 1000 },
            }),
          );
      execFileSync('ffmpeg', [
        '-y',
        '-loglevel',
        'error',
        '-framerate',
        '30',
        '-i',
        `${out}/.w%03d.jpg`,
        '-map_metadata',
        '-1',
        '-c:v',
        'libvpx-vp9',
        '-b:v',
        '0',
        '-crf',
        '30',
        '-row-mt',
        '1',
        '-cpu-used',
        '4',
        `${name}-walk.webm`,
      ]);
      for (let i = 0; i < n; i++) temp.push(`${out}/.w${String(i).padStart(3, '0')}.jpg`);
    }
  }
  if (want.includes('hiding')) {
    // all four hiding at once
    await page.evaluate(async () => {
      const spots = {
        'person-a': ['tummy', 0.15, 1.0, 14],
        'person-b': ['ball', -0.95, 0.25, 22],
        'person-c': ['tree', 0.55, -0.7, 0],
        'person-d': ['peek', 1.75, -0.35, 0],
      };
      for (const c of lab.cast) {
        const [act, x, z, turn] = spots[c.p.id];
        c.p.root.visible = true;
        c.at.set(x, 0, z);
        c.way = Math.PI + (turn * Math.PI) / 180;
        c.p.blink = { next: 1e9, t: 9 };
        lab.act(act, [c]);
      }
      lab.hold('');
      for (let i = 0; i < 150; i++) lab.tick(1 / 60);
      lab.camera.fov = 19;
      lab.camera.updateProjectionMatrix();
      lab.camera.position.set(0.3, 1.5, 7.6);
      lab.camera.lookAt(0.3, 0.85, 0);
      for (let i = 0; i < 3; i++) {
        lab.frame();
        await new Promise(r => requestAnimationFrame(r));
      }
    });
    await page.screenshot({ path: `${out}/hiding.png` });
    execFileSync('mogrify', ['-strip', `${out}/hiding.png`]);
  }
  if (want.includes('lineup')) {
    await shot(2000, { ids, at: 0.93, fov: 15.5, far: 7.4, high: 0.3, gap: 0.82 }, `${out}/lineup.png`);
    execFileSync('mogrify', ['-strip', `${out}/lineup.png`]);
  }
} finally {
  for (const f of new Set(temp)) rmSync(f, { force: true });
  await close();
  await server.close();
}
process.exit(0);
