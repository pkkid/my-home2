// The train game: the map, the rules, the table through the service, and whole games of the computers, with made-up visitors and a made-up clock.
//   node web/server/rails.test.mjs [--pair 1,3 --games 40]      with a pair, it says how often the second strength wins
import assert from 'node:assert/strict';
import {
  ANY,
  CARS,
  CITIES,
  count,
  joined,
  longest,
  open,
  ROUTES,
  TICKETS,
  total,
  TWIN,
  ways,
  winners,
} from './rails.ts';
import { RailsTable, PACE } from './rails-table.ts';
import { COMPUTER, FREE, GONE, SLOW } from './seats.ts';
import { Visitors } from './visitors.ts';
let t = 1e6;
let seed = 7919;
const chance = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
const key = n => `visitor-${String(n).padStart(12, '0')}`;
const option = (name, usual) => {
  const i = process.argv.indexOf(`--${name}`);
  return i < 0 ? usual : process.argv[i + 1];
};
/** All cards and tickets are somewhere, and only once. */
const whole = a => {
  const s = a.save();
  if (!s.hands.length) return;
  assert.equal(
    s.deck.length +
      s.discard.length +
      s.row.filter(c => c >= 0).length +
      s.hands.reduce((n, h) => n + total(h.cards), 0),
    110,
  );
  assert.ok(s.hands.every(h => h.cards.every(n => n >= 0) && h.cars >= 0));
  const all = [...s.pile, ...s.hands.flatMap(h => [...h.tickets, ...h.offer])];
  assert.equal(new Set(all).size, TICKETS.length);
  assert.equal(all.length, TICKETS.length);
  s.hands.forEach((h, i) =>
    assert.equal(h.cars, CARS - s.owner.reduce((n, o, r) => n + (o === i ? ROUTES[r][2] : 0), 0)),
  );
};
/** A visitor watches while computers play, one of them in the place of the visitor. */
function game(levels) {
  const a = new RailsTable(chance);
  a.ask(0, key(0), ['up'], t);
  for (const l of levels.slice(1)) assert.ok(a.ask(0, key(0), ['add', l], t));
  assert.ok(a.ask(0, key(0), ['start'], t));
  a.save().seats[0].level = levels[0];
  let slow = 0;
  for (let i = 0; a.told(t).phase !== 'over'; i++) {
    assert.ok(i < 900, 'the game ends');
    for (const p of a.waiting) {
      const from = performance.now();
      if (a.save().phase === 'over') break;
      const q = a.save().seats[p];
      const was = q.who;
      q.who = COMPUTER;
      a.play(p, (t += 2000));
      q.who = was;
      slow = Math.max(slow, performance.now() - from);
    }
    whole(a);
  }
  const { end, won } = a.told(t);
  return { end, won, slow };
}
const pair = option('pair', '');
if (pair) {
  const [p, q] = pair.split(',').map(Number);
  const games = +option('games', 40);
  let won = 0;
  let slow = 0;
  const sum = [0, 0];
  const reach = [0, 0];
  const all = [0, 0];
  for (let g = 0; g < games; g++) {
    const r = game(g % 2 ? [q, p] : [p, q]);
    const e = g % 2 ? [r.end[1], r.end[0]] : r.end;
    won += r.won.length > 1 ? 0.5 : +(r.won[0] === (g % 2 ? 0 : 1));
    slow = Math.max(slow, r.slow);
    e.forEach((c, i) => {
      sum[i] += c.sum;
      reach[i] += c.done.filter(d => d[1]).length;
      all[i] += c.done.length;
    });
  }
  console.log(
    `${q} against ${p}: won ${won} of ${games}, ${(sum[1] / games).toFixed(1)} to ${(sum[0] / games).toFixed(1)} points, tickets ${reach[1]}/${all[1]} and ${reach[0]}/${all[0]}, ${slow.toFixed(0)} ms at most`,
  );
  process.exit();
}

