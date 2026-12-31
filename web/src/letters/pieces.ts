// The things on the dining table: cards, red wooden cubes, a seal of wax for each player, and the velvet pouch. All cards are one shape, and so are all cubes and all seals, as in ../tiles/pieces.ts.
import * as THREE from 'three/webgpu';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { Room } from '../engine/materials';
import { moved, touch } from '../engine/still';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { flat, Flock } from '../tiles/pieces';
import { dice, turned } from '../yard/shapes';
import { back, face, H, painted, W } from './paint';

/** Real sizes in meters: a card, how thick it is, a seal, and a cube. */
export const CARD = [0.063, 0.0882],
  THICK = 0.0004,
  SEAL = 0.0125,
  CUBE = 0.0115,
  MANY = 26,
  CROSS = 0.098;
export const NAMES = ['Red', 'Blue', 'Yellow', 'Purple'],
  COLORS = ['#c4372e', '#2f67b0', '#d79a14', '#8242a3'];
const COLS = 4;
const ROWS = 3;
const SCALE = 1.024;
const WAX = [
  [0.5, 0.03, 0.025],
  [0.025, 0.11, 0.42],
  [0.68, 0.36, 0.02],
  [0.2, 0.05, 0.36],
];

/** A card that lies on y = 0 with its face up and its head toward -z. u is 0 to 1 on top, and 2 to 3 below. */
function card() {
  const [w, h] = CARD;
  const r = 0.0035;
  const p: number[] = [];
  const n: number[] = [];
  const uv: number[] = [];
  const ix: number[] = [];
  const spots: [number, number][] = [];
  for (const [cx, cz, a0] of [
    [1, 1, 0],
    [-1, 1, 1],
    [-1, -1, 2],
    [1, -1, 3],
  ])
    for (let i = 0; i <= 4; i++) {
      const a = ((a0 + i / 4) * Math.PI) / 2;
      spots.push([cx * (w / 2 - r) + Math.cos(a) * r, cz * (h / 2 - r) + Math.sin(a) * r]);
    }
  for (const [y, up] of [
    [THICK, 1],
    [0, -1],
  ]) {
    const at = p.length / 3;
    for (const [x, z] of spots) {
      p.push(x, y, z);
      n.push(0, up, 0);
      uv.push(up > 0 ? x / w + 0.5 : 2.5 - x / w, z / h + 0.5);
    }
    for (let i = 1; i < spots.length - 1; i++) ix.push(at, ...(up > 0 ? [at + i + 1, at + i] : [at + i, at + i + 1]));
  }
  const at = p.length / 3;
  for (const [x, z] of spots)
    for (const y of [THICK, 0]) {
      p.push(x, y, z);
      const l = Math.hypot(x, z);
      n.push(x / l, 0, z / l);
      uv.push(0.02, 0.5);
    }
  for (let i = 0; i < spots.length; i++) {
    const a = at + i * 2;
    const b = at + ((i + 1) % spots.length) * 2;
    ix.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(ix);
  return g;
}
/** Where a card's picture lies in the sheet with all of them. The back of all cards is number 0, and whoever may not see a card gets the back on both sides. */
export const cut =
  (kind: number) =>
  (u: number, v: number): [number, number] => {
    const k = u >= 2 ? 0 : kind;
    const x = u >= 2 ? u - 2 : u;
    return [((k % COLS) + 0.003 + x * 0.994) / COLS, 1 - (Math.floor(k / COLS) + 0.003 + v * 0.994) / ROWS];
  };
/** A blob of sealing wax, pressed flat in the middle: its rim is never quite round. */
function seal() {
  const R = SEAL;
  const g = turned(
    [
      [0, 0],
      [R * 0.97, 0],
      [R, 0.0012],
      [R * 0.95, 0.0026],
      [R * 0.8, 0.0033],
      [R * 0.66, 0.0027],
      [R * 0.6, 0.0016],
      [0, 0.0016],
    ],
    48,
  );
  const p = g.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const z = p.getZ(i);
    const a = Math.atan2(z, x);
    const out = THREE.MathUtils.smoothstep(Math.hypot(x, z) / R, 0.62, 1);
    const k = 1 + out * (0.07 * Math.sin(a * 3 + 0.7) + 0.05 * Math.sin(a * 5 + 2) + 0.03 * Math.sin(a * 8));
    p.setXYZ(i, x * k, p.getY(i), z * k);
  }
  g.computeVertexNormals();
  return g;
}

