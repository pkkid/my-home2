// What can be thrown, how far, how it comes to rest, and what it sounds like. A tap on Q still puts a thing down, and holding it winds up for a throw.
import type { SoundName } from './sound';

/** How long the key is down before it means a throw, and how long it takes from there to the farthest one, in seconds. */
export const TAP = 0.25,
  FULL = 1.1;
/** Dishes, plants, pictures, sharp tools, food, paint, and what a chore could miss are only put down. Those are the names of the things, as in house/layout. */
const KEPT =
  /plant|succulent|flowers|vase|bottles|spices|photo|picture|pliers|scissors|screwdriver|knife|paint|eggs|peppers|cheese|ukulele|pencils|cup|tray|thermometer/;
const LOOSE = /^(thing|book|lying|soft|remote)$/;

/** Things of the house that lie down on their largest side after a throw. */
export const tumbles = (kind: string, item: string) => LOOSE.test(kind) && !KEPT.test(item);
/** sealed: a can that is still closed. empty: nothing is left in it. An open can that is not empty would spill. */
export const throwable = (kind: string, item: string, sealed = false, empty = false) =>
  /^(ball|ring)$/.test(kind) || (kind === 'drink' && (sealed || empty)) || tumbles(kind, item);

/** The slowest and the fastest throw in meters a second, and how much of it goes up. */
const PACE: Record<string, [number, number, number]> = {
  ball: [4, 16, 0.17],
  ring: [5, 13, 0.06],
  drink: [2.6, 10, 0.24],
  soft: [2.2, 7, 0.3],
  book: [2.4, 8.5, 0.22],
  thing: [2.4, 9.5, 0.24],
  lying: [2.4, 9, 0.24],
  remote: [2.4, 9, 0.24],
};
/** power: from 0 to 1. Returns the speed and how much of that is added upward. */
export function pace(kind: string, power: number) {
  const [low, high, up] = PACE[kind] ?? PACE.thing;
  const k = Math.min(1, Math.max(0, power));
  const v = low + (high - low) * k;
  return { v, up: v * up };
}
/** How far a throw is wound up after so many seconds of holding the key, or -1 while it is still a tap. */
export const wound = (held: number) => (held < TAP ? -1 : Math.min(1, (held - TAP) / FULL));

/** How a thing lies: 0 as it stands, 1 on its back, 2 on its side. Whatever is shortest points up. */
export const rests = (wide: number, high: number, deep: number) =>
  high <= Math.min(wide, deep) * 1.15 ? 0 : deep <= wide ? 1 : 2;

/** All ways in which it can lie. What is about as high as it is wide stays on whatever side it falls. */
export function lies(wide: number, high: number, deep: number) {
  const least = Math.min(wide, high, deep) * 1.15;
  const all = [high, deep, wide].flatMap((h, how) => (h <= least ? [how] : []));
  const usual = rests(wide, high, deep);
  return all.includes(usual) ? all : [usual];
}

/** What it sounds like when it hits something. main: the material that most of it is made of. */
export function voice(
  kind: string,
  say: string,
  main: string,
): { name: SoundName; rate: number; loud: number /** Cloth: it lands without a bounce. */; limp?: boolean } {
  if (kind === 'ball' || kind === 'ring') return { name: 'thud', rate: 0.95, loud: 1 };
  if (kind === 'soft' || /^(fabric|plush|cloth|fleece|knit|velvet|fur)/.test(main))
    return { name: 'thud', rate: 1.7, loud: 0.3, limp: true };
  if (/^brick /.test(say)) return { name: 'rattle', rate: 1.5, loud: 0.8 };
  if ((kind === 'book' && /book|fabric/.test(say)) || say === 'books') return { name: 'thud', rate: 1.2, loud: 0.9 };
  if (/^(metal|steel|enamel|chrome|iron|brass)/.test(main) || kind === 'drink')
    return { name: 'clatter', rate: 0.95, loud: 1 };
  if (/^(ceramic|porcelain|glaze|glass|stone)/.test(main)) return { name: 'clink', rate: 0.75, loud: 1.1 };
  if (/^(wood|bamboo|cork|plywood)/.test(main)) return { name: 'thud', rate: 1.65, loud: 0.8 };
  return { name: 'click', rate: 0.72, loud: 1.3 };
}
