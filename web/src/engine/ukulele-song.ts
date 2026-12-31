// What the ukulele plays: its strings, four chords, one whole short song, and the sound of a plucked string. Nothing here needs a browser, so all of it can be tested (tools/ukulele.test.mjs).
// "When the Saints Go Marching In" is a traditional song in the public domain, and this arrangement of it is our own.

/** The open strings as MIDI notes, from the one on top: G, C, E, A. The first is higher than the second, as usual for a ukulele. */
export const OPEN = [67, 60, 64, 69];
/** At which fret each string is pressed. The keys 1 to 4 play them in this order. Fingers in duet.ts. */
export const CHORDS = [
  ['C', [0, 0, 0, 3]],
  ['Am', [2, 0, 0, 0]],
  ['F', [2, 0, 1, 0]],
  ['G7', [0, 2, 1, 2]],
] as const;
export type ChordName = (typeof CHORDS)[number][0];
export const notesOf = (chord: string) => {
  const at = CHORDS.find(([n]) => n === chord)?.[1] ?? [0, 0, 0, 0];
  return OPEN.map((n, i) => n + at[i]);
};

/** t: seconds from the start. down: across the strings toward the floor. */
export interface Stroke {
  t: number;
  chord: ChordName;
  down: boolean;
  loud: number;
}
export interface Pluck {
  t: number;
  midi: number;
  loud: number;
}

const BEAT = 60 / 132;
const SWING = 0.62; // the off-beat comes a little late
/** The melody in quarter notes, one bar after the other. A dash rests. */
const TUNE =
  '-1 C1 E1 F1|G4|-1 C1 E1 F1|G4|-1 C1 E1 F1|G2 E2|C2 E2|D4|-1 E1 E1 D1|C3 C1|E2 G1 G1|F4|-2 E1 F1|G2 E2|C2 D2|C4'
    .split('|')
    .map(b =>
      b.split(' ').map(n => ({
        midi: ({ C: 60, D: 62, E: 64, F: 65, G: 67 } as Record<string, number>)[n[0]] ?? 0,
        beats: +n[1],
      })),
    );
const HARMONY: ChordName[] = ['C', 'C', 'C', 'C', 'C', 'C', 'C', 'G7', 'G7', 'C', 'C', 'F', 'F', 'C', 'G7', 'C'];

function arrange() {
  const strokes: Stroke[] = [];
  const plucks: Pluck[] = [];
  const at = (bar: number, beat: number) => 0.35 + (bar * 4 + Math.floor(beat) + (beat % 1 ? SWING : 0)) * BEAT;
  const strum = (bar: number, chord: ChordName, soft = 1) => {
    for (const [beat, down, loud] of [
      [0, 1, 0.8],
      [1, 1, 0.55],
      [1.5, 0, 0.4],
      [2, 1, 0.7],
      [3, 1, 0.55],
      [3.5, 0, 0.4],
    ])
      strokes.push({ t: at(bar, beat), chord, down: !!down, loud: loud * soft });
  };
  strum(0, 'C');
  strum(1, 'G7');
  TUNE.forEach((notes, i) => {
    let beat = 0;
    strum(i + 2, HARMONY[i], 0.62);
    for (const { midi, beats } of notes) {
      if (midi) plucks.push({ t: at(i + 2, beat), midi, loud: beat ? 0.9 : 1 });
      beat += beats;
    }
  });
  const end = TUNE.length + 2;
  for (const [beat, chord, loud] of [
    [0, 'F', 0.75],
    [1, 'G7', 0.8],
    [2, 'C', 1],
  ] as const)
    strokes.push({ t: at(end, beat), chord, down: true, loud });
  return { strokes, plucks, length: at(end, 2) + 2.6 };
}
export const SONG = { title: 'When the Saints Go Marching In', ...arrange() };

const REACHES = 0.075; // seconds from the middle of the strings to where the hand turns around
const eased = (x: number) => {
  const k = Math.min(1, Math.max(0, x));
  return k * k * (3 - 2 * k);
};
/** Where the hand is across the strings at a moment of the song, from -1 to 1. It is at 0 with every stroke. */
export function handAt(time: number, all: readonly Stroke[] = SONG.strokes) {
  let i = all.findIndex(s => s.t > time);
  if (i < 0) i = all.length;
  const before = all[i - 1];
  const next = all[i];
  const side = (s: Stroke) => (s.down ? 1 : -1);
  const start = next ? -side(next) : -0.6;
  if (next && next.t - time < REACHES) return (start * (next.t - time)) / REACHES;
  if (!before) return start;
  const since = time - before.t;
  const from = side(before);
  if (since < REACHES) return from * (since / REACHES);
  const free = next ? next.t - before.t - 2 * REACHES : 0.5;
  return from + (start - from) * (free > 0 ? eased((since - REACHES) / free) : 1);
}

/** The notes of one stroke, one string after the other. */
export const strummed = (s: Stroke): Pluck[] => {
  const all = notesOf(s.chord);
  const order = s.down ? [0, 1, 2, 3] : [3, 2, 1, 0];
  return order.map((n, i) => ({
    t: s.t + (i - 1.5) * 0.013,
    midi: all[n],
    loud: s.loud * (s.down ? 1 : 0.85) * (1 - 0.06 * i),
  }));
};
/** All notes of the song in their order. */
export const SCORE: Pluck[] = [
  ...SONG.plucks,
  ...SONG.strokes.flatMap(s => strummed(s).map(p => ({ ...p, loud: p.loud * 0.52 }))),
].sort((a, b) => a.t - b.t);

/** One nylon string, plucked with the flesh of a finger: a short soft noise that runs around a loop, where every round takes some of its brightness. After Karplus and Strong. */
export function pluck(midi: number, rate: number, chance: () => number = Math.random) {
  const hz = 440 * 2 ** ((midi - 69) / 12);
  const size = rate / hz;
  const fades = 0.95 - (midi - 60) * 0.022;
  const n = Math.floor(rate * 1.7);
  const out = new Float32Array(n);
  const whole = Math.floor(size - 0.5 - 0.1);
  const part = size - 0.5 - whole;
  const turn = (1 - part) / (1 + part);
  const line = new Float32Array(whole);
  // The finger is soft, so the string starts without its highest tones, and where it is plucked some are missing.
  let low = 0;
  let sum = 0;
  for (let i = 0; i < whole; i++) {
    low += (chance() * 2 - 1 - low) * 0.42;
    line[i] = low;
    sum += low;
  }
  const raw = line.map(v => v - sum / whole);
  const from = Math.max(1, Math.round(whole * 0.24));
  for (let i = 0; i < whole; i++) line[i] = raw[i] - 0.85 * raw[(i + whole - from) % whole];
  const keep = 10 ** (-3 / (hz * fades * 1.6));
  let last = 0;
  let x1 = 0;
  let y1 = 0;
  let most = 0;
  for (let i = 0, k = 0; i < n; i++) {
    const v = line[k];
    const mean = (v + last) * 0.5 * keep;
    last = v;
    const y = turn * mean + x1 - turn * y1;
    x1 = mean;
    y1 = y;
    line[k] = y;
    out[i] = v;
    if (++k >= whole) k = 0;
    most = Math.max(most, Math.abs(v));
  }
  for (let i = 0; i < n; i++)
    out[i] *= (0.9 / most) * Math.min(1, i / (rate * 0.0015)) * Math.min(1, (n - i) / (rate * 0.08));
  return out;
}
