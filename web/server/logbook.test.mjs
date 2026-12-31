// The log book in the shed: that it stays forever, who may sign, and its pages. Run: node web/server/logbook.test.mjs
import assert from 'node:assert/strict';
import { STEP } from './condition.ts';
import { GROWN } from './lawn.ts';
import { STAY } from './left.ts';
import { dayOf, earned, LogBook, WHOLE } from './logbook.ts';
import { LINES } from './pages.ts';
import { AWAY, Visitors } from './visitors.ts';

// ---- The book alone
const book = (last = 0, kept) => {
  const b = new LogBook();
  b.begin(last, kept);
  return b;
};
const names = p => p.lines.map(l => l[0]);
{
  const b = book();
  assert.equal(b.read(1), null);
  assert.equal(b.read(0), null);
  assert.equal(b.dirty, false);
  for (const bad of ['', 'a@b', '1234', null, 5, 'x'.repeat(13)]) assert.equal(b.sign(bad, 9), 'name');
  assert.equal(b.last, 0);
  assert.equal(b.dirty, false);
  // Page after page. Only pages with something new are written down
  const store = new Map();
  const put = () => {
    const all = b.save();
    for (const [n, k] of all) store.set(n, JSON.parse(JSON.stringify(k)));
    return all.map(([n]) => n);
  };
  assert.deepEqual(b.sign('  Ann ', 20000), [1, 0]);
  assert.deepEqual(put(), [1]);
  assert.deepEqual(put(), []);
  assert.deepEqual(store.get(1), { v: 1, lines: [['Ann', 20000]] });
  for (let i = 1; i < 25; i++) assert.deepEqual(b.sign(`Bob ${i}`, 20000 + i), [1 + Math.floor(i / LINES), i % LINES]);
  assert.deepEqual(put(), [1, 2, 3]);
  b.sign('Cleo', 20100);
  assert.deepEqual(put(), [3]);
  assert.deepEqual(b.read(3), {
    page: 3,
    last: 3,
    lines: [...Array(5)].map((_, i) => [`Bob ${i + 20}`, 20020 + i]).concat([['Cleo', 20100]]),
  });
  // After sleep only the last page is there, and the others come when somebody turns to them
  const c = book(3, store.get(3));
  assert.ok(c.misses(1) && !c.misses(3) && !c.misses(4) && !c.misses(0));
  assert.equal(c.read(1), null);
  c.load(1, store.get(1));
  assert.equal(names(c.read(1))[0], 'Ann');
  c.tidy();
  assert.ok(c.misses(1));
  assert.deepEqual(c.sign('Dan', 20200), [3, 6]);
  // The owner takes a line away, also on an old page, which gets shorter and is not filled again
  c.load(1, store.get(1));
  assert.equal(c.strike(1, 2, 'Ann'), false);
  assert.equal(c.strike(2, 1, 'Bob 10'), false, 'not loaded');
  assert.equal(c.strike(1, 1, 'Ann'), true);
  assert.equal(c.read(1).lines.length, LINES - 1);
  assert.deepEqual(
    c
      .save()
      .map(([n]) => n)
      .sort(),
    [1, 3],
  );
  assert.deepEqual(c.sign('Eve', 20201), [3, 7]);
  // Not written down: tried again
  c.save();
  c.again(3);
  assert.ok(c.dirty);
}
// Damage: nothing is written over, no other page suffers, and the book goes on with a new page
for (const bad of [
  null,
  undefined,
  5,
  'x',
  [],
  {},
  { v: 2, lines: [] },
  { v: 1, lines: 'x' },
  { v: 1, lines: [['Ann', 20000], ['Bob', 'x'], null] },
  { v: 1, lines: Array(LINES + 1).fill(['Ann', 1]) },
]) {
  const b = book(7, bad);
  assert.equal(b.last, 7);
  assert.equal(b.dirty, false);
  assert.equal(b.read(7).worn, true);
  assert.equal(b.strike(7, 1, 'Ann'), false);
  assert.deepEqual(b.sign('Zoë', 20001), [8, 0]);
  assert.deepEqual(
    b.save().map(([n]) => n),
    [8],
  );
}
{
  const b = book(7, { v: 1, lines: [['Ann', 20000], ['Bob', 'x'], null] });
  assert.deepEqual(names(b.read(7)), ['Ann']);
  const old = book(1, { v: 1, lines: [['www.no.longer.allowed', 20000]] });
  assert.equal(old.read(1).worn, undefined, 'stricter names later change nothing');
}
// Before it is known what is in it, nobody writes
{
  const b = new LogBook();
  assert.equal(b.sign('Ann', 1), 'later');
  assert.equal(b.dirty, false);
  assert.equal(b.last, 0);
}
// The day: an evening still belongs to it
{
  const day = Date.UTC(2027, 4, 14) / 864e5;
  assert.equal(dayOf(Date.UTC(2027, 4, 14, 12)), day);
  assert.equal(dayOf(Date.UTC(2027, 4, 15, 3)), day);
  assert.equal(dayOf(Date.UTC(2027, 4, 15, 7)), day + 1);
}
assert.ok(
  earned(10, true, 900) &&
    !earned(10, false, 900) &&
    earned(100, false, 900) &&
    !earned(3, true, 900) &&
    !earned(50, true, WHOLE - 1),
);

