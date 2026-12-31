// What can be seen from a point. The house is a set of zones joined by holes: doorways, windows, and skylights. Looking through one of them
// is like looking through a frame: only what lies inside the frame, as seen from the eye, can show. A second doorway behind it narrows the
// view further. Whatever is outside of every frame is not drawn, not by the visitor's camera, not by mirrors, and not by the sun.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';

/** A hole between two zones, in house coordinates. way: from a to b. door: what closes it. */
export interface Gap {
  id: string;
  a: string;
  b: string;
  corners: number[][];
  way: number[];
  deep: number;
  door?: string;
}
/** Where a mesh is: the zones it belongs to, its box, and its radius. pad: it moves or bends by that much, so its box is measured every time. wall: the shadow of something as large as a wall. */
export interface Spot {
  zones: string[];
  box: THREE.Box3;
  size: number;
  pad: number;
  wall?: boolean;
}
/** Everything between these planes. The first ones go through the eye. */
type Cone = THREE.Plane[];
interface Hole {
  gap: Gap;
  ring: THREE.Vector3[];
  mid: THREE.Vector3;
  way: THREE.Vector3;
  box: THREE.Box3;
  near: THREE.Box3;
  rim: THREE.Box3;
}

const at = new THREE.Vector3();
const MARGIN = 0.05;
const CLOSE = 0.4;

export const slab = ([x0, y0, z0, x1, y1, z1]: number[]) =>
  new THREE.Box3().setFromPoints([toThree([x0, y0, z0]), toThree([x1, y1, z1])]);
/** Whether a solid box hides another one completely: from the eye, the way to each of its corners goes through the solid one. */
export function hides(wall: THREE.Box3, eye: THREE.Vector3, b: THREE.Box3) {
  for (let i = 0; i < 8; i++) {
    const q = [i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z];
    let from = 0;
    let to = 1;
    for (let k = 0; k < 3; k++) {
      const e = eye.getComponent(k);
      const d = q[k] - e;
      const lo = wall.min.getComponent(k);
      const hi = wall.max.getComponent(k);
      if (Math.abs(d) < 1e-6) {
        if (e < lo || e > hi) return false;
        continue;
      }
      const a = (lo - e) / d;
      const c = (hi - e) / d;
      from = Math.max(from, Math.min(a, c));
      to = Math.min(to, Math.max(a, c));
    }
    if (from >= to) return false;
  }
  return true;
}

/** What one eye can see. */
export class View {
  /** For every zone, the frames it is seen through, or true for all of it. */
  zones = new Map<string, Cone[] | true>();
  rims = new Set<THREE.Box3>();
  sees(zone: string, b: THREE.Box3) {
    const z = this.zones.get(zone);
    if (z === true) return true;
    if (z)
      for (const c of z)
        if (
          c.every(p => {
            at.set(
              p.normal.x > 0 ? b.max.x : b.min.x,
              p.normal.y > 0 ? b.max.y : b.min.y,
              p.normal.z > 0 ? b.max.z : b.min.z,
            );
            return p.distanceToPoint(at) >= 0;
          })
        )
          return true;
    for (const r of this.rims) if (r.intersectsBox(b)) return true; // frames, sills, and doors reach a little into both rooms
    return false;
  }
}

export class Sight {
  private holes: Hole[];
  private from = new Map<string, Hole[]>();
  constructor(
    gaps: Gap[],
    private open: (door: string) => boolean,
    private slabs: THREE.Box3[] = [],
  ) {
    this.holes = gaps.map(gap => {
      const c = gap.corners.map(p => toThree(p));
      const mid = c.reduce((s, p) => s.add(p), new THREE.Vector3()).divideScalar(c.length);
      const u = c[1].clone().sub(c[0]).setLength(MARGIN);
      const v = c[3].clone().sub(c[0]).setLength(MARGIN);
      const ring = c.map((p, i) =>
        p
          .clone()
          .addScaledVector(u, i === 1 || i === 2 ? 1 : -1)
          .addScaledVector(v, i > 1 ? 1 : -1),
      );
      const box = new THREE.Box3().setFromPoints(c);
      return {
        gap,
        ring,
        mid,
        way: toThree(gap.way),
        box,
        near: box.clone().expandByScalar(CLOSE),
        rim: box.clone().expandByScalar(0.16 + gap.deep / 2),
      };
    });
    for (const h of this.holes) for (const z of [h.gap.a, h.gap.b]) this.from.set(z, [...(this.from.get(z) ?? []), h]);
  }

  /** What can be seen from an eye in a zone. through: only what shows inside this frame, for mirrors. */
  view(eye: THREE.Vector3, zone: string, through?: THREE.Vector3[]) {
    const out = new View();
    const frame = through && cone(eye, through);
    this.slabbed = !through;
    this.enter(out, eye, zone, frame ?? null, []);
    return out;
  }
  private slabbed = false;
  private enter(out: View, eye: THREE.Vector3, zone: string, frame: Cone | null, path: Hole[]) {
    const known = out.zones.get(zone);
    if (known === true) return;
    if (!frame) out.zones.set(zone, true);
    else if (known) known.push(frame);
    else out.zones.set(zone, [frame]);
    if (path.length > 6) return;
    for (const h of this.from.get(zone) ?? []) {
      if (path.includes(h)) continue;
      const { gap } = h;
      const on = gap.a === zone ? 1 : -1;
      const to = on > 0 ? gap.b : gap.a;
      const side = at.copy(eye).sub(h.mid).dot(h.way) * on;
      const close = h.near.containsPoint(eye);
      if (side > 0 && !close) continue; // looking at the wall from its other side
      if (this.slabbed && !close && this.slabs.some(s => hides(s, eye, h.box))) continue;
      const left = close ? null : frame ? clip(h.ring, frame) : h.ring;
      if (left && left.length < 3) continue;
      out.rims.add(h.rim);
      if (gap.door && !this.open(gap.door)) continue;
      this.enter(out, eye, to, left ? cone(eye, left) : frame, [...path, h]);
    }
  }
}

/** The part of a flat shape that lies between planes. */
function clip(ring: THREE.Vector3[], planes: Cone) {
  let q = ring;
  for (const p of planes) {
    const next: THREE.Vector3[] = [];
    for (let i = 0; i < q.length; i++) {
      const a = q[i];
      const b = q[(i + 1) % q.length];
      const da = p.distanceToPoint(a);
      const db = p.distanceToPoint(b);
      if (da >= 0) next.push(a);
      if (da * db < 0) next.push(a.clone().lerp(b, da / (da - db)));
    }
    q = next;
    if (q.length < 3) return [];
  }
  return q;
}
/** Planes from the eye through every edge of a shape. */
function cone(eye: THREE.Vector3, ring: THREE.Vector3[]) {
  const mid = ring.reduce((s, p) => s.add(p), new THREE.Vector3()).divideScalar(ring.length);
  const out: Cone = [];
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i];
    const b = ring[(i + 1) % ring.length];
    const n = a.clone().sub(eye).cross(at.copy(b).sub(eye));
    if (n.lengthSq() < 1e-12) continue;
    const p = new THREE.Plane().setFromNormalAndCoplanarPoint(n.normalize(), eye);
    if (p.distanceToPoint(mid) < 0) p.negate();
    out.push(p);
  }
  return out;
}
