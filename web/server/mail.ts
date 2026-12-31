// The mail: what can lie in the box at the street, which of it is junk, and where each piece has to go. All senders are made up, and nothing here names a person or a place.
// The deliveries have numbers, and everything else follows from it, so all pages see the same letters.
import type { Info } from './chores.ts';

/** How it looks: a long envelope, one for a card, a postcard, a leaflet, or a catalog. */
export type Shape = 'letter' | 'card' | 'postcard' | 'leaflet' | 'catalog';
/** Wide and high in millimeters, and how thick. */
export const SIZES: Record<Shape, [number, number, number]> = {
  letter: [241, 105, 1.2],
  card: [184, 133, 1.6],
  postcard: [152, 102, 0.4],
  leaflet: [216, 140, 0.4],
  catalog: [200, 262, 3],
};
/** say: how the house calls it. wrong: what it says when somebody puts it where it does not belong. */
export interface Piece {
  id: string;
  shape: Shape;
  junk: boolean;
  say: string;
  wrong: string;
}
const real = (id: string, shape: Shape, say: string, wrong: string): Piece => ({ id, shape, junk: false, say, wrong });
const junk = (id: string, shape: Shape, say: string, wrong: string): Piece => ({ id, shape, junk: true, say, wrong });
export const PIECES: Piece[] = [
  real('water', 'letter', 'water bill', 'That was the water bill. Nice try'),
  real('power', 'letter', 'electric bill', 'That was the electric bill. They do turn it off, you know'),
  real(
    'plumber',
    'letter',
    "plumber's invoice",
    "That was the plumber's invoice. The plumber knows where the pipes are",
  ),
  real('refund', 'letter', 'refund', 'That was a refund. Actual money. In the trash'),
  real('town', 'letter', 'letter from the town', 'That was from the town. They keep a list'),
  real('friend', 'card', 'letter from an old friend', 'Somebody wrote that by hand. Fish it out'),
  real('birthday', 'card', 'birthday card', 'That was a birthday card. There could be money in it'),
  real('wedding', 'card', 'wedding invitation', 'That was a wedding invitation. There will be cake'),
  real('lake', 'postcard', 'postcard', 'That was a postcard. A nice one, too'),
  real('library', 'postcard', 'note from the library', 'That was the library. They never forget'),
  real('dentist', 'postcard', 'note from the dentist', "That was the dentist. Hiding won't help"),
  real('neighbor', 'postcard', 'note from next door', 'That was from next door. They can see us, you know'),
  real('hardware', 'postcard', 'coupon from the hardware store', 'That was a good coupon. Those are rare'),
  real('seeds', 'catalog', 'seed catalog', 'That was the seed catalog. Have a heart'),
  real('phone', 'letter', 'phone bill', 'That was the phone bill. They will call about it'),
  real('oil', 'letter', 'heating bill', 'That was the heating bill. The boiler sends its regards'),
  real('bank', 'letter', 'bank statement', 'That was from the bank. We made eleven cents'),
  real('school', 'letter', 'report card', 'That was the report card. Hiding it never worked for me either'),
  real('mechanic', 'letter', "mechanic's letter", 'That was the mechanic. Good news, for once'),
  real('tickets', 'letter', 'theater tickets', 'Those were the theater tickets. Row Q, too'),
  real('photos', 'card', 'photo prints', 'Those were photo prints. Do not bend, do not bin'),
  real('thanks', 'card', 'thank-you card', 'That was a thank-you card. We hardly ever get those'),
  real(
    'knitter',
    'card',
    'letter about a sweater',
    "There is a sweater coming. You can't stop it by throwing out the letter",
  ),
  real('party', 'card', 'block party invitation', 'That was the block party. They would notice'),
  real('baby', 'card', 'baby news', 'That was baby news. Put it back, softly'),
  real('beach', 'postcard', 'postcard from the beach', 'That was a postcard. There is still sand on it'),
  real('mountain', 'postcard', 'postcard from the mountains', 'Somebody carried that down a mountain'),
  real('mixup', 'postcard', 'note about mixed-up mail', 'That was the neighbor with half our mail'),
  real('scoop', 'postcard', 'ice cream coupon', 'One free scoop, and you throw it out'),
  real('clamps', 'catalog', 'tool catalog', 'That was the clamp catalog. You can never have enough clamps'),
  junk('mattress', 'letter', 'mattress sale', "It's a mattress sale. It is always a mattress sale"),
  junk('card', 'letter', 'credit card offer', 'Nobody needs a tenth credit card'),
  junk('warranty', 'letter', 'mower warranty', 'The mower is fine. That one is junk'),
  junk('urgent', 'letter', '"important documents"', "They only look important. It's gutters again"),
  junk('check', 'letter', 'check that is no check', 'Read the small print. That is not a check'),
  junk('handmade', 'card', '"handwritten" letter', 'A machine wrote that. It wants to sell siding'),
  junk('rake', 'leaflet', 'rake lottery', 'We have a rake. That one is junk'),
  junk('pizza', 'leaflet', 'old pizza coupons', 'Those ran out in March. I checked'),
  junk('houses', 'postcard', 'offer for the house', 'The house is not for sale'),
  junk('driveway', 'leaflet', 'driveway ad', 'The driveway is doing fine by itself'),
  junk('cruise', 'postcard', 'free cruise', 'There is no cruise. There never was'),
  junk('carpet', 'leaflet', 'carpet cleaner ad', "We don't even have carpets"),
  junk('lawn', 'postcard', 'lawn care ad', 'We mow our own lawn here'),
  junk('knives', 'leaflet', 'free knives', 'Nothing with a little star is free'),
  junk('shower', 'leaflet', 'shower door ad', 'The shower has doors already'),
  junk('gutters', 'catalog', 'Gutters Weekly', 'Nobody ordered Gutters Weekly. Nobody'),
  junk('gnomes', 'catalog', 'gnome catalog', 'No gnomes. That was settled years ago'),
  junk('beige', 'catalog', 'Modern Beige', 'The house is beige enough'),
  junk('windows', 'letter', 'window ad', 'They noticed our windows. Good for them'),
  junk('insurance', 'letter', 'insurance offer', 'Insurance for the insurance. No'),
  junk('survey', 'letter', 'survey', 'Forty-eight pages about surveys. Not today'),
  junk('rate', 'letter', 'loan offer', 'That is the ninth second notice this month'),
  junk('million', 'letter', 'grand prize letter', 'We are always the millionth resident'),
  junk('renewal', 'letter', '"last chance" letter', 'It is never the last chance'),
  junk('roofer', 'card', '"personal" invitation', 'The seminar is about roofs. It is always about roofs'),
  junk('swamp', 'postcard', 'timeshare offer', 'One week a year in a swamp. No, thank you'),
  junk('psychic', 'postcard', "psychic's card", 'They should have seen that coming'),
  junk('moles', 'postcard', 'mole ad', 'We have no moles. We have a dog door'),
  junk('blinds', 'postcard', 'window blinds ad', 'The blinds are fine. You can hardly see them'),
  junk('chimney', 'postcard', 'chimney sweep ad', 'The chimney tells nobody anything'),
  junk('solar', 'leaflet', 'solar ad', "The sun is free. That leaflet isn't worth it"),
  junk('gym', 'leaflet', 'gym ad', 'We have stairs'),
  junk('sofas', 'leaflet', 'closing sale', 'They have been closing for 23 years'),
  junk('internet', 'leaflet', 'internet ad', 'Fast internet, by mail. Think about it'),
  junk('hottub', 'leaflet', 'hot tub ad', 'Nobody needs a hot tub that seats eleven'),
  junk('realtor', 'leaflet', '"just sold" ad', 'Those people were not even selling'),
  junk('dogs', 'catalog', 'catalog for dressed-up dogs', 'A dog does not need a vest'),
  junk('gadgets', 'catalog', 'gadget catalog', 'The title says it all'),
  junk('candles', 'catalog', 'candle catalog', 'One of them smells like Tuesday'),
];

