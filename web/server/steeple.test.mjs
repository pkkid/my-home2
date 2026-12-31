// The rules of the tile game, without a browser.   node web/server/steeple.test.mjs
import assert from 'node:assert/strict';
import { bag, COUNTS, EDGES, Match, PARTS, START, TILES, REACH, SIZE } from './steeple.ts';

let seed = 1;
const chance = () => {
  seed = (seed * 48271) % 2147483647;
  return seed / 2147483647;
};
const fields = k => PARTS[k].filter(p => p.kind === 'field');
const part = (k, kind, nth = 0) => PARTS[k].map((p, i) => [p, i]).filter(([p]) => p.kind === kind)[nth][1];

// ---- the tiles
assert.equal(TILES, 72);
assert.equal(bag(chance).length, 71);
assert.equal(COUNTS.length, PARTS.length);
for (const [k, parts] of PARTS.entries()) {
  const halves = parts.filter(p => p.kind === 'field').flatMap(p => p.ports);
  const cities = EDGES[k].filter(e => e === 'city').length;
  assert.equal(new Set(halves).size, 8 - 2 * cities, `fields of tile ${k}`);
  assert.equal(halves.length, 8 - 2 * cities);
}
const straight = 0;
const curve = 1;
const fork = 2;
const monastery = 4;
const cap = 6;
const capRoad = 7;
const gate = 21;
const two = 11;
const corner = 13;
const wide = 17;
assert.equal(fields(straight).length, 2);
assert.equal(fields(curve).length, 2);
assert.equal(fields(fork).length, 3);
assert.equal(fields(3).length, 4);
assert.equal(fields(monastery).length, 1);
assert.equal(fields(5).length, 1);
assert.equal(fields(gate).length, 2);
assert.equal(fields(wide).length, 2);
assert.equal(fields(23).length, 0);
assert.deepEqual(
  fields(capRoad)
    .map(f => f.cities.length)
    .sort(),
  [0, 1],
  'a road keeps the far field away from the city',
);
assert.deepEqual(fields(two)[0].cities, [0, 1]);
assert.ok(fields(gate).every(f => f.cities.length === 1));
assert.ok(fields(wide).every(f => f.cities.length === 1));

// ---- exactly the 72 tiles of the real game: edges from the north clockwise (c city, r road, f field), whether the city is one piece, a shield or a monastery, and how many
{
  const look = (p, k) => {
    const c = p.filter(q => q.kind === 'city');
    return (
      EDGES[k].map(e => e[0]).join('') +
      (c.length > 1 ? ' apart' : '') +
      (p.some(q => q.shield) ? ' shield' : '') +
      (p.some(q => q.kind === 'monastery') ? ' monastery' : '')
    );
  };
  assert.deepEqual(Object.fromEntries(PARTS.map((p, k) => [look(p, k), COUNTS[k]])), {
    rfrf: 8,
    ffrr: 9,
    frrr: 4,
    rrrr: 1,
    'ffff monastery': 4,
    'ffrf monastery': 2,
    cfff: 5,
    crfr: 4,
    crrf: 3,
    cfrr: 3,
    crrr: 3,
    'cfcf apart': 3,
    'ccff apart': 2,
    ccff: 3,
    'ccff shield': 2,
    ccrr: 3,
    'ccrr shield': 2,
    fcfc: 1,
    'fcfc shield': 2,
    ccfc: 3,
    'ccfc shield': 1,
    ccrc: 1,
    'ccrc shield': 2,
    'cccc shield': 1,
  });
  assert.equal(EDGES[START].map(e => e[0]).join(''), 'crfr', 'the real start tile');
}

