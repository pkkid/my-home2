// What takes two hands: eating from a bowl or a plate, and playing the ukulele. Where the thing is before the body, and where both hands are on it. The visitor's own view (carry.ts) and the body that
// mirrors and other visitors show (people.ts) both take it from here. The bowl or plate lies on the left hand, close to the chest, and the right one brings spoon after spoon to the mouth: the handle
// between thumb and index finger, resting on the middle finger, as one holds a pencil. The ukulele leans high against the chest, under the right forearm, with its neck to the left and up. The thumb
// of the left hand is behind the neck, its fingertips press the strings, and the right index finger strums where the neck meets the body.
import * as THREE from 'three/webgpu';
import type { Touch } from './digits';
import type { Foot } from './landing';

/** One hand: which grip, and where on the thing. */
export interface Reach {
  hand: string;
  frame: THREE.Matrix4;
}
/** thing: where it is, in the axes of somebody who looks along -z, from between the eyes. spoon: where spoon or fork are on the thing: their handle along +z, their top +y, held at the origin. */
export interface Duet {
  thing: THREE.Matrix4;
  right: Reach;
  left: Reach;
  spoon?: THREE.Matrix4;
}

const ACROSS = new THREE.Vector3(1, 0, 0);
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const soft = (t: number, a: number, b: number) => {
  const k = THREE.MathUtils.clamp((t - a) / (b - a), 0, 1);
  return k * k * (3 - 2 * k);
};
const spot = (x: number, y: number, z: number) => new THREE.Matrix4().makeTranslation(x, y, z);

// ------------------------------------------------ the ukulele. Its own axes: +y to the head, +z out of its front, the middle of its back at the origin

const NUT = 0.16;
const SCALE = 0.343;
const STRINGS = 0.0757;
const BOARD = 0.0733; // where the strings begin, how long they are, and how high they are over the back
/** Between two frets, close to the higher one, where a finger presses. */
const fret = (n: number) => NUT - SCALE * (1 - 2 ** (-(n - 0.28) / 12));
/** The strings as one sees them from the front, from left to right: G, C, E, A. Under a playing hand the first one is on top. */
const string = (n: number, y = NUT) => (n - 1.5) * 0.009 * (1 + ((NUT - y) / SCALE) * 0.556);
/** Which finger presses which string at which fret. Fingers: 1 the index finger to 4 the little one. */
export const SHAPES: Record<string, Partial<Record<1 | 2 | 3 | 4, [string: number, fret: number]>>> = {
  C: { 3: [3, 3] },
  Am: { 2: [0, 2] },
  F: { 1: [2, 1], 2: [0, 2] },
  G7: { 1: [2, 1], 2: [1, 2], 3: [3, 2] },
  open: {},
};
/** Where fingers wait that press nothing: just over the strings. */
const WAITS: Record<number, [number, number]> = { 1: [2.3, 1], 2: [1.6, 2], 3: [2.6, 3], 4: [3.1, 3.7] };
/** Everything for a left hand is told for the mirrored ukulele, held by a right one. */
const chord = (name: string): Touch => ({
  like: 'drink',
  along: [0.72, 0.2, 0.66],
  back: [-0.66, 0, 0.72],
  at: [-0.034, 0.124, BOARD - 0.002],
  spot: [-0.012, 0.1055, -0.004],
  elbow: [0.05, -1, -0.12],
  pads: [
    [-0.009, 0.14, 0.0535],
    ...[1, 2, 3, 4].map(n => {
      const press = SHAPES[name][n as 1];
      const [s, f] = press ?? WAITS[n];
      return [-string(s, fret(f)), fret(f), press ? STRINGS - 0.0004 : STRINGS + 0.014];
    }),
  ],
});

