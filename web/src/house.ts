// What is special about this house, and which parts of the engine it uses. Everything else is read from the packed scene (rooms/house/scene.json, house/house.json).

export const TITLE = 'House Two';
/** Where a visit begins, if the scene does not say it. */
export const START = 'go-front';

/** What can be switched off. Whatever is off is never built: its things stand in the house as ordinary, still pieces, and no text mentions it. docs/code.md says what each one needs. */
type Feature =
  /** Dust, laundry, trash, plants to water, burnt bulbs, the lawn that grows, mail, and the list of all of it. */
  | 'chores'
  /** Hunger, thirst, and the other rings, and what low ones do to the visitor (woes). */
  | 'needs'
  | 'woes'
  /** Breakers that trip, and the main breaker that resets the house. */
  | 'breakers'
  /** Things a visitor can carry around, throw, eat, or cook. Remotes work without it. */
  | 'carry'
  | 'cooking'
  | 'closets'
  | 'boards'
  | 'mower'
  | 'ladder'
  | 'lock'
  /** Games: hide and seek, rock paper scissors, the board and card games, the lists of the best. */
  | 'games'
  | 'corn'
  | 'darts'
  | 'chess'
  | 'telescope'
  | 'headset'
  | 'pcs'
  | 'piano'
  | 'tvs'
  /** The small car that comes by. Its lane is still written into engine/car.ts for the street of the sister house. */
  | 'car'
  /** Other visitors, and talking to them. Without a service everybody is alone, whatever this says. */
  | 'together'
  | 'voices'
  /** F1 notes and moving the furniture, in development only. */
  | 'notes'
  | 'furniture';

export const on: Readonly<Record<Feature, boolean>> = {
  chores: false,
  needs: false,
  woes: false,
  breakers: false,
  carry: false,
  cooking: false,
  closets: false,
  boards: false,
  mower: false,
  ladder: false,
  lock: false,
  games: false,
  corn: false,
  darts: false,
  chess: false,
  telescope: false,
  headset: false,
  pcs: false,
  piano: false,
  tvs: true,
  car: false,
  together: true,
  voices: true,
  notes: true,
  furniture: true,
};

/** Rooms by what they are like. The names are those of the zones in rooms/house/scene.json, for lamps those of the rooms in house/house.json. */
export const ROOMS = {
  /** How a floor sounds where its material does not say it. All other rooms are wood, everything outdoors is grass. */
  tile: ['kitchen', 'pantry', 'entry', 'hall-bath', 'primary-bath', 'basement-bath'],
  concrete: ['garage', 'closet-utility'],
  /** Lamps in these are on for whoever comes in the dark. */
  welcome: ['foyer', 'stairs', 'hall', 'kitchen', 'great-room'],
  /** How much a room answers to a voice, from 0 to 1. Bare walls and high ceilings do most. */
  echo: {
    outside: 0.05,
    hall: 0.35,
    'great-room': 0.35,
    garage: 0.5,
    'basement-hall': 0.3,
    'rec-room': 0.25,
    'hall-bath': 0.42,
    'primary-bath': 0.42,
    'basement-bath': 0.42,
    entry: 0.3,
  } as Record<string, number>,
};

/** The pool, in house coordinates: the shallowest and the deepest place of its floor as x, y, and depth in meters, as in house/yard.json. The floor slopes evenly between them. */
export const POOL = { shallow: [4.4, 15.4, 1.05], deep: [-2.6, 17.6, 2.4] };

/** Doors that hit each other when both are open, so only one of the two opens at a time: what has to be closed first, by the id of the opening, and its name. */
export const CLASH: Record<string, [string, string]> = {};

/** The floors in the menu with the places, from top to bottom. */
export const FLOORS = ['Upstairs', 'Main floor', 'Basement', 'Outside'];
