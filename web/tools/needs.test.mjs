// The five needs of a visitor, without a browser. Run: node web/tools/needs.test.mjs
import assert from 'node:assert/strict';
import { BLADDER, Breath, EMPTY, Hop, LOW, Needs, NEEDS, WOES } from '../src/needs.ts';
const worst = () => new Needs(() => 0);
const levels = n => NEEDS.map(k => n.level[k]);
{
  const n = worst();
  assert.ok(levels(n).every(v => v === 0.8));
  assert.ok(levels(new Needs(() => 1)).every(v => v <= 0.9));
  for (let i = 0; i < 20 * 120; i++) n.pass(0.5, [], true);
  assert.ok(
    NEEDS.every(k => !n.low(k)),
    'nothing is low after a tour of 20 minutes at night',
  );
  const day = worst();
  const night = worst();
  day.pass(600);
  night.pass(600, [], true);
  assert.ok(night.level.rested < day.level.rested && night.level.fed === day.level.fed);
  n.pass(1e7);
  assert.ok(levels(n).every(v => v === 0));
  n.give('fed', NaN);
  assert.equal(n.level.fed, 0);
}
// What helps, from empty: a can, a burger, a shower, a nap that is quicker at night, and only so much from washed hands
{
  const empty = () => {
    const n = worst();
    n.pass(1e7);
    return n;
  };
  let n = empty();
  for (let i = 0; i < 10; i++) n.did('sip');
  assert.ok(n.level.hydrated > 0.7);
  for (let i = 0; i < 5; i++) n.did('burger');
  assert.ok(n.level.fed > 0.6);
  n = empty();
  n.pass(45, ['shower']);
  assert.ok(n.level.clean < 0.01 && n.level.relaxed > 0.05, 'water alone does not wash');
  n.pass(40, ['shower', 'washing']);
  assert.ok(n.level.clean > 0.9);
  const a = empty();
  const b = empty();
  a.pass(WOES.sleep.opens - WOES.sleep.shuts, ['sleep']);
  b.pass(WOES.sleep.opens - WOES.sleep.shuts, ['sleep'], true);
  assert.ok(a.level.rested > 0.95 && b.level.rested > 0.95, 'one sleep is enough, day and night');
  n = empty();
  for (let i = 0; i < 5; i++) n.did('hands');
  assert.ok(n.level.clean === 0 && n.cleanHands && n.dirt === 3, 'washed hands are no shower');
  n.level.clean = 0.3;
  for (let i = 0; i < 5; i++) n.did('hands');
  assert.ok(n.level.clean > 0.5 && n.level.clean <= 0.6);
  n.pass(7 * 60);
  assert.ok(!n.cleanHands);
  const c = new Needs(() => 1);
  c.did('hands');
  assert.ok(c.level.clean > 0.89, 'clean hands do not make anybody dirtier');
  for (const fun of ['tv', 'pc', 'piano', 'darts', 'chess', 'cornhole', 'sit']) {
    const m = empty();
    m.pass(60, [fun]);
    assert.ok(m.level.relaxed > 0.04, fun);
  }
}
// A reload keeps them. A later visit, a damaged note, and a visit that is over do not
{
  const box = new Map();
  const store = { getItem: k => box.get(k) ?? null, setItem: (k, v) => box.set(k, v), removeItem: k => box.delete(k) };
  const n = worst();
  n.give('fed', -0.55);
  n.did('hands');
  n.save(store, 1000);
  const back = worst();
  back.load(store, 5000);
  assert.equal(back.level.fed, 0.25);
  assert.ok(back.cleanHands);
  assert.equal(box.size, 0);
  n.save(store, 1000);
  const late = worst();
  late.load(store, 9e6);
  assert.equal(late.level.fed, 0.8);
  for (const bad of ['{', '7', '{"at":1000}', '{"at":1000,"level":[1,1,1,1,9]}', '{"at":1000,"level":[1]}']) {
    box.set('needs', bad);
    const m = worst();
    m.load(store, 1001);
    assert.equal(m.level.fed, 0.8);
  }
  n.end();
  n.save(store, 1000);
  assert.equal(box.size, 0);
}
// Whoever cares for nothing sees the first sign of each need after 20 to 26 minutes, and all of it later
{
  for (const [chance, night] of [
    [0, false],
    [1, false],
    [0, true],
  ]) {
    const n = new Needs(() => chance);
    const low = {};
    const empty = {};
    for (let t = 0; t < 60 * 60; t += 0.5) {
      n.pass(0.5, [], night);
      for (const k of NEEDS) {
        if (n.stage(k) >= 1) low[k] ??= t / 60;
        if (n.stage(k) === 2) empty[k] ??= t / 60;
      }
    }
    for (const k of NEEDS) {
      assert.ok(low[k] >= 20 && low[k] <= 26.1, `${k} low after ${low[k]}`);
      assert.ok(empty[k] - low[k] > 6 && empty[k] - low[k] < 10, `${k} empty after ${empty[k]}`);
    }
  }
  const n = worst();
  assert.equal(n.dirt, 0);
  for (const [v, d] of [
    [0.24, 1],
    [0.14, 2],
    [0.04, 3],
    [LOW, 0],
  ]) {
    n.level.clean = v;
    assert.equal(n.dirt, d);
  }
  n.level.fed = EMPTY;
  assert.equal(n.stage('fed'), 1);
}
// The bathroom: at most once in 25 minutes, however much somebody drinks, later without a drink, urgent after a while, and it survives a reload
{
  const n = worst();
  const when = [];
  for (let t = 0; t < 7200; t++) {
    if (t % 20 === 0) n.did('sip');
    n.pass(1);
    if (n.bathroom) {
      when.push(t);
      n.relieve();
    }
  }
  assert.ok(when.length >= 3 && when.every((t, i) => t - (when[i - 1] ?? 0) >= BLADDER.apart * 60 - 1), when.join());
  const dry = worst();
  dry.pass(40 * 60);
  assert.equal(dry.bathroom, 0);
  for (let i = 0; i < 11 * 60; i++) dry.pass(1);
  assert.equal(dry.bathroom, 1);
  const box = new Map();
  const store = { getItem: k => box.get(k) ?? null, setItem: (k, v) => box.set(k, v), removeItem: k => box.delete(k) };
  dry.pass(BLADDER.urgent * 60);
  dry.save(store, 1000);
  const back = worst();
  back.load(store, 1001);
  assert.equal(back.bathroom, 2);
  back.relieve();
  assert.equal(back.bathroom, 0);
}
// Out of breath for a moment, never for good. And no jump for the hungry, unless they mean it
{
  const b = new Breath();
  let ran = 0;
  for (let t = 0; t < 16; t += 0.1) ran += +b.tick(0.1, true, true);
  assert.ok(ran > 55 && ran < 70, `hurried ${ran / 10} s of 16`);
  assert.ok(b.tick(0.1, true, false) && !b.out);
  const h = new Hop();
  assert.ok(h.may(0, false));
  assert.deepEqual(
    [0, 1, 2, 3].map(t => h.may(t, true)),
    [false, false, true, false],
  );
  assert.ok(![10, 20, 30].some(t => h.may(t, true)));
  assert.ok(WOES.rested.pace < 1);
}
console.log('ok   the needs keep their rules');
