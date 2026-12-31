// Voices: who is introduced to whom, access to the relay and all its limits, and how far a voice carries. Run: node web/server/voice.test.mjs
import assert from 'node:assert/strict';
import { carries } from '../src/engine/carries.ts';
import { DAILY, LOOK, MONTHLY, Relay, SECONDS } from './relay.ts';
import { LONGEST } from './voice.ts';
import { AWAY, Visitors } from './visitors.ts';
let t = 1e6;
const v = new Visitors(() => t);
const ended = [];
const wanted = [];
v.speaking = true;
v.ends = u => ended.push(u);
v.wants = (l, k) => wanted.push(k);
const come = n => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    last: k => l.got.findLast(m => m[0] === k),
    of: k => l.got.filter(m => m[0] === k),
    key: `visitor-${String(n).padStart(12, '0')}`,
    say: (...m) => v.hear(l, JSON.stringify(m)),
  };
  v.hello(l, l.key);
  return l;
};
const [a, b, c, _d, line] = [0, 1, 2, 3, 4].map(come);
a.say('be', 0);
b.say('be', 1);
a.say('voice', 3, 'pageofa');
a.say('voice', 9, 'pageofa');
a.say('voice', 3, 'no!');
b.say('voice', 3, 'pageofb');
let all = a.last('voices')[1];
assert.deepEqual(
  all.map(o => o.slice(0, 3)),
  [
    [0, 3, 'pageofa'],
    [1, 3, 'pageofb'],
  ],
);
assert.deepEqual(b.last('voices')[1], all);
// Only between two characters who have something to say to each other. Nobody without a character, and nobody in the line
a.say('call', 1, { hello: 1 });
assert.deepEqual(b.last('call'), ['call', 0, { hello: 1 }]);
assert.equal(c.of('call').length, 0);
c.say('call', 1, 'x');
c.say('voice', 3, 'pageofc');
c.say('relay');
line.say('voice', 3, 'pageofl');
line.say('call', 0, 'x');
line.say('relay');
assert.equal(b.of('call').length, 1);
assert.equal(a.of('call').length, 0);
assert.equal(wanted.length, 0);
assert.equal(line.last('voices'), undefined);
c.say('be', 2);
c.say('voice', 1, 'pageofc');
b.say('voice', 1, 'pageofb');
b.say('call', 2, 'x');
assert.equal(c.of('call').length, 0);
b.say('voice', 3, 'pageofb');
a.say('call', 0, 'x');
assert.equal(a.of('call').length, 0);
a.say('call', 1, 'x'.repeat(8000));
assert.equal(b.of('call').length, 2);
a.say('call', 1, 'x'.repeat(LONGEST));
assert.equal(b.of('call').length, 2);
// Access: only with company, not all the time, and the old one ends when a new one comes, when the voice is off, and when they go
t += 2000;
a.say('relay');
a.say('relay');
assert.deepEqual(wanted, [a.key]);
assert.equal(a.last('relay')[1].servers, null);
v.relayed(a.key, 'one');
v.relayed(a.key, 'two');
assert.deepEqual(ended, ['one']);
a.say('voice', 0, 'pageofa');
assert.deepEqual(ended, ['one', 'two']);
assert.equal(v.relayed(a.key, 'late'), false);
assert.deepEqual(ended.at(-1), 'late');
a.say('relay');
assert.equal(wanted.length, 1);
// The same visit as another character, after sleep, and gone
const visit = b.last('voices')[1].find(o => o[0] === 1)[3];
b.say('be', 3);
assert.equal(c.last('voices')[1].find(o => o[0] === 3)[3], visit);
v.relayed(b.key, 'bee');
const w = new Visitors(() => t);
w.load(JSON.parse(JSON.stringify(v.save())));
assert.equal(w.save().inside.find(p => p.key === b.key).relay, 'bee');
v.lost(b);
t += AWAY;
v.tick();
assert.equal(ended.at(-1), 'bee');
assert.ok(!c.last('voices')[1].some(o => o[3] === visit));

