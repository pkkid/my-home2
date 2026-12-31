// Checks the song of the ukulele, how the hand moves to it, and whether every string sounds at its own pitch.   node web/tools/ukulele.test.mjs
import { CHORDS, handAt, notesOf, pluck, SCORE, SONG, strummed } from '../src/engine/ukulele-song.ts';
let bad = 0;
const check = (n, ok, info = '') => {
  if (!ok) bad++;
  if (!ok) console.log('FAIL', n, info);
};
const near = (a, b, e) => Math.abs(a - b) <= e;
const names = { C: [0, 4, 7], Am: [9, 0, 4], F: [5, 9, 0], G7: [7, 11, 2, 5] };
for (const [n] of CHORDS)
  check(
    `${n} has only its own notes`,
    notesOf(n).every(m => names[n].includes(m % 12)) && new Set(notesOf(n).map(m => m % 12)).size === names[n].length,
    notesOf(n),
  );
check('a whole short song', SONG.length > 25 && SONG.length < 50, SONG.length);
check(
  'in order',
  SCORE.every((n, i) => !i || n.t >= SCORE[i - 1].t) && SCORE[0].t >= 0 && SCORE.at(-1).t < SONG.length,
);
check(
  'the melody starts C E F G',
  SONG.plucks
    .slice(0, 4)
    .map(p => p.midi)
    .join() === '60,64,65,67',
);
check(
  'every melody note can be played',
  SONG.plucks.every(p => p.midi >= 60 && p.midi <= 81),
);
check(
  'sixteen bars',
  near(SONG.plucks.at(-1).t - SONG.plucks[0].t, ((16 * 4 - 4 - 1) * 60) / 132, 0.01),
  SONG.plucks.at(-1).t - SONG.plucks[0].t,
);
let last = handAt(0);
let jump = 0;
for (let t = 0; t < SONG.length; t += 0.005) {
  const h = handAt(t);
  jump = Math.max(jump, Math.abs(h - last));
  last = h;
  if (!(Math.abs(h) <= 1.0001)) check('the hand stays at the strings', false, `${t} ${h}`);
}
check('the hand never jumps', jump < 0.12, jump);
check(
  'it is at the strings with every stroke',
  SONG.strokes.every(s => Math.abs(handAt(s.t)) < 0.01 && Math.sign(handAt(s.t + 0.04)) === (s.down ? 1 : -1)),
);
check(
  'one string after the other',
  strummed(SONG.strokes[0]).every((n, i, a) => !i || n.t > a[i - 1].t),
);
let seed = 1;
const chance = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
for (const rate of [44100, 48000])
  for (const midi of new Set(SCORE.map(n => n.midi))) {
    const a = pluck(midi, rate, chance);
    const hz = 440 * 2 ** ((midi - 69) / 12);
    const from = (rate * 0.15) | 0;
    const n = 4096;
    const at = lag => {
      let s = 0;
      for (let i = 0; i < n; i++) s += a[from + i] * a[from + i + lag];
      return s;
    };
    let best = 0;
    let most = -Infinity;
    for (let l = Math.floor((rate / hz) * 0.7); l < (rate / hz) * 1.4; l++) {
      const v = at(l);
      if (v > most) {
        most = v;
        best = l;
      }
    }
    const [p, q, r] = [at(best - 1), most, at(best + 1)];
    const cents = 1200 * Math.log2(rate / (best + (p - r) / (2 * (p - 2 * q + r))) / hz);
    const loud = (t, d = 0.05) => {
      let s = 0;
      const k = (rate * t) | 0;
      const m = (rate * d) | 0;
      for (let i = k; i < k + m; i++) s += a[i] ** 2;
      return Math.sqrt(s / m);
    };
    check(`${midi} in tune at ${rate}`, Math.abs(cents) < 7, `${cents.toFixed(1)} cents`);
    check(
      `${midi} fades`,
      loud(0.6) < loud(0.03) * 0.5 && loud(0.4) > loud(0.03) * 0.03,
      [0.03, 0.2, 0.4, 0.6, 1].map(t => loud(t).toFixed(3)).join(' '),
    );
    check(`${midi} starts and ends without a click`, Math.abs(a[0]) < 0.01 && Math.abs(a.at(-1)) < 0.01);
  }
if (bad) process.exit(1);
console.log('ok');
