// The golden crown of whoever did a whole mile on the walker, and what glitters behind their golden shoes. Every head has another size and other hair, so a crown is made for the head it sits on.
import * as THREE from 'three/webgpu';
import { glare } from './fire';
import { tsl } from './tsl';
const {
  attribute,
  cameraProjectionMatrix,
  cameraWorldMatrix,
  float,
  screenSize,
  smoothstep,
  cameraPosition,
  uniform,
  varying,
  vec3,
  texture,
  uv,
} = tsl;

const ROUND = 120;
const POINTS = 9;
const BAND = 0.031;
const HIGH = 0.036;
const THICK = 0.0026;
const FLARE = 0.16;
const SIGN = 0.62; // steps around, points, how high the band and the points above it are, and how far it leans out toward the top. SIGN: half of the angle that the sign in front takes
const FALL = 0.85;
const G = 9.8;
const BOUNCE = 0.33; // from how high it drops, in meters, and how much of its speed is left after it hits the head
export const GOLD = new THREE.Color('#e3a52b');
const v = new THREE.Vector3();

interface Body {
  bones: THREE.Bone[];
  meshes: THREE.SkinnedMesh[];
  size: number;
}
interface Head {
  /** The crown's middle and axes, in the axes of the head's bone. */
  frame: THREE.Matrix4;
  /** Half of its width and of its length. */
  wide: number;
  long: number;
}

/** Where a crown rests: at the height where the hair is about as wide as the head, and as wide as the hair is there. */
function measure({ bones, meshes, size }: Body): Head {
  const bone = (id: string) => bones.find(b => b.name === id)!;
  const head = bone('head');
  const h = bones.indexOf(head);
  const eyes = ['eye_l', 'eye_r'].map(id => bone(id).position);
  const up = new THREE.Vector3(0, 1, 0);
  const side = eyes[0].clone().sub(eyes[1]).normalize();
  const ahead = side.clone().cross(up).normalize();
  const mid = eyes[0].clone().add(eyes[1]).multiplyScalar(0.5);
  const m4 = new THREE.Matrix4();
  const all: number[][] = [];
  for (const m of meshes) {
    const p = m.geometry.getAttribute('position');
    const s = m.geometry.getAttribute('skinIndex');
    const k = m.geometry.getAttribute('skinWeight');
    if (!s || !k) continue;
    m4.copy(m.skeleton.boneInverses[h]).multiply(m.bindMatrix);
    for (let i = 0; i < p.count; i++) {
      let much = 0;
      for (let j = 0; j < 4; j++) {
        const q = bones[s.getComponent(i, j)];
        if (q === head || q?.parent === head) much += k.getComponent(i, j);
      }
      if (much < 0.6) continue;
      v.fromBufferAttribute(p, i).applyMatrix4(m4).sub(mid);
      all.push([v.dot(side), v.dot(up), v.dot(ahead)]);
    }
  }
  const most = (l: number[], share: number) => l.sort((a, b) => a - b)[Math.floor((l.length - 1) * share)] ?? 0;
  const top = most(
    all.filter(q => Math.hypot(q[0], q[2] + 0.07 * size) < 0.07 * size).map(q => q[1]),
    0.98,
  );
  const y = top * REST;
  const lean = LEAN;
  const at = all.filter(q => Math.abs(q[1] - y - q[2] * Math.tan(lean)) < 0.014 * size);
  const wide = most(
    at.map(q => Math.abs(q[0])),
    0.93,
  );
  const front = most(
    at.filter(q => Math.abs(q[0]) < 0.05 * size).map(q => q[2]),
    0.96,
  );
  const back = most(
    at.filter(q => Math.abs(q[0]) < 0.05 * size).map(q => q[2]),
    0.04,
  );
  const z = (front + back) / 2;
  const frame = new THREE.Matrix4()
    .makeBasis(side, up, ahead)
    .setPosition(mid)
    .multiply(new THREE.Matrix4().makeTranslation(0, y + z * Math.tan(lean), z))
    .multiply(new THREE.Matrix4().makeRotationX(-lean));
  return { frame, wide: Math.max(0.05 * size, wide) + 0.001, long: Math.max(0.055 * size, (front - back) / 2) + 0.001 };
}
const REST = 0.62;
const LEAN = 0.1; // how far up between the eyes and the top of the hair it sits, and how much higher it is in front