/** An outline with rounder bends: a smooth line through all points. */
const soft = (line: number[][]) =>
  new THREE.CatmullRomCurve3(
    line.map(([r, y]) => new THREE.Vector3(r, y, 0)),
    false,
    'catmullrom',
  )
    .getPoints((line.length - 1) * 4)
    .map((v): [number, number] => [Math.max(0, v.x), Math.max(0, v.y)]);
/** The pouch: soft velvet, slumped a little to one side, drawn shut with a golden cord. */
function sack() {
  const r = dice(23);
  const cloth = turned(
    soft([
      [0, 0],
      [0.041, 0.0005],
      [0.053, 0.007],
      [0.0575, 0.022],
      [0.054, 0.042],
      [0.041, 0.06],
      [0.022, 0.0735],
      [0.0155, 0.079],
      [0.0165, 0.084],
      [0.026, 0.094],
      [0.0335, 0.104],
      [0.031, 0.1035],
      [0.018, 0.09],
      [0, 0.082],
    ]),
    65,
  );
  const p = cloth.getAttribute('position');
  const a0 = r() * 6;
  const a1 = r() * 6;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    const a = Math.atan2(z, x);
    const tight = Math.exp(-(((y - 0.08) / 0.02) ** 2));
    const k =
      1 + 0.03 * Math.sin(a * 4 + a0) + (0.03 + 0.13 * tight) * Math.sin(a * 13 + a1) + 0.02 * Math.sin(a * 7 + y * 60);
    p.setXYZ(i, x * k + y * y * 0.9, y, z * k * 0.93);
  }
  cloth.computeVertexNormals();
  const t = cloth.getAttribute('uv');
  for (let i = 0; i < t.count; i++) t.setXY(i, t.getX(i) * 1.3, t.getY(i) * 0.5);
  const x = 0.0057;
  const cord: THREE.BufferGeometry[] = [0.0772, 0.0806].map(y =>
    new THREE.TorusGeometry(0.0172, 0.0014, 8, 32).rotateX(Math.PI / 2).translate(x, y, 0),
  );
  for (const s of [-1, 1])
    cord.push(
      new THREE.TubeGeometry(
        new THREE.CatmullRomCurve3(
          [
            [x + s * 0.004, 0.079, 0.0165],
            [x + s * 0.014, 0.07, 0.036],
            [x + s * 0.022, 0.034, 0.057],
            [x + s * 0.031, 0.003, 0.066],
            [x + s * 0.047, 0.0016, 0.077],
          ].map(q => new THREE.Vector3(...q)),
        ),
        26,
        0.0012,
        7,
      ),
      new THREE.SphereGeometry(0.0034, 12, 9).translate(x + s * 0.049, 0.0032, 0.079),
    );
  return { cloth, cord: mergeGeometries(cord)! };
}

