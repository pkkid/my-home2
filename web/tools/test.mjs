// The only way to run the tests.   node web/tools/test.mjs                 lists them
//   node web/tools/test.mjs doors piano     up to 3 tests, for what you changed
//   node web/tools/test.mjs --full          the set for a release, never more than 15 minutes. ONLY when the owner asks, normally before a deployment
//   node web/tools/test.mjs --failed        only what failed the last time
//   --webgpu   the other renderer, only for new drawing code. The logs are in build/tmp/tests/
// Several tests run side by side. All worktrees share the places, and each worktree has one run at a time, so nobody can queue up a pile of tests.
import { spawn, spawnSync } from 'node:child_process';
import { appendFileSync, createWriteStream, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { TESTS } from './tests.mjs';
const web = resolve(import.meta.dirname, '..');
const build = resolve(web, '../build');
const logs = join(build, 'tmp/tests');
const PLACES = +(process.env.PLACES ?? 1);
const LIMIT = +(process.env.LIMIT ?? 120);
const MOST = 3;
const WHOLE = 15;
mkdirSync(logs, { recursive: true });
const args = process.argv.slice(2);
const full = args.includes('--full');
const webgpu = args.includes('--webgpu');
const memo = join(logs, 'failed.json');
const failed = (() => {
  try {
    return JSON.parse(readFileSync(memo, 'utf8'));
  } catch {
    return [];
  }
})().filter(n => TESTS[n] && !TESTS[n].off);
const again = args.includes('--failed');
const names = again ? failed : args.filter(a => !a.startsWith('--'));
if (again && !names.length) {
  console.log('Nothing failed the last time.');
  process.exit(0);
}
if (!full && !names.length) {
  for (const [n, t] of Object.entries(TESTS))
    console.log(`${n.padEnd(12)} ${t.off ? '(off) ' : t.full === false ? '(not in --full) ' : ''}${t.about}`);
  process.exit(0);
}
const wrong = names.filter(n => !TESTS[n]);
if (wrong.length) {
  console.log(`No such test: ${wrong.join(', ')}. Without a name this lists them.`);
  process.exit(2);
}
const idle = names.filter(n => TESTS[n].off);
if (idle.length) {
  for (const n of idle) console.log(`${n} is off: ${TESTS[n].off}.`);
  process.exit(2);
}
if (!full && !again && names.length > MOST) {
  console.log(
    `At most ${MOST} tests at a time. Run only what your change can break. The full set waits until the owner asks for it.`,
  );
  process.exit(2);
}
// One run for each worktree: this process starts itself again under a lock that does not wait.
if (process.env.TEST_RUN !== 'yes') {
  const r = spawnSync(
    'flock',
    ['-n', '-E', '75', join(build, 'tmp/test-run.lock'), process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit', env: { ...process.env, TEST_RUN: 'yes' } },
  );
  if (r.status === 75)
    console.log('Tests of this worktree are already running or waiting. Wait for them instead of queueing more.');
  process.exit(r.status ?? 1);
}
const lock = realpathSync(join(build, 'browser.lock'));
const nap = ms => new Promise(r => setTimeout(r, ms));
const began = Date.now();
const secs = t => Math.round((Date.now() - t) / 1000);
/** Runs one test in a free place. Pictures and speed measurements take browser.lock for themselves, tests share it. A page needs up to 5 GB, and 3 more must stay free for bakes and builds. */
const NEED = 5;
const SPARE = 3;
const LOW = 1.5;
let told = false;
const now = new Set();
const left = () => +/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1] / 1e6;
const end = p => {
  try {
    process.kill(-p.pid, 'SIGTERM');
  } catch {
    /* already gone */
  }
};
for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP'])
  process.on(s, () => {
    now.forEach(end);
    setTimeout(() => process.exit(1), 2500);
  });
async function run(name) {
  const { file, args: more = [], node, pages = 1 } = TESTS[name];
  const log = join(logs, `${name}${webgpu ? '-webgpu' : ''}.txt`);
  const test = [process.execPath, join(web, file), ...(node || webgpu ? [] : ['--webgl']), ...more];
  for (let k = 0; ; k++) {
    // The gate lets one page start at a time and grow before the next one looks at the memory. The second place opens only with 16 GB free
    const cmd = node
      ? test
      : [
          'flock',
          '-n',
          '-E',
          '75',
          join(dirname(lock), `browser-${(k % PLACES) + 1}.lock`),
          'flock',
          '-s',
          lock,
          join(web, 'tools/test-gate.sh'),
          String(NEED * pages + (k % PLACES ? 11 : SPARE)),
          join(dirname(lock), 'browser-gate.lock'),
          join(web, '../pipeline/capped.sh'),
          String(NEED * pages + 1),
          'timeout',
          '-k',
          '5',
          String(LIMIT),
          ...test,
        ];
    const out = createWriteStream(log);
    const p = spawn(cmd[0], cmd.slice(1), {
      cwd: web,
      detached: true,
      env: { ...process.env, TEST_RUN: 'yes', ...(full && { OWNER_ALLOWED: 'yes' }) },
    });
    now.add(p);
    let t = Date.now();
    p.stdout.pipe(out, { end: false });
    p.stderr.on('data', d => {
      if (/^GATE wait/.test(d) && !told) {
        told = true;
        console.log('Waiting for free memory: a page needs 5 GB, and 3 more must stay free...');
      } else if (/^GATE go/.test(d)) t = Date.now();
      else out.write(d);
    });
    let short = false;
    const watch = node
      ? 0
      : setInterval(() => {
          if (!short && left() < LOW) {
            short = true;
            end(p);
          }
        }, 1000); // somebody else started something large: make room, and try again later
    const code = await new Promise(r => p.on('close', r));
    clearInterval(watch);
    now.delete(p);
    await new Promise(r => out.end(r));
    if (code === 75) {
      await nap(k % PLACES === PLACES - 1 ? 1000 : 10);
      continue;
    }
    if (short) {
      console.log(`     ${name}: memory ran low, starts again later`);
      await nap(15000);
      continue;
    }
    if (code === 124 || code === 137)
      appendFileSync(
        log,
        `\nFAIL stopped after ${secs(t)} seconds, or it used too much memory. Limit: ${LIMIT} seconds, ${NEED * pages + 1} GB\n`,
      );
    const said = readFileSync(log, 'utf8')
      .split('\n')
      .filter(l => /FAIL|^BAD|DIFFERS|PROBLEM|something missing/.test(l))
      .slice(0, 12);
    console.log(`${code ? 'FAIL' : 'ok  '} ${name.padEnd(12)} ${secs(t)} s`);
    if (code)
      for (const l of said.length ? said : [readFileSync(log, 'utf8').trim().slice(-400)])
        console.log('       ', l.slice(0, 220));
    return !code;
  }
}
const todo = (full ? Object.keys(TESTS).filter(n => TESTS[n].full !== false) : names).sort(
  (a, b) => (TESTS[b].seconds ?? 1) - (TESTS[a].seconds ?? 1),
);
let bad = 0;
const lost = new Set(failed);
await Promise.all(
  Array.from({ length: PLACES }, async () => {
    while (todo.length && secs(began) < WHOLE * 60) {
      const n = todo.shift();
      if (await run(n)) lost.delete(n);
      else {
        bad++;
        lost.add(n);
      }
      writeFileSync(memo, JSON.stringify([...lost]));
    }
  }),
);
if (todo.length) console.log(`Stopped after ${WHOLE} minutes. Not run: ${todo.join(', ')}`);
console.log(
  `${bad ? `${bad} failed` : 'all good'}, ${Math.floor(secs(began) / 60)} min ${secs(began) % 60} s. Logs: ${logs}`,
);
process.exit(bad ? 1 : 0);