export const GRIPS: Record<string, Touch> = {
  /** A bowl on the hand: the palm under its foot, the fingers up its side. The bowl's foot is at the origin. */
  cup: {
    like: 'burger',
    along: [-0.62, 0.1, -0.78],
    back: [0, -1, 0],
    at: [0.012, -0.002, 0.01],
    spot: [0, 0.088, -0.024],
    elbow: [0, -0.96, 0.28],
    pads: [
      [0.049, 0.014, -0.022],
      [0.003, 0.014, -0.05],
      [-0.019, 0.012, -0.047],
      [-0.035, 0.01, -0.031],
      [-0.038, 0.005, -0.003],
    ],
  },
  /** A plate on the open hand. */
  palm: {
    like: 'open',
    along: [-0.62, 0, -0.78],
    back: [0, -1, 0],
    at: [0.016, -0.002, 0.012],
    spot: [0, 0.088, -0.022],
    elbow: [0, -0.96, 0.28],
    pads: [
      [0.061, 0.003, -0.024],
      [0.006, 0.003, -0.057],
      [-0.018, 0.003, -0.053],
      [-0.033, 0.003, -0.032],
      [-0.032, 0.003, -0.003],
    ],
  },
  /** A spoon like a pencil: thumb and index finger on it, the middle finger under it. */
  pencil: {
    like: 'dart',
    along: [-0.42, 0.6, -0.68],
    back: [0.43, 0.79, 0.43],
    at: [0.016, 0.012, 0.03],
    spot: [-0.03, 0.085, 0.0],
    elbow: [0.1, -0.4, -0.92],
    pads: [[-0.005, 0.003, 0.006], [0.0005, 0.0058, -0.022], [0.005, -0.0045, -0.026], null, null],
  },
  strum: {
    like: 'drink',
    along: [0.52, 0.82, -0.24],
    back: [0.1, 0.22, 0.97],
    at: [0.004, -0.112, STRINGS + 0.04],
    spot: [-0.02, 0.105, 0],
    elbow: [0, -1, 0.1],
    pads: [
      [-0.018, -0.092, STRINGS + 0.024],
      [0.004, -0.078, STRINGS + 0.003],
      [0.016, -0.094, STRINGS + 0.006],
      [0.024, -0.112, STRINGS + 0.01],
      [0.028, -0.13, STRINGS + 0.014],
    ],
  },
  ...Object.fromEntries(Object.keys(SHAPES).map(n => [`chord-${n}`, chord(n)])),
};
/** The grip whose fingers move from chord to chord. */
export const FRET = 'fret';

/** size: of the person, compared with an adult. own: for the eyes that hold it, which see it a little higher and further away than others do. swing: how far across the strings the right hand is, from -1 to 1. tilt: how far the own eyes look up or down with it. */
export function playing(size: number, own: boolean, swing = 0, tilt = 0): Duet {
  const up = 0.5;
  const back = own ? 0.42 : 0.24;
  const y = V(-Math.cos(up), Math.sin(up), own ? -0.1 : -0.16).normalize();
  const z = V(0, Math.sin(back), -Math.cos(back));
  z.addScaledVector(y, -z.dot(y)).normalize();
  const turn = new THREE.Matrix4().makeBasis(y.clone().cross(z), y, z);
  const at = own ? V(0.035, -0.225, -0.4) : V(0.075, -0.4, -0.03);
  const s = Math.sin(0.16 * swing);
  const across = new THREE.Matrix4()
    .makeTranslation(0.024 * swing, 0, 0.004 * Math.abs(swing))
    .multiply(new THREE.Matrix4().makeRotationZ(s * 0.6));
  return {
    thing: turn.setPosition(at.multiplyScalar(size).applyAxisAngle(ACROSS, tilt)),
    right: { hand: 'strum', frame: across },
    left: { hand: FRET, frame: spot(0, 0, 0) },
  };
}

// ------------------------------------------------ eating

