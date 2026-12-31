// Puts the walkthrough online at Cloudflare. Always the last commit, never half-finished edits.
//   node web/tools/publish.mjs                          builds and checks build/online, sends nothing
//   node web/tools/publish.mjs house2.pkarma.com        the same, then publishes it there
// Both work only with OWNER_SAID_PUBLISH=yes in the environment, and only the owner says that. The other house has an address and a worker of its own, which this never touches.
// The private word list goes in through stdin for the privacy check: `<print the words> | node web/tools/publish.mjs`.
import { execFileSync } from 'node:child_process';
import {
  cpSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  symlinkSync,
  writeFileSync,
} from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../..');
if (process.env.OWNER_SAID_PUBLISH !== 'yes')
  throw new Error('Nothing is published before the owner says so. Then: OWNER_SAID_PUBLISH=yes.');
const HOST = 'house2.pkarma.com';
const WORKER = 'house2-walkthrough';
const host = process.argv[2];
const WRANGLER = 'wrangler@4.177.0';
const work = join(ROOT, 'build/publish');
const site = join(ROOT, 'build/online');
const pack = join(ROOT, 'build/pack');
const run = (cmd, args, o = {}) => execFileSync(cmd, args, { cwd: ROOT, stdio: 'inherit', ...o });
if (host && host !== HOST) throw new Error(`This house goes to ${HOST} and nowhere else.`);
let words = '';
if (!process.stdin.isTTY) for await (const part of process.stdin) words += part;
if (!words.trim()) throw new Error('No private words came in, so the privacy check cannot run.');

// Packing replaces files one by one. A copy made meanwhile would mix old and new light.
const packing = () => {
  try {
    return execFileSync('pgrep', ['-f', 'python.*pipeline/pack\\.py']).length > 0;
  } catch {
    return false;
  }
};
const steady = () => {
  if (packing()) throw new Error('pipeline/pack.py is running. Try again when it is done.');
};
steady();
const before = statSync(join(pack, 'house/scene.json')).mtimeMs;

// 1. The app, from the last commit
for (const d of [work, site]) {
  rmSync(d, { recursive: true, force: true });
  mkdirSync(d, { recursive: true });
}
run('tar', ['-x', '-C', work, '--exclude=web/public'], {
  input: execFileSync('git', ['archive', 'HEAD', 'web'], { cwd: ROOT, maxBuffer: 2 ** 30 }),
  stdio: ['pipe', 'inherit', 'inherit'],
});
symlinkSync(join(ROOT, 'web/node_modules'), join(work, 'web/node_modules'));
run('npx', ['biome', 'check', '.'], { cwd: join(work, 'web') });
run('npx', ['tsc', '--noEmit'], { cwd: join(work, 'web') });
run('npx', ['vite', 'build', '--logLevel', 'warn'], { cwd: join(work, 'web') });
cpSync(join(work, 'web/dist'), site, { recursive: true });

// 2. Only the data visitors need: no test room, no plain-shape house, no material that nothing uses
const scene = JSON.parse(readFileSync(join(pack, 'house/scene.json'), 'utf8'));
const data = join(site, 'data');
const used = new Set(scene.materials);
for (const f of ['agx.lut', 'house', 'people', 'plants', 'tv', ...[...used].map(m => `materials/${m}`)]) {
  if (!existsSync(join(pack, f))) throw new Error(`${f} is missing in build/pack.`);
  cpSync(join(pack, f), join(data, f), { recursive: true, dereference: true });
}
steady();
if (statSync(join(pack, 'house/scene.json')).mtimeMs !== before)
  throw new Error('The packed files changed during the copy. Run this again.');
// Search engines are asked to stay away while the house is unfinished. Names in assets/ change with their content.
writeFileSync(
  join(site, '_headers'),
  '/*\n  X-Robots-Tag: noindex\n  X-Content-Type-Options: nosniff\n/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n',
);

// 3. Checks
const files = readdirSync(site, { recursive: true })
  .map(f => join(site, f))
  .filter(f => statSync(f).isFile());
const sizes = files.map(f => statSync(f).size);
if (Math.max(...sizes) > 25 * 2 ** 20 || files.length > 20000)
  throw new Error('Cloudflare takes at most 25 MiB per file and 20,000 files.');
run('python3', ['pipeline/privacy_check.py', site], { input: words, stdio: ['pipe', 'inherit', 'inherit'] });
console.log(
  `build/online: ${files.length} files, ${(sizes.reduce((a, b) => a + b) / 1e6).toFixed(0)} MB, biggest ${(Math.max(...sizes) / 2 ** 20).toFixed(1)} MiB`,
);

// The service that lets visitors see each other goes along, from the same commit. It only answers at /together, /channels, and /logbook; everything else is a plain file.
rmSync(join(ROOT, 'build/service'), { recursive: true, force: true });
cpSync(join(work, 'web/server'), join(ROOT, 'build/service'), { recursive: true });
const { main, ...service } = JSON.parse(readFileSync(join(ROOT, 'build/service/wrangler.json'), 'utf8'));
const config = join(ROOT, 'build/wrangler.json');
writeFileSync(
  config,
  JSON.stringify(
    {
      ...service,
      name: WORKER,
      main: `./service/${main}`,
      assets: { directory: './online', binding: 'ASSETS' },
      workers_dev: false,
      preview_urls: false,
      ...(host && { routes: [{ pattern: host, custom_domain: true }] }),
    },
    null,
    1,
  ),
);
rmSync(work, { recursive: true, force: true });

// 4. Online. Only at the host name: the extra workers.dev and preview addresses stay off. To try build/online here first, run in build/: npx wrangler@4.177.0 dev --config wrangler.json
if (host) {
  run('npx', ['--yes', WRANGLER, 'deploy', '--config', config], {
    cwd: join(ROOT, 'build'),
    env: { ...process.env, WRANGLER_SEND_METRICS: 'false', WRANGLER_HIDE_BANNER: 'true' },
  });
}
