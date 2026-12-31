// Counts what a visitor makes the service write down, with a made-up clock. Cloudflare allows 100,000 writes a day. Run: node web/server/keeper.test.mjs
import assert from 'node:assert/strict';
import { CALM, Keeper } from './keeper.ts';
import { AWAY, IDLE, Visitors } from './visitors.ts';

function house() {
  const h = { t: 1.8e12, writes: 0, saved: null, ring: 0, got: [], alone: false };
  let timers = [];
  const v = (h.v = new Visitors(() => h.t));
  const count = async () => void h.writes++;
  const k = new Keeper(
    v,
    {
      put: s => ((h.saved = structuredClone(s)), count()),
      clear: () => ((h.saved = null), count()),
      alarm: t => ((h.ring = t), count()),
      silence: () => ((h.ring = 0), count()),
      now: () => h.t,
      timer: (act, ms) => {
        const one = { act, at: h.t + ms };
        timers.push(one);
        return one;
      },
      stop: one => (timers = timers.filter(o => o !== one)),
    },
    0,
    false,
  );
  const link = { send: m => h.got.push(JSON.parse(m)), close() {} };
  h.come = async () => {
    v.hello(link, 'abcdefghijklmnopqrst');
    await k.keep();
    await h.say('be', 0);
  };
  h.say = async (...m) => {
    v.hear(link, JSON.stringify(m));
    await k.keep();
  };
  h.go = async () => {
    v.lost(link);
    h.alone = true;
    await k.keep(true);
  };
  h.pass = async ms => {
    h.t += ms;
    for (const o of timers.filter(o => o.at <= h.t)) {
      timers = timers.filter(q => q !== o);
      o.act();
      await null;
    }
    if (h.ring && h.ring <= h.t) {
      h.ring = 0;
      await k.rang();
      await k.keep(h.alone);
    }
  };
  return h;
}
const where = (h, x) => h.say('at', x, 0, 300, 0, 0, 0, 0, 0, 0, 0);

// An hour of walking and of moving something ten times a second costs next to nothing, and is never more than a minute old
const h = house();
await h.come();
h.writes = 0;
for (let i = 1; i <= 36_000; i++) {
  await h.pass(100);
  if (i % 300 === 0) await h.say('here');
  await where(h, i);
  await h.say('set', 'thing:cup', [1, i / 1000, 0, 0]);
  if (i > 700) assert.ok(i - h.saved.inside[0].at[0] <= CALM / 100 + 1);
}
console.log('Writes in an hour of walking and moving things:', h.writes);
assert.ok(h.writes < 150);

// The last one goes: all of it is written down at once, and the place is free a moment later, also without a timer
await where(h, 77);
await h.go();
assert.equal(h.saved.inside[0].at[0], 77);
assert.ok(h.ring <= h.t + AWAY + 500);
await h.pass(AWAY + 500);
assert.equal(h.saved.inside.length, 0);
assert.equal(h.saved.set[0][0], 'thing:cup');

// Whoever does nothing is still warned and shown out in time
const q = house();
await q.come();
for (let i = 0; i < IDLE / 1000 + 2; i++) await q.pass(1000);
assert.deepEqual(
  ['warn', 'out'].map(n => q.got.filter(m => m[0] === n).length),
  [1, 1],
);
console.log('Keeping: all good');
