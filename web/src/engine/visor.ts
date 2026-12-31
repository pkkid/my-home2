// The VR headset on the head of somebody else while they play, with a controller in each hand. The headset on the shelf has a strap that lies slumped behind it, so here only its visor is
// used, and a strap is laid around the head it sits on: every character has another head and other hair. The arms cut through the air as if there were blocks.
import * as THREE from 'three/webgpu';
import type { Limbs } from './wave';

const HIGH = 0.052;
const CUSHION = 0.013;
const HINGE = [0.0965, 0.05, 0.04];
const ARMS = 0.018;
const WIDE = 0.1657;
const ELASTIC = 'fabric-elastic-gray'; // in the axes of the headset: the height of the middle of its visor, where a face touches it, where the strap begins, behind what the old strap is, and how wide the cushion is
const BAND = 0.021;
const THICK = 0.0028;
const STEPS = 40;
const TIGHT = 1.32; // TIGHT: hair that reaches out further than this, seen from the skin, sticks out beside the strap
const v = new THREE.Vector3();
const w = new THREE.Vector3();
const n = new THREE.Vector3();
const by = new THREE.Quaternion();
const none = new THREE.Quaternion();
const dressed = (o: THREE.Object3D) => {
  const all: THREE.Mesh[] = [];
  o.traverse(q => {
    if ((q as THREE.Mesh).isMesh) all.push(q as THREE.Mesh);
  });
  return all;
};
const name = (m: THREE.Mesh) =>
  ((m.material as THREE.Material).userData.id ?? (m.material as THREE.Material).name) as string;

/** The visor alone: without the strap, and without the two arms and the buckle behind it. */
function visor(thing: THREE.Object3D) {
  const g = new THREE.Group();
  const back = thing.matrixWorld.clone().invert();
  let cloth: THREE.Material | null = null;
  for (const m of dressed(thing)) {
    if (name(m) === ELASTIC) {
      cloth = m.material as THREE.Material;
      continue;
    }
    const q = m.geometry.clone().applyMatrix4(back.clone().multiply(m.matrixWorld));
    if (name(m) === 'plastic-headset-white' && q.index) {
      const p = q.getAttribute('position');
      const i = q.index;
      const keep: number[] = [];
      for (let k = 0; k < i.count; k += 3) {
        const c = [0, 1, 2].map(j => i.getX(k + j));
        if (c.some(j => p.getZ(j) > ARMS)) keep.push(...c);
      }
      q.setIndex(keep);
    }
    g.add(new THREE.Mesh(q, m.material));
  }
  return { g, cloth };
}