// The relay and its limits
let used = 1;
let fails = false;
const asked = [];
const keys = { TURN_KEY_ID: 'id', TURN_KEY_SECRET: 'secret', USAGE_TOKEN: 'usage', ACCOUNT_ID: 'account' };
let now = Date.UTC(2027, 0, 5);
let book;
const ask = async (url, o) => {
  asked.push([url, o]);
  if (/graphql/.test(url))
    return fails
      ? new Response('', { status: 500 })
      : Response.json({
          data: {
            viewer: {
              accounts: [{ callsTurnUsageAdaptiveGroups: used === null ? [] : [{ sum: { egressBytes: used } }] }],
            },
          },
          errors: null,
        });
  return url.endsWith('/revoke')
    ? new Response(null, { status: 204 })
    : Response.json(
        { iceServers: [{ urls: ['stun:x'] }, { urls: ['turn:x'], username: 'u', credential: 'c' }] },
        { status: 201 },
      );
};
const relay = (k = keys, b) =>
  new Relay(
    k,
    b,
    x => {
      book = structuredClone(x);
    },
    ask,
    () => now,
  );
assert.equal(await relay({}).access(), 'none');
assert.equal(await relay({ ...keys, USAGE_TOKEN: '' }).access(), 'blind');
assert.equal(asked.length, 0);
let r = relay();
const got = await r.access();
assert.deepEqual(got, { servers: [{ urls: ['turn:x'], username: 'u', credential: 'c' }], user: 'u', seconds: SECONDS });
assert.deepEqual(JSON.parse(asked[0][1].body).variables, { account: 'account', from: '2027-01-01', to: '2027-01-05' });
assert.equal(JSON.parse(asked[1][1].body).ttl, SECONDS);
assert.ok(!/secret|usage/.test(JSON.stringify([got, book])));
await r.access();
assert.equal(asked.length, 3);
now += LOOK;
used = MONTHLY;
assert.equal(await r.access(), 'month');
r = relay(keys, book);
assert.equal(await r.access(), 'month');
now += LOOK;
used = null;
fails = true;
assert.equal(await r.access(), 'blind');
fails = false;
assert.equal(typeof (await r.access()), 'object');
r = relay(keys, { ...book, given: DAILY - 1 });
assert.deepEqual(
  (await Promise.all([r.access(), r.access()])).map(x => (typeof x === 'string' ? x : 'ok')),
  ['ok', 'day'],
);
now += 864e5;
assert.equal(typeof (await r.access()), 'object');
assert.equal(book.given, 1);
now = Date.UTC(2027, 1, 1);
used = 5;
r = relay(keys, { ...book, used: MONTHLY, looked: now });
assert.equal(typeof (await r.access()), 'object');

// How far a voice carries
const open = { loud: 1, clear: 1, far: 0 };
const near = carries(1, open, 'kitchen');
assert.deepEqual([near.loud, near.clear], [1, 1]);
let last = near;
for (let m = 2; m < 15; m++) {
  const q = carries(m + 0.5, open, 'kitchen');
  assert.ok(q.loud < last.loud && q.clear < last.clear);
  last = q;
}
assert.equal(carries(15, open, 'outside').loud, 0);
assert.ok(carries(3, { loud: 0.06, clear: 0.15 }, 'office').loud < 0.06);
assert.ok(carries(2, { ...open, far: 16 }, 'office').loud === 0);
assert.ok(carries(5, open, 'basement').echo > 5 * carries(5, open, 'outside').echo);
// Without keys there are no voices
assert.equal(relay({}).ready, false);
assert.equal(relay({ ...keys, USAGE_TOKEN: '' }).ready, false);
assert.equal(relay(keys).ready, true);
{
  const w = new Visitors(() => t);
  const got = [];
  const link = { send: m => got.push(JSON.parse(m)), close() {} };
  w.hello(link, 'made-up-visitor-mute-1');
  for (const m of [
    ['be', 0],
    ['voice', 3, 'pageofm'],
  ])
    w.hear(link, JSON.stringify(m));
  assert.deepEqual(
    got.filter(m => m[0] === 'voices'),
    [['voices', null]],
  );
  assert.ok(!w.save().inside[0].voice);
}
console.log('ok   voices: introductions, the relay and its limits, distance');
