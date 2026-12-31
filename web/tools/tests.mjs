// The tests. A new one must be listed here, find real bugs, overlap with nothing, and take under a minute. Read "Testing" in AGENTS.md before adding any.
// off: why a test of the sister house does not run here. test.mjs refuses it, and it is not in the whole set. Take the word away once the reason is gone. What each part needs is in docs/code.md.
// seconds: measured with one browser, the longest start first. full: false means that only a change to that part needs it, never the whole set. pages: browsers open at the same time, 5 GB each.
const page = (file, about, seconds, ...args) => ({ file: `tools/${file}-test.mjs`, about, seconds, args });
const rare = (...a) => ({ ...page(...a), full: false });
const off = (why, test) => ({ ...test, off: why, full: false });
const FEATURE = 'its feature is off in web/src/house.ts';
const ROOMS = 'it names rooms and things of the sister house. Rewrite it for this one when its rooms are packed';
export const TESTS = {
  rules: {
    file: 'tools/rules.mjs',
    about: 'all rules without a browser: visitors, lawn, games, signs, channels, cards',
    seconds: 4,
    node: true,
  },
  walk: {
    file: 'tools/blockout-walk.mjs',
    about:
      'the plain house: every room, door, and seat can be reached, and nobody gets out. After any change in house/',
    seconds: 35,
  },
  house: off(
    ROOMS,
    page('house', 'doors and seats below, in one go', 72, '--only', 'doors,garage,shades,seats,switches,lamps,bed'),
  ),
  doors: off(ROOMS, rare('house', 'one door of each kind, a garage door, shades', 30, '--only', 'doors,garage,shades')),
  seats: off(
    ROOMS,
    rare(
      'house',
      'one seat of each kind, every switch and lamp, the adjustable bed',
      42,
      '--only',
      'seats,switches,lamps,bed',
    ),
  ),
  things: off(
    FEATURE,
    page(
      'house',
      'water, carrying and putting down, showers, basement, bar, fires, cooking',
      68,
      '--only',
      'water,carry,putdown,shower,basement,bar,fire,cooking',
    ),
  ),
  breakfast: off(FEATURE, rare('house', 'glasses, cereal, and the dishwasher', 30, '--only', 'breakfast')),
  ladder: off(FEATURE, rare('house', 'the ladder and the roofs', 26, '--only', 'ladder')),
  sight: off(
    ROOMS,
    page('sight', 'nothing a visitor could see is skipped. After changing openings, doors, or sight.ts', 85),
  ),
  fade: off(ROOMS, rare('fade', 'no flash and no black picture while the time of day changes', 25)),
  menu: page('menu', 'the first screen in all its states', 32),
  mouse: page('mouse', 'the game takes the mouse and gives it back, and no door is missing', 12),
  phone: off(ROOMS, page('phone', 'walking, doors, and buttons with fingers only', 53, '--upright')),
  mower: off(FEATURE, page('mower', 'riding, mowing, bumping into things, pulling it free', 22)),
  yard: off(FEATURE, rare('yard', 'umbrella, fans, percent mown', 17)),
  life: off(ROOMS, rare('life', 'soft seats, curtains, clouds, bird, car, doorbell, waving', 60)),
  upkeep: off(
    FEATURE,
    rare('upkeep', 'the small chores, coffee, brushing teeth, the elliptical, and the 3D printer', 60),
  ),
  woes: off(
    FEATURE,
    rare('woes', 'what low needs do: dirt, footprints, dozing, jumps, slamming doors, the toilet', 50),
  ),
  poses: off(ROOMS, rare('poses', 'ducking, lying down, crawling under beds, and the other poses', 60)),
  sound: off(ROOMS, rare('sound', 'steps, doors, muffling through walls, mute', 60)),
  tv: off(ROOMS, page('tv', 'channels and videos of the TVs', 28)),
  piano: off(FEATURE, rare('piano', 'the first song: keys, fingers, pages', 34)),
  telescope: off(FEATURE, rare('telescope', 'stars and yard through the telescope', 32)),
  headset: off(FEATURE, rare('headset', 'the VR headset: putting it on, a song, and back', 45)),
  pc: off(FEATURE, page('pc', 'every game on the PCs', 27)),
  darts: off(FEATURE, rare('darts-match', 'a dart game alone', 40, '--only=alone')),
  together: off(ROOMS, page('together', 'two visitors see each other, doors, seats, the mower, the piano', 50)),
  hide: off(FEATURE, rare('hide', 'two rounds of hide and seek', 60)),
  voice: rare('voice', 'two visitors talk: microphone, connection, distance, the choices in the menu', 60),
  remember: off(FEATURE, rare('remember', 'the lawn is remembered between visits', 60)),
  // Only after a change to that part
  scores: off(FEATURE, rare('scores', 'the lists of the best on the PCs: names, places, the owner', 45)),
  chess: off(FEATURE, { ...rare('chess', 'two visitors play chess', 60), pages: 2 }),
  steeple: off(
    FEATURE,
    rare('tables', 'the tile game at the dining table, from setting it up to the last count', 45, '--only=steeple'),
  ),
  letters: off(
    FEATURE,
    rare('tables', 'the card game there, from emptying the pouch to the last cube', 45, '--only=letters'),
  ),
  rails: off(FEATURE, rare('tables', 'the train game there, from setting it up to the last count', 40, '--only=rails')),
  'tables-phone': off(
    FEATURE,
    rare('tables', 'all three games at the dining table with fingers on a phone', 75, '--phone'),
  ),
  signs: off(FEATURE, { ...rare('signs', 'two visitors play rock, paper, scissors', 60), pages: 2 }),
  cornhole: off(FEATURE, { ...rare('cornhole', 'two visitors play cornhole', 60), pages: 2 }),
  'darts-two': off(FEATURE, { ...rare('darts-match', 'two visitors play darts', 60, '--only=together'), pages: 2 }),
  shaders: off(
    ROOMS,
    rare(
      'shaders',
      'things that share a shader look the same as with their own. After changing materials.ts or lend.ts',
      41,
    ),
  ),
  still: off(ROOMS, rare('still', 'things that stand still show every change of light. After changing still.ts', 60)),
  furniture: off(ROOMS, rare('furniture', 'moving furniture in the dev server', 60)),
  sweep: off(
    FEATURE,
    rare(
      'mower',
      'the mower against everything in the yard. After changing how it moves or where it may go',
      60,
      '--sweep',
    ),
  ),
  'sight-yard': off(
    ROOMS,
    rare('sight', 'every spot in the yard and on the roofs. After changing a roof', 120, '--yard'),
  ),
  'phone-wide': off(ROOMS, rare('phone', 'the phone held sideways', 60)),
};
