// How the hands hold every kind of thing. The visitor's own view (carry.ts) and the body that mirrors and other visitors show (people.ts) both take it from here, so they cannot differ.
// A grip knows the thing it was made for (assets/people/arm/fit.py): along x for a stick, the right edge for something flat. A frame puts that into the axes of the real thing, whose front is +z and whose top is +y.
import * as THREE from 'three/webgpu';
import { USUAL } from './stature';
import type { Foot } from './landing';

/** hand: which grip. frame, left: where it is on the thing, for the right and the left hand. way: ahead of the body, hanging from a straight arm, or a long tool that stands on the floor. works: the left hand comes only for work. */
export interface Grasp {
  hand: string;
  frame: THREE.Matrix4;
  left?: THREE.Matrix4;
  way: 'ahead' | 'hang' | 'pole';
  works?: boolean;
  /** How much further the thing is turned in the hand of the body, whose front is the other way around. */
  turn?: number;
  foot: Foot;
}
/** Grips that can go around their bar to where the arm comes from. */
export const FREE = 'stick';
const spot = (x: number, y: number, z: number) => new THREE.Matrix4().makeTranslation(x, y, z);
/** A hand around a bar. thumb: the way the thumb points along it. */
export const barred = (at: THREE.Vector3, thumb: THREE.Vector3, left = false) => {
  const x = thumb
    .clone()
    .normalize()
    .multiplyScalar(left ? 1 : -1);
  const up = Math.abs(x.y) > 0.8 ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(0, 1, 0);
  const z = x.clone().cross(up).normalize();
  const y = z.clone().cross(x);
  return new THREE.Matrix4().makeBasis(x, y, z).setPosition(at);
};
const ASIDE = 1.2; // a fist is square to what it holds, so something long points ahead and to the left, away from the lower arm
const SMALLS = /^(thing|book|armful|soft|lying)$/;
const TALL = 0.05;
const THIN = 0.036; // from what height on something is carried from below, and how thin a picture is

/** Small things of the house that are held by a certain part: how high their handle is, as a share of their height. */
const HANDLES: [RegExp, number][] = [
  [/screwdriver/, 0.72],
  [/scissors/, 0.8],
  [/pliers/, 0.28],
];
export const POURS = /-watering-can$/;

