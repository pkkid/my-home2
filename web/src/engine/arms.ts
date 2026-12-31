// The visitor's own arms. The hands are finished models with a straight piece of sleeve on them (assets/hand-open), which looked like a pipe whenever a hand was far from the eyes. Here that
// piece makes way for an arm with a cuff, an elbow, and an upper arm that ends at a shoulder beside and below the eyes, in the clothes the character wears. Whoever makes a new hand calls watch().
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import { reshape } from './flat';
import { FREE, spun } from './grasp';
import type { Materials, Room } from './materials';
import type { Crowd, Outfit } from './people';
import { eyesOf, USUAL } from './stature';
import { tsl } from './tsl';
const { abs, attribute, fract, mix, normalView, own, smoothstep, step, vec3 } = tsl;

/** The sleeve of an outfit. bare: a short one, with skin below it. grain: how much of the knit shows. bars: rings around the arm, in meters. */
export interface SleeveLook {
  color: string;
  cuff?: string;
  bare?: boolean;
  grain?: number;
  bars?: { color: string; every: number; wide: number };
  checks?: { color: string; line: string; every: number; wide: number };
}
const PLAIN: SleeveLook = { color: '#8d9096', grain: 1 };
const FORE = 0.262;
const UPPER = 0.29;
const BEND = 0.6;
const EASY = 0.1; // from the wrist to the elbow and on to the shoulder, how far the forearm may turn away from the hand in radians, and how far a shoulder reaches ahead before the whole body has to
const SIDES = 28;
const ROWS = 84;
const EDGE = 0.026;
const SEAM = 0.091;
const LEAST = 0.05; // EDGE: where a long sleeve begins, from the wrist. SEAM: where the skin of the hand models ends
const BULK = 0.009; // the muscle of a bare forearm, which is thickest below the elbow
const WEAVE = 0.08;
const BARE = 48; // BARE: rows of a bare arm

/** What a hand tells about its forearm, in the axes of its sleeve: the wrist, the way to the elbow, the thumb's side, and up. */
interface Fit {
  wrist: THREE.Vector3;
  way: THREE.Vector3;
  side: THREE.Vector3;
  up: THREE.Vector3;
  /** The middle of the arm beside that line, and half of its width and height where the sleeve begins. */
  mid: THREE.Vector2;
  half: THREE.Vector2;
}
const fits = new WeakMap<THREE.BufferGeometry, Fit>();

/** Marks the sleeve of a hand, which is not drawn itself. left: for a hand that was made in a mirror. */
export function tag(m: THREE.Mesh, left = false, grip = '') {
  m.geometry.userData = { ...m.geometry.userData, sleeve: true, left, grip };
  m.layers.disableAll();
  m.castShadow = false;
}
/** Turns the shape of a right hand into one of a left hand. */
export function leftward(g: THREE.BufferGeometry) {
  if (g.userData.sleeve) g.userData = { ...g.userData, left: true };
  return g;
}

