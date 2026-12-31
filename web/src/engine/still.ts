// Three looks after every single thing in every picture: did it move, did its numbers change? In a house where nearly everything stands
// still, that is most of the work. Here a material says so: a still thing is set up once, and again only after something in the house changed.
import * as THREE from 'three/webgpu';
import type { Spot } from './sight';

const { FULL, NONE, SHARED } = (THREE as any).RenderObjectRefreshType;
let changes = 0;
let restless = 0;
/** Call when the size of the picture or something else that everything uses changed. All things are set up again for a few pictures, which is slow. Light needs none of it: it
 *  changes inside pictures that stay the same ones. */
export const stir = (pictures = 3) => {
  restless = Math.max(restless, pictures);
};
/** Call when only one material got another picture or another number of its own. */
export const touch = (m: THREE.Material) => {
  due.set(m.userData, 2);
};
const due = new Map<{ turns?: number }, number>();
/** Once per frame. */
export const breathe = () => {
  if (restless > 0) {
    restless--;
    changes++;
  }
  for (const [u, n] of due) {
    u.turns = (u.turns ?? 0) + 1;
    if (n > 1) due.set(u, n - 1);
    else due.delete(u);
  }
};
/** Counts the changes so far that concern a material. */
export const changed = (m: THREE.Material) => changes + (m.userData.turns ?? 0);

// The camera, the time, and the like are the same for all things that share a shader, so one of them is enough per picture. A picture within a
// picture (a mirror) starts a new turn, and going on with the outer one another.
let turn = 0;
let last = -1;
const done = new WeakMap<object, number>();
/** Whether the shared numbers of this shader still have to be set for this picture. */
export const first = (shader: object, picture: number) => {
  if (picture !== last) {
    last = picture;
    turn++;
  }
  if (done.get(shader) === turn) return false;
  done.set(shader, turn);
  return true;
};
/** Whether a thing looks the same until it is moved or something in the house changes. Doors and chairs do too, `steps` tells when they were moved. */
export const rests = (o: THREE.Object3D) => {
  const { spot, lively, role } = o.userData as { spot?: Spot; lively?: boolean; role?: string };
  return !lively && (!!spot || role === 'plant');
};
/** How often a thing was moved or bent. */
export const steps = (o: THREE.Object3D): number => o.userData.steps ?? 0;
export const moved = (o: THREE.Object3D) => {
  o.userData.steps = steps(o) + 1;
};

class Calm {
  private known = new WeakMap<
    object,
    { changes: number; target: unknown; share: number; skip: number; steps: number; index: unknown }
  >();
  needsRefresh(it: any, frame: any) {
    const { object, geometry, material } = it;
    const changes = changed(material);
    const { share, skip } = object.userData as { share?: { value: number }; skip?: number };
    if (!rests(object)) return FULL;
    const target = it.renderer.getRenderTarget();
    const q = this.known.get(it);
    if (
      !q ||
      q.changes !== changes ||
      q.target !== target ||
      q.share !== (share?.value ?? 1) ||
      q.skip !== (skip ?? 0) ||
      q.steps !== steps(object) ||
      q.index !== geometry.index
    ) {
      this.known.set(it, {
        changes,
        target,
        share: share?.value ?? 1,
        skip: skip ?? 0,
        steps: steps(object),
        index: geometry.index,
      });
      return FULL;
    }
    return first(it.getNodeBuilderState(), frame.renderId) ? SHARED : NONE;
  }
}
/** Tells three that things of this material stay as they are. */
const calm = new WeakSet<THREE.Material>();
/** Whether a material was made for things that stay as they are. */
export const isStill = (m: THREE.Material) => calm.has(m);
export function still<T extends THREE.Material>(m: T) {
  (m as any).setupObserver = () => new Calm();
  calm.add(m);
  return m;
}
