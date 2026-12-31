// Checks the rules and the songs of Block Party, without a browser: node tools/party-rules.test.mjs
import { readFileSync } from 'node:fs';
import { EARLY, hand, LATE, points, Round } from '../src/vr/party-rules.ts';
let bad = 0;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
const song = ways => ({
  title: '',
  bpm: 120,
  lead: 0,
  bars: 1,
  seconds: 60,
  parts: [],
  charts: { easy: ways, normal: ways, hard: ways },
});
const row = n => song(Array.from({ length: n }, (_, i) => [1 + i, 'WASD'[i % 4]]));
check(
  'the exact moment is worth 100, and less on both sides',
  points(0) === 100 &&
    points(0.05) < 95 &&
    points(-0.05) === points(0.05) &&
    points(0.1) < points(0.06) &&
    points(LATE) === 30,
);
{
  const r = new Round(row(40), 'hard');
  for (const b of r.blocks) r.swing(b.way, b.at);
  check(
    'a perfect round',
    r.accuracy === 100 && r.score === r.most && r.times === 8 && r.longest === 40 && r.done && r.energy === 1,
  );
}
{
  const r = new Round(row(40), 'hard');
  for (const b of r.blocks) r.swing(b.way, b.at + 0.08);
  check(
    'all cut, but late: fewer points',
    r.count.missed === 0 && r.accuracy < 80 && r.score < r.most * 0.8 && Math.abs(r.lean - 0.08) < 1e-9,
    r.accuracy.toFixed(1),
  );
}
{
  const r = new Round(row(40), 'normal');
  for (const b of r.blocks.slice(0, 14)) r.swing(b.way, b.at);
  const was = r.times;
  r.tick(r.blocks[14].at + LATE + 0.01);
  check(
    'a miss ends the row and halves the multiplier',
    was === 8 && r.times === 4 && r.combo === 0 && r.longest === 14,
  );
}
{
  const r = new Round(row(40), 'hard');
  let n = 0;
  for (let t = 0; t < 60 && !r.failed; t += 0.05) n += r.tick(t).length;
  check('five misses at the start end the round', r.failed && n === 5 && !r.swing('W', 9), n);
}
{
  const r = new Round(row(4), 'easy');
  check(
    'the wrong key and the wrong time cut nothing',
    !r.swing('A', 1) && !r.swing('W', 1 - EARLY - 0.01) && r.score === 0 && !!r.swing('W', 1 - EARLY + 0.01),
  );
}
for (const name of ['block-party', 'sprinkler-season', 'cioreh']) {
  const s = JSON.parse(readFileSync(new URL(`../src/vr/songs/${name}.json`, import.meta.url), 'utf8'));
  const step = 15 / s.bpm;
  for (const [level, c] of Object.entries(s.charts)) {
    const near = (a, b, gap) =>
      c.some(([t, w], i) =>
        c.slice(i + 1, i + 8).some(([u, v]) => ((w === a && v === b) || (w === b && v === a)) && u - t < gap),
      );
    const off = c.filter(([t]) => Math.abs((t - s.lead) / step - Math.round((t - s.lead) / step)) > 0.01).length;
    check(
      `${name}, ${level}: on the beat, in order, inside the song`,
      !off && c.every(([t], i) => !i || t >= c[i - 1][0]) && c[0][0] > 1 && c.at(-1)[0] < s.seconds - 1,
      `${c.length} blocks`,
    );
    check(
      `${name}, ${level}: one finger can play it`,
      !near('W', 'S', 0.3) &&
        !c.some(([t, w], i) => c[i + 1]?.[0] === t && hand(w) === hand(c[i + 1][1])) &&
        'WASD'.split('').every(w => c.filter(x => x[1] === w).length >= c.length * 0.08),
    );
  }
}
process.exit(bad ? 1 : 0);
