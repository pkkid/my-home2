// What the browser tests share: counting what went wrong, the real service on this computer, the house in a browser, and a clean end. A test of its own part begins below that.
//   const { check, until, nap, args } = stage;  await stage.service(8801);  const v = await stage.visitor('one', { together: true });
import { spawn } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createServer } from 'vite';
import { launch } from './browser.mjs';

const given = process.argv.slice(2);
/** What stands behind the name of the test. dir: a folder for pictures, also as SHOTS=<folder>. */
export const args = {
  webgl: given.includes('--webgl'),
  phone: given.includes('--phone'),
  upright: given.includes('--upright'),
  dir: given.find(a => !a.startsWith('--')) ?? process.env.SHOTS,
};
if (args.dir) mkdirSync(args.dir, { recursive: true });
export const nap = ms => new Promise(r => setTimeout(r, ms));
let bad = 0;
const began = Date.now();
export const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, typeof info === 'string' ? info : JSON.stringify(info));
};
export const until = async (what, s = 5) => {
  for (let i = 0; i < s * 25; i++) {
    if (await what()) return true;
    await nap(40);
  }
  return false;
};

const ends = [];
const open = [];
const services = new Set();
const kill = s => {
  try {
    process.kill(-s.pid, 'SIGTERM');
  } catch {
    /* already gone */
  }
};
process.on('exit', () => services.forEach(kill));
process.on('SIGTERM', () => process.exit(1));

let port = 0;
/** Starts the real service. vars: settings for it. change: { 'game.ts': [['HIDE = 30_000', 'HIDE = 6_000']] } starts a copy with other numbers. state: a folder that it remembers things in. Returns how to stop it. */
export async function service(at, { vars = {}, change = null, state = '' } = {}) {
  port = at;
  const work = mkdtempSync(join(tmpdir(), 'house-service-'));
  let from = 'server';
  if (change) {
    from = join(work, 'server');
    cpSync('server', from, { recursive: true });
    for (const [file, all] of Object.entries(change)) {
      const f = join(from, file);
      let s = readFileSync(f, 'utf8');
      for (const [was, now] of all) {
        if (!s.includes(was)) throw new Error(`"${was}" is not in ${file} any more`);
        s = s.replace(was, now);
      }
      writeFileSync(f, s);
    }
  }
  const s = spawn(
    'npx',
    [
      ...['-y', 'wrangler@4.177.0', 'dev', '--config', join(from, 'wrangler.json')],
      ...['--port', String(at), '--inspector-port', '0', '--persist-to', state || join(work, 'state')],
      ...Object.entries(vars).flatMap(([k, v]) => ['--var', `${k}:${v}`]),
    ],
    {
      detached: true,
      stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...process.env, WRANGLER_SEND_METRICS: 'false', CI: '1' },
    },
  );
  services.add(s);
  let said = '';
  for (const out of [s.stdout, s.stderr])
    out.on('data', d => {
      said += d;
    });
  if (!(await until(() => /Ready on/.test(said), 60)))
    throw new Error(`the service did not start: ${said.slice(-1500)}`);
  return async () => {
    if (!services.delete(s)) return;
    const gone = new Promise(r => s.once('exit', r));
    kill(s);
    await gone;
  };
}

let site = null;
/** The address of the house, with this behind it. */
export async function address(more = '') {
  site ??= (async () => {
    const proxy = port ? { '/together': { target: `ws://localhost:${port}`, ws: true } } : undefined;
    const s = await createServer({ server: { port: 0, hmr: false, watch: null, proxy }, logLevel: 'error' });
    await s.listen();
    ends.push(() => s.close());
    return s;
  })();
  const s = await site;
  return `http://localhost:${s.httpServer.address().port}/?nostream&scene=house${more}${args.webgl ? '&webgl' : ''}`;
}

