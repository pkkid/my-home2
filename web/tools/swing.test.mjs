// The swings: in time it goes higher, out of time it gets lower, and alone it calms down.
import { DRAG, GENTLE, HIGH, rack, reach, swing } from '../src/engine/pendulum.ts';
let bad = 0;
const RAD = Math.PI / 180;
const L = 1.6;
const check = (name, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, info);
};
const run = (s, seconds, push, most = HIGH * RAD, drag = DRAG) => {
  const all = [];
  for (let t = 0; t < seconds; t += 1 / 60) {
    swing(s, 1 / 60, L, push(s), drag, most);
    all.push(s.angle / RAD);
  }
  return all;
};
const high = s => reach(s, L) / RAD;
const top = a => Math.max(...a.map(Math.abs));
const s = { angle: 0, speed: 0.15 };
const first = run(s, 10, s => Math.sign(s.speed));
const ten = high(s);
const more = run(s, 30, s => Math.sign(s.speed));
const forty = high(s);
check(
  'in time it goes higher and higher',
  ten > 14 && ten < 35 && forty > 42,
  `${ten.toFixed(0)} degrees after 10 s, ${forty.toFixed(0)} after 40 s`,
);
check('but never too high', top([...first, ...more]) < HIGH + 1, top(more).toFixed(1));
{
  const q = { ...s };
  run(q, 8, s => -Math.sign(s.speed));
  check('out of time it gets lower', high(q) < forty - 20, high(q).toFixed(0));
}
{
  const q = { ...s };
  run(q, 15, () => 0);
  const a = high(q);
  run(q, 75, () => 0);
  check(
    'without a push it calms down slowly',
    a > 15 && a < 35 && high(q) < 3,
    `${a.toFixed(0)} after 15 s, ${high(q).toFixed(1)} after 90 s`,
  );
}
{
  const q = { angle: 0, speed: 0 };
  run(q, 30, () => 1);
  check('holding one key alone gets nowhere', high(q) < 6, high(q).toFixed(1));
}
{
  const q = { angle: 0, speed: 0.1 };
  run(q, 40, s => Math.sign(s.speed), GENTLE * RAD);
  check('gentle with reduced motion', high(q) > 8 && high(q) < GENTLE + 0.5, high(q).toFixed(1));
}
{
  const r = rack({ up: 0.262, low: 0.43, deep: 1.399 }, 0);
  check('a glider at rest', Math.abs(r.tilt) + Math.abs(r.side) + Math.abs(r.high) < 1e-6);
  const a = rack({ up: 0.262, low: 0.43, deep: 1.399 }, 24 * RAD);
  const b = rack({ up: 0.262, low: 0.43, deep: 1.399 }, -24 * RAD);
  check(
    'and to both sides alike',
    a.side > 0.4 && Math.abs(a.side + b.side) < 1e-5 && Math.abs(a.high - b.high) < 1e-5 && a.high > 0,
    `${a.side.toFixed(2)} along, ${a.high.toFixed(2)} up, tilted by ${(a.tilt / RAD).toFixed(0)}`,
  );
}
process.exit(bad ? 1 : 0);
