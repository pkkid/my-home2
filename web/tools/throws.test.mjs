// Checks what can be thrown, and how far.   node web/tools/throws.test.mjs
import { FULL, pace, rests, TAP, throwable, tumbles, wound } from '../src/engine/throws.ts';
let bad = 0;
const check = (n, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', n, ok ? '' : JSON.stringify(info));
};
for (const [kind, item] of [
  ['soft', 'sofa-1-pillow-left'],
  ['thing', 'piano-frog-red'],
  ['book', 'coffee-book'],
  ['remote', 'tv-remote-living'],
  ['ball', 'toy-baseball'],
  ['ring', 'toy-flying-ring'],
  ['thing', 'office-mouse'],
  ['lying', 'garage-helmet'],
])
  check(`${item} can be thrown`, throwable(kind, item));
for (const [kind, item] of [
  ['tumbler', 'cupboard-glass-1'],
  ['glass', 'bar-glass-1'],
  ['plate', 'kitchen-plate-1'],
  ['bowl', 'cupboard-bowl-1'],
  ['mug', 'mug'],
  ['spoon', 'spoon-1'],
  ['pan', 'kitchen-pan'],
  ['wrench', 'garage-wrench'],
  ['tin', 'foyer-fish-food'],
  ['bulb', 'spare-bulb'],
  ['oil', 'oil-can'],
  ['pack', 'burger-buns'],
  ['carton', 'fridge-milk'],
  ['armful', 'garage-box'],
  ['thing', 'fridge-eggs'],
  ['thing', 'nook-plant-5'],
  ['lying', 'garage-scissors'],
  ['lying', 'bedroom-a-ukulele'],
  ['thing', 'kitchen-knife-block'],
  ['thing', 'garage-cup-1'],
  ['thing', 'basement-shelf-paint-item-1'],
  ['thing', 'family-shelf-a-photo'],
  ['book', 'primary-dresser-tray'],
])
  check(`${item} cannot`, !throwable(kind, item));
check(
  'a closed can and an empty one can be thrown, an open one would spill',
  throwable('drink', 'soda-1', true) &&
    throwable('drink', 'soda-1', false, true) &&
    !throwable('drink', 'soda-1') &&
    !tumbles('drink', 'soda-1'),
);
check('a tap is no throw', wound(0) < 0 && wound(TAP - 0.01) < 0);
check('and holding it winds up', wound(TAP) === 0 && wound(TAP + FULL / 2) > 0.45 && wound(9) === 1);
for (const kind of ['ball', 'ring', 'drink', 'soft', 'book', 'thing', 'lying', 'remote']) {
  const v = [0, 0.25, 0.5, 0.75, 1].map(p => pace(kind, p).v);
  check(`${kind}: longer means faster`, v.every((x, i) => !i || x > v[i - 1]) && pace(kind, 5).v === v[4], v);
}
check(
  'a book on end falls on its back, a thin box on its side, and flat things stay as they are',
  rests(0.15, 0.2, 0.03) === 1 &&
    rests(0.03, 0.2, 0.15) === 2 &&
    rests(0.15, 0.03, 0.2) === 0 &&
    rests(0.1, 0.1, 0.1) === 0,
);
if (bad) process.exit(1);
