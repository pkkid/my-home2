// The games at the real dining table, each from its box to the last count and back into the box, all in one house. The rules alone are in server/*.test.mjs.
//   node tools/tables-test.mjs [--only=steeple,letters,rails] [--webgl] [--phone]      SHOTS=<folder> also takes pictures. Start it with test.mjs
import { args, run, visitor } from './stage.mjs';
import { play as letters } from './tables/letters.mjs';
import { play as rails } from './tables/rails.mjs';
import { play as steeple } from './tables/steeple.mjs';

const only = process.argv
  .find(a => a.startsWith('--only='))
  ?.slice(7)
  .split(',');
await run(async () => {
  const v = await visitor('table', { phone: args.phone });
  for (const [name, play] of Object.entries({ steeple, letters, rails }))
    if (!only || only.includes(name)) await play(v);
});