// ---- In the house
let t = Date.UTC(2027, 4, 14, 15);
const DAY = dayOf(t);
const make = () => {
  const v = new Visitors(
    () => t,
    () => 0.5,
  );
  v.book.begin(0);
  return v;
};
let v = make();
const key = n => `visitor-${String(n).padStart(12, '0')}`;
const come = (n, at = v) => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    last: () => l.got.findLast(m => m[0] === 'book')?.[1],
    say: (...m) => {
      t += 30;
      at.hear(l, JSON.stringify(m));
    },
  };
  at.hello(l, key(n));
  return l;
};
/** Stripes up and down: so many of 40 m each. */
const mow = (l, from, many) => {
  for (let k = 0; k < many; k++) {
    const x = -17 + from + k;
    const up = k % 2;
    let part = [];
    for (let i = 0; i <= 200; i++) {
      part.push(+x.toFixed(2), +(up ? 30 - i * 0.2 : -10 + i * 0.2).toFixed(2), up ? 0 : 3.14, i ? 0 : 1);
      if (part.length === 60) {
        l.say('mow', ...part);
        part = [];
      }
    }
    if (part.length) l.say('mow', ...part);
  }
};
let [a, b, c, d] = [0, 1, 2, 3].map(n => come(n));
[a, b, c, d].forEach((l, i) => l.say('be', i));
assert.deepEqual(a.last(), { last: 0, may: false });
a.say('book', 'sign', 'Ann');
assert.equal(a.last().why, 'not');
for (const bad of [[], ['open'], [null], ['sign']]) a.say('book', ...bad);
assert.equal(v.book.last, 0);
// A page cannot say it is done after a few meters
mow(c, 0, 1);
c.say('whole', 'lawn', 1);
c.say('whole', 'lawn', 2);
assert.equal(c.last().may, false);
t += 1;
v = make();
[a, b, c, d] = [0, 1, 2, 3].map(n => come(n));
[a, b, c, d].forEach((l, i) => l.say('be', i));
// a mows most of it, b a good part, c only a moment, d nothing. b does the last stripe
mow(a, 0, 10);
mow(c, 10, 0.5);
mow(b, 11, 6);
b.say('whole', 'lawn', 1);
b.say('whole', 'lawn', 2);
assert.deepEqual(
  [a, b, c, d].map(l => !!l.last().may),
  [true, true, false, false],
);
assert.ok(a.last().now && b.last().now);
c.say('book', 'sign', 'Cleo');
assert.equal(c.last().why, 'not');
a.say('book', 'sign', 'a@b');
assert.equal(a.last().why, 'name');
t += 20 * 3600e3 - (t % 3600e3);
a.say('book', 'sign', 'Ann');
assert.deepEqual(a.last(), { last: 1, may: false, mine: [1, 0] });
assert.deepEqual(d.last(), { last: 1 }, 'others hear only that there is more');
assert.deepEqual(v.book.read(1).lines, [['Ann', DAY]], 'the day it was mown, and nothing else');
a.say('book', 'sign', 'Again');
assert.equal(a.last().why, 'not');
// Saying once more that it is done earns nothing, not even with a few more stripes
mow(a, 0, 2);
a.say('whole', 'lawn', 1);
a.say('whole', 'lawn', 2);
assert.equal(a.last().why, 'not');
// The right lasts through a reload and through sleep
v.lost(b);
b = come(1);
assert.deepEqual(b.last(), { last: 1, may: true });
{
  const w = new Visitors(() => t);
  w.book.begin(1, v.book.save()[0][1]);
  const s = JSON.parse(JSON.stringify(v.save()));
  const cond = v.condition.save();
  w.load(s);
  for (const [n, e] of cond) if (e) w.condition.load(n, e);
  const l = { got: [], send: s => l.got.push(JSON.parse(s)), close() {} };
  assert.ok(w.again(l, key(1)));
  w.hear(l, JSON.stringify(['book', 'sign', 'Bob']));
  assert.deepEqual(names(w.book.read(1)), ['Ann', 'Bob']);
  assert.ok(!/visitor-|who/.test(JSON.stringify(w.book.save())));
}
// Until the grass is long again. Then nobody signs, and the next one who mows can
t += STEP * Math.ceil(GROWN / 2);
v.tick();
for (const l of [a, b, c, d]) assert.ok(l.last().may === false || l.got.some(m => m[1] === 'idle'));
assert.equal(b.last().may, false);
v = make();
v.book.sign('Ann', 5);
a = come(0);
a.say('be', 0);
mow(a, 0, 14);
a.say('whole', 'lawn', 1);
a.say('whole', 'lawn', 2);
assert.ok(a.last().may);
const kept = JSON.stringify(v.book.read(1));
// A new round of chores takes the grass and the right to sign, never the book. Nor do the breaker, empty hours, or a damaged house
a.say('at', 0, 0, 0);
v.fresh();
v.fresh(true);
assert.equal(JSON.stringify(v.book.read(1)), kept);
for (let i = 0; i < 5; i++) v.comes('lawn', 5);
v.dry();
assert.equal(a.last().may, false);
assert.equal(JSON.stringify(v.book.read(1)), kept);
assert.ok(
  !v.condition.names.some(n => /book/.test(n)) && !/"Ann"/.test(JSON.stringify([v.save(), v.condition.save()])),
  'it is kept apart from everything that can start afresh',
);
v.lost(a);
t += AWAY;
v.tick();
t += STAY;
v.tick();
assert.equal(v.due, null);
assert.equal(JSON.stringify(v.book.read(1)), kept);
assert.throws(() => v.load({}));
assert.equal(JSON.stringify(v.book.read(1)), kept);
// The owner
a = come(3);
a.say('be', 0);
assert.equal(v.erase(1, 1, 'Nobody'), false);
assert.equal(v.erase(1, 1, 'Ann'), true);
assert.deepEqual(a.last(), { last: 1 });
assert.deepEqual(v.book.read(1).lines, []);
console.log('ok   the log book stays, and only those who mowed sign it');