// ---- the map: every city can be reached, both lines of a double one are alike, and tickets are worth their shortest way
{
  assert.equal(
    new Set(
      joined(
        0,
        ROUTES.map(() => 0),
      ),
    ).size,
    1,
  );
  ROUTES.forEach((r, i) => {
    if (TWIN[i] >= 0) {
      assert.equal(TWIN[TWIN[i]], i);
      assert.equal(ROUTES[TWIN[i]][2], r[2]);
    }
    assert.ok(r[2] >= 1 && r[2] <= 6);
  });
  assert.equal(TICKETS.length, 30);
  assert.equal(new Set(CITIES.map(c => c[0])).size, CITIES.length);
}
// ---- paying, double lines, and the longest line
{
  const red = ROUTES.findIndex(r => r[3] === 0 && r[2] === 3);
  const gray = ROUTES.findIndex(r => r[3] === ANY && r[2] === 2);
  const h = [2, 2, 0, 0, 0, 0, 0, 0, 1];
  assert.deepEqual(ways(red, h), [[0, 1]]);
  assert.deepEqual(
    ways(gray, h).filter(w => !w[1]),
    [
      [0, 0],
      [1, 0],
    ],
  );
  assert.deepEqual(ways(gray, [0, 0, 0, 0, 0, 0, 0, 0, 2]), [[ANY, 2]]);
  assert.equal(ways(red, [2, 9, 0, 0, 0, 0, 0, 0, 0]).length, 0);
  const d = TWIN.findIndex(x => x >= 0);
  const o = ROUTES.map(() => -1);
  o[TWIN[d]] = 0;
  assert.equal(open(d, 1, o, 3), false);
  assert.equal(open(d, 1, o, 4), true);
  assert.equal(open(d, 0, o, 4), false);
  const at = c => CITIES.findIndex(q => q[0] === c);
  const r = (a, b) => ROUTES.findIndex(q => [q[0], q[1]].includes(at(a)) && [q[0], q[1]].includes(at(b)));
  const own = ROUTES.map(() => -1);
  for (const [a, b] of [
    ['Seattle', 'Spokane'],
    ['Spokane', 'Boise'],
    ['Boise', 'Eugene'],
    ['Eugene', 'Seattle'],
    ['Boise', 'Reno'],
    ['Spokane', 'Billings'],
  ])
    own[r(a, b)] = 0;
  const all = own.reduce((s, q, i) => s + (q === 0 ? ROUTES[i][2] : 0), 0);
  assert.equal(
    longest(0, own).cars,
    all - ROUTES[r('Spokane', 'Boise')][2],
    'around a ring and out at the other end, without riding anything twice',
  );
  assert.equal(longest(1, own).cars, 0);
  const c = count(own, [[], []]);
  assert.deepEqual([c[0].bonus, c[1].bonus], [10, 0]);
  assert.deepEqual(winners(c), [0]);
  assert.deepEqual(
    winners(
      count(
        ROUTES.map(() => -1),
        [[], []],
      ),
    ),
    [0, 1],
  );
}
// ---- the beginning: nobody else learns what somebody holds, and at least two tickets are kept
const two = () => {
  const a = new RailsTable(chance);
  a.ask(0, key(0), ['up'], t);
  a.ask(1, key(1), ['sit'], t);
  assert.ok(a.ask(0, key(0), ['start'], t));
  return a;
};
const begun = () => {
  const a = two();
  for (const i of [0, 1]) assert.ok(a.ask(i, key(i), ['keep', 0, a.secret(i).offer.slice(0, 2)], t));
  assert.equal(a.told(t).phase, 'on');
  return a;
};
{
  const a = two();
  const q = a.told(t);
  const m = a.secret(0);
  assert.equal(q.phase, 'pick');
  assert.equal(total(m.hand), 4);
  assert.equal(m.offer.length, 3);
  assert.equal(q.deck, 97);
  assert.ok(!/"(offer|tickets|hand|cards)":\[/.test(JSON.stringify(q)));
  assert.equal(a.secret(2), null);
  assert.equal(a.secret(-2), null);
  assert.equal(a.ask(0, key(0), ['keep', 0, [m.offer[0]]], t), false);
  assert.equal(a.ask(0, key(0), ['keep', 0, [m.offer[0], m.offer[0]]], t), false);
  assert.equal(a.ask(0, key(0), ['keep', 0, [m.offer[0], a.secret(1).offer[0]]], t), false);
  assert.ok(a.ask(0, key(0), ['keep', 0, m.offer], t));
  whole(a);
}
// ---- a turn: two cards, or one open engine, or tickets, or a route
{
  const a = begun();
  const s = a.save();
  const i = s.turn;
  const j = 1 - i;
  const ask = (...m) => a.ask(i, key(i), m, t);
  s.row = [ANY, 0, 1, 2, 3];
  const n = s.n;
  assert.equal(a.ask(j, key(j), ['card', n, -1], t), false);
  assert.equal(ask('card', n + 1, -1), false);
  assert.ok(ask('card', n, 1));
  assert.equal(ask('card', n, 1), false, 'not twice');
  s.row = [ANY, 0, 1, 2, 3];
  assert.equal(ask('card', n + 1, 0), false, 'no engine as the second card');
  assert.equal(ask('tickets', n + 1), false);
  assert.ok(ask('card', n + 1, -1));
  assert.equal(a.told(t).turn, j);
  assert.equal(a.told(t).did.card, -1, 'nobody sees a card from the pile');
}
{
  const a = begun();
  const s = a.save();
  const i = s.turn;
  s.row = [ANY, 0, 1, 2, 3];
  assert.ok(a.ask(i, key(i), ['card', s.n, 0], t));
  assert.equal(s.turn, 1 - i, 'an open engine is the whole turn');
}
{
  const a = begun();
  const s = a.save();
  const i = s.turn;
  const ask = (...m) => a.ask(i, key(i), m, t);
  assert.ok(ask('tickets', s.n));
  assert.equal(s.turn, i);
  assert.equal(ask('card', s.n, -1), false);
  assert.equal(ask('keep', s.n, []), false);
  assert.ok(ask('keep', s.n, [a.secret(i).offer[1]]));
  assert.equal(s.turn, 1 - i);
  whole(a);
}
{
  const a = begun();
  const s = a.save();
  const i = s.turn;
  const h = s.hands[i];
  const r = ROUTES.findIndex(q => q[3] === 2);
  for (let c = 0; c < 9; c++) {
    while (h.cards[c]) {
      h.cards[c]--;
      s.deck.push(c);
    }
  }
  for (let k = 0; k < ROUTES[r][2]; k++) {
    s.deck.splice(s.deck.indexOf(2), 1);
    h.cards[2]++;
  }
  assert.equal(a.ask(i, key(i), ['claim', s.n, r, 3, 0], t), false);
  assert.ok(a.ask(i, key(i), ['claim', s.n, r, 2, 0], t));
  assert.equal(s.owner[r], i);
  whole(a);
}
// ---- the end: once somebody has two cars or fewer left, everybody has one more turn
{
  const a = begun();
  const s = a.save();
  const i = s.turn;
  const h = s.hands[i];
  const r = ROUTES.findIndex(q => q[2] === 2 && q[3] === ANY);
  h.cards[ANY] += 2;
  h.cars = 4;
  assert.ok(a.ask(i, key(i), ['claim', s.n, r, ANY, 2], t));
  assert.equal(s.last, 2);
  for (const p of [1 - i, i]) {
    assert.equal(s.turn, p);
    for (let k = 0; k < 2; k++) a.ask(p, key(p), ['card', s.n, -1], t);
  }
  const q = a.told(t);
  assert.equal(q.phase, 'over');
  assert.equal(q.end[0].done.length, 2, 'now everybody sees the tickets');
  assert.ok(a.ask(0, key(0), ['again'], t));
  assert.equal(a.told(t).phase, 'set');
}
// ---- three engines never lie open, and an empty pile is mixed again from what was played
{
  const a = begun();
  const s = a.save();
  s.row = [ANY, ANY, 0, 1, 2];
  s.deck.splice(s.deck.lastIndexOf(ANY), 1);
  s.deck.push(ANY);
  s.row[2] = -1;
  a.fill();
  assert.ok(s.row.filter(c => c === ANY).length < 3);
  s.discard.push(...s.deck.splice(0));
  a.fill();
  assert.ok(s.deck.length > 0);
}
// ---- somebody leaves: the computer plays for them after a moment, and they get their place and cards back. It is saved at every step
{
  let a = begun();
  const i = a.save().turn;
  const held = JSON.stringify(a.secret(i));
  a.leave(i, t);
  assert.equal(a.told(t).seats[i].who, GONE);
  assert.equal(a.tick(t + 5000), false);
  assert.ok(a.back(i, key(i)));
  assert.equal(JSON.stringify(a.secret(i)), held);
  a.leave(i, t);
  t += FREE + 2000;
  for (let k = 0; k < 9 && a.save().turn === i; k++) {
    a.tick((t += 2500));
    const b = new RailsTable(chance);
    b.load(JSON.parse(JSON.stringify(a.save())));
    assert.deepEqual(b.told(t), a.told(t));
    a = b;
  }
  assert.equal(a.save().turn, 1 - i);
}
{
  const a = begun();
  const s = a.save();
  const i = s.turn;
  const j = 1 - i;
  assert.equal(a.ask(j, key(j), ['help'], t), false);
  t += SLOW;
  assert.ok(a.tick(t));
  assert.ok(a.told(t).slow);
  assert.ok(a.ask(j, key(j), ['help'], t));
  a.tick((t += PACE));
  assert.ok(s.n > 0);
}
// ---- time never stands still for the service, and computers do not play alone
{
  const a = new RailsTable(chance);
  a.ask(0, key(0), ['up'], t);
  a.ask(0, key(0), ['add', 2], t);
  a.ask(0, key(0), ['start'], t);
  a.tick((t += 500));
  a.ask(0, key(0), ['keep', 0, a.secret(0).offer], t);
  a.leave(0, t);
  for (let i = 0; a.due !== null; i++) {
    assert.ok(i < 9, 'the service is not woken forever');
    t = Math.max(t, a.due);
    a.tick(t);
  }
  a.save().n = 1;
  a.rest(t);
  assert.ok(a.stays());
  assert.equal(a.due, null);
  assert.equal(a.playing(), false);
  assert.ok(a.ask(3, key(3), ['sit'], t));
  assert.equal(a.told(t).phase, 'on');
  assert.ok(a.secret(3));
  assert.ok(a.ask(3, key(3), ['down'], t));
  assert.equal(a.stays(), false);
}
// ---- without the service it goes on in the page, with the own cards
{
  const a = begun();
  const b = RailsTable.from({ ...a.told(t), mine: a.secret(0) }, 0, t, chance);
  assert.deepEqual(b.secret(0), a.secret(0));
  whole(b);
  assert.equal(b.told(t).seats[1].who, COMPUTER);
}
// ---- through the real service: everybody hears the news, each player only their own cards, and only one game lies on the table
{
  const v = new Visitors(() => t);
  const come = n => {
    const l = {
      got: [],
      send: s => l.got.push(JSON.parse(s)),
      close() {},
      say: (...m) => v.hear(l, JSON.stringify(m)),
      last: name => l.got.findLast(m => m[0] === name)?.[1],
    };
    v.hello(l, key(n));
    v.hear(l, JSON.stringify(['be', n]));
    return l;
  };
  const a = come(0);
  const b = come(1);
  const c = come(2);
  a.say('steeple', 'up');
  a.say('rails', 'up');
  assert.ok(a.last('rails').up, 'the other game is packed up first');
  assert.equal(b.last('steeple').up, false);
  b.say('steeple', 'up');
  assert.equal(b.last('steeple').up, false, 'not while somebody else sits there');
  assert.ok(b.last('rails').up);
  b.say('rails', 'sit');
  a.say('rails', 'start');
  assert.equal(total(a.last('rails').mine.hand), 4);
  assert.equal(c.last('rails').mine, null);
  assert.notDeepEqual(a.last('rails').mine.offer, b.last('rails').mine.offer);
}
// ---- whole games of computers
{
  let slow = 0;
  for (const l of [
    [2, 3],
    [1, 2, 3],
    [2, 1, 3, 2],
    [3, 3, 3, 3],
    [1, 1],
  ])
    slow = Math.max(slow, game(l).slow);
  assert.ok(slow < 200, `it thinks for ${slow} ms`);
}
console.log('ok  the train game');