/** A flat band along some points. out: away from the head at each of them. */
function band(at: THREE.Vector3[], out: THREE.Vector3[], wide: number, cloth: THREE.Material) {
  const p: number[] = [];
  const uv: number[] = [];
  const index: number[] = [];
  const ring = [
    [-0.5, 0],
    [-0.46, 1],
    [0.46, 1],
    [0.5, 0],
    [0.46, -0.4],
    [-0.46, -0.4],
  ];
  let far = 0;
  at.forEach((a, i) => {
    v.copy(at[Math.min(at.length - 1, i + 1)])
      .sub(at[Math.max(0, i - 1)])
      .normalize();
    w.crossVectors(out[i], v).normalize();
    n.crossVectors(v, w);
    if (i) far += a.distanceTo(at[i - 1]);
    for (const [x, y] of ring) {
      p.push(
        a.x + w.x * x * wide + n.x * y * THICK,
        a.y + w.y * x * wide + n.y * y * THICK,
        a.z + w.z * x * wide + n.z * y * THICK,
      );
      uv.push(far / 0.025, (x * wide) / 0.025);
    }
  });
  const m = ring.length;
  for (let i = 0; i < at.length - 1; i++)
    for (let k = 0; k < m; k++) {
      const a = i * m + k;
      const b = i * m + ((k + 1) % m);
      index.push(a, a + m, b, b, a + m, b + m);
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return new THREE.Mesh(g, cloth);
}

interface Body {
  bones: THREE.Bone[];
  meshes: THREE.SkinnedMesh[];
  size: number;
}

export class Visor {
  private head = new THREE.Group();
  private hands: THREE.Group[] = [];
  private t = Math.random() * 60;
  private w = 0;
  /** things: headset, right, and left controller of the house. */
  constructor(body: Body, things: THREE.Object3D[], mine: (o: THREE.Object3D) => void) {
    const bone = (id: string) => body.bones.find(b => b.name === id)!;
    const head = bone('head');
    const eyes = ['eye_l', 'eye_r'].map(id => bone(id).position);
    const up = new THREE.Vector3(0, 1, 0);
    const side = eyes[0].clone().sub(eyes[1]).normalize();
    const ahead = side.clone().cross(up).normalize();
    const mid = eyes[0].clone().add(eyes[1]).multiplyScalar(0.5);
    // What the head and its hair look like, seen from the middle between the eyes: x to its left, y up, z ahead.
    const skin: number[][] = [];
    const all: number[][] = [];
    const h = body.bones.indexOf(head);
    const m4 = new THREE.Matrix4();
    for (const m of body.meshes) {
      const p = m.geometry.getAttribute('position');
      const s = m.geometry.getAttribute('skinIndex');
      const k = m.geometry.getAttribute('skinWeight');
      if (!s || !k) continue;
      m4.copy(m.skeleton.boneInverses[h]).multiply(m.bindMatrix);
      const bare = /skin/.test(name(m)) || /skin|face/.test(m.name);
      for (let i = 0; i < p.count; i++) {
        let much = 0;
        for (let j = 0; j < 4; j++) {
          const q = body.bones[s.getComponent(i, j)];
          if (q === head || q?.parent === head) much += k.getComponent(i, j);
        }
        if (much < 0.6) continue;
        v.fromBufferAttribute(p, i).applyMatrix4(m4).sub(mid);
        const at = [v.dot(side), v.dot(up), v.dot(ahead)];
        all.push(at);
        if (bare) skin.push(at);
      }
    }
    const face = (skin.length > 50 ? skin : all).filter(q => Math.abs(q[1]) < 0.03 * body.size);
    const most = (l: number[], share: number) => l.sort((a, b) => a - b)[Math.floor((l.length - 1) * share)] ?? 0.08;
    const half = most(
      face.filter(q => q[2] > -0.07 * body.size).map(q => Math.abs(q[0])),
      0.9,
    );
    const front = most(
      face.filter(q => Math.abs(q[0]) < 0.022 * body.size).map(q => q[2]),
      0.85,
    );
    const big = THREE.MathUtils.clamp((half * 2) / WIDE, 0.72, 1.45);
    const own = visor(things[0]);
    const at = new THREE.Vector3(0, 0.004 * big, front + 0.002);
    this.head.add(own.g);
    own.g.scale.setScalar(big);
    own.g.position.set(0, at.y - HIGH * big, at.z - CUSHION * big);
    this.head.position.copy(mid);
    this.head.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(side, up, ahead));
    head.add(this.head);
    if (own.cloth) {
      // How far out the head reaches in every direction around its middle, at the height of the band, and in the plane of the nose for the one over the top.
      const deep = most(
        all.filter(q => Math.abs(q[1]) < 0.04).map(q => -q[2]),
        0.97,
      );
      const c = [0, (front - deep) / 2];
      const start = [HINGE[0] * big, own.g.position.y + HINGE[1] * big, own.g.position.z + HINGE[2] * big];
      const reach = (of: number[][], x: number, y: number, a: number, wide: number) => {
        let r = 0;
        for (const q of of) {
          const b = Math.atan2(q[y] - (y === 2 ? c[1] : 0), q[x] - (x === 2 ? c[1] : 0));
          if (Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a))) < wide)
            r = Math.max(r, Math.hypot(q[x] - (x === 2 ? c[1] : 0), q[y] - (y === 2 ? c[1] : 0)));
        }
        return r;
      };
      const soft = (r: number[]) => {
        for (let k = 0; k < 3; k++)
          r = r.map((q, i) => (r[Math.max(0, i - 1)] + 2 * Math.max(q, 0.05) + r[Math.min(r.length - 1, i + 1)]) / 4);
        return r;
      };
      const level = all.filter(q => Math.abs(q[1]) < 0.028);
      const bare = skin.filter(q => Math.abs(q[1]) < 0.028);
      const from = Math.atan2(start[2] - c[1], start[0]);
      const turns = Array.from({ length: STEPS + 1 }, (_, i) => from - ((Math.PI + 2 * from) * i) / STEPS);
      const limit = Math.max(half * TIGHT, deep * 0.72);
      const r = soft(
        turns.map(
          a =>
            Math.min(reach(level.length ? level : bare, 0, 2, a, 0.12), limit + 0.03 * Math.max(0, -Math.sin(a))) +
            0.002,
        ),
      );
      const first = Math.hypot(start[0], start[2] - c[1]);
      r[0] = r[STEPS] = first;
      for (const i of [1, STEPS - 1]) r[i] = (first + r[i]) / 2;
      const p = turns.map(
        (a, i) =>
          new THREE.Vector3(
            Math.cos(a) * r[i],
            start[1] + (0.012 - start[1]) * Math.min(1, Math.sin((Math.PI * i) / STEPS) * 1.4),
            c[1] + Math.sin(a) * r[i],
          ),
      );
      const out = turns.map(a => new THREE.Vector3(Math.cos(a), 0, Math.sin(a)));
      this.head.add(band(p, out, BAND * big, own.cloth));
      const nose = all.filter(q => Math.abs(q[0]) < 0.02);
      const top = own.g.position.y + (HIGH + 0.0515) * big;
      const z0 = own.g.position.z + 0.072 * big;
      const a0 = Math.atan2(top, z0 - c[1]);
      const rear = p[STEPS / 2];
      const a1 = Math.atan2(rear.y, rear.z - c[1]) + (rear.y < 0 ? Math.PI * 2 : 0);
      const over = Array.from({ length: STEPS + 1 }, (_, i) => a0 + ((a1 - a0) * i) / STEPS);
      const q = soft(over.map(a => Math.min(reach(nose, 2, 1, a, 0.12), Math.max(half * TIGHT * 1.35, 0.1)) + 0.002));
      q[0] = Math.hypot(top, z0 - c[1]);
      q[1] = Math.max((q[0] + q[1]) / 2, q[0]);
      q[STEPS] = Math.hypot(rear.y, rear.z - c[1]);
      this.head.add(
        band(
          over.map((a, i) => new THREE.Vector3(0, Math.sin(a) * q[i], c[1] + Math.cos(a) * q[i])),
          over.map(a => new THREE.Vector3(0, Math.sin(a), Math.cos(a))),
          BAND * big,
          own.cloth,
        ),
      );
    }
    for (const [i, id] of [
      [1, 'hand_r'],
      [2, 'hand_l'],
    ] as const) {
      // the grip lies across the palm, its head beside the thumb
      const g = new THREE.Group();
      const k = i === 1 ? 1 : -1;
      const copy = things[i].clone(true);
      copy.traverse(o => {
        delete o.userData.spot;
        o.visible = true;
      });
      copy.position.set(0, -0.0195, 0.02);
      copy.quaternion.identity();
      copy.scale.setScalar(1);
      g.add(copy);
      g.position.set(k * 0.004, 0.078 * body.size, -0.036 * body.size);
      g.rotation.set(0, 0, 0);
      g.quaternion.setFromRotationMatrix(
        new THREE.Matrix4().makeBasis(
          new THREE.Vector3(0, -k, 0),
          new THREE.Vector3(0, 0, 1).multiplyScalar(1),
          new THREE.Vector3(-k, 0, 0),
        ),
      );
      g.scale.setScalar(Math.min(1, 0.55 + 0.45 * body.size));
      bone(id).add(g);
      this.hands.push(g);
    }
    for (const o of [this.head, ...this.hands])
      o.traverse(q => {
        mine(q);
        q.castShadow = !!(q as THREE.Mesh).isMesh;
        q.userData.lively = true;
      });
  }
  off() {
    for (const o of [this.head, ...this.hands]) o.removeFromParent();
  }

  /** Where a hand is on a beat, seen from its shoulder. Every beat ends on another side of the block than it began, so the way there is a cut. */
  private spot(k: number, beat: number, to: THREE.Vector3) {
    const r = (s: number) => {
      const x = Math.sin(beat * 12.9898 + s * 78.233 + k) * 43758.5453;
      return x - Math.floor(x);
    };
    const a = beat * Math.PI + (r(1) - 0.5) * 2.1;
    return to.set(-k * (0.09 + 0.05 * r(2)) + Math.sin(a) * 0.15, -0.1 + Math.cos(a) * 0.19, 0.4 - 0.05 * r(3));
  }
  /** Moves the arms. reach: brings a hand to a place, seen from the root. calm: without any cutting. */
  play(dt: number, body: Limbs, size: number, reach: (side: 'l' | 'r', at: THREE.Vector3, w: number) => void) {
    this.t += dt;
    this.w = Math.min(1, this.w + dt / 0.6);
    (['l', 'r'] as const).forEach((side, i) => {
      const k = i ? -1 : 1;
      const s = this.t * 1.55 + i * 0.5;
      const beat = Math.floor(s);
      const f = s - beat;
      const go = THREE.MathUtils.smoothstep(f, 0.38, 0.72);
      const from = this.spot(k, beat, new THREE.Vector3());
      const to = this.spot(k, beat + 1, new THREE.Vector3());
      const at = from.lerp(to, go);
      at.z += 0.07 * Math.sin(Math.PI * go);
      reach(side, at.multiplyScalar(size).add(body.at(`arm_${side}`)), this.w);
      // The hand goes on in the direction of the forearm, the thumb up, and leads the cut a little.
      const y = body
        .at(`hand_${side}`)
        .clone()
        .sub(body.at(`fore_${side}`))
        .normalize();
      y.addScaledVector(to.sub(this.spot(k, beat, v)).normalize(), 0.5 * Math.sin(Math.PI * go)).normalize();
      const z = new THREE.Vector3(k, 0.25, 0.1);
      const x = y.clone().cross(z).normalize();
      z.crossVectors(x, y);
      const way = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
      body.swing(`hand_${side}`, by.copy(none).slerp(way.multiply(body.turn(`hand_${side}`).clone().invert()), this.w));
    });
  }
}
