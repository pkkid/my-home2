// Packs Epoch 95 into one page that opens without a server and without the house: node tools/epoch-page.mjs [file]
import { build } from 'vite';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
const web = resolve(import.meta.dirname, '..');
const to = resolve(process.argv[2] ?? `${web}/../build/review/epoch-95.html`);
const [{ output }] = [
  await build({
    root: web,
    configFile: false,
    logLevel: 'error',
    publicDir: false,
    build: {
      write: false,
      target: 'es2023',
      lib: { entry: `${web}/lab/epoch.ts`, formats: ['es'], fileName: 'epoch' },
    },
  }),
].flat();
const code = output.find(o => o.type === 'chunk').code.replaceAll('</script', '<\\/script');
const page = readFileSync(`${web}/lab/epoch.html`, 'utf8').replace(
  /<script type="module" src="[^"]+"><\/script>/,
  () => `<script type="module">${code}</script>`,
);
if (output.length > 1 || !page.includes(code)) throw new Error('The page did not become one file.');
mkdirSync(dirname(to), { recursive: true });
writeFileSync(to, page);
console.log(to, `${Math.round(page.length / 1024)} kB`);
