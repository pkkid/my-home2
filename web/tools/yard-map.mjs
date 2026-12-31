// Makes the yard of the game Mow My Lawn from the measured house: node tools/yard-map.mjs [--check]
// Run it again after moving anything outdoors in house/. --check only says whether the game still shows the real yard.
import { readFileSync, writeFileSync } from 'node:fs';
const read = n => JSON.parse(readFileSync(new URL(`../../house/${n}.json`, import.meta.url)));
const layout = n => read(`layout/${n}`);
const out = new URL('../src/pc/yard.json', import.meta.url);
const house = read('house');
const back = layout('backyard');
const front = layout('front');
const side = layout('side-yard');
const deck = layout('deck');
const shed = layout('shed');
const swing = layout('swing-set');
const box = (x0, y0, x1, y1) => [
  [x0, y0],
  [x1, y0],
  [x1, y1],
  [x0, y1],
];
const item = (l, id) => {
  const i = l.items.find(i => i.id === id);
  if (!i) throw new Error(`${id} is gone`);
  return i;
};
const stands = i => {
  const across = Math.abs(i.rotation % 180) === 90;
  const [w, d] = across ? [i.size[1], i.size[0]] : i.size;
  const [x, y] = i.position;
  return box(x - w / 2, y - d / 2, x + w / 2, y + d / 2);
};
const roof = id => house.roofs.find(r => r.id === id);
const main = roof('main-front');
const right = roof('main-rear-right');
const long = roof('main-rear-long');
const low = roof('rear-shed');
const garage = roof('garage');
const nook = roof('nook');
const porch = roof('porch');
const [mx0, mx1] = main.ridge.x;
const ry = main.ridge.y;
const cut = 0.25; // where the long roof of the living room ends
// Every slope of the roofs: which way it falls, and its corners
const slope = (falls, x0, y0, x1, y1) => ({ falls, outline: box(x0, y0, x1, y1) });
const roofs = [
  slope('back', cut, low.top.y, mx1, low.eave.y),
  slope('back', cut, ry, mx1, right.eave.y),
  slope('back', mx0, ry, cut, long.eave.y),
  slope('front', mx0, main.eave.y, mx1, ry),
  slope('front', garage.ridge.x[0], garage.eaves[0].y, garage.ridge.x[1], garage.ridge.y),
  slope('back', garage.ridge.x[0], garage.ridge.y, garage.ridge.x[1], garage.eaves[1].y),
  slope('front', nook.ridge.x[0], nook.eaves[0].y, nook.ridge.x[1], nook.ridge.y),
  slope('back', nook.ridge.x[0], nook.ridge.y, nook.ridge.x[1], nook.eaves[1].y),
  slope('left', porch.eaves[0].x, porch.ridge.y[1], porch.ridge.x, porch.ridge.y[0]),
  slope('right', porch.ridge.x, porch.ridge.y[1], porch.eaves[1].x, porch.ridge.y[0]),
];
const grown = [...back.plants, ...front.plants, ...side.plants, ...swing.plants];
const tree = p => ({
  at: p.position,
  trunk: p.trunk ?? 0,
  crown: p.crown ?? 1,
  dark: /spruce|hemlock|juniper|arborvitae|yew/i.test(p.likely),
});
const yard = {
  own: back.plan.own,
  start: back.plan.shed_front,
  woods: back.plan.woods_edge,
  paved: [
    { what: 'asphalt', outline: front.plan.driveway.outline },
    { what: 'brick', outline: front.plan.walkway.outline },
    { what: 'stone', outline: house.porch.slab.outline },
    { what: 'stone', outline: side.plan.left.pavers.outline },
    { what: 'gravel', outline: back.plan.beds.find(b => b.id === 'gravel-strip').outline },
  ],
  beds: [...back.plan.beds.filter(b => b.id !== 'gravel-strip'), ...front.plan.beds, side.plan.left.garage_bed].map(
    b => b.outline,
  ),
  step: back.plan.step_off.outline,
  play: swing.plan.border.outline,
  swing: {
    at: item(swing, 'swing-set').position.slice(0, 2),
    turn: item(swing, 'swing-set').rotation,
    wide: item(swing, 'swing-set').size[0],
    deep: item(swing, 'swing-set').size[1],
  },
  deck: [deck.plan.main.outline, deck.plan.side.outline],
  gazebo: deck.gazebo.roof.outline,
  umbrella: item(deck, 'umbrella').position.slice(0, 2),
  roofs,
  chimney: box(house.chimney.x[0], house.chimney.y[0], house.chimney.x[1], house.chimney.y[1]),
  skylight: box(nook.skylight.x[0], nook.skylight.y[0], nook.skylight.x[1], nook.skylight.y[1]),
  shed: shed.outline,
  ramp: shed.ramp.outline,
  raised: back.items.filter(i => /^raised-\d$/.test(i.id)).map(stands),
  post: item(front, 'mailbox-post').position.slice(0, 2),
  trees: grown.filter(p => p.trunk).map(tree),
  shrubs: grown.filter(p => !p.trunk && p.crown).map(tree),
};
const text =
  JSON.stringify(yard, (_, v) => (typeof v === 'number' ? Math.round(v * 100) / 100 : v))
    .replace(
      /"(own|start|woods|paved|beds|step|play|swing|deck|gazebo|umbrella|roofs|chimney|skylight|shed|ramp|raised|post|trees|shrubs)":/g,
      '\n"$1": ',
    )
    .replace(/\n"(at|falls)/g, '"$1') + '\n';
if (process.argv.includes('--check')) {
  const same = readFileSync(out, 'utf8') === text;
  console.log(
    same ? 'ok   the yard in the game is the real one' : 'FAIL the yard has changed: run node tools/yard-map.mjs',
  );
  process.exit(same ? 0 : 1);
}
writeFileSync(out, text);
console.log(`${yard.beds.length} beds, ${yard.trees.length} trees, ${yard.shrubs.length} shrubs, ${text.length} bytes`);