/** How high the crown is at an angle from its front. The sign in front stays free of points at its sides. */
const rim = (a: number) => {
  const f = Math.abs((((((a / (2 * Math.PI)) * POINTS) % 1) + 1.5) % 1) - 0.5) * 2;
  return BAND + HIGH * (1 - f) ** 1.25 * (0.86 + 0.14 * Math.cos(a));
};

/** Ring, points, balls, and the plate with its words. */
function make({ wide, long }: Head, k: number) {
  const p: number[] = [];
  const index: number[] = [];
  const at = (a: number, y: number, out: number) => {
    const f = 1 + FLARE * y;
    const x = Math.sin(a) * (wide * f + out);
    const z = Math.cos(a) * (long * f + out);
    return [x, y * k, z];
  };
  // Every side has its own points, so that edges stay crisp.
  const strip = (one: (a: number) => number[], two: (a: number) => number[]) => {
    const from = p.length / 3;
    for (let i = 0; i <= ROUND; i++) {
      const a = (i / ROUND) * 2 * Math.PI;
      p.push(...one(a), ...two(a));
    }
    for (let i = 0; i < ROUND; i++) {
      const q = from + i * 2;
      index.push(q, q + 2, q + 1, q + 1, q + 2, q + 3);
    }
  };
  strip(
    a => at(a, 0, THICK),
    a => at(a, rim(a), THICK),
  );
  strip(
    a => at(a, rim(a), 0),
    a => at(a, 0, 0),
  );
  strip(
    a => at(a, rim(a), THICK),
    a => at(a, rim(a), 0),
  );
  strip(
    a => at(a, 0, 0),
    a => at(a, 0, THICK),
  );
  for (const y of [0.0025, BAND - 0.002]) {
    // two round rims along the band
    const n = 8;
    const r = 0.0026;
    const from = p.length / 3;
    for (let i = 0; i <= ROUND; i++)
      for (let j = 0; j < n; j++) {
        const b = (j / n) * 2 * Math.PI;
        p.push(...at((i / ROUND) * 2 * Math.PI, y + (Math.sin(b) * r) / k, THICK + Math.cos(b) * r));
      }
    for (let i = 0; i < ROUND; i++)
      for (let j = 0; j < n; j++) {
        const a = from + i * n + j;
        const b = from + i * n + ((j + 1) % n);
        index.push(a, a + n, b, b, a + n, b + n);
      }
  }
  for (let i = 0; i < POINTS; i++) {
    const a = (i / POINTS) * 2 * Math.PI;
    const s = new THREE.SphereGeometry(0.0058 * k, 14, 10);
    const c = at(a, rim(a) + 0.002, THICK / 2);
    const q = s.getAttribute('position');
    const from = p.length / 3;
    for (let j = 0; j < q.count; j++) p.push(q.getX(j) + c[0], q.getY(j) + c[1], q.getZ(j) + c[2]);
    index.push(...[...s.index!.array].map(j => j + from));
    s.dispose();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute(
    'uv',
    new THREE.Float32BufferAttribute(
      Array.from({ length: p.length / 3 }, (_, i) => [p[i * 3] * 5, p[i * 3 + 1] * 5 + p[i * 3 + 2] * 5]).flat(),
      2,
    ),
  );
  g.setIndex(index);
  g.computeVertexNormals();
  // The plate: a little in front of the band and as high as it needs for the words.
  const o: number[] = [];
  const u: number[] = [];
  const list: number[] = [];
  const n = 32;
  const low = 0.001;
  const tall = BAND + 0.004;
  const half = Math.min(SIGN, (0.058 * k) / wide);
  for (let i = 0; i <= n; i++) {
    const a = ((i / n) * 2 - 1) * half;
    for (const [y, q] of [
      [low, 0],
      [tall, 1],
    ]) {
      o.push(...at(a, y, THICK + 0.0045));
      u.push(i / n, q);
    }
    if (i < n) {
      const q = i * 2;
      list.push(q, q + 2, q + 1, q + 1, q + 2, q + 3);
    }
  }
  for (const [i, j] of [
    ...Array.from({ length: n }, (_, i) => [i * 2 + 1, i * 2 + 3]),
    ...Array.from({ length: n }, (_, i) => [i * 2 + 2, i * 2]),
    [n * 2, n * 2 + 1],
    [1, 0],
  ] as [number, number][]) {
    const f = o.length / 3;
    const back = (q: number) => {
      const a = ((Math.floor(q / 2) / n) * 2 - 1) * half;
      return at(a, q % 2 ? tall : low, THICK - 0.001);
    };
    o.push(...o.slice(i * 3, i * 3 + 3), ...o.slice(j * 3, j * 3 + 3), ...back(i), ...back(j));
    u.push(0, 0, 0, 0, 0, 0, 0, 0);
    list.push(f, f + 1, f + 2, f + 2, f + 1, f + 3);
  }
  const s = new THREE.BufferGeometry();
  s.setAttribute('position', new THREE.Float32BufferAttribute(o, 3));
  s.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2));
  s.setIndex(list);
  s.computeVertexNormals();
  return [g, s];
}

