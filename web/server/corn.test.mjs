// Checks the rules of cornhole, without a browser: how bags fly and lie, whose turn it is, and the score.
//   node server/corn.test.mjs
import { Bag, Court, COURT, FRONT, HOLE, LONG, WIDE, seen } from './bags.ts';
import { BAGS, bagOf, Corn, count, fair, IDLE, toss } from './corn.ts';
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, typeof info === 'string' ? info : JSON.stringify(info));
};
const around = { here: [0, 1, 2], at: () => null };
const way = (end = -1, v = 7.8, y = 0) => {
  const x = end * (FRONT + 0.1);
  const up = 5.3;
  const z = 0.8;
  const t = (2 * FRONT) / v;
  return [x, 0.6, z, -end * v, (y - 0.6) / (t + 0.13), up, 0.8];
};

// The bags
{
  const lies = v => {
    const c = toss(Array(BAGS).fill(null), 0, way(-1, v));
    c.settle();
    return [c.bags[0].lies, ...seen(1, c.bags[0].middle[0], c.bags[0].middle[2])];
  };
  check('a weak throw lies on the lawn', lies(7)[0] === 'off');
  const on = lies(7.7);
  check('a good one on the board', on[0] === 'on' && on[1] > 0 && on[1] < LONG, on);
  check('a strong one behind it', lies(9)[0] === 'off');
  check(
    'and some go into the hole',
    [8, 8.05, 8.1, 8.3, 8.35].some(v => lies(v)[0] === 'in'),
  );
  const same = [0, 1].map(() => {
    const c = toss(Array(BAGS).fill(null), 0, way());
    c.settle();
    return c.bags[0].packed.join();
  });
  check('the same throw always ends the same', same[0] === same[1]);
  const mirror = toss(Array(BAGS).fill(null), 0, way(1));
  mirror.settle();
  check('the other direction works as well', mirror.bags[0].lies === 'on' && mirror.bags[0].middle[0] < 0);
  let worst = 0;
  let high = 0;
  let slow = 0;
  for (let k = 0; k < 250; k++) {
    const n = () => Math.random() - 0.5;
    const c = toss(Array(BAGS).fill(null), 0, way(k % 2 ? 1 : -1, 8 + n() * 1.6, n() * 0.7));
    const t = performance.now();
    c.settle();
    slow = Math.max(slow, performance.now() - t);
    const p = c.bags[0].p;
    for (let i = 0; i < p.length; i++) worst = Math.max(worst, Math.abs(p[i]) > 9 || !Number.isFinite(p[i]) ? 1 : 0);
    high = Math.max(high, c.bags[0].middle[2]);
  }
  check('no bag flies away', !worst && high < 0.6, { high });
  check('a throw is worked out quickly', slow < 120, `${slow.toFixed(0)} ms at most`);
  let bags = Array(BAGS).fill(null);
  let long = 0;
  for (let i = 0; i < BAGS; i++) {
    const c = toss(bags, i, way(-1, 7.72 + i * 0.02, ((i % 3) - 1) * 0.05));
    c.settle();
    long = Math.max(long, c.time);
    bags = c.bags.map(b => (b.waits ? null : b.packed));
    if (i === 7)
      check(
        'eight bags in one place lie on each other',
        c.bags.filter(b => b.lies === 'on' || b.lies === 'in').length > 5,
        c.bags.map(b => b.lies).join(),
      );
  }
  const c = new Court([new Bag(), new Bag()]);
  c.bags[0].put(FRONT + 0.7, 0, 0.26);
  c.bags[0].waits = c.bags[0].still = false;
  c.settle();
  const was = c.bags[0].middle[0];
  c.bags[1].throw({ at: way()[0] ? way().slice(0, 3) : [], v: way(-1, 7.75).slice(3, 6), spin: 0.8 });
  c.settle();
  check('one bag pushes another', c.bags[0].middle[0] > was + 0.02, { by: +(c.bags[0].middle[0] - was).toFixed(3) });
  check('the hole is as wide as the rules say', Math.abs(2 * HOLE - 0.152) < 0.002 && WIDE === 0.61);
}
check(
  'only fair throws',
  fair(way(), -1) &&
    !fair(way(), 1) &&
    !fair([0, 0, 1, 5, 0, 5, 0], -1) &&
    !fair([-4.2, 0, 1, 30, 0, 5, 0], -1) &&
    !fair([-4.2, 0, 1, NaN, 0, 5, 0], -1) &&
    !fair('x', -1) &&
    !fair([-4.2, 0, 1, 5, 0, 5], -1),
);
check(
  'they take turns',
  [0, 1, 2, 3, 4, 5, 6, 7].map(n => bagOf(n, 0)).join() === '0,4,1,5,2,6,3,7' && bagOf(0, 1) === 4,
);
check(
  'three for the hole, one for the board',
  count(['in', 'on', 'off', 'air', 'on', 'on', 'on', 'on']).join() === '4,4',
);

