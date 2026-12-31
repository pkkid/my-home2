// What `state` says about glasses, bowls, plates, and pans. The parts that belong to a state are listed in their asset.json.
/** As the house was built: dirty for the dishes of the chore, clean for everything in the cupboards. */
export const BUILT = 0,
  RINSED = 1,
  RACK = 2,
  CLEAN = 3,
  WASHED = 4; // RACK: dirty in the dishwasher, WASHED: clean, and still in there
/** Used by a visitor. A glass remembers what was in it. */
export const USED = 5,
  USED_MILK = 6,
  USED_WATER = 7;
/** What a glass can hold. */
export const WATER = 11,
  MILK = 12,
  JUICE = 13;
/** From here on there is something in a bowl: the cereal from 0 to 3 or none, and then milk and a spoon. */
const FULL = 20;
const NONE = 4;
const WITH_MILK = 5;
const WITH_SPOON = 10;
export const CEREALS = ['loops', 'flakes', 'clusters', 'moons'] as const;
export const SIPS = 5,
  SPOONFULS = 8,
  BITES = 6;
/** What cooks in a pan. On the stove and still empty, raw eggs, eggs with peppers, half set, ready, and half of it left. With cheese it is so many more. */
export const HOT = 30,
  EGGS = 31,
  RAW = 32,
  SETTING = 33,
  DONE = 34,
  HALF = 35,
  WITH_CHEESE = 10;
/** Dinner on a plate, and the same with cheese. */
export const DINNER = 50,
  DINNER_CHEESE = 51;
export const isDinner = (s: number) => s === DINNER || s === DINNER_CHEESE;
export const cooks = (s: number) => {
  const cheese = s >= HOT + WITH_CHEESE;
  return { stage: cheese ? s - WITH_CHEESE : s, cheese };
};

export interface Meal {
  cereal: number;
  milk: boolean;
  spoon: boolean;
}
export const isDirty = (s: number) => s >= USED && s <= USED_WATER,
  isDrink = (s: number) => s >= WATER && s <= JUICE,
  inBowl = (s: number) => s >= FULL;
export const meal = (s: number): Meal => {
  const q = s - FULL;
  return q < 0
    ? { cereal: -1, milk: false, spoon: false }
    : { cereal: q % 5 === NONE ? -1 : q % 5, milk: q % WITH_SPOON >= WITH_MILK, spoon: q >= WITH_SPOON };
};
export const served = ({ cereal, milk, spoon }: Meal) =>
  cereal < 0 && !milk && !spoon
    ? CLEAN
    : FULL + (cereal < 0 ? NONE : cereal) + (milk ? WITH_MILK : 0) + (spoon ? WITH_SPOON : 0);
/** Ready to eat or drink. */
export const ready = (s: number) => {
  if (isDrink(s) || isDinner(s)) return true;
  const m = meal(s);
  return m.cereal >= 0 && m.milk && m.spoon;
};
/** What is left of it once it is empty. */
export const after = (s: number) => (s === WATER ? USED_WATER : s === MILK ? USED_MILK : USED);