/** item: its name, for the few whose shape does not say where their handle is. */
export function graspOf(kind: string, foot: Foot, grip: THREE.Vector3, item = ''): Grasp {
  const { x, z, wide, deep, high, low } = foot;
  const right = x + wide / 2;
  const left = x - wide / 2;
  const mid = low + high / 2;
  const g = (hand: string, frame: THREE.Matrix4, more: Partial<Grasp> = {}): Grasp => ({
    hand,
    frame,
    way: 'ahead',
    foot,
    ...more,
  });
  const tool = SMALLS.test(kind) && HANDLES.find(([r]) => r.test(item));
  if (tool) return g(FREE, barred(new THREE.Vector3(x, low + high * tool[1], z), new THREE.Vector3(0, 1, 0)));
  if (SMALLS.test(kind) && /ukulele/.test(item)) return g('drink', spot(x, low + high * 0.6 - 0.061, z));
  if (kind === 'armful' && POURS.test(item)) return g(FREE, barred(grip, new THREE.Vector3(1, 0, 0)), { way: 'hang' });
  const flat = (two = false) =>
    g(
      'edge',
      spot(right, Math.min(mid, low + 0.012), z),
      two ? { left: spot(left, Math.min(mid, low + 0.012), z) } : {},
    );
  const lift = (two = false) =>
    g(
      'lift',
      spot(right - (wide < 0.16 ? wide * 0.2 : 0.004), low + (wide < 0.16 ? 0.006 : 0), z - (wide < 0.16 ? 0.024 : 0)),
      two ? { left: spot(left + 0.004, low, z) } : {},
    );
  switch (kind) {
    case 'remote':
      return g('remote', spot(0, 0, 0));
    case 'drink':
    case 'glass':
    case 'tumbler':
    case 'mug':
    case 'bottle':
    case 'tin':
      return g('drink', spot(grip.x, Math.min(grip.y, mid - 0.061), grip.z));
    case 'oil':
      return g('drink', spot(grip.x, grip.y, grip.z));
    case 'ball':
    case 'bulb':
    case 'apple':
      return g('drink', spot(x, mid - 0.061, z));
    case 'burger':
    case 'patty':
      return g('burger', spot(grip.x, grip.y, grip.z));
    case 'banana':
    case 'popsicle':
      return g(FREE, barred(grip, new THREE.Vector3(0, 1, 0)));
    case 'smore':
      return g('snack', spot(right, mid, z));
    case 'toast':
      return g('card', spot(right, low + high * 0.32, z));
    case 'nozzle':
      return g('drink', spot(grip.x, grip.y, grip.z));
    case 'plate':
      return g('edge', spot(grip.x, low + 0.004, grip.z));
    case 'bowl':
      return lift();
    case 'pack':
      return g('edge', spot(grip.x, grip.y, grip.z));
    case 'ring':
    case 'mail':
    case 'pizza':
      return flat();
    case 'tray':
      return flat(true);
    case 'load':
    case 'linen':
    case 'crate':
    case 'cushions':
    case 'armful':
    case 'soft':
      return high < TALL ? flat(true) : lift(true);
    case 'nibbles':
      if (/^fries/.test(item)) return g('drink', spot(grip.x, -0.012, grip.z)); /* falls through */
    case 'box':
    case 'carton':
      return g('side', spot(right, low + high * 0.42, z));
    case 'can':
    case 'pail':
    case 'basket':
    case 'bucket':
      return g(FREE, barred(grip, new THREE.Vector3(-1, 0, 0)), { way: 'hang' });
    case 'broom':
      return g(FREE, barred(new THREE.Vector3(0, -0.28, 0), new THREE.Vector3(0, 1, 0)), {
        left: barred(new THREE.Vector3(0, 0.12, 0), new THREE.Vector3(0, 1, 0), true),
        way: 'pole',
        works: true,
      });
    case 'pan':
      return g(FREE, barred(grip, new THREE.Vector3(0, 0, -1)), { turn: ASIDE });
    case 'spoon':
      return g('dart', spot(grip.x, grip.y, grip.z - 0.0));
    case 'dart':
      return g('dart', new THREE.Matrix4().makeRotationY(Math.PI), { turn: Math.PI });
    case 'wrench':
    case 'brush':
    case 'scraper':
    case 'trowel':
    case 'tool':
    case 'skewer': {
      // the thumb points to the end that does the work, which is the one further away
      const long = Math.max(wide, high, deep);
      const way =
        long === high
          ? new THREE.Vector3(0, grip.y - low < low + high - grip.y + 0.02 ? 1 : -1, 0)
          : long === deep
            ? new THREE.Vector3(0, 0, grip.z < z - 0.02 ? 1 : -1)
            : new THREE.Vector3(grip.x < x ? 1 : -1, 0, 0);
      return g(FREE, barred(grip, way), long === high ? {} : { turn: ASIDE });
    }
  }
  // Small things of the house: held as their shape allows.
  if (high < TALL) return flat();
  if (deep < THIN) return g('card', spot(right, low + Math.min(0.06, high * 0.4), z));
  if (wide > 0.036 && wide < 0.076 && deep > 0.036 && deep < 0.076)
    return g('drink', spot(x, Math.max(low - 0.03, mid - 0.061), z));
  return lift();
}
/** Turns a hand around its bar, so that its arm comes from the right side. turn: of the frame. elbow: where the grip wants the lower arm, in that frame. to: where it should go, in the axes that turn is in. */
export function spun(turn: THREE.Quaternion, elbow: THREE.Vector3, to: THREE.Vector3) {
  const w = to.clone().applyQuaternion(turn.clone().invert());
  return turn.multiply(
    new THREE.Quaternion().setFromAxisAngle(
      new THREE.Vector3(1, 0, 0),
      Math.atan2(w.z, w.y) - Math.atan2(elbow.z, elbow.y),
    ),
  );
}

/** Where hands go on a pole while somebody works with it: smaller people hold it further down, with the hands closer together. eyes: how high theirs are. */
export function lower(g: Grasp, frame: THREE.Matrix4, eyes: number) {
  if (g.way !== 'pole' || eyes >= USUAL) return frame;
  const at = new THREE.Vector3().setFromMatrixPosition(frame);
  at.y += (eyes - USUAL) * (at.y < 0 ? 0.3 : 0.85);
  return frame.clone().setPosition(at);
}
