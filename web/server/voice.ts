// Voices between visitors. The service only introduces two browsers to each other and says who may use the relay. It never hears anything, and nothing said comes near it.
// Nothing here knows about connections or Cloudflare. visitors.ts passes on who asks for what, and relay.ts talks to the relay.

/** What a visitor takes part in, added up: speaks, and hears the others. */
export const SPEAKS = 1,
  HEARS = 2;
/** Everybody who takes part: character, SPEAKS and HEARS added up, a word that is new with every page, and a number that stays the same for the whole visit, also as another character. */
export type Voiced = [who: number, does: number, page: string, visit: number];
export interface Voice {
  does: number;
  page: string;
  visit: number;
}

export const LONGEST = 12_000; // characters in one message that introduces two browsers to each other. All other messages are shorter
const AGAIN = 4000;
const MOST = 40; // milliseconds between two requests for the relay by one visitor, and how many in one visit

/** What a visitor says about their voice, or null if it makes no sense. */
export function voice(m: unknown[], was: Voice | undefined, chance: () => number): Voice | null {
  const [does, page] = m;
  if ((does !== 0 && does !== 1 && does !== 2 && does !== 3) || typeof page !== 'string' || !/^\w{6,24}$/.test(page))
    return null;
  return { does, page, visit: was?.visit ?? 1 + Math.floor(chance() * 2 ** 31) };
}
/** Whether two of them have anything to say to each other. */
export const talks = (a: number, b: number) => !!((a & SPEAKS && b & HEARS) || (b & SPEAKS && a & HEARS));

/** How often one visitor asked for the relay. */
export interface Asked {
  last: number;
  times: number;
}
export function may(asked: Asked | undefined, t: number): Asked | null {
  if (asked && (t - asked.last < AGAIN || asked.times >= MOST)) return null;
  return { last: t, times: (asked?.times ?? 0) + 1 };
}