// Alone
{
  const c = new Corn();
  let t = 1000;
  const ask = (who, ...m) => c.ask(who, `k${who}`, m, (t += 10_000), around);
  const told = () => c.told(t);
  check('nothing without the boards', !ask(0, 'play') && !ask(0, 'throw', 0, way()));
  check('sets it up', ask(0, 'up') && told().up && !ask(1, 'up'));
  check('begins to practice', ask(0, 'play') && told().players.join() === '0,-1' && told().alone);
  check('nobody else throws', !ask(1, 'throw', 0, way()));
  check('a wrong number does nothing', !ask(0, 'throw', 3, way()));
  for (let n = 0; n < 8; n++) check(`bag ${n + 1}`, ask(0, 'throw', n, way(-1, 7.6 + n * 0.07)));
  check(
    'all eight count',
    told().won[0] === count(told().lies).reduce((a, b) => a + b) && told().best === told().won[0],
    told().lies,
  );
  check('no ninth', !ask(0, 'throw', 8, way()));
  around.at = () => [COURT[0] - FRONT, 0, -COURT[1]].map(v => v * 100);
  check('picks them up only at the other board', !ask(0, 'next'));
  around.at = () => [COURT[0] + FRONT + 1, 0, -COURT[1] - 1].map(v => v * 100);
  check(
    'and throws back from there',
    ask(0, 'next') &&
      told().end === 1 &&
      told().thrown === 0 &&
      !ask(0, 'throw', 0, way(-1)) &&
      ask(0, 'throw', 0, way(1)),
  );
  around.at = () => null;
  check('puts it away', ask(0, 'down') && !told().up);
}
// Two
{
  const c = new Corn();
  let t = 0;
  const ask = (who, ...m) => c.ask(who, `k${who}`, m, (t += 10_000), around);
  const told = () => c.told(t);
  ask(0, 'up');
  ask(0, 'play');
  ask(0, 'throw', 0, way());
  check(
    'somebody joins, and it begins anew',
    ask(1, 'play') && told().players.join() === '0,1' && told().thrown === 0 && !told().alone,
  );
  check('a third one does not', !ask(2, 'play') && !ask(2, 'down') && !ask(1, 'down'));
  check(
    'only in turns',
    !ask(1, 'throw', 0, way()) &&
      ask(0, 'throw', 0, way()) &&
      !ask(0, 'throw', 1, way()) &&
      ask(1, 'throw', 1, way(-1, 9)),
  );
  const early = c.ask(0, 'k0', ['throw', 2, way()], t + 100, around);
  check('not before the last one lies still', !early);
  for (let n = 2; n < 8; n++) ask(n % 2, 'throw', n, way(-1, n % 2 ? 9 : 7.7, (n - 4) * 0.06));
  const w = told().won;
  check('one is taken from the other', w[0] >= 3 && w[1] === 0 && told().scores[0] === w[0], w);
  ask(1, 'next');
  check('whoever scored throws first', told().turn === 0);
  let rounds = 1;
  while (!told().over && rounds++ < 20) {
    const { end, thrown } = told();
    if (thrown === 8) ask(0, 'next');
    else ask(told().turn, 'throw', thrown, way(end, told().turn ? 9 : 7.7, (thrown - 4) * 0.06));
    if (!told().over && told().thrown < 8) rounds--;
  }
  check('until 21', told().over?.won === 0 && told().scores[0] >= 21, { rounds, scores: told().scores });
  check(
    'the same two again',
    ask(1, 'play') && told().players.join() === '0,1' && !told().over && told().scores.join() === '0,0',
  );
  check('a player leaves', c.leave(1, t) && told().away[1] && told().players[1] < -1);
  check('and comes back as somebody else', c.back(2, 'k1', t + 5000) && told().players.join() === '0,2');
  const s = JSON.parse(JSON.stringify(c.save()));
  const d = new Corn();
  d.load(s);
  check('is remembered', JSON.stringify(d.told(t)) === JSON.stringify(c.told(t)));
  check('somebody who gives up has lost', ask(2, 'stop') && told().over.left && told().over.won === 0);
  c.tick(t + 1e6);
  check('then the lawn is free', told().players.join() === '-1,-1' && told().up);
  ask(0, 'play');
  ask(1, 'play');
  c.leave(0, t);
  c.tick(t + 100_000);
  check('gone for too long', c.told(t).over?.won === 1);
  c.tick(t + 1e6);
  ask(0, 'play');
  check('somebody who does nothing is out', c.due !== null && c.tick(t + IDLE + 10) && c.told(t).players[0] === -1);
}
{
  const c = new Corn();
  const ask = (who, ...m) => c.ask(who, `k${who}`, m, 1000, around);
  ask(0, 'up');
  ask(0, 'play');
  c.leave(0, 1000);
  check(
    'nobody plays against somebody who left',
    ask(1, 'play') && c.told(1000).players.join() === '1,-1' && c.told(1000).alone,
    c.told(1000).players,
  );
}
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
