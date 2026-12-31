// The visitor's own body in their own view: chest, legs, and feet when they look down, the lap in a chair, and both arms while they hang free. It is the character that mirrors show, on
// the same skeleton, only without its head, or the eyes would look at it from inside. An arm makes way while arms.ts draws one with a hand that holds or does something.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import { reshape } from './flat';
import type { Limb } from './limb';
import type { Person } from './people';

type Side = 'l' | 'r';
/** An arm that holds something: its bones in the world, and what brings them close to the eyes, where held things are drawn small. kind: the grip. */
export interface Own {
  bones: Map<string, [THREE.Vector3, THREE.Quaternion]>;
  near: THREE.Matrix4;
  shift: THREE.Vector3;
  kind: string;
}
const ONE = new THREE.Vector3(1, 1, 1);
const p0 = new THREE.Vector3();
const q0 = new THREE.Quaternion();
const LEGS = /^(hips|thigh|shin|foot|toe)/;
const HEAD = /^(neck|head|eye_|lid_)/;
const ARM = /^(arm|armtwist|fore|foretwist|hand|thumb|index|middle|ring|little)\d?_/;

/** Closes the end of a sleeve that belongs to the shoulder, or a look down along the arm goes into it. */
function lid(p: THREE.BufferAttribute | THREE.InterleavedBufferAttribute, list: number[]) {
  const key = (i: number) =>
    `${Math.round(p.getX(i) * 1e4)},${Math.round(p.getY(i) * 1e4)},${Math.round(p.getZ(i) * 1e4)}`;
  const open = new Map<string, [number, number]>();
  const next = new Map<string, number>();
  const name = new Map<number, string>();
  for (const i of list) if (!name.has(i)) name.set(i, key(i));
  for (let k = 0; k < list.length; k += 3)
    for (let j = 0; j < 3; j++) {
      const a = list[k + j];
      const b = list[k + ((j + 1) % 3)];
      const A = name.get(a)!;
      const B = name.get(b)!;
      if (!open.delete(`${B}|${A}`)) open.set(`${A}|${B}`, [a, b]);
    }
  for (const [a, b] of open.values()) next.set(name.get(a)!, b);
  const start = new Map([...open.values()].map(([a]) => [name.get(a)!, a]));
  const loops: number[][] = [];
  while (start.size) {
    const loop: number[] = [];
    for (
      let i: number | undefined = start.values().next().value;
      i !== undefined && start.delete(name.get(i)!);
      i = next.get(name.get(i)!)
    )
      loop.push(i);
    loops.push(loop);
  }
  const inner =
    loops
      .filter(l => l.length > 7)
      .sort(
        (a, b) =>
          a.reduce((s, i) => s + Math.abs(p.getX(i)), 0) / a.length -
          b.reduce((s, i) => s + Math.abs(p.getX(i)), 0) / b.length,
      )[0] ?? [];
  const out: number[] = [];
  for (let k = 1; k + 1 < inner.length; k++) out.push(inner[0], inner[k + 1], inner[k]);
  return out;
}

export class Self {
  private readonly group = new THREE.Group();
  private body: THREE.SkinnedMesh[] = [];
  private limbs: Record<Side, THREE.SkinnedMesh[]> = { l: [], r: [] };

  /** New arms (limb.ts) have a skeleton of their own here, because a hand that holds something is not where others see it. */
  private readonly arms = new THREE.Group();
  private readonly own: Partial<Record<Side, { limb: Limb; skeleton: THREE.Skeleton }>> = {};

  /** The bones of the body, moved so that the collar is below the visitor's eyes while hips and legs stay where they really are: on the seat, or on the plates of the walker. */
  private readonly trunk: THREE.Skeleton;

