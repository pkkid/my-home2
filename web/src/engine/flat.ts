// Three walks through the whole house for every picture, every map of the sun, and every mirror: where is each thing, can it be seen? There are four
// thousand of them, and nearly all stand still. So the house is written down once as a flat list. Where still things are is worked out
// when the list is made, and only the others are looked after in every frame.
import * as THREE from 'three/webgpu';
import { moved, rests } from './still';

let shape = 0;
const homes = new WeakSet<THREE.Object3D>();
const proto = THREE.Object3D.prototype as any;
/** Call when things that are in the house already turn out to stand still or to move. Adding and removing is noticed without it. */
export const reshape = () => {
  shape++;
};
/** Another number whenever the house has changed. */
export const shapes = () => shape;
for (const name of ['add', 'remove', 'attach', 'clear']) {
  const plain = proto[name];
  proto[name] = function (this: THREE.Object3D, ...a: any[]) {
    let top: THREE.Object3D = this;
    while (top.parent) top = top.parent;
    if (homes.has(top)) shape++;
    return plain.apply(this, a);
  };
}

const GROUP = 0;
const MESH = 1;
const OTHER = 2;
const NONE: THREE.Object3D[] = [];
const at = new THREE.Vector4();
const ball = new THREE.Sphere();

export class Flat {
  private made = -1;
  /** Everything that can be drawn and what holds it, in three's order. end: where to go on when a thing is hidden. */
  private nodes: THREE.Object3D[] = [];
  private kinds: number[] = [];
  private end: number[] = [];
  private group: (THREE.Object3D | null)[] = [];
  /** Still things: center and radius. A radius below zero: it moves, so it is measured every time. */
  private balls = new Float32Array(0);
  /** What may move, parents first, and where it was. */
  private live: { o: THREE.Object3D; own: boolean; was: Float32Array | null }[] = [];

  /** whole: whether to leave it to three, to check this. */
  constructor(
    private scene: THREE.Scene,
    private renderer: any,
    whole: () => boolean,
  ) {
    homes.add(scene);
    const line = renderer.drawingPipeline;
    const plain = line.project;
    line.project = (o: any, camera: any, order: number, list: any, clip: any) => {
      if (o === scene && !camera.isArrayCamera && !whole()) this.project(line, plain, camera, list, clip);
      else plain.call(line, o, camera, order, list, clip);
    };
  }

  private make() {
    this.made = shape;
    this.scene.updateMatrixWorld(true);
    const { nodes, kinds, end, group, live } = this;
    const balls: number[] = [];
    nodes.length = kinds.length = end.length = group.length = live.length = 0;
    const draws = (o: any) => o.isMesh || o.isLine || o.isPoints || o.isSprite || o.isLight || o.isLOD;
    const go = (o: any, holder: THREE.Object3D | null) => {
      const i = nodes.length;
      const kind =
        o.isMesh && !Array.isArray(o.material) && !o.isInstancedMesh && !o.isBatchedMesh && !o.isSkinnedMesh
          ? MESH
          : draws(o) || o.isBundleGroup || o.isClippingGroup
            ? OTHER
            : GROUP;
      nodes.push(o);
      kinds.push(kind);
      end.push(0);
      group.push(holder);
      if (kind === MESH && o.frustumCulled && rests(o) && !o.userData.spot?.pad) {
        if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
        ball.copy(o.geometry.boundingSphere).applyMatrix4(o.matrixWorld);
        balls.push(ball.center.x, ball.center.y, ball.center.z, ball.radius);
      } else balls.push(0, 0, 0, -1);
      for (const c of o.children) go(c, o.isGroup ? o : holder);
      if (kind === GROUP && nodes.length === i + 1) {
        nodes.pop();
        kinds.pop();
        end.pop();
        group.pop();
        balls.length -= 4;
      } else end[i] = nodes.length;
    };
    for (const c of this.scene.children) go(c, null);
    const care = (o: any): boolean => {
      const own = o.updateMatrixWorld !== proto.updateMatrixWorld;
      const k = live.length;
      live.push({ o, own, was: o.isMesh && o.userData.spot?.pad ? new Float32Array(16) : null });
      let any = own || (!(o.isMesh && rests(o) && !o.userData.spot?.pad) && (o.isMesh || !o.children.length));
      if (!own) for (const c of o.children) if (care(c)) any = true;
      if (!any) live.length = k;
      return any;
    };
    for (const c of this.scene.children) care(c);
    this.balls = new Float32Array(balls);
  }

  /** Works out where everything is. */
  place() {
    if (this.made !== shape) this.make();
    for (const { o, own, was } of this.live) {
      if (own) {
        o.updateMatrixWorld(true);
        continue;
      }
      if (o.matrixAutoUpdate) o.updateMatrix();
      o.matrixWorld.multiplyMatrices(o.parent!.matrixWorld, o.matrix);
      o.matrixWorldNeedsUpdate = false;
      if (was) {
        const e = o.matrixWorld.elements;
        for (let i = 0; i < 16; i++)
          if (was[i] !== Math.fround(e[i])) {
            was.set(e);
            moved(o);
            break;
          }
      }
    }
  }

  /** What three's own way through the house does, without the way. */
  private project(line: any, plain: any, camera: any, list: any, clip: any) {
    if (this.made !== shape) this.make();
    const { nodes, kinds, end, group, balls } = this;
    const mask = camera.layers.mask;
    const sun = !!camera.userData.sun;
    const sort = this.renderer.sortObjects;
    const M = line._projScreenMatrix.elements;
    const P: number[] = [];
    for (const p of line._frustum.planes) P.push(p.normal.x, p.normal.y, p.normal.z, p.constant);
    all: for (let i = 0; i < nodes.length; ) {
      const o = nodes[i] as any;
      const k = i++;
      if (!o.visible) {
        i = end[k];
        continue;
      }
      const kind = kinds[k];
      if (kind === GROUP || !(o.layers.mask & mask)) continue;
      const order = group[k]?.renderOrder ?? 0;
      if (kind === OTHER) {
        const { children } = o;
        o.children = NONE;
        plain.call(line, o, camera, order, list, clip);
        o.children = children;
        continue;
      }
      if ((sun && !o.castShadow) || !o.material.visible) continue;
      const r = balls[k * 4 + 3];
      let z = 0;
      if (r >= 0) {
        const x = balls[k * 4];
        const y = balls[k * 4 + 1];
        const w = balls[k * 4 + 2];
        for (let q = 0; q < 24; q += 4) if (P[q] * x + P[q + 1] * y + P[q + 2] * w + P[q + 3] < -r) continue all;
        if (sort) z = M[2] * x + M[6] * y + M[10] * w + M[14];
      } else {
        if (line.isCulled(o, camera)) continue;
        if (sort) {
          if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
          z = at
            .copy(o.geometry.boundingSphere.center as any)
            .applyMatrix4(o.matrixWorld)
            .applyMatrix4(line._projScreenMatrix).z;
        }
      }
      list.push(o, o.geometry, o.material, order, z, null, clip);
    }
  }
}