/** Finds the axis of a sleeve, which is by far its longest side. */
function fit(sleeve: THREE.Mesh, hand: THREE.Mesh): Fit {
  const g = sleeve.geometry;
  const had = fits.get(g);
  if (had) return had;
  hand.geometry.computeBoundingSphere();
  const back = sleeve.matrixWorld.clone().invert().multiply(hand.matrixWorld);
  const skin = hand.geometry.boundingSphere!.center.clone().applyMatrix4(back);
  const a = g.getAttribute('position');
  const c = new THREE.Vector3();
  const v = new THREE.Vector3();
  const n = a.count;
  for (let i = 0; i < n; i++) c.add(v.fromBufferAttribute(a, i));
  c.divideScalar(n);
  const way = c.clone().sub(skin).normalize();
  const sum = new THREE.Vector3();
  for (let turn = 0; turn < 12; turn++) {
    sum.set(0, 0, 0);
    for (let i = 0; i < n; i++) {
      v.fromBufferAttribute(a, i).sub(c);
      sum.addScaledVector(v, v.dot(way));
    }
    way.copy(sum).normalize();
  }
  // The rows of the sleeve are not evenly spread, and its folds are, so the middle of each end counts.
  let lo = Infinity;
  let hi = -Infinity;
  for (let i = 0; i < n; i++) {
    const t = v.fromBufferAttribute(a, i).sub(c).dot(way);
    lo = Math.min(lo, t);
    hi = Math.max(hi, t);
  }
  const box = (from: number, to: number) => {
    const p = new THREE.Vector3();
    let k = 0;
    for (let i = 0; i < n; i++) {
      v.fromBufferAttribute(a, i);
      const t = v.clone().sub(c).dot(way);
      if (t >= from && t <= to) {
        p.add(v);
        k++;
      }
    }
    return p.divideScalar(Math.max(1, k));
  };
  const near = box(lo, lo + 0.04);
  const far = box(hi - 0.03, hi + 1);
  way.copy(far).sub(near).normalize();
  const wrist = near.addScaledVector(way, lo - near.clone().sub(c).dot(way) - 0.0625);
  const side = new THREE.Vector3(1, 0, 0);
  if (Math.abs(side.dot(way)) > 0.9) side.set(0, 1, 0);
  side.addScaledVector(way, -side.dot(way)).normalize();
  // An arm is wider than it is high just above the wrist, and its sleeve has to be so as well.
  const up = new THREE.Vector3().crossVectors(way, side);
  const p = hand.geometry.getAttribute('position');
  const flat: number[][] = [];
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(back).sub(wrist);
    const s = v.dot(way);
    const x = v.dot(side);
    const y = v.dot(up);
    if (s > 0.045 && s < 0.095 && Math.hypot(x, y) < 0.07) flat.push([x, y]);
  }
  let xx = 0;
  let xy = 0;
  let yy = 0;
  const mx = flat.reduce((n, q) => n + q[0], 0) / Math.max(1, flat.length);
  const my = flat.reduce((n, q) => n + q[1], 0) / Math.max(1, flat.length);
  for (const [x, y] of flat) {
    xx += (x - mx) ** 2;
    xy += (x - mx) * (y - my);
    yy += (y - my) ** 2;
  }
  const turn = Math.atan2(2 * xy, xx - yy) / 2;
  side.multiplyScalar(Math.cos(turn)).addScaledVector(up, Math.sin(turn)).normalize();
  up.crossVectors(way, side);
  const lo2 = [1, 1];
  const hi2 = [-1, -1];
  for (const [x, y] of flat)
    [x * Math.cos(turn) + y * Math.sin(turn), y * Math.cos(turn) - x * Math.sin(turn)].forEach((c, k) => {
      lo2[k] = Math.min(lo2[k], c);
      hi2[k] = Math.max(hi2[k], c);
    });
  const it = {
    wrist,
    way,
    side,
    up,
    mid: flat.length ? new THREE.Vector2((lo2[0] + hi2[0]) / 2, (lo2[1] + hi2[1]) / 2) : new THREE.Vector2(),
    half: flat.length
      ? new THREE.Vector2((hi2[0] - lo2[0]) / 2, (hi2[1] - lo2[1]) / 2)
      : new THREE.Vector2(0.03, 0.025),
  };
  fits.set(g, it);
  return it;
}

/** What a bare arm takes from the skin of its hand: how far that is from its middle all around where it ends, and a small patch of its picture without a seam, which the arm repeats turned around. */
interface Strip {
  far: Float32Array;
  at: [number, number];
  along: [number, number];
  round: [number, number];
}
const TURN = 0.75;
const SPAN = 0.036;
const START = SEAM - 0.007; // half the width of that patch in radians, its length, and where the arm begins, inside the hand's own skin
function strip(skin: THREE.Mesh, sleeve: THREE.Mesh, f: Fit): Strip {
  const g = skin.geometry;
  const p = g.getAttribute('position');
  const t = g.getAttribute('uv');
  const back = sleeve.matrixWorld.clone().invert().multiply(skin.matrixWorld);
  const v = new THREE.Vector3();
  const all: number[][] = [];
  for (let k = 0; k < p.count; k++) {
    v.fromBufferAttribute(p, k).applyMatrix4(back).sub(f.wrist);
    const s = v.dot(f.way);
    const x = v.dot(f.side) - f.mid.x;
    const y = v.dot(f.up) - f.mid.y;
    const r = Math.hypot(x, y);
    if (s > SEAM - SPAN - 0.012 && s < SEAM + 0.01 && r < 0.05)
      all.push([s - SEAM, Math.atan2(y, x), r, t.getX(k), t.getY(k)]);
  }
  const apart = (a: number, b: number) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
  const far = new Float32Array(SIDES + 1);
  for (let k = 0; k <= SIDES; k++) {
    let sum = 0;
    let w = 0;
    for (const [s, a, r] of all) {
      const q =
        Math.exp(-((apart(a, (k / SIDES) * Math.PI * 2) / 0.2) ** 2) - (Math.min(0, s + 0.004) / 0.01) ** 2) + 1e-9;
      sum += r * q;
      w += q;
    }
    far[k] = w ? sum / w : 0.027;
  }
  // The picture lies almost flat there, so a plane says where on it a point of the arm is. Where the skin has a seam, no plane fits.
  let best = Infinity;
  let out: number[][] = [
    [0.5, 0, 0],
    [0.5, 0, 0],
  ];
  for (let c = 0; c < 16; c++) {
    const near = all
      .map(q => [q[0], apart(q[1], (c / 16) * Math.PI * 2), q[3], q[4]])
      .filter(q => Math.abs(q[1]) < TURN + 0.12);
    if (near.length < 12) continue;
    const m = new THREE.Matrix3();
    const n = [0, 0, 0, 0, 0, 0, 0, 0, 0];
    const b = [
      [0, 0, 0],
      [0, 0, 0],
    ];
    for (const [x, a, u, w] of near) {
      const row = [1, x, a];
      for (let i = 0; i < 3; i++) {
        for (let j = 0; j < 3; j++) n[i * 3 + j] += row[i] * row[j];
        b[0][i] += row[i] * u;
        b[1][i] += row[i] * w;
      }
    }
    m.fromArray(n).invert();
    const fits = b.map(q => new THREE.Vector3(...(q as [number, number, number])).applyMatrix3(m).toArray());
    const off = near.reduce(
      (e, [x, a, u, w]) =>
        Math.max(
          e,
          Math.hypot(
            fits[0][0] + fits[0][1] * x + fits[0][2] * a - u,
            fits[1][0] + fits[1][1] * x + fits[1][2] * a - w,
          ),
        ),
      0,
    );
    if (off < best) {
      best = off;
      out = fits;
    }
  }
  return { far, at: [out[0][0], out[1][0]], along: [out[0][1], out[1][1]], round: [out[0][2], out[1][2]] };
}
/** To and fro between 0 and 1. */
const fold = (x: number) => 1 - Math.abs((((x % 2) + 2) % 2) - 1);

