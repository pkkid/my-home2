// All tests of plain rules, which need no browser, and the check of style and unused code. Together they take a few seconds. Any new *.test.mjs is found by itself.   node web/tools/test.mjs rules
import { execFile } from 'node:child_process';
import { readdirSync } from 'node:fs';

/** Runs one command and says what went wrong. */
const run = (name, command, args) =>
  new Promise(done =>
    execFile(command, args, { encoding: 'utf8', timeout: 30000 }, (error, out, err) => {
      console.log(error ? `FAIL ${name}\n${(out + err).trim().slice(-700)}` : `ok   ${name}`);
      done(!error);
    }),
  );
const files = ['server', 'tools'].flatMap(d =>
  readdirSync(d)
    .filter(f => f.endsWith('.test.mjs'))
    .map(f => `${d}/${f}`),
);
const jobs = [
  () => run('style (pnpm tidy repairs most of it)', 'npx', ['biome', 'check', '.']),
  ...files.map(f => () => run(f, process.execPath, [f])),
];
let good = true;
await Promise.all(
  Array.from({ length: 6 }, async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) good = (await job()) && good;
  }),
);
process.exit(good ? 0 : 1);
