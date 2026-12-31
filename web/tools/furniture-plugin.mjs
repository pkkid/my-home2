// Development only: moving furniture in the game (B). Saves where pieces stand in house/, and has their light baked again while the owner looks on.
// The baker is pipeline/bl/live.py, one Blender for the room the owner is in. pipeline/live_pack.py packs its light for the browser.
import { spawn } from 'node:child_process';
import {
  createReadStream,
  existsSync,
  readdirSync,
  readFileSync,
  realpathSync,
  renameSync,
  writeFileSync,
} from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline';

const WEB = resolve(fileURLToPath(import.meta.url), '../..');
const NAME = /^[a-z0-9-]+$/;
const LAYER = /^[a-z0-9+-]+$/;
/** The house whose light the page shows, also when the page comes from a second checkout. */
const ROOT = () => {
  if (process.env.FURNITURE_ROOT) return process.env.FURNITURE_ROOT;
  const pack = join(WEB, 'public/data');
  return existsSync(pack) ? resolve(realpathSync(pack), '../..') : resolve(WEB, '..');
};
const json = f => JSON.parse(readFileSync(f, 'utf8'));
const whole = (f, text) => {
  writeFileSync(f + '.part', text);
  renameSync(f + '.part', f);
};
/** What belongs to the building. */
const BUILT_IN =
  /(^|-)(outlet|register|hatch|thermostat|climate-control|wall-control|opener|post|base|uppers|sink|faucet|toilet|vanity|fireplace|curtain|blind|shade|tub|shower|paper-holder|vent|end-panel|cubby|microwave|range|heater|mini-split|bar-top|decal|dart-cabinet|dart-backing|dishwasher|counter|mirror-cabinet)(-|$)/;
const BEDS = /^primary-bed-base$|^family-chest/;

/** Every piece in the rooms: where it is by the layout files, and where it was when the house was built. */
export function pieces(root = ROOT()) {
  const scene = json(join(root, 'build/house/scene.json'));
  const out = [];
  const names = new Map();
  const asset = id => {
    if (!names.has(id)) {
      const f = join(root, 'assets', id ?? '', 'asset.json');
      names.set(id, id && existsSync(f) ? json(f) : {});
    }
    return names.get(id);
  };
  const home = new Map(
    Object.entries(scene.chunks).flatMap(([c, v]) => [...(v.rooms ?? []), ...(v.closets ?? [])].map(r => [r, c])),
  );
  const add = (id, room, more) => {
    const chunk = home.get(room);
    if (!chunk || !scene.placed?.[id]) return;
    const outdoors = chunk === 'outside';
    out.push({
      id,
      room,
      chunk,
      built: scene.placed[id],
      fixed: outdoors || (!BEDS.test(id) && BUILT_IN.test(id)),
      ...more,
    });
  };
  for (const f of readdirSync(join(root, 'house/layout')).filter(f => f.endsWith('.json'))) {
    const d = json(join(root, 'house/layout', f));
    for (const i of d.items ?? []) {
      const a = asset(i.asset);
      add(i.id, d.room, {
        name: a.name ?? i.asset,
        at: [...i.position, i.rotation ?? 0],
        size: i.size,
        on: i.on,
        hangs: a.origin === 'wall' || a.origin === 'ceiling',
      });
    }
    for (const a of d.art ?? [])
      if (a.center)
        add(a.id, d.room, {
          name: 'picture',
          at: [...a.center, 0],
          size: [a.size?.[0] ?? 0.3, 0.05, a.size?.[1] ?? 0.3],
          hangs: true,
          wall: a.wall,
          on: a.on,
        });
  }
  const inside = new Map();
  for (const f of readdirSync(join(root, 'house/layout')).filter(f => f.endsWith('.json'))) {
    const d = json(join(root, 'house/layout', f));
    for (const e of d.inside ?? []) inside.set(e.id, [e.in, d.room]);
  }
  for (const [id, [box, room]] of inside)
    add(id, room, { name: id, at: scene.placed[id], size: [0, 0, 0], in: box, fixed: true });
  for (const l of json(join(root, 'house/lights.json')).lights)
    if (l.mount && l.asset) {
      const a = asset(l.asset);
      add(l.id, l.room, {
        name: a.name ?? l.asset,
        at: [...l.mount, l.rotation ?? 0],
        size: a.size ?? [0.3, 0.3, Math.max(0.1, l.position[2] - l.mount[2])],
        ...(!['table', 'floor'].includes(l.kind) && { fixed: true }),
      });
    }
  const house = json(join(root, 'house/house.json'));
  const rooms = Object.fromEntries(
    Object.entries(house.rooms).map(([n, r]) => [n, { plan: r.floor, z: house.levels[r.level]?.z ?? 0 }]),
  );
  return { pieces: out, rooms, stamps: scene.stamps };
}