/** Two strokes with a wide brush that ran a little dry toward the end. White is paint. */
function brush() {
  const c = document.createElement('canvas');
  const S = 256;
  const r = dice(31);
  c.width = c.height = S;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.fillStyle = '#000';
  g.fillRect(0, 0, S, S);
  g.lineCap = 'round';
  for (const [x0, y0, x1, y1] of [
    [42, 36, 212, 222],
    [218, 40, 38, 214],
  ]) {
    const long = Math.hypot(x1 - x0, y1 - y0);
    const nx = (y0 - y1) / long;
    const ny = (x1 - x0) / long;
    for (let i = 0; i < 46; i++) {
      const o = (i / 45 - 0.5) * 34;
      const dry = r();
      const to = dry < 0.3 ? 0.72 + r() * 0.24 : 0.96 + r() * 0.07;
      const from = r() * 0.035;
      const bend = Math.sin(i * 0.5) * 2;
      g.strokeStyle = `rgb(255 255 255 / ${0.55 + r() * 0.45})`;
      g.lineWidth = 1.4 + r() * 2.2;
      const at = (k: number): [number, number] => [x0 + (x1 - x0) * k + nx * o, y0 + (y1 - y0) * k + ny * o];
      g.beginPath();
      g.moveTo(...at(from));
      const [mx, my] = at(0.5);
      g.quadraticCurveTo(mx + nx * (7 + bend), my + ny * (7 + bend), ...at(to));
      g.stroke();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 8;
  return t;
}

export class Pieces {
  readonly root = new THREE.Group();
  readonly cards: Flock;
  readonly seals: Flock[];
  readonly cubes: Flock;
  readonly soft: Flock;
  /** Painted on the table for whoever is out. */
  readonly cross: Flock;
  private room: Room;
  readonly pouch = new THREE.Group();
  constructor(
    private world: World,
    center: THREE.Vector3,
    turn: number,
  ) {
    this.root.name = 'letters';
    this.root.position.copy(center);
    this.root.rotation.y = turn;
    this.root.visible = false;
    this.room = world.rooms.get('dining') ?? world.plan.roomOf('dining');
    const box = new THREE.Box3(new THREE.Vector3(-0.61, 0, -0.61), new THREE.Vector3(0.61, 0.4, 0.61));
    const sheet = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    this.cards = new Flock(card(), MANY, 'letters-cards', box);
    this.seals = COLORS.map((_, i) => new Flock(seal(), 1, `letters-seal-${i}`, box));
    this.cubes = new Flock(new RoundedBoxGeometry(CUBE, CUBE, CUBE, 2, 0.0012), 24, 'letters-cubes', box);
    this.soft = new Flock(sheet, MANY + 34, 'letters-soft', box);
    this.cross = new Flock(sheet, 4, 'letters-cross', box);
  }
  async build() {
    const { world, root, room } = this;
    const { texture, uv, vec3 } = tsl;
    const w = Math.round(W * SCALE);
    const h = Math.round(H * SCALE);
    const c = document.createElement('canvas');
    c.width = COLS * w;
    c.height = ROWS * h;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    await painted();
    for (let k = 0; k < 9; k++) {
      g.save();
      g.translate((k % COLS) * w, Math.floor(k / COLS) * h);
      g.scale(SCALE, SCALE);
      if (k) face(g, k);
      else back(g);
      g.restore();
      if (k % 3 === 2) await new Promise(r => setTimeout(r));
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 16;
    const wear = async (
      mesh: THREE.Mesh,
      id: string,
      own = '',
      color?: any,
      rough?: number,
      onto: THREE.Object3D = root,
    ) => {
      const m = (await world.materials.get(id, { atlas: null, room, ...(own && { own }) } as any)) as any;
      if (color) {
        m.colorNode = color;
        if (rough) m.roughnessNode = tsl.float(rough);
        m.needsUpdate = true;
      }
      mesh.material = m;
      mesh.name ||= own;
      mesh.userData.lively = true;
      mesh.castShadow = mesh.receiveShadow = true;
      onto.add(mesh);
    };
    const plain = 'paper-carton-white';
    await wear(this.cards.mesh, plain, 'letters-cards', texture(t, uv()).rgb.pow(1.2).mul(0.7), 0.5);
    await Promise.all([
      ...this.seals.map((f, i) =>
        wear(
          f.mesh,
          plain,
          `letters-seal-${i}`,
          vec3(...(WAX[i] as [number, number, number])).mul(
            tsl.mx_noise_float(tsl.positionLocal.mul(420)).mul(0.14).add(0.95),
          ),
          0.32,
        ),
      ),
      wear(
        this.cubes.mesh,
        plain,
        'letters-cubes',
        vec3(0.46, 0.022, 0.02).mul(
          tsl
            .mx_noise_float(tsl.positionLocal.mul(vec3(900, 160, 900)))
            .mul(0.16)
            .add(0.92),
        ),
        0.48,
      ),
    ]);
    // The same pouch as in the closet, see assets/game-pouch-velvet/build.py
    const { cloth, cord } = sack();
    const velvet = new THREE.Mesh(cloth);
    const gold = new THREE.Mesh(cord);
    velvet.name = 'letters-pouch';
    gold.name = 'letters-cord';
    root.add(this.pouch);
    await Promise.all([
      wear(velvet, 'velvet-red', '', undefined, undefined, this.pouch),
      wear(gold, plain, 'letters-cord', vec3(0.5, 0.29, 0.06), 0.5, this.pouch),
    ]);
    const far = uv().sub(0.5).abs();
    const edge = tsl.max(far.x, far.y).mul(2);
    (this.soft.mesh as any).material = flat(
      room,
      this.soft.mesh.geometry,
      'letters-soft',
      vec3(0, 0, 0),
      tsl.smoothstep(1, 0.72, edge).mul(0.24),
    ).material;
    this.soft.mesh.renderOrder = -1;
    root.add(this.soft.mesh);
    (this.cross.mesh as any).material = flat(
      room,
      this.cross.mesh.geometry,
      'letters-cross',
      vec3(0.62, 0.022, 0.016),
      texture(brush(), uv()).r,
    ).material;
    root.add(this.cross.mesh);
    (world.kept.get('dining')?.group ?? world.scene).add(root);
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) world.view.include('dining', o as THREE.Mesh);
    });
  }
  /** Everything that was written since the last picture is drawn again. */
  stir() {
    this.root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) moved(o);
    });
    for (const f of [this.cards, ...this.seals, this.cubes, this.soft, this.cross])
      touch(f.mesh.material as THREE.Material);
    this.world.sky.shadows.touch();
  }
}
