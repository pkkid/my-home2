// Writes web/src/channels.json, the videos the TVs choose from, as it ships with the site. It asks YouTube's public feeds, without a key and without an account.
// The feeds only know the last 15 videos and often fail for a while. Every run adds to what is there, so run it again later if channels are missing.
//   node web/tools/channels.mjs
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { CHANNELS, gather, listing, recent } from '../server/channels.ts';
const file = fileURLToPath(new URL('../src/channels.json', import.meta.url));
const old = existsSync(file) ? listing(JSON.parse(readFileSync(file, 'utf8'))) : null;
const { list, missed } = await gather(old, { get: fetch, requests: 200 });
writeFileSync(
  file,
  `{ "made": ${JSON.stringify(list.made)}, "channels": {\n${Object.entries(list.channels)
    .map(([c, v]) => `  ${JSON.stringify(c)}: ${JSON.stringify(v)}`)
    .join(',\n')}\n} }\n`,
);
for (const c in CHANNELS)
  console.log(
    c.padEnd(22),
    String(recent(list.channels[c]).length).padStart(3),
    'videos',
    missed.includes(c) ? '(no answer this time)' : '',
  );
