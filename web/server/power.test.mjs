// The breakers, the reset, and the lock on the shed, with a made-up clock and made-up chance. Run: node web/server/power.test.mjs
import assert from 'node:assert/strict';
import { CIRCUITS, LATCHED, OFF, ON, Power, TRIPPED } from './power.ts';
import { HIDINGS, Lock } from './lock.ts';
import { AWAY, Visitors } from './visitors.ts';
import { STAY } from './left.ts';
// Off and on by hand. One that tripped has to go off first, and only then on
{
  const p = new Power(() => 0);
  assert.ok(p.has('kitchen') && p.has('nowhere'));
  assert.ok(p.flip(0));
  assert.ok(!p.has('kitchen') && !p.has('pantry') && p.has('nook'));
  p.flip(0);
  assert.equal(p.told()[0], ON);
  for (const bad of [-1, CIRCUITS.length, 0.5, NaN, '0', null, undefined]) assert.equal(p.flip(bad), false);
  p.pass(1);
  const [a, b, c, d, f] = CIRCUITS[0].box;
  const there = [(a + b) / 2, f, (c + d) / 2];
  assert.equal(p.trip([], true), false);
  assert.ok(p.trip([there], false));
  assert.equal(p.told()[0], ON);
  assert.equal(p.tripped, 1); // nobody is left in the dark
  p.pass(9);
  assert.equal(p.trip([], false), false);
  p.flip(1);
  assert.equal(p.told()[1], LATCHED);
  assert.ok(!p.has('primary-bedroom'));
  p.flip(1);
  assert.equal(p.tripped, -1);
}
// The outdoors and the basement never trip by themselves
for (const chance of [0, 0.3, 0.6, 0.999]) {
  const p = new Power();
  let n = 0;
  p.chance = () => (n++ ? chance : 0);
  p.pass(1);
  assert.ok(p.trip([], false));
  assert.ok(CIRCUITS[p.tripped].box);
}
// The big one mends everything. After hours without anybody only what a hand switched off is on again. It survives a restart, and damaged data starts afresh
{
  const p = new Power(() => 0);
  p.flip(3);
  p.pass(1);
  p.trip([], false);
  p.renew();
  assert.equal(p.told()[3], ON);
  assert.ok(p.tripped >= 0);
  p.start();
  assert.ok(p.told().every(s => s === ON));
  p.flip(4);
  const q = new Power();
  assert.ok(q.load(structuredClone(p.save())));
  assert.equal(q.told()[4], OFF);
  const good = p.save();
  for (const bad of [
    null,
    5,
    {},
    { ...good, state: [0] },
    { ...good, state: good.state.map(() => TRIPPED) },
    { ...good, state: good.state.map(() => 9) },
  ])
    assert.equal(new Power().load(bad), false);
}
// The lock: only its code opens it, it closes only when that locks nobody in, and the note never stays where it was
{
  const l = new Lock();
  const { code, place } = l.told();
  const wrong = [(code[0] + 1) % 10, code[1], code[2]];
  for (const bad of [wrong, code.slice(1), code.join(''), null, [...code, 1], code.map(String)])
    assert.equal(l.try(bad), false);
  assert.ok(l.try(code) && l.open);
  l.start(true);
  assert.ok(l.open);
  assert.notEqual(l.told().place, place);
  assert.equal(l.tick(true), false);
  assert.ok(l.tick(false));
  assert.ok(!l.open);
  for (let i = 0; i < 200; i++) {
    const was = l.told().place;
    l.start(false);
    const { code: c, place: n } = l.told();
    assert.ok(n !== was && HIDINGS[n] && new Set(c).size > 1 && c.every(d => d >= 0 && d < 10));
  }
  const m = new Lock();
  assert.ok(m.load(structuredClone(l.save())));
  assert.deepEqual(m.told(), l.told());
  assert.equal(m.load({ ...l.save(), place: HIDINGS.length }), false);
}
// Through the service: everybody hears of it, only from close by, and whoever comes later is told
{
  let now = 1e12;
  const v = new Visitors(() => now);
  const come = n => {
    const l = {
      got: [],
      send: s => l.got.push(JSON.parse(s)),
      close() {},
      last: k => l.got.findLast(m => m[0] === k),
      say: (...m) => v.hear(l, JSON.stringify(m)),
    };
    v.hello(l, `made-up-visitor-${n}`);
    l.say('be', n);
    return l;
  };
  const a = come(0);
  const b = come(1);
  assert.ok(a.last('power') && a.last('lock'));
  a.say('power', 2);
  assert.equal(b.last('power')[1][2], OFF);
  const { code } = b.last('lock')[1];
  b.say('unlock', code);
  assert.ok(a.last('lock')[1].open);
  a.say('chore', 'boiler', 0.4, [0, 0.6]);
  a.say('at', 0, 0, 0, 0, 0, 165, 0);
  a.say('power', 5);
  assert.equal(b.last('power')[1][5], ON);
  a.say('reset');
  assert.equal(a.last('reset'), undefined);
  b.say('reset');
  assert.ok(a.last('reset'));
  assert.equal(a.last('power')[1][2], ON);
  assert.equal(a.last('lock')[1].open, false);
  assert.deepEqual(a.last('chores')[1].boiler, [0, 0, 1]);
  b.say('reset');
  assert.deepEqual(b.last('no'), ['no', 'reset', 600]);
  assert.equal(come(2).last('lock')[1].open, false);
}
// Everybody leaves, and only a breaker, the lock, or the boiler is not as it was. Hours later they are, also after a sleep, and then nothing is kept any more
for (const what of ['power', 'unlock', 'chore']) {
  let now = 1e12;
  const start = () =>
    new Visitors(
      () => now,
      () => 0.99,
    );
  const v = start();
  const l = { got: [], send: s => l.got.push(JSON.parse(s)), close() {} };
  const say = (...m) => v.hear(l, JSON.stringify(m));
  v.hello(l, 'made-up-visitor-0');
  say('be', 0);
  const { code } = l.got.findLast(m => m[0] === 'lock')[1];
  if (what === 'power') say('power', 2);
  else if (what === 'unlock') say('unlock', code);
  else say('chore', 'boiler', 0.4, [0, 0.6]);
  v.lost(l);
  now += AWAY;
  v.tick();
  assert.equal(v.due, now + STAY, what);
  const parts = v.condition.save();
  const u = start();
  for (const [n, e] of parts) if (e) assert.ok(u.condition.load(n, structuredClone(e)));
  u.load(JSON.parse(JSON.stringify(v.save())));
  now += STAY;
  u.tick();
  assert.equal(u.due, null, what);
  const m = { got: [], send: s => m.got.push(JSON.parse(s)), close() {} };
  const last = k => m.got.findLast(q => q[0] === k)[1];
  u.hello(m, 'made-up-visitor-1');
  u.hear(m, '["be",1]');
  assert.equal(last('power')[2], ON);
  assert.equal(last('lock').open, false);
  assert.equal(last('chores').boiler[1], 0);
}
console.log('ok   breakers, the reset, and the lock on the shed');
