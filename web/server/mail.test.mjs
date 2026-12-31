// The mail: every delivery can be finished, and nothing but the right places counts.
import assert from 'node:assert';
import { Task } from './chores.ts';
import { delivery, IN, KEEP, MAIL, MANY, OOPS, OUT, PIECES, SIZES, share } from './mail.ts';

assert.equal(new Set(PIECES.map(p => p.id)).size, PIECES.length);
for (const p of PIECES) assert.ok(SIZES[p.shape] && p.say && p.wrong, p.id);
for (let seed = 0; seed < 100_000; seed += 37) {
  const all = delivery(seed);
  const good = all.filter(p => !p.junk).length;
  assert.equal(new Set(all.map(p => p.id)).size, MANY);
  assert.ok(good >= 3 && good <= 5, `${seed}: ${good}`);
  assert.deepEqual(delivery(seed), all);
  assert.equal(share(all.map(p => (p.junk ? OUT : IN))), 1);
  assert.ok(share(all.map(p => (p.junk ? OUT : OOPS))) < 1);
  assert.ok(share(all.map(p => (p.junk ? OUT : KEEP))) < 1);
}
for (let deck = 0; deck < 300; deck++) {
  const all = Array.from({ length: 7 }, (_, i) => delivery(deck * 7 + i));
  assert.equal(new Set(all.flat().map(p => p.id)).size, 7 * MANY, 'nothing comes twice in a row of seven');
  for (const d of all) assert.ok(d.filter(p => p.shape === 'catalog').length <= 3);
}
// The numbers count on, also after the house was reset
const keep = new Task(MAIL.keep);
const first = keep.state.at(-1);
keep.again();
assert.equal(keep.state.at(-1), (first + 1) % 100_002);
console.log('mail: ok');