/** Whatever goes wrong in a page counts. */
export const errors = (page, name) => {
  page.on('pageerror', e => check(`${name}: page error`, false, String(e.stack ?? e).slice(0, 700)));
  page.on('console', m => {
    if (/did not start|shader|WebGL.*error/i.test(m.text())) check(`${name}: console`, false, m.text().slice(0, 500));
    else if (['error', 'warning'].includes(m.type())) console.log('     browser says:', m.text().slice(0, 200));
  });
};
/** A browser with an empty page. */
export async function browse(name = 'page', more = {}) {
  const b = await launch({ width: 1280, height: 720, webgpu: !args.webgl, args: ['--mute-audio'], ...more });
  ends.unshift(b.close);
  b.page.setDefaultTimeout(180000);
  errors(b.page, name);
  return b;
}
/** Opens the house in a browser of its own and walks in. person: which character, when others are there too. */
export async function visitor(name, { together = false, person = 1, phone = false, wide = false, ...more } = {}) {
  const [width, height] = phone ? (wide ? [844, 390] : [390, 844]) : [1280, 720];
  const { page, close } = await browse(name, { width, height, phone, ...more });
  /** Through the first screen. Also after loading the page again. */
  const begin = async () => {
    if (together) {
      await page.waitForSelector('#people:not([hidden])');
      await page.click(`#people button:nth-child(${person})`);
    }
    await page.waitForFunction(() => window.lab || window.labError);
    const failed = await page.evaluate(() => window.labError);
    if (failed) throw new Error(failed);
    await page.evaluate(() => lab.rest);
    await page.waitForSelector('#enter:not([hidden])');
    await page.evaluate(() => {
      HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    });
    await page[phone ? 'tap' : 'click']('#enter');
    await nap(400);
  };
  await page.goto(await address(together ? '&together' : ''));
  const v = {
    page,
    phone,
    close,
    begin,
    prompt: () =>
      page.evaluate(() => {
        const p = document.getElementById('prompt');
        return p.classList.contains('on') ? p.innerText.replace(/\s+/g, ' ') : '';
      }),
    says: async (re, s = 6) => {
      let said = '';
      const ok = await until(async () => re.test((said = await v.prompt())), s);
      return [ok, said];
    },
    shot: async n => {
      if (args.dir) await page.screenshot({ path: `${args.dir}/${phone ? 'phone-' : ''}${n}.png` });
    },
    key: async key => {
      await page.keyboard.press(key);
      await nap(120);
    },
    /** A click or a tap on that spot of the screen. */
    press: async (x, y) => {
      if (phone) await page.touchscreen.tap(x, y);
      else {
        await page.mouse.move(x, y);
        await nap(60);
        await page.mouse.down();
        await page.mouse.up();
      }
      await nap(150);
    },
    place: (eye, to) =>
      page.evaluate(
        ([e, t]) => {
          const V = lab.THREE.Vector3;
          lab.player.place(new V(...e), new V(...t));
        },
        [eye, to],
      ),
  };
  open.push(v);
  await begin();
  return v;
}

/** A made-up visitor, who only talks to the service. */
export const stranger = (n = 0) =>
  new Promise((ok, no) => {
    const w = new WebSocket(`ws://localhost:${port}/together`, { headers: { Origin: `http://localhost:${port}` } });
    const v = {
      got: [],
      say: (...m) => w.send(JSON.stringify(m)),
      close: () => w.close(),
      of: k => v.got.filter(m => m[0] === k),
      last: k => v.of(k).at(-1),
    };
    w.onmessage = e => {
      if (e.data !== '.') v.got.push(JSON.parse(e.data));
    };
    w.onerror = () => no(new Error('refused'));
    w.onopen = () => {
      v.say('hi', `made-up-visitor-${n}-${Date.now()}`);
      ok(v);
    };
  });

/** Runs the test, closes everything, and says how it went. */
export async function run(test) {
  try {
    await test();
  } catch (e) {
    check('the test ran to its end', false, String(e.stack ?? e).slice(0, 900));
    for (const [i, v] of open.entries()) await v.shot(`broken-${i}`).catch(() => {});
  }
  for (const end of ends) await Promise.resolve(end()).catch(() => {});
  console.log(bad ? `${bad} problems` : 'all good', `${Math.round((Date.now() - began) / 1000)} s`);
  process.exit(bad ? 1 : 0);
}
