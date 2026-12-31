// The hand signs of rock, paper, scissors: how far each finger is bent, and how the arm goes up and down while both count. Used for the characters (people.ts) and for the visitor's
// own hand (sign-hand.ts). Nothing here knows how a character looks, only that it has the bones of the shared skeleton.
import { COUNT, type Duel } from '../../server/signs';

/** shape: 0 rock, 1 paper, 2 scissors. open: how far the fist has turned into it. up: how far the arm is raised. beat: how high the fist is right now, from 0 to 1. */
export interface Sign {
  shape: number;
  open: number;
  up: number;
  beat: number;
}
/** Of the thumb and the four fingers, in degrees: for the thumb how far it is out, and its three joints. For the fingers how far they are apart, and their three joints. */
type Bent = [number, number, number, number][];
const FIST: Bent = [
  [14, 30, 44, 46],
  [0, 74, 96, 58],
  [0, 78, 98, 60],
  [0, 80, 98, 60],
  [0, 82, 94, 58],
];
export const FINGERS: readonly Bent[] = [
  FIST,
  [
    [34, 0, 4, 4],
    [-5, 3, 5, 3],
    [-1, 2, 5, 3],
    [3, 3, 6, 4],
    [8, 5, 7, 4],
  ],
  [[14, 38, 40, 40], [-9, 4, 5, 3], [8, 2, 5, 3], FIST[3], FIST[4]],
];
export const NAMES = ['rock', 'paper', 'scissors'] as const,
  BEATS = 4,
  BEAT = COUNT / BEATS;
const soft = (x: number, a: number, b: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** The fingers on their way from the fist to the sign. */
export const fingers = ({ shape, open }: Sign): Bent =>
  FIST.map((f, i) => f.map((a, k) => a + (FINGERS[shape][i][k] - a) * open)) as Bent;
/** What the hand of one of the two does. t: milliseconds since this phase of the game began. */
export function signOf(d: Duel, who: number, t: number): Sign | null {
  const i = d.two.indexOf(who);
  if (i < 0) return null;
  if (d.phase === 'choose') return d.ready[i] ? { shape: 0, open: 0, up: soft(t, 0, 1), beat: 0 } : null;
  if (d.phase === 'show' && d.picks)
    return {
      shape: d.picks[i],
      open: soft(t, COUNT - 110, COUNT + 40),
      up: 1,
      beat: t < COUNT ? Math.sin((Math.PI * (t % BEAT)) / BEAT) ** 1.4 : 0,
    };
  if (d.phase === 'over' && d.how === 'won' && d.picks && t < 500)
    return { shape: d.picks[i], open: 1, up: 1, beat: 0 };
  return null;
}