let words: THREE.CanvasTexture | null = null;
/** "1 MILE", white where the gold is cut away. */
function sign() {
  if (words) return words;
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 296;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.fillStyle = '#000';
  g.fillRect(0, 0, 1024, 296);
  g.strokeStyle = g.fillStyle = '#fff';
  g.lineWidth = 12;
  g.lineJoin = 'round';
  g.font = '700 236px Georgia, "Times New Roman", serif';
  g.textAlign = 'center';
  g.textBaseline = 'alphabetic';
  for (const put of ['fillText', 'strokeText'] as const) g[put]('1 MILE', 512, 231, 930);
  words = new THREE.CanvasTexture(c);
  words.anisotropy = 8;
  return words;
}
/** Two pieces of polished metal become the gold of the crown and of its plate. */
export function gild(band: any, plate: any) {
  const gold = vec3(GOLD.r, GOLD.g, GOLD.b);
  const cut = texture(sign(), uv()).r;
  band.colorNode = gold;
  plate.colorNode = gold.mul(cut.mul(0.985).oneMinus());
  plate.roughnessNode = cut.mul(0.4).add(0.27); // dark metal instead of a dark paint, which would still mirror a bright window
  return [band, plate] as THREE.Material[];
}

export class Crown {
  private head: Head;
  private k: number;
  /** Shapes whose hair is held in, and how it was before. */
  private held = new Map<THREE.BufferAttribute, ArrayLike<number>>();
  private pressed = false;
  private group = new THREE.Group();
  private high = 0;
  private speed = 0;
  private hits = 9;
  private readonly turn = (Math.random() - 0.5) * 0.5;
  /** mine: puts a piece on the layers of its wearer. */
  constructor(
    private body: Body,
    gold: THREE.Material[],
    mine: (o: THREE.Object3D) => void,
  ) {
    const head = (this.head = measure(body));
    const at = new THREE.Group();
    const k = (this.k = THREE.MathUtils.clamp(head.wide / 0.085, 0.85, 1.4));
    at.name = 'crown';
    head.frame.decompose(at.position, at.quaternion, at.scale);
    at.add(this.group);
    make(head, k).forEach((g, i) => {
      const m = new THREE.Mesh(g, gold[i]);
      m.name = i ? 'crown-sign' : 'crown-band';
      m.castShadow = true;
      m.userData.lively = true;
      this.group.add(m);
    });
    at.traverse(o => mine(o));
    body.bones.find(b => b.name === 'head')!.add(at);
    this.at = at;
    this.press(true);
  }
  private at: THREE.Group;
  /** Lets it drop onto the head from above. */
  drop() {
    this.high = FALL;
    this.speed = 0;
    this.hits = 0;
    this.press(false);
  }
  show(on: boolean) {
    if (this.at.visible === on) return;
    this.at.visible = on;
    this.press(on);
  }
  /** Hair that would stick through the ring is held in by it, as by a real one. */
  press(on: boolean) {
    this.pressed = on;
    for (const [a, was] of this.held) {
      (a.array as Float32Array).set(was);
      a.needsUpdate = true;
    }
    this.held.clear();
    if (!on) return;
    const { bones, meshes } = this.body;
    const { frame, wide, long } = this.head;
    const { k } = this;
    const h = bones.findIndex(b => b.name === 'head');
    const to = new THREE.Matrix4();
    const back = new THREE.Matrix4();
    const { smoothstep: soft } = THREE.MathUtils;
    for (const m of meshes) {
      const raw = m.geometry.getAttribute('position') as any;
      const p = raw.isInterleavedBufferAttribute ? raw.data : raw;
      const s = m.geometry.getAttribute('skinIndex');
      const w = m.geometry.getAttribute('skinWeight');
      if (!s || !w) continue;
      to.copy(frame).invert().multiply(m.skeleton.boneInverses[h]).multiply(m.bindMatrix);
      back.copy(to).invert();
      let was: ArrayLike<number> | null = null;
      for (let i = 0; i < raw.count; i++) {
        v.fromBufferAttribute(raw, i).applyMatrix4(to);
        const y = v.y / k;
        if (y < -0.014 || y > 0.09 || Math.abs(v.x) > 0.3 || Math.abs(v.z) > 0.3) continue;
        let much = 0;
        for (let j = 0; j < 4; j++) {
          const q = bones[s.getComponent(i, j)];
          if (q === bones[h] || q?.parent === bones[h]) much += w.getComponent(i, j);
        }
        if (much < 0.6) continue;
        const f = 1 + FLARE * Math.max(0, y);
        const r = Math.hypot(v.x / (wide * f - 0.0015), v.z / (long * f - 0.0015));
        if (r <= 1) continue;
        was ??= p.array.slice();
        const q = 1 - (1 - 1 / r) * soft(y, -0.014, 0) * (1 - soft(y, 0.06, 0.09));
        v.x *= q;
        v.z *= q;
        v.applyMatrix4(back);
        raw.setXYZ(i, v.x, v.y, v.z);
      }
      if (was) {
        this.held.set(p, was);
        p.needsUpdate = true;
      }
    }
  }
  /** Other clothes, and with them another copy of the same hair. */
  again() {
    this.held.clear();
    if (this.pressed) this.press(true);
  }
  off() {
    this.press(false);
    this.at.removeFromParent();
    this.at.traverse(o => {
      (o as THREE.Mesh).geometry?.dispose();
    });
  }
  /** Returns true while it moves. */
  tick(dt: number) {
    if (this.hits > 4) return false;
    this.speed -= G * dt;
    this.high += this.speed * dt;
    if (this.high <= 0) {
      this.high = 0;
      this.speed = this.hits < 3 ? -this.speed * BOUNCE : 0;
      this.hits += this.hits < 3 ? 1 : 9;
      if (!this.pressed) this.press(true);
    }
    const w = Math.min(1, this.high / 0.12);
    this.group.position.y = this.high;
    this.group.rotation.set(0.35 * this.turn * w, this.turn * 3 * Math.min(1, this.high / FALL), 0.5 * this.turn * w);
    return true;
  }
}