const LONG = { spoon: 0.128, fork: 0.112 }; // from where it is held to its tip
/** How the way of one spoonful is spread over it, from 0 to 1: how far the hand is on its way to the mouth. */
export const lifted = (k: number) => soft(k, 0.1, 0.4) * (1 - soft(k, 0.62, 0.92));
/** Whether there is something on the spoon. */
export const loaded = (k: number) => k > 0.1 && k < 0.5;
/** lips: where the mouth is. k: how far this spoonful is, from 0 to 1, or -1 between two. full: how much is left, from 0 to 1. */
export function meal(
  kind: 'bowl' | 'plate',
  foot: Foot,
  lips: THREE.Vector3,
  size: number,
  own: boolean,
  k: number,
  full: number,
  tilt = 0,
): Duet {
  const plate = kind === 'plate';
  const thing = spot(0, 0, 0).setPosition(
    (own ? V(plate ? -0.035 : -0.045, -0.235, plate ? -0.44 : -0.41) : V(-0.035, -0.375, -0.255))
      .multiplyScalar(size)
      .applyAxisAngle(ACROSS, tilt),
  );
  const low = foot.low;
  const base = V(foot.x, low, foot.z);
  const lift = k < 0 ? 0 : lifted(k);
  const dig = k < 0 ? 0 : soft(k, 0, 0.07) * (1 - soft(k, 0.07, 0.16));
  const long = LONG[plate ? 'fork' : 'spoon'];
  const origin = new THREE.Vector3().setFromMatrixPosition(thing);
  // In the bowl it leans on the rim. On the way up it is level, and at the lips it points to them from the right.
  const deep = plate ? 0.016 : 0.022 + 0.018 * full;
  const inside = V(plate ? 0.028 : 0.008, deep - 0.006 * dig, plate ? 0.014 : 0.004 - 0.016 * dig).add(base);
  const mouth = lips.clone().sub(origin);
  const tip = inside.clone().lerp(mouth, lift);
  tip.y += Math.sin(Math.PI * lift) * 0.045 * (1 - lift * 0.5);
  tip.z -= Math.sin(Math.PI * lift) * 0.05;
  const down = V(-0.7, plate ? -0.34 : -0.54, -0.4).normalize();
  const level = V(-0.8, -0.06, -0.1).normalize();
  const there = V(-0.92, 0.05, 0.38).normalize();
  const way = lift < 0.3 ? down.lerp(level, soft(lift, 0, 0.3)) : level.lerp(there, soft(lift, 0.3, 1));
  way.normalize();
  const z = way.clone().negate();
  const x = V(0, 1, 0).cross(z).normalize();
  const y = z.clone().cross(x);
  const spoon = new THREE.Matrix4().makeBasis(x, y, z).setPosition(tip.addScaledVector(way, -long));
  return {
    thing,
    spoon,
    right: { hand: 'pencil', frame: spoon },
    left: { hand: plate ? 'palm' : 'cup', frame: spot(base.x, base.y, base.z) },
  };
}
/** Spoon and fork as they lie in the bowl and on the plate, when nobody holds them: from their own axes to those of the thing. See assets/bowl-cereal-blue and assets/plate-dinner-white. */
export const LAID = {
  bowl: new THREE.Matrix4()
    .makeRotationY(THREE.MathUtils.degToRad(38))
    .multiply(spot(-0.026, 0.0115, 0))
    .multiply(new THREE.Matrix4().makeRotationZ(THREE.MathUtils.degToRad(29)))
    .multiply(held(LONG.spoon, 1)),
  plate: spot(-0.084, 0.0135, 0.068).multiply(held(LONG.fork, 0.86)),
};
/** Both were made with their tip at the origin and the handle along +x. This turns that into the axes of the hand. */
function held(long: number, scale: number) {
  return new THREE.Matrix4()
    .makeBasis(V(0, 0, -1), V(0, 1, 0), V(1, 0, 0))
    .setPosition(V(long, (scale === 1 ? 0.0095 : 0.007) * scale, 0));
}

// ------------------------------------------------ what both views share

/** What a thing needs two hands for right now, or nothing. Stands in the userData of its root as `duo`, and whoever copies the thing reads it from there. full: how much of the meal is left. */
export interface Task {
  kind: 'bowl' | 'plate' | 'ukulele';
  full: number;
}
export const UKULELE = /ukulele/;
/** Seconds from holding something with one hand to eating with both, and seconds for a spoonful. */
export const SETTLES = 0.65,
  SPOONFUL = 1.9;
/** How far each part is on its way: the thing itself, the left hand, the hand that let go, and the one that takes the spoon. */
export const stages = (k: number) => ({
  thing: soft(k, 0, 0.7),
  left: soft(k, 0, 0.5),
  off: soft(k, 0.35, 0.6),
  right: soft(k, 0.6, 1),
});