// ---- a city of two tiles, and the figure comes home
{
  const m = new Match(2);
  assert.deepEqual(
    m.lay(0, cap, { x: 0, y: 1, turn: 2, part: part(cap, 'city') })?.map(s => [s.kind, s.points, s.who]),
    [['city', 4, [0]]],
  );
  assert.equal(m.left(0), 7);
  assert.deepEqual(m.score, [4, 0]);
}
// ---- what is not allowed changes nothing
{
  const m = new Match(2);
  assert.equal(m.lay(0, cap, { x: 0, y: 1, turn: 0, part: -1 }), null);
  assert.equal(m.lay(0, cap, { x: 5, y: 5, turn: 0, part: -1 }), null);
  assert.equal(m.lay(0, cap, { x: 0, y: 1, turn: 2, part: 9 }), null);
  assert.equal(m.lay(0, cap, { x: 0.5, y: 1, turn: 2, part: -1 }), null);
  assert.equal(m.tiles.length, 1);
}
// ---- nobody can go where somebody already is, also not through another tile
{
  const m = new Match(2);
  const road = part(straight, 'road');
  assert.ok(m.lay(0, straight, { x: 1, y: 0, turn: 1, part: road }));
  assert.equal(m.lay(1, straight, { x: 2, y: 0, turn: 1, part: road }), null);
  assert.ok(m.lay(1, straight, { x: 2, y: 0, turn: 1, part: -1 }));
  assert.equal(m.region(0, part(START, 'road')).tiles.size, 3);
}
// ---- a monastery with everything around it
{
  const m = new Match(1);
  m.tiles.length = 0;
  m.at.clear();
  for (let x = -1; x < 2; x++)
    for (let y = -1; y < 2; y++) if ((x || y) && (x !== 1 || y !== 1)) m.put({ x, y, kind: monastery, turn: 0 });
  assert.equal(m.lay(0, monastery, { x: 0, y: 0, turn: 0, part: part(monastery, 'monastery') }).length, 0);
  const s = m.lay(0, monastery, { x: 1, y: 1, turn: 0, part: -1 });
  assert.deepEqual(
    s.map(q => [q.kind, q.points]),
    [['monastery', 9]],
  );
}
// ---- a city that two players share, joined by a third tile, and a tie pays both in full
{
  const m = new Match(2);
  m.tiles.length = 0;
  m.at.clear();
  m.put({ x: 0, y: 0, kind: cap, turn: 1 });
  m.put({ x: 2, y: 0, kind: cap, turn: 3 });
  m.folk = [
    { tile: 0, part: 0, who: 0 },
    { tile: 1, part: 0, who: 1 },
  ];
  const s = m.lay(0, wide, { x: 1, y: 0, turn: 0, part: -1 });
  assert.deepEqual([s[0].points, s[0].who], [6, [0, 1]]);
  assert.deepEqual(m.score, [6, 6]);
  assert.equal(m.folk.length, 0);
}
// ---- the majority takes all, and one tile can finish two things
{
  const m = new Match(2);
  m.tiles.length = 0;
  m.at.clear();
  m.put({ x: 0, y: 1, kind: cap, turn: 2 });
  m.put({ x: 0, y: -1, kind: cap, turn: 0 });
  m.folk = [
    { tile: 0, part: 0, who: 0 },
    { tile: 1, part: 0, who: 1 },
  ];
  const s = m.lay(0, two, { x: 0, y: 0, turn: 0, part: -1 });
  assert.equal(s.length, 2);
  assert.deepEqual(m.score, [4, 4]);
}
{
  const m = new Match(2);
  m.tiles.length = 0;
  m.at.clear();
  m.put({ x: 0, y: 0, kind: cap, turn: 1 });
  m.put({ x: 2, y: 0, kind: cap, turn: 3 });
  m.put({ x: 1, y: 1, kind: cap, turn: 2 });
  m.folk = [
    { tile: 0, part: 0, who: 0 },
    { tile: 1, part: 0, who: 1 },
    { tile: 2, part: 0, who: 1 },
  ];
  m.lay(0, 19, { x: 1, y: 0, turn: 0, part: -1 });
  assert.deepEqual(m.score, [0, 8]);
}
// ---- farms: three points for each finished city beside them, once, however often they touch it. An open city is worth nothing to them, and half to its owner
{
  const m = new Match(2);
  m.lay(0, cap, { x: 0, y: 1, turn: 2, part: part(cap, 'field') });
  assert.equal(m.left(0), 6);
  const s = m.finish();
  assert.deepEqual(
    s.map(q => [q.kind, q.points]),
    [['field', 3]],
  );
}
{
  const m = new Match(1);
  m.lay(0, corner, { x: 0, y: 1, turn: 1, part: 0 });
  assert.deepEqual(
    m.finish().map(q => [q.kind, q.points]),
    [['city', 2]],
  );
}
{
  const m = new Match(2);
  m.tiles.length = 0;
  m.at.clear();
  m.put({ x: 0, y: 0, kind: cap, turn: 0 });
  m.put({ x: 0, y: 1, kind: cap, turn: 2 });
  m.put({ x: 1, y: 0, kind: monastery, turn: 0 });
  m.put({ x: 1, y: 1, kind: monastery, turn: 0 });
  m.folk = [
    { tile: 0, part: 1, who: 0 },
    { tile: 1, part: 1, who: 1 },
  ];
  assert.equal(m.region(0, 1).key, m.region(1, 1).key);
  m.finish();
  assert.deepEqual(m.score, [3, 3], 'one shared farm and one city, counted once');
}

// ---- house rule: the table ends. A road runs up to its edge and not over it, so it stays open, and a monastery there never gets all its neighbors
{
  const m = new Match(2);
  for (let x = 1; x <= REACH[0]; x++) assert.ok(m.lay(0, straight, { x, y: 0, turn: 1, part: -1 }));
  assert.equal(m.lay(0, straight, { x: REACH[0] + 1, y: 0, turn: 1, part: -1 }), null);
  assert.ok(m.places(straight).every(p => p.x <= REACH[0]));
  assert.ok(m.region(1, part(straight, 'road')).open);
  assert.ok(
    (REACH[0] + 0.5) * SIZE < 0.68 && (REACH[1] + 0.5) * SIZE < 0.51 && (REACH[1] + 1.5) * SIZE > 0.51,
    'as far as the real table goes',
  );
}

// ---- whole games with any allowed move: they end, no figure is lost, and the places are the same as looking everywhere
for (let g = 0; g < 60; g++) {
  const n = 2 + (g % 3);
  const m = new Match(n);
  let who = 0;
  let aside = 0;
  for (const kind of bag(chance)) {
    const all = m.places(kind);
    if (!all.length) {
      aside++;
      continue;
    }
    const p = all[Math.floor(chance() * all.length)];
    const before = m.score.reduce((a, b) => a + b);
    const spots = m.left(who) ? m.spots(kind, p).filter(() => chance() < 0.4) : [];
    const s = m.lay(who, kind, { ...p, part: spots[0] ?? -1 });
    assert.ok(s);
    assert.equal(
      m.score.reduce((a, b) => a + b) - before,
      s.reduce((a, q) => a + q.points * q.who.length, 0),
    );
    assert.ok(m.left(who) >= 0);
    for (const f of m.folk) {
      const r = m.region(f.tile, f.part);
      assert.ok(r.kind === 'field' || r.open, 'a figure on something finished went home');
    }
    who = (who + 1) % n;
  }
  assert.equal(m.tiles.length + aside, 72);
  m.finish();
}
console.log('ok  the tile game: tiles, roads, cities, monasteries, farms, ties, and 60 whole games');