const smooth = (x: number, a: number, b: number) => {
  const t = THREE.MathUtils.clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
const dynamic = (n: number, k: number) =>
  new THREE.BufferAttribute(new Float32Array(n * k), k).setUsage(THREE.DynamicDrawUsage) as THREE.BufferAttribute;
const v0 = new THREE.Vector3();
const v1 = new THREE.Vector3();
const v2 = new THREE.Vector3();
const v3 = new THREE.Vector3();

/** The line in the middle of an arm, in even steps, with a frame at each that does not twist. */
class Line {
  static readonly N = 64;
  at = Array.from({ length: Line.N }, () => new THREE.Vector3());
  way = Array.from({ length: Line.N }, () => new THREE.Vector3());
  side = Array.from({ length: Line.N }, () => new THREE.Vector3());
  up = Array.from({ length: Line.N }, () => new THREE.Vector3());
  /** From the wrist to the shoulder. */
  long = 1;
  /** Where the elbow is on the way. */
  elbow = 0.3;
  /** a: the way the hand itself points. It turns into the forearm over the first half of that. straight: how far it goes on before. */
  draw(
    wrist: THREE.Vector3,
    a: THREE.Vector3,
    side: THREE.Vector3,
    elbow: THREE.Vector3,
    shoulder: THREE.Vector3,
    straight = 0,
  ) {
    const start = wrist;
    wrist = wrist.clone().addScaledVector(a, straight);
    const fore = wrist.distanceTo(elbow);
    const up = elbow.distanceTo(shoulder);
    const one = v0.copy(shoulder).sub(elbow).divideScalar(up);
    const knots: THREE.Vector3[] = [];
    const round = Math.min(0.055, up * 0.4);
    const b0 = wrist.clone().addScaledVector(a, fore * 0.45);
    const b1 = elbow.clone().addScaledVector(elbow.clone().sub(b0).normalize(), -round);
    const out = elbow.clone().addScaledVector(one, round);
    const bow = (p: THREE.Vector3, q: THREE.Vector3, r: THREE.Vector3, n: number) => {
      for (let i = 0; i < n; i++) {
        const t = i / n;
        knots.push(
          new THREE.Vector3()
            .addScaledVector(p, (1 - t) * (1 - t))
            .addScaledVector(q, 2 * t * (1 - t))
            .addScaledVector(r, t * t),
        );
      }
    };
    if (straight) knots.push(start);
    bow(wrist, b0, b1, 24);
    const bends = knots.length;
    bow(b1, elbow, out, 14);
    for (let i = 0; i <= 10; i++) knots.push(out.clone().lerp(shoulder, i / 10));
    const far = [0];
    for (let i = 1; i < knots.length; i++) far.push(far[i - 1] + knots[i].distanceTo(knots[i - 1]));
    this.long = far.at(-1)!;
    this.elbow = (far[bends] + far[bends + 14]) / 2;
    let j = 0;
    for (let i = 0; i < Line.N; i++) {
      const s = (i / (Line.N - 1)) * this.long;
      while (j < knots.length - 2 && far[j + 1] < s) j++;
      this.at[i].copy(knots[j]).lerp(knots[j + 1], (s - far[j]) / Math.max(1e-6, far[j + 1] - far[j]));
    }
    for (let i = 0; i < Line.N; i++)
      this.way[i]
        .copy(this.at[Math.min(Line.N - 1, i + 1)])
        .sub(this.at[Math.max(0, i - 1)])
        .normalize();
    this.side[0].copy(side);
    for (let i = 0; i < Line.N; i++) {
      if (i) this.side[i].copy(this.side[i - 1]);
      this.side[i].addScaledVector(this.way[i], -this.side[i].dot(this.way[i])).normalize();
      this.up[i].crossVectors(this.way[i], this.side[i]);
    }
  }
  /** A point beside the line: s along it, and x and y away from it. Past the ends it goes straight on. */
  point(s: number, x: number, y: number, to: THREE.Vector3) {
    const t = THREE.MathUtils.clamp(s / this.long, 0, 1) * (Line.N - 1);
    const i = Math.min(Line.N - 2, Math.floor(t));
    const f = t - i;
    const over = s < 0 ? s : Math.max(0, s - this.long);
    return to
      .copy(this.at[i])
      .multiplyScalar(1 - f)
      .addScaledVector(this.at[i + 1], f)
      .addScaledVector(this.side[i], x * (1 - f))
      .addScaledVector(this.side[i + 1], x * f)
      .addScaledVector(this.up[i], y * (1 - f))
      .addScaledVector(this.up[i + 1], y * f)
      .addScaledVector(this.way[i], over);
  }
}

/** How thick an arm is with its clothes, from the wrist to the elbow and on to the shoulder, as measured on the character (wrists.ts). */
let girth: Float32Array = new Float32Array([0.036, 0.05, 0.055]);
const thick = (s: number, elbow: number, long: number) => {
  const t =
    (THREE.MathUtils.clamp(s < elbow ? s / elbow : 1 + (s - elbow) / Math.max(1e-3, long - elbow), 0, 2) / 2) *
    (girth.length - 1);
  const i = Math.min(girth.length - 2, Math.floor(t));
  return girth[i] + (girth[i + 1] - girth[i]) * (t - i);
};

class Arm {
  readonly line = new Line();
  readonly cloth: THREE.Mesh;
  readonly skin: THREE.Mesh;
  private rim = new Float32Array(ROWS);
  private off = new Float32Array(ROWS);
  constructor(cloth: THREE.Material, skin: THREE.Material, name: string) {
    const g = new THREE.BufferGeometry();
    const n = ROWS * (SIDES + 1);
    const index: number[] = [];
    const uv = dynamic(n, 2);
    const on = dynamic(n, 2);
    g.setAttribute('position', dynamic(n, 3));
    g.setAttribute('normal', dynamic(n, 3));
    g.setAttribute('uv', uv);
    g.setAttribute('_arm', on);
    for (let r = 0; r < ROWS - 1; r++)
      for (let k = 0; k < SIDES; k++) {
        const a = r * (SIDES + 1) + k;
        const b = a + SIDES + 1;
        index.push(a, a + 1, b, a + 1, b + 1, b);
      }
    g.setIndex(index);
    this.cloth = this.mesh(g, cloth, `${name}-sleeve`);
    const own = new THREE.BufferGeometry();
    const m = BARE * (SIDES + 1);
    own.setAttribute('position', dynamic(m, 3));
    own.setAttribute('normal', dynamic(m, 3));
    own.setAttribute('uv', dynamic(m, 2));
    own.setIndex(index.slice(0, (BARE - 1) * SIDES * 6));
    this.skin = this.mesh(own, skin, `${name}-skin`);
  }
  private mesh(g: THREE.BufferGeometry, m: THREE.Material, name: string) {
    const o = new THREE.Mesh(g, m);
    o.name = name;
    o.frustumCulled = false;
    o.visible = false;
    o.castShadow = o.receiveShadow = false;
    o.layers.set(NEAR_LAYER);
    o.userData.lively = true;
    return o;
  }
  hide() {
    this.cloth.visible = this.skin.visible = false;
  }

  /** big: how large the hand is drawn. */
  sleeve(big: number, bare: boolean, soft: number, f: Fit) {
    const { line, rim, off } = this;
    const L = line.long / big;
    const elbow = line.elbow / big;
    const from = bare ? elbow + (L - elbow) * 0.42 : EDGE;
    const hem = [
      [0.012, -0.0022],
      [0.004, -0.0012],
      [0.0008, 0.0004],
      [0, 0.0016],
      [0.0008, 0.0028],
      [0.003, 0.0034],
      [0.012, 0.0036],
      [0.028, 0.0037],
      [0.038, 0.004],
      [0.042, 0.0047],
      [0.0455, 0.006],
    ];
    const loose = bare ? 0.011 : 0.0065 + 0.003 * soft;
    // The edge is rolled in, the cuff hugs the arm, the rest hangs loose, and the last rows close it around the shoulder.
    const cap = 8;
    const body = ROWS - hem.length - cap;
    hem.forEach(([s, o], i) => {
      rim[i] = from + s;
      off[i] = o + (bare ? 0.007 : 0.0045);
    });
    for (let i = 0; i < body; i++) {
      rim[hem.length + i] = from + 0.0455 + ((L - from - 0.0455) * (i + 1)) / body;
      off[hem.length + i] = loose;
    }
    const p = this.cloth.geometry.getAttribute('position') as THREE.BufferAttribute;
    const uv = this.cloth.geometry.getAttribute('uv') as THREE.BufferAttribute;
    const on = this.cloth.geometry.getAttribute('_arm') as THREE.BufferAttribute;
    const end = thick(L, elbow, L);
    for (let r = 0; r < ROWS; r++) {
      const last = r - (ROWS - cap) + 1;
      const a = last > 0 ? ((last / cap) * Math.PI) / 2 : 0;
      const s = last > 0 ? L + Math.sin(a) * end : rim[r];
      const base = last > 0 ? Math.cos(a) * end : thick(s, elbow, L) + off[r] - loose;
      const d = s - from;
      const deep = last > 0 ? 0 : smooth(d, bare ? 0.01 : 0.042, 0.075);
      const bent = 1 + 1.5 * Math.exp(-(((s - elbow) / 0.05) ** 2));
      for (let k = 0; k <= SIDES; k++) {
        const t = (k / SIDES) * Math.PI * 2;
        const mm = d * 1000;
        const phase = mm + 5 * Math.sin(t + 0.8) + 3.2 * Math.sin(2 * t + mm * 0.05);
        const fold =
          1.5 *
            Math.sin((phase * Math.PI * 2) / 37 + 0.9 * Math.sin(mm * 0.045)) *
            (0.45 + 0.55 * Math.sin(t * 2 + 1.7 + mm * 0.045)) +
          1.4 * Math.sin((phase * Math.PI * 2) / 83 + 2 * t) +
          0.5 * Math.sin(3 * t + mm * 0.11);
        const wide =
          (base +
            deep * fold * bent * 0.001 * (bare ? 0.7 : 1) +
            (1 - deep) * (last > 0 ? 0 : 0.0003 * Math.sin(2 * t + 1))) *
          big;
        const i = r * (SIDES + 1) + k;
        const near = bare || last > 0 ? 0 : 1 - smooth(s, 0.05, 0.13);
        const more = off[r] * big;
        const x =
          Math.cos(t) * (wide * (1 - near) + ((f.half.x + deep * fold * 0.001) * big + more) * near) +
          f.mid.x * near * big;
        const y =
          Math.sin(t) * (wide * (1 - near) + ((f.half.y + deep * fold * 0.001) * big + more) * near) +
          f.mid.y * near * big;
        line.point(s * big, x, y, v1);
        p.setXYZ(i, v1.x, v1.y, v1.z);
        uv.setXY(i, (k / SIDES) * 3, s / WEAVE);
        on.setXY(i, d, k / SIDES);
      }
    }
    this.normals(this.cloth.geometry, ROWS);
    p.needsUpdate = uv.needsUpdate = on.needsUpdate = true;
    this.cloth.visible = true;
  }
  private normals(g: THREE.BufferGeometry, rows: number) {
    const p = g.getAttribute('position');
    const n = g.getAttribute('normal');
    const row = SIDES + 1;
    for (let r = 0; r < rows; r++)
      for (let k = 0; k <= SIDES; k++) {
        const i = r * row + k;
        const l = r * row + ((k + SIDES - 1) % SIDES);
        const q = r * row + ((k + 1) % SIDES);
        const a = Math.max(0, r - 1) * row + k;
        const b = Math.min(rows - 1, r + 1) * row + k;
        v1.fromBufferAttribute(p, q).sub(v2.fromBufferAttribute(p, l));
        v2.fromBufferAttribute(p, b).sub(v3.fromBufferAttribute(p, a));
        v1.cross(v2);
        if (v1.lengthSq() < 1e-18) {
          const e = Line.N - 1;
          v1.copy(this.line.way[e]);
        }
        v1.normalize();
        n.setXYZ(i, v1.x, v1.y, v1.z);
      }
    n.needsUpdate = true;
  }

  /** The bare part, from the end of the hand's own skin until well into a short sleeve. */
  bare(big: number, from: Strip, mid: THREE.Vector2) {
    const { line } = this;
    const L = line.long / big;
    const elbow = line.elbow / big;
    const until = elbow + (L - elbow) * 0.55;
    const g = this.skin.geometry;
    const p = g.getAttribute('position') as THREE.BufferAttribute;
    const uv = g.getAttribute('uv') as THREE.BufferAttribute;
    const first = thick(SEAM, elbow, L);
    for (let r = 0; r < BARE; r++) {
      const s = START + ((until - START) * r) / (BARE - 1);
      const own = 1 - smooth(s, SEAM, SEAM + 0.09);
      const more =
        Math.max(0, thick(s, elbow, L) - first) * smooth(s, SEAM, SEAM + 0.05) +
        BULK * Math.sin(Math.PI * smooth(s, SEAM - 0.01, elbow * 1.25)) -
        0.004 * smooth(s, elbow, until);
      const tuck = 0.0012 * (1 - smooth(s, START, SEAM + 0.001));
      const a = -SPAN * fold((SEAM - s) / SPAN);
      for (let k = 0; k <= SIDES; k++) {
        const t = (k / SIDES) * Math.PI * 2;
        const i = r * (SIDES + 1) + k;
        const wide = from.far[k] * own + first * (1 - own) + more - tuck;
        const b = (fold((t * 2) / Math.PI) * 2 - 1) * TURN;
        line.point(s * big, (Math.cos(t) * wide + mid.x * own) * big, (Math.sin(t) * wide + mid.y * own) * big, v1);
        p.setXYZ(i, v1.x, v1.y, v1.z);
        uv.setXY(
          i,
          from.at[0] + from.along[0] * a + from.round[0] * b,
          from.at[1] + from.along[1] * a + from.round[1] * b,
        );
      }
    }
    this.normals(g, BARE);
    p.needsUpdate = uv.needsUpdate = g.getAttribute('normal').needsUpdate = true;
    this.skin.visible = true;
  }
}

interface House {
  readonly scene: THREE.Object3D;
  readonly materials: Materials;
  readonly who: number;
  readonly crowd: Crowd;
}

export class Arms {
  private groups: THREE.Object3D[] = [];
  private pool: Arm[] = [];
  private strips = new WeakMap<THREE.BufferGeometry, Strip>();
  private look: SleeveLook = PLAIN;
  private worn = '';
  private made: Promise<void> | null = null;
  private color = own(new THREE.Color(PLAIN.color));
  private cuff = own(new THREE.Color(PLAIN.color));
  private second = own(new THREE.Color());
  private third = own(new THREE.Color());
  private rings = own(new THREE.Vector2(1, 0));
  private grid = own(new THREE.Vector2(1, 0));
  private grain = own(1);
  private eye = new THREE.Vector3();
  constructor(private house: House) {}

  /** How much closer the body has to come to what a hand works at, in the world, or null while nothing asks for that. */
  strain: THREE.Vector3 | null = null;
  /** Whether a hand is at a real place in the house. */
  working = () => false;
  readonly busy = { l: false, r: false };
  /** Whether the visitor sees out of the own eyes. */
  within = true;
  private joint = new THREE.Vector3();
  private readonly away: THREE.Object3D[] = [];
  /** The hands are back, for the eyes on the seat. */
  back() {
    for (const g of this.away) g.visible = true;
    this.away.length = 0;
  }
  /** A group with hands in it, wherever they are. Arms appear while it is shown. */
  watch(...g: THREE.Object3D[]) {
    this.groups.push(...g);
  }
  /** light: of the hands. skin: their skin. */
  dress(light: Room, skin: THREE.Material) {
    this.made ??= this.house.materials
      .get('knit-sleeve-gray', { atlas: null, room: light, own: 'own-arms' })
      .then(cloth => {
        const m = cloth as any;
        const at = attribute('_arm', 'vec2');
        const knit = m.colorNode;
        const bumps = m.normalNode;
        let c: any = vec3(this.color);
        c = mix(c, this.second, step(fract(at.x.div(this.rings.x)), this.rings.y)); // rings
        const line = (v: any) => step(fract(v.div(this.grid.x)), this.grid.y);
        const hair = (v: any) =>
          smoothstep(0.045, 0.02, abs(fract(v.div(this.grid.x).add(0.24)).sub(0.5))).mul(step(0.001, this.grid.y));
        const round = at.y.mul(0.28);
        c = mix(
          mix(c, this.second, line(at.x).mul(0.5).add(line(round).mul(0.5)).mul(0.92)),
          this.third,
          hair(at.x).max(hair(round)).mul(0.55),
        );
        c = mix(this.cuff, c, step(0.0445, at.x));
        m.colorNode = c.mul(
          mix(
            vec3(1),
            knit.rgb.div(knit.rgb.dot(vec3(0.333)).max(0.02)).mul(
              smoothstep(0.02, 0.35, knit.rgb.dot(vec3(0.333)))
                .mul(0.4)
                .add(0.72),
            ),
            this.grain,
          ),
        );
        if (bumps) m.normalNode = mix(normalView, bumps, this.grain.mul(0.85).add(0.15)).normalize();
        m.side = THREE.DoubleSide;
        this.pool = ['one', 'two', 'three'].map(n => {
          const a = new Arm(m, skin, `arm-${n}`);
          this.house.scene.add(a.cloth, a.skin);
          return a;
        });
        reshape();
      });
    return this.made;
  }
  private wear() {
    const { who, crowd } = this.house;
    const n = crowd.wears[who];
    const key = `${who}/${n}`;
    if (key === this.worn) return;
    this.worn = key;
    void crowd
      .outfits(who)
      .then((all: Outfit[]) => {
        if (this.worn !== key) return;
        const l = (this.look = all[n]?.arm ?? PLAIN);
        const pattern = l.bars ?? l.checks;
        this.color.value.set(l.color);
        this.cuff.value.set(l.cuff ?? l.color);
        this.second.value.set(pattern?.color ?? l.color);
        this.third.value.set(l.checks?.line ?? l.color);
        this.rings.value.set(l.bars?.every ?? 1, l.bars ? l.bars.wide / l.bars.every : 0);
        this.grid.value.set(l.checks?.every ?? 1, l.checks ? l.checks.wide / l.checks.every : 0);
        this.grain.value = l.grain ?? 0.3;
      })
      .catch(() => {
        this.worn = '';
      });
  }

  /** Right before the picture is drawn, when every hand is where it belongs. */
  place(camera: THREE.Camera) {
    let n = 0;
    const { me } = this.house.crowd;
    this.busy.l = this.busy.r = false;
    if (me) me.holding.l = me.holding.r = undefined;
    this.strain = this.working() ? new THREE.Vector3() : null;
    if (this.within)
      me?.align(
        camera.getWorldPosition(this.eye),
        new THREE.Euler().setFromQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y,
      );
    if (this.within && this.pool.length)
      for (const g of this.groups) {
        if (!shown(g)) continue;
        g.updateWorldMatrix(true, true);
        g.traverseVisible(o => {
          const m = o as THREE.Mesh;
          if (n < this.pool.length && m.isMesh && m.geometry.userData.sleeve) {
            if (!n) this.wear();
            this.one(this.pool[n++], m, camera);
          }
        });
      }
    for (; n < this.pool.length; n++) this.pool[n].hide();
    me?.seen(this.within, this.busy);
    this.back();
    if (!this.within)
      for (const g of this.groups)
        if (g.visible) {
          g.visible = false;
          this.away.push(g);
        }
  }
  /** An arm in one piece, for a character that has one with a grip for this thing. The hand model only says where the thing is, and is not drawn. */
  private whole(sleeve: THREE.Mesh, camera: THREE.Camera) {
    const { me } = this.house.crowd;
    const { grip: kind, left } = sleeve.geometry.userData;
    const shape = me?.armShape;
    if (!me || !kind) return false;
    const on = !!shape?.grips.has(kind);
    for (let o = sleeve.parent, n = 0; o && n < 4; o = o.parent, n++) {
      let hands = 0;
      o.traverse(q => {
        const id = ((q as THREE.Mesh).material as THREE.Material | undefined)?.userData?.id;
        if (id === 'skin-hand' || id === 'nail-hand') {
          hands++;
          if (on) q.layers.disableAll();
          else q.layers.set(NEAR_LAYER);
        }
      });
      if (hands) break;
    }
    if (!on) return false;
    const side = left ? 'l' : 'r';
    const s = left ? -1 : 1;
    const M = sleeve.matrixWorld;
    const big = M.getMaxScaleOnAxis();
    const eye = camera.getWorldPosition(this.eye).clone();
    const p = new THREE.Vector3();
    const q = new THREE.Quaternion();
    const hand = new THREE.Vector3();
    const turn = new THREE.Quaternion();
    M.decompose(p, q, v0);
    p.sub(eye).divideScalar(big).add(eye);
    if (kind === FREE)
      spun(
        q,
        shape!.easy(kind, side),
        new THREE.Vector3(0.24 * s, -0.42, 0.1)
          .applyQuaternion(
            new THREE.Quaternion().setFromEuler(
              new THREE.Euler(
                0,
                new THREE.Euler().setFromQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y,
                0,
              ),
            ),
          )
          .add(eye)
          .sub(p),
      );
    shape!.hand({ kind, frame: new THREE.Matrix4().compose(p, q, v0.set(1, 1, 1)) }, side, hand, turn);
    const look = new THREE.Euler().setFromQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()), 'YXZ');
    const body = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, look.y, 0));
    const tall = eyesOf(this.house.who) / USUAL;
    const real = me.shoulder(side);
    const S =
      real.distanceTo(eye) < 0.55
        ? real.clone()
        : new THREE.Vector3(0.185 * s, -0.235, 0.05).multiplyScalar(tall).applyQuaternion(body).add(eye);
    const [fore, upper] = me.lengths;
    const most = (fore + upper) * 0.985;
    const far = S.distanceTo(hand);
    this.busy[side] = true;
    if (far > most) {
      const short = far - most;
      const step = far - Math.max(most, (FORE + UPPER) * 0.985 * tall) - EASY;
      if (this.strain && step > 0)
        this.strain.add(
          v3
            .copy(hand)
            .sub(S)
            .multiplyScalar(step / far),
        );
      S.lerp(hand, short / far);
    } // bones do not stretch, see one(). A little more reach comes from the shoulders and back, or visitors would step past what they look at
    // The sleeve ends at the shoulder, which belongs behind the edge of the picture. As far as the arm allows, it stays behind the eyes.
    const back = camera.getWorldDirection(new THREE.Vector3()).negate();
    const front = -S.clone().sub(eye).dot(back) + 0.04;
    if (front > 0) {
      const from = S.clone().sub(hand);
      const b = from.dot(back);
      const room = Math.sqrt(Math.max(0, b * b - from.lengthSq() + most * most)) - b;
      S.addScaledVector(back, THREE.MathUtils.clamp(room, 0, front));
    }
    // The elbow is where the hand wants it.
    const axis = S.clone().sub(hand);
    const d = Math.max(0.06, axis.length());
    axis.normalize();
    const a = THREE.MathUtils.clamp((d * d + fore * fore - upper * upper) / (2 * d), -fore, fore);
    const h = Math.sqrt(Math.max(0, fore * fore - a * a));
    const pole = shape!.pole(kind, side, turn, axis, new THREE.Vector3());
    const E = hand.clone().addScaledVector(axis, a).addScaledVector(pole, h);
    me.holding[side] = {
      kind,
      bones: me.chain(side, S, E, hand, turn, pole, kind),
      shift: S.clone().sub(real),
      near: new THREE.Matrix4()
        .makeTranslation(eye)
        .multiply(new THREE.Matrix4().makeScale(big, big, big))
        .multiply(new THREE.Matrix4().makeTranslation(eye.clone().negate())),
    };
    return true;
  }
  private one(arm: Arm, sleeve: THREE.Mesh, camera: THREE.Camera) {
    if (this.whole(sleeve, camera)) {
      arm.hide();
      return;
    }
    const skin = skinOf(sleeve);
    if (!skin) {
      arm.hide();
      return;
    }
    skin.layers.set(NEAR_LAYER);
    const f = fit(sleeve, skin);
    const { matrixWorld: M } = sleeve;
    const big = M.getMaxScaleOnAxis();
    const turn = (v: THREE.Vector3) => v.clone().transformDirection(M);
    const eye = camera.getWorldPosition(this.eye);
    const right = !sleeve.geometry.userData.left;
    const tall = eyesOf(this.house.who) / USUAL;
    const wrist = f.wrist.clone().applyMatrix4(M);
    const way = turn(f.way);
    const real = wrist.clone().sub(eye).divideScalar(big).add(eye);
    const look = new THREE.Euler().setFromQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()), 'YXZ');
    // The shoulder belongs to the body, which turns with the visitor. Somebody who looks down leans their head over it, so it stays out of view.
    const body = new THREE.Quaternion().setFromEuler(
      new THREE.Euler(look.x < 0 ? look.x * 0.72 : look.x * 0.25, look.y, 0, 'YXZ'),
    );
    const shoulder = new THREE.Vector3((right ? 0.185 : -0.185) * tall, -0.235 * tall, 0.05)
      .applyQuaternion(body)
      .add(eye);
    const fore = FORE * tall;
    const upper = UPPER * tall;
    const mine = this.house.crowd.me?.shoulder(right ? 'r' : 'l', this.joint);
    if (mine && mine.distanceTo(eye) < 0.55) shoulder.copy(mine);
    const reach = shoulder.distanceTo(real);
    const short = reach - (fore + upper) * 0.985;
    this.busy[right ? 'r' : 'l'] = true;
    // Bones do not stretch. What the shoulder cannot give, the body has to come closer (player.ts), and until it is there the shoulder goes along.
    if (short > 0) {
      if (this.strain && short > EASY)
        this.strain.add(
          v3
            .copy(real)
            .sub(shoulder)
            .multiplyScalar((short - EASY) / reach),
        );
      shoulder.lerp(real, short / reach);
    }
    // Two bones between shoulder and wrist: of all places for the elbow, the one closest to where the hand's own forearm points.
    const to = shoulder.clone().sub(real);
    const d = Math.max(LEAST, to.length());
    const axis = to.divideScalar(d);
    const s = Math.max(1, d / ((fore + upper) * 0.995));
    const a = THREE.MathUtils.clamp((d * d + (fore * s) ** 2 - (upper * s) ** 2) / (2 * d), -fore * s, fore * s);
    const h = Math.sqrt(Math.max(0, (fore * s) ** 2 - a * a));
    const pole = way.clone().addScaledVector(axis, -way.dot(axis));
    if (pole.lengthSq() < 1e-6) pole.set(0, -1, 0).addScaledVector(axis, axis.y);
    const out = axis.clone().multiplyScalar(a).addScaledVector(pole.normalize(), h).normalize();
    const off = out.angleTo(way);
    if (off > BEND) out.copy(way).applyAxisAngle(v0.crossVectors(way, out).normalize(), BEND); // a wrist bends only so far
    const elbow = real.clone().addScaledVector(out, fore * Math.min(s, 1.12));
    const small = (p: THREE.Vector3) => p.sub(eye).multiplyScalar(big).add(eye);
    if (elbow.distanceTo(shoulder) < 0.09) shoulder.addScaledVector(way, 0.1);
    small(elbow);
    small(shoulder);
    if (this.house.crowd.me) girth = this.house.crowd.me.girth;
    const { look: l } = this;
    const side = turn(f.side);
    let own: Strip | undefined;
    if (l.bare) {
      own = this.strips.get(skin.geometry);
      if (!own) this.strips.set(skin.geometry, (own = strip(skin, sleeve, f)));
    }
    arm.line.draw(wrist, way, side, elbow, shoulder, l.bare ? SEAM * big : 0);
    arm.sleeve(big, !!l.bare, l.grain ?? 0.3, f);
    if (own) arm.bare(big, own, f.mid);
    else arm.skin.visible = false;
  }
}
/** The skin of the same hand: the closest one around. */
const skinOf = (sleeve: THREE.Mesh) => {
  for (let o = sleeve.parent; o; o = o.parent) {
    let got: THREE.Mesh | undefined;
    o.traverse(q => {
      if (
        !got &&
        (q as THREE.Mesh).isMesh &&
        ((q as THREE.Mesh).material as THREE.Material).userData.id === 'skin-hand'
      )
        got = q as THREE.Mesh;
    });
    if (got) return got;
  }
  return undefined;
};
const shown = (o: THREE.Object3D | null) => {
  for (; o; o = o.parent) if (!o.visible) return false;
  return true;
};
