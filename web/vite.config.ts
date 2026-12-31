import { defineConfig } from 'vite';
import { readdirSync, statSync } from 'node:fs';
import { devnotes } from './tools/devnotes-plugin.mjs';
import { TITLE } from './src/house.ts';
import { furniture } from './tools/furniture-plugin.mjs';
/** Cloudflare refuses single files over 25 MiB, so the build stops first. */
let out = '';
const sizes = {
  name: 'file-sizes',
  apply: 'build' as const,
  configResolved(c: { build: { outDir: string; write: boolean } }) {
    out = c.build.write ? c.build.outDir : '';
  },
  closeBundle() {
    if (out)
      for (const f of readdirSync(out, { recursive: true }) as string[]) {
        const s = statSync(`${out}/${f}`);
        if (s.isFile() && s.size > 25 * 2 ** 20)
          throw new Error(`${f} is ${(s.size / 2 ** 20).toFixed(1)} MiB. Hosting allows 25 at most.`);
      }
  },
};
/** The name of the house stands in src/house.ts alone. */
const named = { name: 'title', transformIndexHtml: (html: string) => html.replaceAll('%TITLE%', TITLE) };
export default defineConfig({
  base: './',
  publicDir: process.env.HOUSE_FILES ?? 'public', // tests can run with other packed files than those in build/pack
  plugins: [devnotes, furniture, sizes, named],
  server: { proxy: { '/together': { target: 'ws://localhost:8790', ws: true }, '/logbook': 'http://localhost:8790' } }, // the service for visitors together, if it runs on this computer: see web/server
  build: { target: 'es2023', chunkSizeWarningLimit: 2000 },
  resolve: { alias: [{ find: /^three$/, replacement: 'three/webgpu' }] }, // add-ons ask for 'three'; one copy is enough
  optimizeDeps: { exclude: ['three/addons/loaders/KTX2Loader.js'] }, // it finds its decoder next to itself
});