  constructor(
    scene: THREE.Object3D,
    meshes: THREE.SkinnedMesh[],
    private bones: THREE.Bone[],
    private person: Person,
  ) {
    this.trunk = new THREE.Skeleton(
      bones.map(b => {
        const o = new THREE.Bone();
        o.name = b.name;
        o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false;
        return o;
      }),
      meshes[0].skeleton.boneInverses.map(m => m.clone()),
    );
    if (person.armShape)
      for (const s of ['l', 'r'] as const) {
        const limb = person.makeLimb(s, true);
        limb.slim = person.stature < 1.55 ? 0.8 : 0.87;
        limb.cover(person.hems[s]);
        for (const m of limb.meshes) {
          m.layers.set(NEAR_LAYER);
          this.arms.add(m);
        }
        const { boneInverses } = meshes[0].skeleton;
        this.own[s] = {
          limb,
          skeleton: new THREE.Skeleton(
            bones.map(b => {
              const o = new THREE.Bone();
              o.name = b.name;
              o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false;
              return o;
            }),
            boneInverses.map(m => m.clone()),
          ),
        };
      }
    this.arms.name = 'own-arms';
    scene.add(this.arms);
    const kind = bones.map(b => (HEAD.test(b.name) ? 1 : ARM.test(b.name) ? (b.name.endsWith('_l') ? 2 : 3) : 0));
    for (const m of meshes) {
      const g = m.geometry;
      const J = g.getAttribute('skinIndex');
      const W = g.getAttribute('skinWeight');
      const { index } = g;
      if (!J || !index || /hair|cornea/.test(`${m.name} ${(m.material as THREE.Material).userData.id ?? ''}`)) continue;
      const share = new Float32Array(J.count * 4);
      for (let i = 0; i < J.count; i++)
        for (let k = 0; k < 4; k++) share[i * 4 + kind[J.getComponent(i, k)]] += W.getComponent(i, k);
      const parts: number[][] = [[], [], []];
      for (let k = 0; k < index.count; k += 3) {
        const c = [0, 1, 2].map(j => index.getX(k + j));
        const much = (n: number) => c.reduce((s, i) => s + share[i * 4 + n], 0) / 3;
        if (c.some(i => share[i * 4 + 1] > 0.45)) continue;
        parts[much(2) > 0.5 ? 1 : much(3) > 0.5 ? 2 : 0].push(...c);
      }
      parts.forEach((list, n) => {
        if (!list.length) return;
        if (n && m.name === 'cloth') list.push(...lid(g.getAttribute('position'), list));
        const own = new THREE.BufferGeometry();
        for (const [name, a] of Object.entries(g.attributes)) own.setAttribute(name, a as THREE.BufferAttribute);
        own.setIndex(list);
        own.boundingSphere = g.boundingSphere;
        own.boundingBox = g.boundingBox;
        this.add(
          own,
          m,
          `own-${m.name}-${n}`,
          n ? this.limbs[n === 1 ? 'l' : 'r'] : this.body,
          n ? this.own[n === 1 ? 'l' : 'r']?.skeleton : this.trunk,
        );
      });
    }
    this.plug(meshes, bones, kind);
    this.group.name = 'own-body';
    scene.add(this.group);
    reshape();
  }
  /** Skin inside the collar. The body ends there, and a look down would go through the opening into the empty clothes. */
  private plug(meshes: THREE.SkinnedMesh[], bones: THREE.Bone[], kind: number[]) {
    const skin = meshes.find(m => m.name === 'skin');
    const worn = meshes.find(m => m.name === 'cloth');
    if (!worn || !skin) return;
    this.plugged(worn, skin, bones, kind) || this.plugged(skin, skin, bones, kind); // without a collar, the edge of the skin itself
  }
  private plugged(cloth: THREE.SkinnedMesh, skin: THREE.SkinnedMesh, bones: THREE.Bone[], kind: number[]) {
    const neck = new THREE.Vector3().setFromMatrixPosition(
      skin.skeleton.boneInverses[bones.findIndex(b => b.name === 'neck')].clone().invert(),
    );
    const P = cloth.geometry.getAttribute('position');
    const J = cloth.geometry.getAttribute('skinIndex');
    const W = cloth.geometry.getAttribute('skinWeight');
    const N = 32;
    const rim: { r: number; i: number; y: number }[] = Array.from({ length: N }, () => ({ r: 9, i: -1, y: 0 }));
    for (let i = 0; i < P.count; i++) {
      // all around the neck, the cloth that is closest to it
      const x = P.getX(i) - neck.x;
      const y = P.getY(i);
      const z = P.getZ(i) - neck.z;
      const r = Math.hypot(x, z);
      if (y < neck.y - 0.11 || y > neck.y + 0.05 || r < 0.025 || r > 0.16) continue;
      let up = 0;
      for (let k = 0; k < 4; k++) if (kind[J.getComponent(i, k)] === 1) up += W.getComponent(i, k);
      if (up > 0.45) continue;
      const q = rim[Math.floor((Math.atan2(z, x) / Math.PI / 2 + 1) * N) % N];
      if (r < q.r) {
        q.r = r;
        q.i = i;
        q.y = y;
      }
    }
    const all = rim.flatMap((q, k) => (q.i < 0 ? [] : [{ ...q, a: ((k + 0.5) / N) * Math.PI * 2 }]));
    if (all.length < N / 2) return false;
    const S = skin.geometry;
    const at = S.getAttribute('position');
    let near = 0;
    let least = 9;
    for (let i = 0; i < at.count; i++) {
      const d = Math.hypot(at.getX(i) - neck.x, at.getY(i) - neck.y - 0.03, at.getZ(i) - neck.z - 0.06);
      if (d < least) {
        least = d;
        near = i;
      }
    }
    const soft = (k: number, of: (q: (typeof all)[0]) => number) =>
      [-2, -1, 0, 1, 2].reduce((s, d) => s + of(all[(k + d + all.length) % all.length]), 0) / 5;
    const n = all.length;
    const middle = all.reduce((s, q) => s + q.y, 0) / n;
    const own = new THREE.BufferGeometry();
    const index: number[] = [];
    for (const [name, a] of Object.entries(S.attributes)) {
      const b = new THREE.BufferAttribute(
        new (a.array.constructor as any)((2 * n + 1) * a.itemSize),
        a.itemSize,
        a.normalized,
      );
      for (let i = 0; i < b.count; i++)
        for (let c = 0; c < a.itemSize; c++) b.setComponent(i, c, a.getComponent(near, c));
      own.setAttribute(name, b);
    }
    const pos = own.getAttribute('position');
    const nor = own.getAttribute('normal');
    const put = (i: number, r: number, a: number, y: number) => {
      pos.setXYZ(i, neck.x + Math.cos(a) * r, y, neck.z + Math.sin(a) * r);
      nor.setXYZ(i, Math.cos(a) * 0.3, 0.95, Math.sin(a) * 0.3);
    };
    const j = own.getAttribute('skinIndex');
    const w = own.getAttribute('skinWeight');
    all.forEach((q, k) => {
      const r = soft(k, p => p.r);
      const y = soft(k, p => p.y);
      put(k, r + 0.002, q.a, y - 0.02);
      put(n + k, r * 0.6, q.a, y * 0.6 + middle * 0.4 - 0.002);
      for (const i of [k, n + k])
        for (let c = 0; c < 4; c++) {
          j.setComponent(i, c, J.getComponent(q.i, c));
          w.setComponent(i, c, W.getComponent(q.i, c));
        }
      const l = (k + 1) % n;
      index.push(k, n + k, l, l, n + k, n + l, n + k, 2 * n, n + l);
    });
    put(2 * n, 0, 0, middle + 0.004);
    for (let c = 0; c < 4; c++) {
      j.setComponent(2 * n, c, j.getComponent(n, c));
      w.setComponent(2 * n, c, w.getComponent(n, c));
    }
    own.setIndex(index);
    this.add(own, skin, 'own-throat', this.body, this.trunk);
    return true;
  }
  private add(
    g: THREE.BufferGeometry,
    m: THREE.SkinnedMesh,
    name: string,
    to: THREE.SkinnedMesh[],
    skeleton?: THREE.Skeleton,
  ) {
    const o = new THREE.SkinnedMesh(g, m.material);
    o.name = name;
    o.bindMode = THREE.DetachedBindMode;
    o.bind(skeleton ?? m.skeleton, m.bindMatrix);
    o.layers.set(NEAR_LAYER);
    o.frustumCulled = false;
    o.castShadow = false;
    o.receiveShadow = true;
    o.userData.lively = true;
    (skeleton && skeleton !== this.trunk ? this.arms : this.group).add(o);
    to.push(o);
  }
  /** Whether the body can be seen, and which arms are drawn elsewhere. firm: how much the legs stay behind when the collar moves, from 0 to 1. */
  show(on: boolean, busy: Record<Side, boolean>, shift: THREE.Vector3, firm = 0) {
    this.group.position.copy(shift);
    if (on)
      this.trunk.bones.forEach((b, i) => {
        const { person } = this;
        const id = this.bones[i].name;
        const k = firm * (id === 'spine' ? 0.75 : id === 'chest' ? 0.35 : LEGS.test(id) ? 1 : 0);
        person.bone(id, p0, q0);
        b.matrixWorld.compose(p0, q0, ONE).premultiply(person.root.matrixWorld);
        if (k)
          for (const [n, v] of [
            [12, shift.x],
            [13, shift.y],
            [14, shift.z],
          ])
            b.matrixWorld.elements[n] -= v * k;
      });
    for (const o of this.body) o.visible = on;
    for (const s of ['l', 'r'] as const)
      for (const o of this.limbs[s]) o.visible = on && (!busy[s] || !!this.person.holding[s]);
    for (const s of ['l', 'r'] as const) this.follow(s, on && (!busy[s] || !!this.person.holding[s]), shift);
  }
  private follow(s: Side, on: boolean, shift: THREE.Vector3) {
    const own = this.own[s];
    if (!own) return;
    for (const m of own.limb.meshes) m.visible = on;
    if (!on) return;
    const { person } = this;
    const hold = person.holding[s];
    const { root } = person;
    const move = new THREE.Matrix4().makeTranslation(shift).multiply(root.matrixWorld);
    if (hold) move.premultiply(new THREE.Matrix4().makeTranslation(hold.shift)).premultiply(hold.near);
    own.skeleton.bones.forEach((b, i) => {
      const at = hold?.bones.get(b.name);
      if (at) b.matrixWorld.compose(at[0], at[1], ONE).premultiply(hold!.near);
      else {
        person.bone(this.bones[i].name, p0, q0);
        b.matrixWorld.compose(p0, q0, ONE).premultiply(move);
      }
    });
    if (hold) {
      own.limb.hold(hold.kind);
      own.limb.follow((n, p, q) => {
        const at = hold.bones.get(n)!;
        p.copy(at[0]);
        q.copy(at[1]);
      }, hold.near);
    } else {
      own.limb.hold(null);
      own.limb.follow(person.bone, move);
    }
  }
  drop() {
    this.trunk.dispose();
    this.group.removeFromParent();
    this.arms.removeFromParent();
    for (const o of Object.values(this.own)) o.limb.drop();
  }
}
