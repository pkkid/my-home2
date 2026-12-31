// The chores between visits, with made-up ones and a made-up clock: coming back, limits, damaged data, everybody hears of it. Run: node web/server/chores.test.mjs
import assert from 'node:assert/strict';
import { BEGUN, called, CHORES, FINISHED, GROUPS, Task, Tasks, UNPARKED, WAITS } from './chores.ts';
import { CLOUDY, FIRST, LOW, packed, share, SQUARES, squares, step } from './aquarium.ts';
import { Condition, STEP } from './condition.ts';
import { Visitors } from './visitors.ts';
import { Chores, worthwhile } from '../src/chores.ts';
import { needs, NEEDS } from '../src/needs.ts';
import { GROUND, LOST } from './yard.ts';
const DAY = 864e5;
const made = (id, more = {}) => ({
  id,
  name: `Do ${id}`,
  group: 'Rooms',
  place: 'living',
  needs: { clean: -0.2, relaxed: 0.1 },
  keep: { days: 2 },
  ...more,
});
const all = [
  made('dust'),
  made('dishes', { group: 'Kitchen', place: 'kitchen', keep: { days: 2, most: [6, 1] } }),
  made('fish', { place: 'foyer' }),
];
assert.equal(new Set(CHORES.map(c => c.id)).size, CHORES.length);
for (const c of CHORES) {
  assert.ok(GROUPS.includes(c.group) && !/^(lawn|breaker|vacuum-|wash-)/.test(c.id) === !!c.keep, c.id);
  assert.ok(Object.keys(c.needs).every(n => NEEDS.includes(n)));
  if (c.keep) assert.ok(c.keep.days > 0 && (c.keep.most ?? []).length <= 16);
}
// A finished one is off the list for its days and never gets worse than in a fresh house. One that was left halfway gets dirty again too
{
  const t = new Task({ days: 2, most: [6] });
  assert.equal(t.save(), null);
  assert.ok(t.work(0.3));
  assert.equal(t.state[1], BEGUN);
  t.work(0.7, [[0, 0]]);
  assert.deepEqual(t.state, [1, FINISHED, 0]);
  t.pass(15);
  assert.equal(t.state[1], FINISHED);
  t.pass(2);
  assert.equal(t.state[1], WAITS);
  assert.ok(t.state[2] > 3 && t.state[2] < 3.3);
  t.dirty = false;
  t.pass(900);
  assert.deepEqual(t.state, [0, WAITS, 6]);
  assert.ok(t.dirty);
  assert.equal(t.save(), null);
  t.work(0.2);
  t.pass(1);
  assert.equal(t.state[1], BEGUN);
  t.pass(20);
  assert.equal(t.save(), null);
  t.work(5, [
    [0, -4],
    [7, 1],
    [0, 99],
  ]);
  assert.deepEqual(t.state, [1, FINISHED, 6]);
  assert.equal(t.work(0.5), false);
  for (let i = 0; i < 10; i++) t.work(-0.1);
  assert.equal(t.state[1], WAITS);
  for (let i = 0; i < 1000; i++) t.work(0.001);
  assert.equal(t.state[1], FINISHED);
}
// A chore that starts finished, such as made beds, is off the note at first, gets due after its days, and is written down from the start, or it would stay done for good
{
  const t = new Task({ days: 2, most: [1, 1], clean: true });
  assert.deepEqual(t.state, [1, FINISHED, 0, 0]);
  assert.ok(t.dirty && t.save());
  t.pass(15);
  assert.equal(t.state[1], FINISHED);
  t.pass(2);
  assert.equal(t.state[1], WAITS);
  assert.ok(t.state[2] > 0.3 && t.state[2] <= 1);
  t.work(1, [
    [0, 0],
    [1, 0],
  ]);
  assert.deepEqual(t.state, [1, FINISHED, 0, 0]);
}
// With `later` a fresh house starts somewhere on the way, about every third one due, and never begun
{
  const many = Array.from({ length: 600 }, () => new Task({ days: 5, most: [4], picks: [3], later: true }));
  const due = many.filter(t => t.state[1] === WAITS).length;
  assert.ok(due > 120 && due < 280, `${due} are due`);
  for (const t of many) {
    const [done, stage, own, lot] = t.state;
    assert.ok(
      stage === WAITS ? done === 0 && own === 4 : stage === FINISHED && done >= 0.5 && own <= 2.001,
      t.state.join(),
    );
    assert.ok(lot >= 0 && lot < 3 && t.save());
  }
}
// Written down, it is small and comes back the same, as much older as it should be. Damaged data starts afresh and spoils nothing else
{
  let now = 1000 * DAY;
  const tasks = new Tasks(all);
  const c = new Condition(tasks.all, () => now);
  tasks.hear(['dust', 1]);
  tasks.hear(['dishes', 0.5, [0, 3]]);
  const kept = c.save();
  assert.deepEqual(
    kept.map(k => k[0]),
    ['dust', 'dishes'],
  );
  assert.ok(JSON.stringify(kept).length < 200);
  assert.deepEqual(c.save(), []);
  now += 3 * STEP;
  c.pass();
  const later = new Tasks(all);
  const d = new Condition(later.all, () => now);
  for (const [n, e] of kept) assert.ok(d.load(n, structuredClone(e)));
  assert.deepEqual(later.show(), tasks.show());
  for (const bad of [
    null,
    7,
    [],
    [0.5],
    [2, 1, 0, 0],
    [0.5, 9, 0, 0],
    [0.5, 1, 7, 0],
    [0.5, 1, NaN, 0],
    [0.5, 1, 1, 1, 1],
    ['1', 1, 0, 0],
    { length: 4 },
  ]) {
    const u = new Tasks(all);
    assert.equal(new Condition(u.all, () => now).load('dishes', { v: 1, step: 1, data: bad }), false);
    assert.deepEqual(u.show(), new Tasks(all).show());
  }
}
// Through the service: everybody hears of it at once, nonsense does nothing, whoever comes later sees it, and it outlives the visit
{
  let now = 1000 * DAY;
  const v = new Visitors(() => now, Math.random, all);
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
  assert.deepEqual(a.last('chores')[1].dust, [0, 0]);
  a.say('chore', 'dust', 0.4);
  for (const l of [a, b]) assert.deepEqual(l.last('chores'), ['chores', { dust: [0.4, 1] }]);
  b.say('chore', 'dust', 0.1);
  assert.deepEqual(a.last('chores')[1].dust, [0.5, 1]);
  const n = b.got.length;
  for (const bad of [
    [],
    ['dust'],
    ['dust', 'x'],
    ['dust', 5],
    ['dust', null],
    ['nothing', 0.1],
    ['constructor', 0.1],
    ['lawn', 0.1],
    ['dishes', 0.1, [0]],
    ['dishes', 0.1, 'no'],
    ['dishes', 0, [0, null]],
    ['dishes', 0, Array(40).fill(1)],
  ])
    a.say('chore', ...bad);
  assert.equal(b.got.length, n);
  assert.deepEqual(come(2).last('chores')[1].dust, [0.5, 1]);
  assert.ok(v.condition.dirty);
  now += STEP;
  a.say('here');
  assert.ok(b.last('chores')[1].dust[0] < 0.5 && b.last('chores')[1].dishes);
}
// The page: tells the service what was done, once, and shows it at once. Nobody is told off by news that is a moment old
{
  const c = new Chores(all);
  const said = [];
  const level = { ...needs.level };
  c.link = (...m) => said.push(m);
  c.work('dust', 0.2);
  c.work('dust', 0.1);
  assert.ok(Math.abs(needs.level.clean - level.clean + 0.06) < 1e-9 && needs.level.relaxed > level.relaxed);
  c.tick(1);
  c.tick(1);
  assert.deepEqual(
    said.map(([i, a, s]) => [i, +a.toFixed(3), s]),
    [['dust', 0.3, []]],
  );
  c.hear({ dust: [0.2, 1], nothing: [1, 2] });
  assert.equal(c.state('dust')[0], 0.3);
  c.hear({ dust: [0.7, 1] });
  assert.equal(c.state('dust')[0], 0.7);
  c.work('dishes', 0.1, [
    [0, 5],
    [0, 4],
  ]);
  c.tick(1);
  assert.deepEqual(said[1], ['dishes', 0.1, [0, 4]]);
  // The order of the note: begun or close by first, then what needs it most. Finished ones are gone
  const order = here => worthwhile(c.lines(p => p === here)).map(l => l.id);
  assert.deepEqual(order(''), ['dishes', 'dust', 'fish']);
  assert.deepEqual(order('living'), ['dust', 'dishes', 'fish']);
  assert.deepEqual(order('foyer'), ['fish', 'dishes', 'dust']);
  c.work('dust', 1);
  assert.deepEqual(order('living'), ['dishes', 'fish']);
  // Somebody who only looks around
  c.tick(1);
  const many = said.length;
  c.tour = true;
  assert.deepEqual(order('living'), []);
  c.work('fish', 1);
  c.tick(1);
  assert.equal(said.length, many);
  c.tour = false;
  assert.equal(c.state('fish')[0], 0);
  const lawn = new Chores(CHORES.filter(c => c.id === 'lawn'));
  assert.equal(lawn.lines().length, 0);
  let share = null;
  lawn.measure('lawn', () => share);
  assert.equal(lawn.lines().length, 0);
  share = 0.4;
  assert.deepEqual(
    worthwhile(lawn.lines()).map(l => [l.id, l.stage]),
    [['lawn', BEGUN]],
  );
  share = 1;
  assert.equal(worthwhile(lawn.lines()).length, 0);
  assert.equal(lawn.lines().length, 1);
}
// Days after the dishes were done, somebody uses one and washes it: the rest does not come back early
{
  const t = new Task({ days: 2, most: [1, 1], spare: 1 });
  t.work(1, [
    [0, 0],
    [1, 0],
  ]);
  t.pass(9);
  t.work(-0.15, [[2, 1]]);
  t.work(0.15, [[2, 0]]);
  assert.equal(t.state[1], FINISHED);
  t.pass(9);
  assert.equal(t.state[1], WAITS);
  t.work(0.1, [[0, 0]]);
  assert.equal(t.state[1], BEGUN);
}
// One that starts over does so from its first step, not from where time has brought its numbers
{
  const t = new Task({ days: 30, most: [1], home: true });
  t.work(1, [[0, 0]]);
  t.pass(239);
  assert.equal(t.state[1], FINISHED);
  t.pass(2);
  assert.deepEqual(t.state, [0, WAITS, 1]);
}
// The aquariums: wiped squares survive the way through the service, a half finished job stays that way, and every order of its three parts ends with a finished chore
{
  const info = CHORES.find(c => c.id === 'aquarium');
  const due = () => {
    const t = new Task(info.keep);
    t.pass(Math.ceil((info.keep.days * DAY) / STEP) + 1);
    return t;
  };
  const go = (t, set) => {
    const { add, set: all } = step(t.state, set);
    assert.ok(add >= 0 && all.length <= 16);
    t.work(add, all);
    return t.state;
  };
  const all = t => Array(SQUARES[t][0] * SQUARES[t][1]).fill(true);
  assert.equal(new Task(info.keep).state[1], FINISHED);
  assert.equal(due().state[1], WAITS);
  assert.equal(due().state.length, 2 + FIRST + 5);
  for (const t of [0, 1]) {
    const some = all(t).map((_, i) => (i * 7) % 3 === 0 || i === 11);
    const d = due();
    go(d, packed(some, t));
    assert.deepEqual(squares(d.state.slice(2), t), some);
    assert.deepEqual(squares(d.state.slice(2), 1 - t).filter(Boolean), []);
    assert.equal(d.state[1], BEGUN);
    d.pass(1);
    assert.deepEqual(squares(d.state.slice(2), t), some);
    const again = new Task(info.keep);
    assert.ok(again.load(d.save()));
    assert.deepEqual(again.state, d.state);
  }
  const jobs = [
    [
      packed(
        all(0).map((_, i) => i < 20),
        0,
      ),
      [[0, 0]],
    ],
    [[[1, 0]]],
    [
      [[LOW, 0.5]],
      [[LOW, 1]],
      [[LOW, 0.5]],
      [
        [CLOUDY, 0],
        [LOW, 0],
      ],
    ],
  ];
  for (const order of [
    [0, 1, 2],
    [2, 1, 0],
    [1, 2, 0],
  ]) {
    const t = due();
    let was = t.state[0];
    for (const j of order)
      for (const set of jobs[j]) {
        assert.notEqual(t.state[1], FINISHED);
        const s = go(t, set);
        assert.ok(s[0] >= was);
        was = s[0];
      }
    assert.deepEqual(t.state, [1, FINISHED, ...Array(FIRST + 5).fill(0)]);
  }
  const long = due();
  long.pass(9999);
  assert.ok(share(long.state.slice(2)) < 0.01);
}
// Finished just now: told once, and who did it. Not what was finished before somebody came in. The last one is a party, and later everything comes back, also without the service
{
  const c = new Chores(all);
  const got = [];
  const realNow = performance.now.bind(performance);
  let skip = 1e5;
  let parties = 0;
  performance.now = () => realNow() + skip;
  c.finished = f => got.push([f.id, f.mine]);
  c.party = () => parties++;
  c.tick(1);
  c.work('dust', 1);
  c.tick(1);
  c.tick(1);
  assert.deepEqual(got, [['dust', true]]);
  c.hear({ dishes: [1, 2, 0, 0] });
  c.tick(1);
  assert.deepEqual(got[1], ['dishes', false]);
  assert.equal(parties, 0);
  assert.equal(c.left, null);
  c.work('fish', 1);
  c.tick(1);
  assert.equal(parties, 1);
  assert.ok(c.left > 3590 && c.left <= 3600);
  skip += 3599e3;
  c.tick(1);
  assert.ok(!c.back);
  skip += 2e3;
  c.tick(1);
  assert.ok(c.back);
  skip += 61e3;
  c.tick(1);
  assert.ok(!c.back && c.left === null);
  assert.deepEqual(
    worthwhile(c.lines()).map(l => l.stage),
    [0, 0, 0],
  );
  const many = Array.from({ length: 12 }, (_, i) => made(`q${i}`));
  const d = new Chores(many);
  const told = Object.fromEntries(many.map(m => [m.id, [1, 2]]));
  let asked = 0;
  d.link = () => {};
  d.claim = () => asked++;
  d.finished = () => assert.fail('somebody who comes in did not do it');
  d.tick(1);
  d.hear(told);
  d.tick(1);
  d.tick(1);
  assert.equal(asked, 1);
  d.turn({ left: 100, back: false });
  d.tick(5);
  assert.equal(asked, 1);
  assert.ok(d.left > 99);
  performance.now = realNow;
}
// A chore that says what is next: only while it is on the list. The ball never lies on a roof, and every name is short enough for the note
{
  const info = id => CHORES.find(c => c.id === id);
  const bin = info('trash');
  assert.deepEqual(
    [
      [0, WAITS, 1],
      [0.5, BEGUN, 0],
      [1, FINISHED, 0],
    ].map(s => called(bin, s)[0]),
    [bin.name, 'Bring the empty garbage can back', bin.name],
  );
  for (let lot = 0; lot < LOST.length; lot++) {
    const [ball, ring] = [0, 1].map(toy => called(info('ball'), [0, WAITS, toy, lot]));
    assert.ok(
      /ball/.test(ball[0]) &&
        !/roof/.test(ball[0]) &&
        /frisbee/.test(ring[0]) &&
        !/ball/.test(ring[0]) &&
        /roof/.test(ring[0]) === lot >= GROUND,
      ball + ring,
    );
    assert.ok(ball[1].length < 32 && ring[1].length < 32);
  }
  assert.equal(called(info('lawn'), [UNPARKED, WAITS])[0], 'Put the mower back in the shed');
  assert.equal(called(info('lawn'), [0.5, WAITS])[0], info('lawn').name);
  for (const c of CHORES)
    if (c.step && c.keep) {
      const t = new Task(c.keep);
      for (let i = 0; i < 9; i++) {
        t.work(0.1, [[0, 1 - i / 9]]);
        const [name, short] = called(c, t.state);
        assert.ok(name && short && !/undefined/.test(name + short), c.id);
      }
    }
}
console.log('ok   chores are kept, come back, and are shared');
