// Checks the rules of the games on the PCs, without a browser: node tools/pc-rules.test.mjs
import { readFileSync } from 'node:fs';
import { CUTS, FINE, GRASS, Lawn } from '../src/pc/mowing-rules.ts';
import { COLS, Field, MINES, NEAR, ROWS } from '../src/pc/minefield-rules.ts';
import { Flight, HL, LEVELS, REACH, SHIP } from '../src/pc/epoch-rules.ts';
import {
  COLS as WIDE,
  Defense,
  GARDENS,
  GATE,
  MAKES,
  ROWS as DEEP,
  SHORT,
  STEP,
  WAVES,
} from '../src/pc/gnomes-rules.ts';
import { COST, DEEP as LOW, HALF, PLANS, Race, Season, Track, WIDE as FAR } from '../src/pc/laps-rules.ts';
import { DEALS, Klondike, rank, red, suit } from '../src/pc/solitaire-rules.ts';
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
const dice = seed => {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}; // the same as in kit.ts

// ------------------------------------------------ Solitaire
const PLACES = ['waste', 'g0', 'g1', 'g2', 'g3', 't0', 't1', 't2', 't3', 't4', 't5', 't6'];
const card = (s, r) => s * 13 + r;
const whole = k => {
  const all = [...k.stock, ...k.waste, ...k.goals.flat(), ...k.down.flat(), ...k.up.flat()];
  return all.length === 52 && new Set(all).size === 52;
};
const sound = k =>
  whole(k) &&
  k.goals.every(g => g.every((c, i) => rank(c) === i && suit(c) === suit(g[0]))) &&
  k.up.every(
    (u, t) =>
      u.every((c, i) => !i || (rank(c) === rank(u[i - 1]) - 1 && red(c) !== red(u[i - 1]))) &&
      (u.length || !k.down[t].length),
  );
{
  const k = new Klondike(dice(1));
  check('deals 52 different cards', whole(k));
  check(
    'columns of one to seven, the last card open',
    k.down.every((d, i) => d.length === i) && k.up.every(u => u.length === 1) && k.stock.length === 24,
  );
  const first = k.stock.at(-1);
  k.draw();
  check('turns over one card', k.waste.length === 1 && k.waste[0] === first && k.stock.length === 23);
  const order = [...k.waste, ...k.stock.toReversed()];
  while (k.stock.length) k.draw();
  k.draw();
  check('the pile turned around keeps its order', !k.waste.length && k.stock.toReversed().join() === order.join());
}
{
  // A table laid by hand
  const k = new Klondike(dice(2));
  Object.assign(k, {
    stock: [],
    waste: [card(1, 5)],
    goals: [[card(0, 0)], [], [], []],
    down: [[card(3, 9)], [], [], [], [], [], []],
    up: [
      [card(2, 4)],
      [card(0, 6)],
      [],
      [card(3, 12), card(0, 11), card(1, 10)],
      [card(2, 11)],
      [card(0, 1)],
      [card(1, 0)],
    ],
  });
  check('red six on black seven', k.may('waste', 't1'));
  check('not on a black five, nor on an empty column', !k.may('waste', 't0') && !k.may('waste', 't2'));
  check('two on its own ace only', k.may('t5', 'g0') && !k.may('t5', 'g1'));
  check('an ace on an empty goal only', k.may('t6', 'g1') && !k.may('t6', 'g0'));
  check('a king with all on it on an empty column', k.may('t3', 't2', 3) && !k.may('t3', 't2', 2));
  check('a part of a column', k.may('t3', 't4', 1) && !k.may('t3', 't4', 2));
  check('never more than there is', !k.may('t1', 't2', 5) && !k.may('waste', 't1', 2));
  check('a click never moves a king that already has its own column', k.best('t3', 3) === null);
  k.move('waste', 't1');
  check(
    'black five follows on the red six, and what lay under it is turned over',
    k.move('t0', 't1') && k.up[0][0] === card(3, 9) && !k.down[0].length && k.up[1].length === 3,
  );
  k.undo();
  check('undo turns it back', k.down[0].length === 1 && k.up[1].length === 2 && k.moves === 3);
  check('nothing happens for a wrong move', !k.move('t1', 't4', 1) && k.moves === 3);
}
{
  // Thousands of moves at random never break a rule
  const r = dice(99);
  let ok = true;
  let n = 0;
  for (let g = 0; g < 60; g++) {
    const k = new Klondike(dice(1000 + g));
    for (let i = 0; i < 300; i++) {
      const all = PLACES.flatMap(from =>
        PLACES.flatMap(to => [1, 2, 3, 4].filter(c => k.may(from, to, c)).map(c => [from, to, c])),
      );
      const [from, to, count] = all[Math.floor(r() * all.length)] ?? ['t0', 't0', 1];
      const before = JSON.stringify([k.stock, k.waste, k.goals, k.down, k.up]);
      if (r() < 0.3) k.draw();
      else if (k.move(from, to, count)) {
        n++;
        if (r() < 0.2) {
          k.undo();
          ok &&= JSON.stringify([k.stock, k.waste, k.goals, k.down, k.up]) === before;
        }
      }
      ok &&= sound(k);
    }
  }
  check('random play keeps all rules', ok && n > 500, `${n} moves`);
}
{
  let won = 0;
  let honest = true;
  let most = 0;
  for (const s of DEALS) {
    const k = new Klondike(dice(s));
    for (let i = 0; i < 600 && !k.won; i++) {
      const m = k.hint(true);
      if (!m) break;
      if (!k.play(m)) {
        honest = false;
        break;
      }
    }
    if (k.won) won++;
    most = Math.max(most, k.moves);
  }
  check('hints are always allowed moves', honest);
  check(
    'every deal can be won, by the hints alone',
    won === DEALS.length && DEALS.length > 200,
    `${won} of ${DEALS.length}, at most ${most} moves`,
  );
}