/** How many come at once. */
export const MANY = 8;
/** Where a piece is. As long as it is below IN, it is in the stack that somebody carries. IN: in the wire basket by the garage door. OUT: in the waste basket. OOPS: there as well, but it should not be. The chore keeps an eighth for each step. */
export const NEW = 0,
  KEEP = 1,
  JUNK = 2,
  IN = 3,
  OUT = 4,
  OOPS = 5,
  PART = 0.125;
const SEEDS = 100_002;
const GOOD = [4, 3, 5, 4, 3, 5, 4];
const THICK = 3;
/** Mixes a list the same way for the same number. */
function mixed<T>(list: T[], seed: number) {
  let s = ((seed + 1) * 48271) % 2147483647;
  const next = () => (s = (s * 48271) % 2147483647) / 2147483647;
  const rest = [...list];
  for (let i = 0; i < 5; i++) next();
  return list.map(() => rest.splice(Math.floor(next() * rest.length), 1)[0]);
}
/** Eight different pieces, of which three to five are worth keeping, in no order. The numbers count on from one delivery to the next, and seven of them in a row are dealt from one deck, so that nothing comes twice in two weeks.
 *  A deck with more than three catalogs in one delivery is mixed again: they would not fit into the box. */
export function delivery(seed: number): Piece[] {
  const deck = Math.floor(seed / GOOD.length);
  const turn = seed % GOOD.length;
  for (let k = 0; ; k++) {
    const good = mixed(
      PIECES.filter(p => !p.junk),
      deck * 101 + k,
    );
    const bad = mixed(
      PIECES.filter(p => p.junk),
      deck * 103 + k + 7,
    );
    let g = 0;
    let b = 0;
    const all = GOOD.map(n => [...good.slice(g, (g += n)), ...bad.slice(b, (b += MANY - n))]);
    if (k > 60 || all.every(d => d.filter(p => p.shape === 'catalog').length <= THICK)) return mixed(all[turn], seed);
  }
}
/** Where all pieces are, from the state of the chore. */
export const places = (state: number[]) => state.slice(2, 2 + MANY).map(v => Math.round(v / PART));
export const seedOf = (state: number[]) => state[2 + MANY] ?? 0;
/** How much of the chore is done. */
export const share = (at: number[]) => at.filter(v => v === IN || v === OUT).length / MANY;

export const MAIL: Info = {
  id: 'mail',
  name: 'Get the mail',
  step: s => (s[1] === 1 || places(s).some(v => v !== NEW) ? ['Finish sorting the mail', 'Sort the mail'] : null),
  group: 'Yard',
  place: 'front',
  needs: { relaxed: 0.05 },
  keep: { days: 2, spare: MANY, tidy: true, picks: [SEEDS], turns: true },
};
