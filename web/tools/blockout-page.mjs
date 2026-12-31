// Packs the blockout into one file that opens without a server.   node tools/blockout-page.mjs [out.html]
import { build } from 'vite';
import { gzipSync } from 'node:zlib';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const web = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const root = resolve(web, '..');
const out = resolve(process.argv[2] ?? `${root}/build/review/blockout.html`);
const { output } = await build({
  root: web,
  logLevel: 'error',
  publicDir: false,
  build: {
    write: false,
    modulePreload: false,
    rollupOptions: { input: `${web}/blockout.html`, output: { codeSplitting: false } },
  },
});
const js = output.find(o => o.type === 'chunk').code;
const css = output.find(o => o.fileName.endsWith('.css')).source;
const json = readFileSync(`${root}/build/blockout/blockout.json`);
const size = Buffer.alloc(4);
size.writeUInt32LE(json.length);
const data = gzipSync(Buffer.concat([size, json, readFileSync(`${root}/build/blockout/shell.bin`)]), {
  level: 9,
}).toString('base64');
const html = readFileSync(`${web}/blockout.html`, 'utf8')
  .replace(/\s*<link rel="stylesheet".*?>/, () => `\n    <style>${css}</style>`)
  .replace(
    /<script type="module".*?<\/script>/,
    () =>
      `<script type="application/octet-stream" id="house-data">${data}</script>\n    <script type="module">${js.replaceAll('</script', '<\\/script')}</script>`,
  );
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, html);
console.log(out, `${(html.length / 1e6).toFixed(1)} MB`);