// ------------------------------------------------ Mow My Lawn
{
  const yard = JSON.parse(readFileSync(new URL('../src/pc/yard.json', import.meta.url)));
  const t0 = performance.now();
  const l = new Lawn(yard);
  const ms = performance.now() - t0;
  const m2 = l.total / FINE ** 2;
  const at = p => {
    const [x, y] = l.cell(p).map(Math.floor);
    return y * l.w + x;
  };
  check('the yard is ready quickly', ms < 400, `${ms.toFixed(0)} ms, ${l.w} x ${l.h} cells`);
  check('about the size of the real lawn', m2 > 700 && m2 < 1500, `${m2.toFixed(0)} square meters`);
  const grass = {
    'in front of the shed': [-7.5, 16],
    'behind the deck': [3, 19],
    'between garage and spruces': [-10.2, 0],
    'left front lawn': [-10.5, -12],
    'right front lawn': [8, -8],
    'near the street': [5, -14.5],
    'at the woods': [0, 30],
  };
  for (const [n, p] of Object.entries(grass)) check(`grass ${n} counts`, l.need[at(p)] === 1);
  const never = {
    'in the house': [0, 4],
    'in the garage': [-7, 3],
    'on the deck': [3.5, 12.5],
    'in the shed': [-11.5, 15],
    'on the driveway': [-5, -8],
    'in the grove': [14, 6],
    'in the foundation bed': [4, -2],
    'in the play area': [-13.2, 25.5],
    'in a raised bed': [-0.75, 13.6],
    'in the nook': [8, 5],
    'deep in the woods': [12, 32],
  };
  for (const [n, p] of Object.entries(never)) check(`nothing to mow ${n}`, l.need[at(p)] === 0);
  check('it crosses the driveway', l.open[at([-5, -8])] === 1);
  check(
    'but no bed, house, or shed',
    [
      [4, -2],
      [0, 4],
      [-11.5, 15],
      [14, 6],
    ].every(p => !l.open[at(p)]),
  );
  // Slowly and stupidly over every place it can reach: then all of it must be cut, and not before
  let fell = 0;
  let count = 0;
  for (let y = 0; y < l.h; y++)
    for (let x = 0; x < l.w; x++)
      if (l.open[y * l.w + x]) {
        fell += l.mow(x, y, 1, () => count++);
      }
  check('all the grass that counts can really be cut', l.left === 0 && fell === l.total, `${fell} of ${l.total}`);
  check(
    'a second time cuts nothing, but turns the stripe',
    l.mow(...l.cell([-7.5, 16]), 1) === 0 &&
      l.mow(...l.cell([-7.5, 16]), 2, () => count++) === 0 &&
      l.cut[at([-7.5, 16])] === 2,
  );
  // Stripes with a little space between them: what stays is too thin to matter
  const s = new Lawn(yard);
  const step = Math.floor(CUTS * FINE * 2) - 1;
  for (let x = 3; x < s.w; x += step) for (let y = 0; y < s.h; y++) if (s.open[y * s.w + x]) s.mow(x, y, 1);
  const before = s.left / s.total;
  s.tidy(40, 1);
  check(
    'straight stripes get nearly everything',
    s.left / s.total < 0.08 && s.left / s.total <= before,
    `${(before * 100).toFixed(1)}% left, ${((s.left / s.total) * 100).toFixed(1)}% after tufts are gone`,
  );
  const n = s.nearest(...s.cell(yard.start));
  check('says where grass is left', !!n && s.need[n[1] * s.w + n[0]] === 1 && !s.cut[n[1] * s.w + n[0]]);
  if (process.argv.includes('--map')) {
    const l2 = new Lawn(yard);
    for (let y = 0; y < l2.h; y += 5)
      console.log(
        Array.from({ length: Math.floor(l2.w / 2.5) }, (_, i) => {
          const q = y * l2.w + Math.floor(i * 2.5);
          return l2.need[q]
            ? l2.open[q]
              ? '.'
              : ','
            : l2.kind[q] === GRASS
              ? 'x'
              : l2.kind[q] === 2
                ? '='
                : l2.kind[q] === 3
                  ? '#'
                  : ' ';
        }).join(''),
      );
  }
}
// ------------------------------------------------ Minefield
{
  const t = performance.now();
  let slow = 0;
  let guess = 0;
  let wrong = 0;
  let near = 0;
  for (let n = 0; n < 60; n++) {
    const f = new Field(dice(n + 1));
    const first = Math.floor(dice(n + 900)() * COLS * ROWS);
    const t0 = performance.now();
    f.dig(first);
    slow = Math.max(slow, performance.now() - t0);
    if (f.count[first]) near++;
    if (f.mine.reduce((a, b) => a + b, 0) !== MINES) wrong++;
    for (let i = 0; i < 300 && !f.over; i++) {
      const q = f.hint();
      if (q < 0) {
        guess++;
        break;
      }
      f.dig(q);
    }
    if (f.lost >= 0) wrong++;
  }
  check(
    'Minefield: 60 fields solved by thinking alone',
    !guess && !wrong && !near,
    `${guess} guesses, ${wrong} wrong, slowest start ${slow.toFixed(0)} ms, ${((performance.now() - t) / 60).toFixed(0)} ms each`,
  );
  check('and it starts at once', slow < 150);
  const f = new Field(dice(5));
  f.dig(80);
  const m = f.mine.indexOf(1);
  f.mark(m);
  check('a flag protects', !f.dig(m).length && f.lost < 0);
  f.mark(m);
  f.dig(m);
  check('a mine ends it', f.lost === m && f.over && !f.won && !f.dig(0).length);
  const g = new Field(dice(8));
  g.dig(80);
  const q = g.open.findIndex((o, i) => o && g.count[i] && NEAR[i].some(p => !g.open[p] && !g.mine[p]));
  for (const p of NEAR[q]) if (g.mine[p]) g.mark(p);
  g.dig(q);
  check('a number with all its flags opens the rest', g.lost < 0 && NEAR[q].every(p => g.open[p] || g.mine[p]));
}
// ------------------------------------------------ Off My Lawn
{
  const d = new Defense();
  const all = () =>
    d
      .route()
      .every(
        ([i, j], n, r) =>
          !d.at[j * WIDE + i] && (!n || Math.max(Math.abs(i - r[n - 1][0]), Math.abs(j - r[n - 1][1])) === 1),
      );
  d.money = 1e6;
  check('Off My Lawn: straight across an empty lawn', d.route().length === WIDE);
  check('the gates stay open', d.no(0, 5) === 'gate' && d.no(WIDE - 1, 4) === 'gate' && !d.build('hose', 0, 5));
  for (let j = 0; j < DEEP - 1; j++) d.build('hose', 9, j);
  check('they go around a row', d.far[5 * WIDE] > WIDE + 2 && all());
  check('but it can never be closed', d.no(9, DEEP - 1) === 'way' && !d.build('hose', 9, DEEP - 1));
  d.sell(d.at[3 * WIDE + 9]);
  d.build('mud', 9, DEEP - 1);
  check('and use the gap that a sale opens', all() && d.route().some(([i, j]) => i === 9 && j === 3));
  const p = new Defense();
  check('nothing without money', !p.build('zapper', 5, 5) && p.money === 50);
  const t = p.build('hose', 5, 5);
  p.sell(t);
  check('before the first wave a sale returns everything', p.money === 50 && !p.towers.length);
}
{
  // Building and selling at random while they walk: nobody is ever walled in, stands in a tower, or gets stuck
  let ok = true;
  let across = 0;
  for (let s = 1; s <= 4; s++) {
    const r = dice(s);
    const d = new Defense();
    d.lives = 1e6;
    d.call();
    for (let k = 0; k < 9000; k++) {
      if (k % 12 === 0) {
        d.money = 1e5;
        const i = Math.floor(r() * WIDE);
        const j = Math.floor(r() * DEEP);
        const t = d.at[j * WIDE + i];
        if (t) d.sell(t);
        else d.build('hose', i, j);
        for (const t of d.towers) t.wait = 1e9;
      }
      d.step();
      across += d.news.filter(n => n.what === 'across').length;
      d.news.length = 0;
      if (
        d.gnomes.some(
          g => g.kind !== 'copter' && g.x >= 0 && g.x < WIDE - 1 && d.at[Math.round(g.y) * WIDE + Math.round(g.x)],
        )
      )
        ok = false;
    }
    if (!GATE.some(j => Number.isFinite(d.far[j * WIDE]))) ok = false;
  }
  check('nobody walks through a tower, and everybody gets across', ok && across > 100, `${across} across`);
}
{
  // A whole game by somebody who builds a snake of rows, and by somebody who builds hoses along the straight way
  const rows = [];
  for (let i = 2, k = 0; i < WIDE - 1; i += 3, k++)
    rows.push(
      ...[...Array(DEEP).keys()]
        .filter(j => j !== (k % 2 ? 0 : DEEP - 1))
        .sort((a, b) => Math.abs(a - 5) - Math.abs(b - 5))
        .map(j => [i, j]),
    );
  const mixed = k =>
    k < 10
      ? 'hose'
      : k < 24
        ? ['hose', 'mud', 'potato', 'hose', 'hose'][k % 5]
        : ['zapper', 'mud', 'potato', 'potato', 'hose', 'zapper'][k % 6];
  const play = (spots, make) => {
    const d = new Defense();
    let k = 0;
    let t = 0;
    let fast = 0;
    const spend = () => {
      for (;;) {
        if (
          k < spots.length &&
          (k < 14 || d.towers.filter(t => t.level === 2).length * 5 > k - 14 || d.towers.every(t => t.level === 2))
        ) {
          const m = make(k);
          const no = d.no(...spots[k]);
          if (no === 'gnome' || d.money < MAKES[m].cost[0]) return;
          d.build(m, ...spots[k]);
          k++;
        } else {
          const t = d.towers
            .filter(t => t.level < 2)
            .sort((a, b) => b.level - a.level || Math.abs(a.j - 5) - Math.abs(b.j - 5))[0];
          if (!t || !d.better(t)) return;
        }
      }
    };
    for (let n = 0; !d.lost && !d.won && t < 1800; n++) {
      if (n % 15 === 0) spend();
      d.step();
      d.news.length = 0;
      t += STEP;
      fast = Math.max(fast, ((d.score - 3000) / t) * 3);
    }
    return { n: d.n, won: d.won, lives: d.lives, score: d.score, t: Math.round(t), fast: Math.round(fast) };
  };
  const good = play(rows, mixed);
  const lazy = play(
    [...Array(WIDE - 2).keys()].flatMap(i => [
      [i + 1, 3],
      [i + 1, 7],
    ]),
    () => 'hose',
  );
  check('a good maze holds all waves', good.won && good.n === WAVES, good);
  check('hoses along the way do not', !lazy.won && lazy.n > 8, lazy);
  check('at triple speed the service still believes it', good.fast < 400 * 0.8, good.fast);
}
{
  // The gardens: the path is one piece from edge to edge, nothing can stand on it, and nobody leaves it
  let ok = true;
  for (const garden of GARDENS) {
    const d = new Defense(garden);
    d.money = 1e6;
    d.lives = 1e6;
    for (const w of d.ways) {
      const ends = [w[0], w.at(-1)].every(([i, j]) => i < 0 || j < 0 || i >= WIDE || j >= DEEP);
      if (!ends || w.slice(1, -1).some(([i, j]) => !d.path(i, j) || d.build('hose', i, j))) ok = false;
    }
    for (let j = 0; j < DEEP; j++) for (let i = 0; i < WIDE; i++) d.build('mud', i, j);
    for (const t of d.towers) t.wait = 1e9;
    let across = 0;
    d.call();
    for (let k = 0; k < 9000; k++) {
      d.step();
      across += d.news.filter(n => n.what === 'across').length;
      d.news.length = 0;
      if (
        d.gnomes.some(
          g => g.kind !== 'copter' && g.x > 0 && g.x < WIDE - 1 && !d.path(Math.round(g.x), Math.round(g.y)),
        )
      )
        ok = false;
    }
    if (across < 50) ok = false;
  }
  check('in a garden everybody keeps to the path, and it stays free', ok);

  // Somebody who builds where most of the path is close, and somebody who fills the lawn from the left edge, far corners first
  const play = (garden, clever) => {
    const d = new Defense(garden);
    const near = (i, j) => d.ways.flat().filter(([x, y]) => Math.hypot(x - i, y - j) <= 2.6).length;
    const spots = [];
    for (let j = 0; j < DEEP; j++) for (let i = 0; i < WIDE; i++) if (!d.no(i, j)) spots.push([i, j, near(i, j)]);
    spots.sort((a, b) => (clever ? b[2] - a[2] : a[0] - b[0]));
    const make = k =>
      k < 7
        ? 'hose'
        : k < 20
          ? ['mud', 'hose', 'potato', 'hose'][k % 4]
          : ['zapper', 'potato', 'mud', 'zapper', 'hose'][k % 5];
    let k = 0;
    for (let n = 0; !d.lost && !d.won && n < 1200 / STEP; n++) {
      while (n % 15 === 0) {
        const top = d.towers.filter(t => t.level === 2).length;
        if (k < 10 || top * 3 > k - 10 || top === k) {
          if (!d.build(make(k), ...spots[k])) break;
          k++;
        } else if (!d.better(d.towers.filter(t => t.level < 2).sort((a, b) => b.level - a.level)[0])) break;
      }
      d.step();
      d.news.length = 0;
    }
    return d;
  };
  for (const garden of GARDENS) {
    const good = play(garden, true);
    const lazy = play(garden, false);
    check(
      `${garden.name}: can be held, but not from the edge`,
      good.won && good.n === SHORT && lazy.lost && lazy.n >= 6,
      [good.lives, lazy.n],
    );
  }
}
// ------------------------------------------------ Epoch 95
/** A fair player: stays below what it wants to hit, looks a second ahead, and goes where nothing comes. */
const steer = f => {
  const aim = f.foes.filter(q => q.age > 0 && q.y > f.y + 1).sort((a, b) => a.y - b.y)[0];
  const want = f.drops[0] ?? (aim ? { x: aim.x + aim.vx * 0.4, y: -5 } : { x: 0, y: -5 });
  let best = [0, 0];
  let least = Infinity;
  for (const [x, y] of [
    [0, 0],
    [1, 0],
    [-1, 0],
    [0, 1],
    [0, -1],
    [0.7, 0.7],
    [-0.7, 0.7],
    [0.7, -0.7],
    [-0.7, -0.7],
  ]) {
    let cost = 0;
    for (let t = 0.1; t < 1; t += 0.1) {
      const X = Math.min(f.hw, Math.max(-f.hw, f.x + x * 9.5 * t));
      const Y = Math.min(REACH.high, Math.max(REACH.low, f.y + y * 8 * t));
      for (const s of f.shots)
        if (s.bad && s.wait < t) {
          const d =
            Math.hypot(s.x + s.vx * (t - Math.max(0, s.wait)) - X, s.y + s.vy * (t - Math.max(0, s.wait)) - Y) -
            s.r -
            SHIP;
          if (d < 0.45) cost += (d < 0.1 ? 60 : 10) / t;
        }
      for (const q of f.foes)
        if (q.age > 0) {
          const d = Math.hypot(q.x + q.vx * t - X, q.y + q.vy * t - Y) - q.r - SHIP;
          if (d < 0.8) cost += (d < 0.2 ? 60 : 10) / t;
        }
      if (t > 0.25 && t < 0.35) cost += Math.abs(X - want.x) * 0.5 + Math.abs(Y - Math.min(want.y, 2)) * 0.25;
    }
    if (cost < least) {
      least = cost;
      best = [x, y];
    }
  }
  return best;
};
{
  const end = [];
  const long = [];
  let sound = true;
  let way = true;
  for (let seed = 1; seed <= 12; seed++) {
    const f = new Flight(11.5, dice(seed));
    let t = 0;
    for (; t < 60 * 60 * 9 && f.state !== 'lost' && f.level <= LEVELS.length; t++) {
      if (t % 3 === 0) f.way = steer(f);
      f.step(1 / 60, ...f.way);
      f.news.length = 0;
      if (
        Math.abs(f.x) > f.hw ||
        f.y < REACH.low ||
        f.y > REACH.high ||
        f.hull < 0 ||
        f.shots.length > 330 ||
        !Number.isFinite(f.score)
      )
        sound = false;
    }
    end.push(f.level);
    long.push(Math.round(t / 60));
  }
  console.log('     a fair player reaches level', end.join(' '), 'in seconds', long.join(' '));
  check('Epoch 95: stays on the table', sound);
  check('the first level can be won', end.filter(l => l > 1).length >= 10);
  check(
    'all five can be won',
    end.some(l => l > LEVELS.length),
  );
  // Somebody new to it: decides only three times a second, and one time in four wrongly
  const slow = [];
  for (let seed = 1; seed <= 24; seed++) {
    const f = new Flight(11.5, dice(seed));
    const r = dice(seed + 99);
    let way = [0, 0];
    for (let t = 0; t < 60 * 60 * 9 && f.state !== 'lost' && f.level <= LEVELS.length; t++) {
      if (t % 20 === 0) way = r() < 0.25 ? [r() * 2 - 1, r() * 2 - 1] : steer(f);
      f.step(1 / 60, ...way);
      f.news.length = 0;
    }
    slow.push(f.level);
  }
  console.log('     somebody new reaches level', slow.join(' '));
  check(
    'somebody new wins the first level now and then, but not all of them',
    slow.filter(l => l > 1).length >= 6 && slow.some(l => l <= LEVELS.length),
  );
  // Whoever does nothing loses. Every wall has a gap that a ship fits through and can reach
  const idle = new Flight(11.5, dice(3));
  for (let t = 0; t < 60 * 240 && idle.state !== 'lost'; t++) idle.step(1 / 60, 0, 0);
  check('doing nothing ends badly', idle.state === 'lost', `after ${Math.round(idle.time)} s`);
  for (const hw of [6, 9, 12.5])
    for (const kind of ['warden', 'lattice', 'koschei'])
      for (let seed = 0; seed < 60; seed++) {
        const f = new Flight(hw, dice(seed));
        f.x = ((seed / 59) * 2 - 1) * hw;
        const xs = f
          .attack({ kind, x: 0, y: HL - 3, r: 2, hold: kind === 'koschei' ? 2 : 0, hits: 1, full: 1, side: 1 })
          .shots.filter(s => !s.wait)
          .map(s => s.x)
          .sort((a, b) => a - b);
        let gap = 0;
        for (let x = -hw; x <= hw; x += 0.05) {
          if (xs.every(q => Math.abs(q - x) > SHIP + 0.26 + 0.6)) gap = Math.max(gap, 1);
        }
        if (!gap) way = false;
      }
  check('every wall leaves a gap', way);
}
// ------------------------------------------------ Hot Laps
{
  const none = () => ({ tires: 0, engine: 0, turbo: 0 });
  const wrong = [];
  for (const plan of PLANS)
    for (const turned of [false, true]) {
      const t = new Track(plan, turned);
      const m = t.main;
      for (let i = 0; i < m.n; i++) {
        if (m.x[i] < HALF || m.x[i] > FAR - HALF || m.y[i] < HALF || m.y[i] > LOW - HALF)
          wrong.push(`${plan.name} leaves the field at ${i}`);
        // Two parts of the road may only meet where one of them is a bridge
        for (let j = i + 24; j < m.n; j++)
          if (Math.hypot(m.x[i] - m.x[j], m.y[i] - m.y[j]) < HALF * 1.7 && Math.min(j - i, m.n - j + i) > 24)
            if (![-12, -6, 0, 6, 12].some(d => t.high((i + d + m.n) % m.n) || t.high((j + d + m.n) % m.n)))
              wrong.push(`${plan.name} meets itself at ${i} and ${j}`);
      }
    }
  check('every track stays in the field and off itself', !wrong.length, [...new Set(wrong)].slice(0, 4));

  const run = (race, wish, long = 200) => {
    for (let i = 0; i < 120 * long && !race.over; i++) {
      race.tick(1 / 120, wish(race.me, race));
      race.news.length = 0;
    }
    return race;
  };
  const times = [];
  for (let i = 0; i < PLANS.length * 2; i++) {
    const r = run(new Race(PLANS[i % PLANS.length], none(), i, dice(i + 5), i >= PLANS.length), (me, r) => r.think(me));
    times.push(r.me.done);
  }
  check(
    'every race can be driven to its end, both ways around',
    times.every(t => t > 20 && t < 110),
    times.map(t => +t.toFixed(0)),
  );

  // Keys that are down or not, seen a tenth of a second late: like somebody at a keyboard
  const typist = () => {
    const keys = [];
    return (me, r) => {
      const was = [me.x, me.y, me.face];
      me.x += me.vx * 0.09;
      me.y += me.vy * 0.09;
      me.face += keys.reduce((a, b) => a + b.turn, 0) / 40;
      const t = r.think(me);
      [me.x, me.y, me.face] = was;
      keys.push({ turn: Math.abs(t.turn) > 0.35 ? Math.sign(t.turn) : 0, gas: t.gas < 0 ? -1 : 1, turbo: t.turbo });
      return keys.length > 12 ? keys.shift() : { turn: 0, gas: 0, turbo: false };
    };
  };
  let through = 0;
  for (let i = 0; i < 12; i++)
    if (
      run(new Race(PLANS[i % 2], none(), i % 2, dice(i * 7)), typist())
        .order.slice(0, 2)
        .includes(0)
    )
      through++;
  check('the first two races are friendly', through >= 9, `${through} of 12`);

  const lazy = new Season(dice(3));
  while (!lazy.over) {
    run(lazy.race, () => ({ turn: 0, gas: 0, turbo: false }));
    if (lazy.settle() || lazy.round) break;
    if (!lazy.over) lazy.next();
  }
  check('whoever does not drive is not waited for, and loses', lazy.over && !lazy.score, lazy.score);

  const slick = new Race(PLANS[0], none(), 0, dice(1));
  slick.time = 0;
  const oil = slick.things.find(t => t.kind === 'oil');
  const wrench = { ...oil, kind: 'wrench', size: 6, x: slick.me.x, y: slick.me.y };
  slick.things.push(wrench);
  slick.tick(1 / 120, { turn: 0, gas: 1, turbo: false });
  check('a wrench is picked up', slick.wrenches === 1 && slick.points === 50);
  Object.assign(slick.me, { x: oil.x, y: oil.y, at: oil.at, vx: 100, vy: 0 });
  slick.tick(1 / 120, { turn: 0, gas: 1, turbo: false });
  check('oil spins a car around', slick.me.spin > 0);

  const pond = new Race(
    PLANS.find(p => p.cut),
    none(),
    0,
    dice(2),
  );
  const { cut } = pond.track;
  const past = at => {
    const { me } = pond;
    pond.time = at;
    Object.assign(me, {
      x: cut.x[4],
      y: cut.y[4],
      vx: 0,
      vy: 0,
      at: cut.from,
      spin: 0,
      face: Math.atan2(cut.ty[4], cut.tx[4]),
    });
    const mid = Math.round(cut.n / 2);
    for (let i = 0; i < 180; i++) pond.tick(1 / 120, { turn: 0, gas: 0.6, turbo: false });
    return (me.x - cut.x[mid]) * cut.tx[mid] + (me.y - cut.y[mid]) * cut.ty[mid] > 0;
  };
  check('the gate of the shortcut lets nobody through while it is shut', past(1) && !past(5.6), [past(1), past(5.6)]);

  const shop = new Season(dice(4));
  shop.wrenches = COST + 1;
  check(
    'a part costs its wrenches',
    shop.buy('tires') && !shop.buy('engine') && shop.wrenches === 1 && shop.parts.tires === 1,
  );
}
console.log(bad ? `${bad} PROBLEMS` : 'all good');
process.exit(bad ? 1 : 0);