const MANY = 72;
const LIFE = 0.75;
const SIZE = 0.017;
/** Small stars that hang in the air for a moment. One shape for everybody, whose oldest star is used again. */
export class Sparkle {
  readonly mesh: THREE.Mesh;
  private time = uniform(0);
  private now = 0;
  private next = 0;
  private last = -9;
  private born: THREE.BufferAttribute;
  private from: THREE.BufferAttribute;
  private dues = new Map<object, number>();
  constructor(scene: THREE.Object3D) {
    const g = new THREE.BufferGeometry();
    const index: number[] = [];
    const corner: number[] = [];
    for (let i = 0; i < MANY; i++) {
      const k = i * 4;
      index.push(k, k + 1, k + 2, k, k + 2, k + 3);
      for (const [x, y] of [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ])
        corner.push(x, y);
    }
    this.from = new THREE.BufferAttribute(new Float32Array(MANY * 12), 3);
    this.born = new THREE.BufferAttribute(new Float32Array(MANY * 8).fill(-9), 2);
    this.from.setUsage(THREE.DynamicDrawUsage);
    this.born.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', this.from);
    g.setAttribute('born', this.born);
    g.setAttribute('corner', new THREE.Float32BufferAttribute(corner, 2));
    g.setIndex(index);
    const born = attribute('born', 'vec2');
    const q = attribute('corner', 'vec2');
    const own = born.y;
    const age = this.time.sub(born.x).div(LIFE).toVar();
    const alive = age.greaterThan(0).and(age.lessThan(1)).select(1, 0);
    const drift = vec3(own.mul(41).sin().mul(0.05), own.mul(0.09).add(0.05), own.mul(67).cos().mul(0.05));
    const spot = attribute('position', 'vec3').add(drift.mul(age)).toVar();
    const far = spot.sub(cameraPosition).length();
    const pixel = far.mul(2).div(cameraProjectionMatrix.element(1).y.mul(screenSize.y));
    const blink = age.mul(own.mul(7).add(9)).add(own.mul(20)).sin().mul(0.35).add(0.65);
    const light = varying(
      smoothstep(0, 0.12, age)
        .mul(smoothstep(1, 0.35, age))
        .mul(blink)
        .mul(alive),
    );
    const size = own.mul(0.6).add(0.7).mul(SIZE).max(pixel.mul(2.5)).mul(alive);
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      fog: false,
    });
    m.name = 'sparkle';
    m.positionNode = spot
      .add(cameraWorldMatrix.element(0).xyz.mul(q.x.mul(size)))
      .add(cameraWorldMatrix.element(1).xyz.mul(q.y.mul(size))) as any;
    const c = varying(q).abs();
    const round = smoothstep(1, 0.7, c.x.max(c.y));
    const star = float(0.035).div(c.x.mul(c.y).add(0.035)).mul(c.x.add(c.y).mul(0.75).oneMinus().max(0));
    const heart = smoothstep(0.3, 0, c.length());
    m.colorNode = vec3(1, 0.78, 0.36).mul(star.mul(1.1).add(heart).mul(round)).mul(light).mul(glare).mul(1.4) as any;
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.name = 'sparkle';
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.visible = false;
    this.mesh.userData.lively = true;
    scene.add(this.mesh);
  }
  /** Shoes that hurry over some meters leave a few. who: whose they are. */
  trail(who: object, feet: THREE.Vector3, far: number) {
    let due = (this.dues.get(who) ?? 0) + far;
    while (due > 0.11) {
      due -= 0.11;
      this.star(feet);
    }
    this.dues.set(who, due);
  }
  private star(p: THREE.Vector3) {
    const i = this.next;
    this.next = (i + 1) % MANY;
    const x = p.x + (Math.random() - 0.5) * 0.24;
    const y = p.y + 0.02 + Math.random() * 0.13;
    const z = p.z + (Math.random() - 0.5) * 0.24;
    const own = Math.random();
    for (let j = 0; j < 4; j++) {
      this.from.setXYZ(i * 4 + j, x, y, z);
      this.born.setXY(i * 4 + j, this.now, own);
    }
    this.from.needsUpdate = this.born.needsUpdate = true;
    this.last = this.now;
  }
  tick(dt: number) {
    this.now += dt;
    this.time.value = this.now;
    const on = this.now - this.last < LIFE;
    if (this.mesh.visible !== on) this.mesh.visible = on;
  }
}