const round = v => +v.toFixed(3);
const turned = ([x, y], deg) => {
  const a = (deg * Math.PI) / 180;
  const c = Math.round(Math.cos(a) * 1e9) / 1e9;
  const s = Math.round(Math.sin(a) * 1e9) / 1e9;
  return [x * c - y * s, x * s + y * c];
};
/** Writes new places into the text of a file and leaves everything else as it is. moves: id to [x, y, z, degrees]. Returns the text and the ids that are done. */
export function rewrite(text, moves) {
  const done = [];
  const old = JSON.parse(text);
  for (const [id, to] of Object.entries(moves)) {
    const start = text.search(new RegExp(`"id":\\s*"${id}"`));
    if (start < 0) continue;
    const more = text.slice(start + 5).search(/"id":\s*"/);
    const end = more < 0 ? text.length : start + 5 + more;
    let part = text.slice(start, end);
    const list = key => {
      const m = part.match(new RegExp(`"${key}":\\s*(\\[[^\\]]*\\])`));
      return m && JSON.parse(m[1]);
    };
    const put = (key, v) => {
      part = part.replace(new RegExp(`("${key}":\\s*)(\\[[^\\]]*\\])`), (_, a, b) => {
        let i = 0;
        return (
          a +
          b.replace(/-?\d+(\.\d+)?/g, n => {
            const to = v[i++];
            return to === undefined || Math.abs(Number(n) - to) < 1e-6 ? n : String(round(to));
          })
        );
      });
    };
    const light = !!list('mount') && /"lumens"/.test(part);
    const base = light ? 'mount' : list('position') ? 'position' : 'center';
    const from = list(base);
    if (!from) continue;
    const was = Number(part.match(/"rotation":\s*(-?[\d.]+)/)?.[1] ?? 0);
    const by = to[3] - was;
    for (const other of ['mount', 'position']) {
      const p = other !== base && list(other);
      if (p) {
        const [x, y] = turned([p[0] - from[0], p[1] - from[1]], by);
        put(other, [to[0] + x, to[1] + y, to[2] + p[2] - from[2]]);
      }
    }
    put(base, to.slice(0, 3));
    if (Math.abs(by) > 1e-6) part = part.replace(/("rotation":\s*)-?[\d.]+/, (_, a) => a + round(to[3]));
    text = text.slice(0, start) + part + text.slice(end);
    done.push(id);
  }
  // Only places may change.
  const bare = o => JSON.stringify(o, (k, v) => (['position', 'mount', 'center', 'rotation'].includes(k) ? null : v));
  if (bare(JSON.parse(text)) !== bare(old)) throw new Error('The file would lose something, so nothing was saved');
  return { text, done };
}
/** Saves new places in the layout files and in lights.json. All or nothing. */
export function place(moves, root = ROOT()) {
  for (const [id, to] of Object.entries(moves))
    if (
      !NAME.test(id) ||
      !Array.isArray(to) ||
      to.length !== 4 ||
      !to.every(v => Number.isFinite(v) && Math.abs(v) < 1000)
    )
      throw new Error(`"${id}" has no proper place`);
  const files = [
    ...readdirSync(join(root, 'house/layout'))
      .filter(f => f.endsWith('.json'))
      .map(f => join(root, 'house/layout', f)),
    join(root, 'house/lights.json'),
  ];
  const left = new Set(Object.keys(moves));
  const write = [];
  for (const f of files) {
    const text = readFileSync(f, 'utf8');
    if (![...left].some(id => text.includes(`"${id}"`))) continue;
    const r = rewrite(text, Object.fromEntries([...left].map(id => [id, moves[id]])));
    for (const id of r.done) left.delete(id);
    if (r.done.length) write.push([f, r.text]);
  }
  if (left.size) throw new Error(`Not in house/: ${[...left].join(', ')}`);
  for (const [f, text] of write) whole(f, text);
}

export const furniture = {
  name: 'furniture',
  apply: 'serve',
  configureServer(vite) {
    let baker = null;
    let packer = null;
    let wanted = null;
    let waiting = [];
    const tell = data => vite.ws.send('furniture:light', data);
    const live = (a, l, end) => join(ROOT(), 'build/house/live', a, l + end);
    const quit = p => {
      try {
        process.kill(-p.pid);
      } catch {
        /* already gone */
      }
    };
    const run = (cmd, args) => spawn(cmd, args, { cwd: ROOT(), detached: true, stdio: ['pipe', 'pipe', 'inherit'] });
    const pack = (atlas, layer) => {
      if (!packer) {
        packer = run('./pipeline/capped.sh', ['5', './pipeline/live_pack.py']);
        const mine = packer;
        let ready = false;
        mine.stdin.on('error', () => {});
        createInterface({ input: mine.stdout }).on('line', l => {
          if (l === 'ready') {
            ready = true;
            for (const w of waiting) mine.stdin.write(w);
            waiting = [];
          } else {
            const [atlas, layer] = l.split(' ');
            if (LAYER.test(layer ?? '') && existsSync(live(atlas, layer, '.packed')))
              tell({ atlas, layer, key: readFileSync(live(atlas, layer, '.packed'), 'utf8').split(' ')[1] });
          }
        });
        mine.on('exit', () => {
          if (packer === mine) {
            packer = null;
            waiting = [];
          }
        });
        mine.send1 = s => {
          if (ready) mine.stdin.write(s);
          else waiting.push(s);
        };
      }
      packer.send1(`${atlas} ${layer}`.trim() + '\n');
    };
    const start = () => {
      if (!wanted) return;
      const { chunk, first } = wanted;
      wanted = null;
      if (available() < 8) {
        tell({ state: 'memory' });
        return;
      }
      baker = run('./pipeline/capped.sh', ['12', './pipeline/run.sh', 'house', '_bake', '--rooms', chunk, '--live']);
      const mine = baker;
      mine.chunk = chunk;
      mine.stdin.on('error', () => {});
      tell({ state: 'starting', chunk });
      mine.stdin.write(JSON.stringify({ first }) + '\n');
      createInterface({ input: mine.stdout }).on('line', l => {
        if (!l.startsWith('LIVE ')) {
          if (/rror|bad light/.test(l)) vite.config.logger.error(`light: ${l}`);
          return;
        }
        if (baker !== mine) return;
        const q = JSON.parse(l.slice(5));
        if (q.ready) {
          pack(q.atlases[0], '');
          tell({ state: 'ready', chunk });
        } else if (q.back) tell({ back: q.back });
        else {
          tell({ state: q.warm ? 'warming' : 'working', chunk, left: q.left, first: q.first });
          if (q.layer) pack(q.atlas, q.layer);
        }
      });
      mine.on('exit', () => {
        if (baker === mine) {
          baker = null;
          tell({ state: 'stopped', chunk });
          start();
        }
      });
    };
    const available = () =>
      Number(readFileSync('/proc/meminfo', 'utf8').match(/MemAvailable:\s+(\d+)/)?.[1] ?? 0) / 2 ** 20;
    const stop = () => {
      for (const p of [baker, packer]) if (p) quit(p);
      baker = packer = null;
    };
    vite.httpServer?.on('close', stop);
    process.once('exit', stop);
    vite.middlewares.use('/__furniture', async (req, res) => {
      const answer = (code, body) => {
        res.statusCode = code;
        res.setHeader('Content-Type', 'application/json');
        res.end(JSON.stringify(body));
      };
      const host = req.headers.host ?? '';
      const here = /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(host);
      const url = req.url.split('?')[0];
      if (!here || (req.headers['sec-fetch-site'] && !['same-origin', 'none'].includes(req.headers['sec-fetch-site'])))
        return answer(403, { error: 'Not allowed' });
      try {
        if (req.method === 'GET') {
          const m = url.match(/^\/light\/([a-z0-9-]+)\/([a-z0-9+-]+)\.light$/);
          if (m) {
            const f = live(m[1], m[2], '.light');
            if (!existsSync(f)) return answer(404, { error: 'No such light' });
            res.setHeader('Cache-Control', 'no-store');
            return createReadStream(f).pipe(res);
          }
          const r = url.match(/^\/pieces\/([a-z0-9-]+)$/);
          if (r) {
            const f = join(ROOT(), 'build/house', r[1], 'pieces.json');
            if (!existsSync(f)) return answer(404, { error: 'Pack the house first' });
            res.setHeader('Cache-Control', 'no-cache');
            return createReadStream(f).pipe(res);
          }
          const all = pieces();
          const lights = [];
          const dir = join(ROOT(), 'build/house/live');
          for (const a of existsSync(dir) ? readdirSync(dir) : [])
            for (const f of readdirSync(join(dir, a)).filter(f => f.endsWith('.packed'))) {
              const [stamp, key] = readFileSync(join(dir, a, f), 'utf8').split(' ');
              if (stamp === all.stamps[a]) lights.push({ atlas: a, layer: f.slice(0, -7), key });
            }
          return answer(200, { ...all, lights });
        }
        if (
          req.method !== 'POST' ||
          req.headers.origin !== `http://${host}` ||
          !req.headers['content-type']?.startsWith('application/json')
        )
          return answer(403, { error: 'Not allowed' });
        const parts = [];
        let size = 0;
        for await (const p of req) {
          size += p.length;
          if (size > 1e6) return answer(413, { error: 'Too much' });
          parts.push(p);
        }
        const q = JSON.parse(Buffer.concat(parts).toString());
        if (q.moves) place(q.moves);
        if (q.chunk !== undefined && process.env.FURNITURE_LIGHT !== 'off') {
          // the room the owner is in, or null when they are done
          if (q.chunk !== null && !NAME.test(q.chunk)) throw new Error('No such room');
          const first = (q.first ?? []).filter(l => LAYER.test(l));
          if (!q.chunk) {
            wanted = null;
            baker?.stdin.write('{"finish": true}\n');
          } else if (baker?.chunk === q.chunk && !baker.leaving) baker.stdin.write(JSON.stringify({ first }) + '\n');
          else {
            wanted = { chunk: q.chunk, first };
            if (baker) {
              baker.leaving = true;
              baker.stdin.write('{"finish": true}\n');
            } else start();
          } // the last room is finished first
        }
        answer(200, { ok: true });
      } catch (e) {
        answer(400, { error: e.message });
      }
    });
  },
};