/** Spoon or fork of a dish, by its object: from the axes of the hand to those of its shape. */
export const utensils = new WeakMap<THREE.Object3D, THREE.Matrix4>();
/** What lies on a spoon, by its object: the part of the dish it is taken from. */
export const helpings = new WeakMap<THREE.Object3D, THREE.Object3D>();
const ROUND = 0.024;
const SMALLER = 0.52; // so much around the middle of the dish goes onto the spoon, and how much smaller it is there
/** Finds the spoon or fork among the parts of a dish, and puts a small helping of everything one can eat on it. root: the dish, which must not be turned or moved while this runs. */
export function lay(root: THREE.Object3D, kind: 'bowl' | 'plate', parts: { object: THREE.Object3D; name: string }[]) {
  const tool = parts.find(p => p.name === (kind === 'plate' ? 'fork' : 'spoon'))?.object;
  const made: THREE.Mesh[] = [];
  if (!tool) return made;
  root.updateWorldMatrix(true, true);
  const back = root.matrixWorld.clone().invert();
  const own = LAID[kind].clone().invert().multiply(back).multiply(tool.matrixWorld);
  const into = own.clone().invert();
  utensils.set(tool, own);
  for (const { object, name } of parts)
    if (/^(cereal|dinner|cheese)-/.test(name))
      object.traverse(o => {
        const m = o as THREE.Mesh;
        if (!m.isMesh || !m.geometry.index) return;
        const to = back.clone().multiply(m.matrixWorld);
        const g = m.geometry;
        const p = g.getAttribute('position');
        const ix = g.index!;
        const at: THREE.Vector3[] = [];
        for (let i = 0; i < p.count; i++)
          at.push(new THREE.Vector3().fromBufferAttribute(p as THREE.BufferAttribute, i).applyMatrix4(to));
        const box = new THREE.Box3().setFromPoints(at);
        const mid = box.getCenter(new THREE.Vector3());
        const keep: number[] = [];
        let low = Infinity;
        let high = -Infinity;
        for (let i = 0; i < ix.count; i += 3) {
          const t = [0, 1, 2].map(k => ix.getX(i + k));
          if (t.every(k => Math.hypot(at[k].x - mid.x, at[k].z - mid.z) < ROUND)) {
            keep.push(...t);
            for (const k of t) {
              low = Math.min(low, at[k].y);
              high = Math.max(high, at[k].y);
            }
          }
        }
        if (!keep.length) return;
        const one = new THREE.BufferGeometry();
        for (const [n, a] of Object.entries(g.attributes)) one.setAttribute(n, a);
        one.setIndex(keep);
        const w = SMALLER;
        const flat = Math.min(1, 0.014 / Math.max(1e-4, (high - low) * w));
        const on = new THREE.Mesh(one, m.material);
        on.name = `${name}/helping`;
        on.userData = { material: m.userData.material, lively: true };
        on.visible = false;
        into
          .clone()
          .multiply(spot(0, -0.001, -LONG[kind === 'plate' ? 'fork' : 'spoon'] + 0.016))
          .multiply(new THREE.Matrix4().makeScale(w, w * flat, w))
          .multiply(spot(-mid.x, -low, -mid.z))
          .multiply(to)
          .decompose(on.position, on.quaternion, on.scale);
        one.computeBoundingBox();
        one.computeBoundingSphere();
        tool.add(on);
        helpings.set(on, object);
        made.push(on);
      });
  return made;
}
/** Puts spoon or fork where the hand has it. k: how far it is from the dish into the hand. */
export function serve(
  tool: THREE.Object3D,
  own: THREE.Matrix4,
  kind: 'bowl' | 'plate',
  spoon: THREE.Matrix4,
  k: number,
) {
  blend(LAID[kind].clone(), spoon, k).multiply(own).decompose(tool.position, tool.quaternion, tool.scale);
}
/** From one place to another. Changes and returns the first. */
export function blend(a: THREE.Matrix4, b: THREE.Matrix4, k: number) {
  const p = V(0, 0, 0);
  const q = new THREE.Quaternion();
  const P = V(0, 0, 0);
  const Q = new THREE.Quaternion();
  const s = V(1, 1, 1);
  a.decompose(p, q, s);
  b.decompose(P, Q, s);
  return a.compose(p.lerp(P, k), q.slerp(Q, k), s.set(1, 1, 1));
}
