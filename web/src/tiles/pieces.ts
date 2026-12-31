// The things on the table: tiles of thick cardboard with a little of the table showing between them, wooden meeples, the cloth bag, and the board with the score. All tiles are one shape, and so are all
// meeples of a color, so the whole game costs a handful of draws. Whatever moves is written into those shapes again.
import * as THREE from 'three/webgpu';
import { mergeVertices, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
import { PARTS } from '../../server/steeple';
import { surfacePoint, toHouse } from '../engine/coords';
import type { Room } from '../engine/materials';
import { moved, touch } from '../engine/still';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { dice, Shapes, turned } from '../yard/shapes';
import { back, paint } from './paint';

export const COLORS = ['#e0190f', '#0f62d6', '#ffc20a', '#a21fc4'],
  NAMES = ['Red', 'Blue', 'Yellow', 'Purple'],
  THICK = 0.082,
  STONES = 50,
  DEPTH = 0.5; // THICK: of a tile, as a part of its width. DEPTH: of a meeple, as a part of its height
const COLS = 6;
const ROWS = 5;
const FACE = 512;
const NOWHERE = new THREE.Matrix4().makeScale(0, 0, 0);

/** The paint of the meeples, as light: deep, because the bright lamp over the table washes colors out. */
const PAINT = [
  [0.15, 0.0005, 0.0004],
  [0, 0.009, 0.14],
  [0.34, 0.205, 0],
  [0.055, 0.0005, 0.095],
];

/** Many copies of one shape in one mesh. */
export class Flock {
  readonly mesh: THREE.Mesh;
  private base: THREE.BufferGeometry;
  private p: THREE.BufferAttribute;
  private n: THREE.BufferAttribute;
  private uv: THREE.BufferAttribute;
  private v = new THREE.Vector3();
  private turn = new THREE.Matrix3();
  constructor(
    base: THREE.BufferGeometry,
    readonly most: number,
    name: string,
    box: THREE.Box3,
  ) {
    this.base = base.index ? base : base;
    const c = base.getAttribute('position').count;
    const g = new THREE.BufferGeometry();
    const ix = base.index ? Array.from(base.index.array) : Array.from({ length: c }, (_, i) => i);
    this.p = new THREE.BufferAttribute(new Float32Array(c * most * 3), 3);
    this.n = new THREE.BufferAttribute(new Float32Array(c * most * 3), 3);
    this.uv = new THREE.BufferAttribute(new Float32Array(c * most * 2), 2);
    g.setAttribute('position', this.p);
    g.setAttribute('normal', this.n);
    g.setAttribute('uv', this.uv);
    const all = new Uint32Array(ix.length * most);
    for (let k = 0; k < most; k++) for (let i = 0; i < ix.length; i++) all[k * ix.length + i] = ix[i] + k * c;
    g.setIndex(new THREE.BufferAttribute(all, 1));
    g.computeBoundingBox = () => {
      g.boundingBox = box.clone();
    };
    g.computeBoundingSphere = () => {
      g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    };
    g.computeBoundingBox();
    g.computeBoundingSphere();
    this.mesh = new THREE.Mesh(g);
    this.mesh.name = name;
    this.mesh.userData.lively = true;
    for (let k = 0; k < most; k++) this.set(k, NOWHERE);
  }
  set(k: number, m: THREE.Matrix4 | null, look?: (u: number, v: number) => [number, number]) {
    const a = this.base.getAttribute('position');
    const b = this.base.getAttribute('normal');
    const t = this.base.getAttribute('uv');
    const c = a.count;
    const { v } = this;
    m ??= NOWHERE;
    if (m !== NOWHERE) this.turn.getNormalMatrix(m);
    for (let i = 0; i < c; i++) {
      v.fromBufferAttribute(a, i).applyMatrix4(m);
      this.p.setXYZ(k * c + i, v.x, v.y, v.z);
      if (m !== NOWHERE) {
        v.fromBufferAttribute(b, i).applyMatrix3(this.turn).normalize();
        this.n.setXYZ(k * c + i, v.x, v.y, v.z);
      }
      if (look) {
        const [x, y] = look(t.getX(i), t.getY(i));
        this.uv.setXY(k * c + i, x, y);
      }
    }
    this.p.needsUpdate = this.n.needsUpdate = true;
    if (look) this.uv.needsUpdate = true;
  }
}

/** How a tile lies: nobody lays them perfectly straight. A little to the side, and a little turned. */
export const askew = (x: number, y: number): [number, number, number] => {
  const n = (k: number) => {
    const v = Math.sin(x * 127.1 + y * 311.7 + k * 74.7) * 43758.5;
    return (v - Math.floor(v)) * 2 - 1;
  };
  return [n(1) * 0.005, n(2) * 0.005, n(3) * 0.009];
};
const HALF = 0.479;
const ROUND = 0.022;
const CORNER = 0.03; // of a tile: half its width, so that the table shows between two of them, how far the edge is rounded, and the corners
/** A tile of one unit, lying on y = 0: thick cardboard, cut out by a press that rounds its upper edge. u is 0 to 1 on top, 2 to 3 below, and 4 to 5 at the sides, where the layers of the cardboard show. */
function card() {
  const p: number[] = [];
  const n: number[] = [];
  const uv: number[] = [];
  const ix: number[] = [];
  const S = 4;
  const around = 4 * (S + 1);
  const spots = Array.from({ length: around }, (_, i) => {
    const c = Math.floor(i / (S + 1));
    const a = ((c + (i % (S + 1)) / S) * Math.PI) / 2;
    return { x: [1, -1, -1, 1][c], z: [1, 1, -1, -1][c], c: Math.cos(a), s: Math.sin(a) };
  });
  const ring = (inset: number, y: number, up: number, side: boolean) => {
    const at = p.length / 3;
    const k = HALF - CORNER;
    const r = CORNER - inset;
    const flat = Math.sqrt(1 - up * up);
    spots.forEach((q, i) => {
      const x = q.x * k + q.c * r;
      const z = q.z * k + q.s * r;
      p.push(x, y, z);
      n.push(q.c * flat, up, q.s * flat);
      if (side) uv.push(4 + i / around, 1 - y / THICK);
      else uv.push(0.5 + x, 0.5 + z);
    });
    return at;
  };
  const join = (a: number, b: number) => {
    for (let i = 0; i < around; i++) {
      const j = (i + 1) % around;
      ix.push(a + i, b + i, b + j, a + i, b + j, a + j);
    }
  };
  const low = ring(0.006, 0, -0.5, true);
  const foot = ring(0, 0.006, 0, true);
  const neck = ring(0, THICK - ROUND, 0, true);
  join(low, foot);
  join(foot, neck);
  let last = ring(0, THICK - ROUND, 0.05, false);
  for (const t of [0.33, 0.66, 1]) {
    const a = (t * Math.PI) / 2;
    const next = ring(ROUND * (1 - Math.cos(a)), THICK - ROUND * (1 - Math.sin(a)), Math.min(1, Math.sin(a)), false);
    join(last, next);
    last = next;
  }
  for (let i = 1; i < around - 1; i++) ix.push(last, last + i + 1, last + i);
  const base = p.length / 3;
  spots.forEach(q => {
    const x = q.x * (HALF - CORNER) + q.c * (CORNER - 0.006);
    const z = q.z * (HALF - CORNER) + q.s * (CORNER - 0.006);
    p.push(x, 0, z);
    n.push(0, -1, 0);
    uv.push(2.5 + x, 0.5 + z);
  });
  for (let i = 1; i < around - 1; i++) ix.push(base, base + i, base + i + 1);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(ix);
  return g;
}
/** Where the picture of a tile lies in the sheet with all of them. */
export const cut =
  (kind: number) =>
  (u: number, v: number): [number, number] => {
    const k = u >= 4 ? 29 : u >= 2 ? 28 : kind;
    const x = u >= 4 ? u - 4 : u >= 2 ? u - 2 : u;
    const y = v;
    return [((k % COLS) + 0.004 + x * 0.992) / COLS, 1 - (Math.floor(k / COLS) + 0.004 + y * 0.992) / ROWS];
  };

/** Half of a meeple's outline, from between the legs up to the top of the head. One unit high. */
export const BODY: [number, number][] = [
  [0, 0.27],
  [0.035, 0.255],
  [0.075, 0.16],
  [0.105, 0.035],
  [0.14, 0],
  [0.33, 0],
  [0.365, 0.03],
  [0.36, 0.08],
  [0.295, 0.25],
  [0.255, 0.39],
  [0.265, 0.435],
  [0.32, 0.445],
  [0.41, 0.43],
  [0.455, 0.455],
  [0.465, 0.51],
  [0.435, 0.56],
  [0.33, 0.62],
  [0.2, 0.675],
  [0.145, 0.705],
  [0.15, 0.735],
  [0.185, 0.79],
  [0.192, 0.85],
  [0.17, 0.92],
  [0.12, 0.972],
  [0.06, 0.995],
  [0, 1],
];
/** A meeple: a little flat person of wood with a round head, open arms, and two legs, with soft edges. */
export function meeple() {
  const all = [
    ...BODY,
    ...BODY.slice(1, -1)
      .reverse()
      .map(([x, y]): [number, number] => [-x, y]),
  ];
  const curve = new THREE.CatmullRomCurve3(
    all.map(([x, y]) => new THREE.Vector3(x, y, 0)),
    true,
    'centripetal',
  );
  const shape = new THREE.Shape(
    curve
      .getPoints(64)
      .slice(0, -1)
      .map(q => new THREE.Vector2(q.x, q.y)),
  );
  const soft = 0.022;
  const g = new THREE.ExtrudeGeometry(shape, {
    depth: DEPTH - 2 * soft,
    bevelEnabled: true,
    bevelThickness: soft,
    bevelSize: soft,
    bevelOffset: -soft,
    bevelSegments: 2,
    steps: 1,
  });
  g.translate(0, 0, soft - DEPTH / 2);
  const t = g.getAttribute('uv');
  const p = g.getAttribute('position');
  for (let i = 0; i < t.count; i++) t.setXY(i, (p.getX(i) + p.getZ(i) * 0.83) * 0.5, p.getY(i) * 0.5);
  return mergeVertices(toCreasedNormals(g, 0.6)); // the grain of the wood runs from the feet to the head
}

/** A flat picture that lies on the table in the light of the room. */
export function flat(room: Room, geometry: THREE.BufferGeometry, name: string, color: any, opacity: any) {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  m.name = name;
  m.toneMapped = false;
  m.colorNode = color.mul(room.volume.irradiance(toHouse(surfacePoint), toHouse(tsl.normalWorldGeometry)).div(Math.PI));
  m.opacityNode = opacity;
  const mesh = new THREE.Mesh(geometry, m);
  mesh.name = name;
  mesh.userData.lively = true;
  return mesh;
}
const canvas = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  return { g: c.getContext('2d', { willReadFrequently: true })!, t };
};

/** Where a stone of the score board is, from its middle: a path that winds from the lower left to the top, ten in a row. */
export const stone = (n: number): [number, number] => {
  const k = ((n % STONES) + STONES) % STONES;
  const row = Math.floor(k / 5);
  const col = k % 5;
  return [((row % 2 ? 4 - col : col) - 2) * 0.041, (4.5 - row) * 0.041];
};
const SCORE = [0.235, 0.435];

export class Pieces {
  readonly root = new THREE.Group();
  readonly tiles: Flock;
  readonly folk: Flock[];
  readonly soft: Flock;
  readonly marks: Flock;
  readonly spots: Flock;
  private room: Room;
  readonly bag = new THREE.Group();
  constructor(
    private world: World,
    center: THREE.Vector3,
    turn: number,
  ) {
    this.root.name = 'steeple';
    this.root.position.copy(center);
    this.root.rotation.y = turn;
    this.root.visible = false;
    this.room = world.rooms.get('dining') ?? world.plan.roomOf('dining');
    const box = new THREE.Box3(new THREE.Vector3(-0.96, 0, -0.51), new THREE.Vector3(0.96, 0.4, 0.51));
    this.tiles = new Flock(card(), 74, 'steeple-tiles', box);
    this.folk = COLORS.map((_, i) => new Flock(meeple(), 8, `steeple-folk-${i}`, box));
    const sheet = () => new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    this.soft = new Flock(sheet(), 74 + 64, 'steeple-soft', box);
    this.marks = new Flock(sheet(), 160, 'steeple-marks', box);
    this.spots = new Flock(sheet(), 12, 'steeple-spots', box);
  }
  async build() {
    const { world, root, room } = this;
    const { materials } = world;
    const sheet = canvas(COLS * FACE, ROWS * FACE);
    const grain = canvas(512, 512);
    const { texture, uv, vec3 } = tsl;
    for (let k = 0; k < PARTS.length; k++) {
      paint(sheet.g, k, (k % COLS) * FACE, Math.floor(k / COLS) * FACE, FACE);
      if (k % 3 === 2) await new Promise(r => setTimeout(r));
    }
    back(sheet.g, (28 % COLS) * FACE, 4 * FACE, FACE);
    layers(sheet.g, (29 % COLS) * FACE, 4 * FACE, FACE);
    fibers(grain.g);
    grain.t.wrapS = grain.t.wrapT = THREE.RepeatWrapping;
    grain.t.colorSpace = THREE.NoColorSpace;
    const wear = async (
      mesh: THREE.Mesh,
      id: string,
      own: string,
      color?: any,
      onto: THREE.Object3D = root,
      matt = false,
    ) => {
      const m = (await materials.get(id, { atlas: null, room, ...(color && { own }) } as any)) as any;
      if (color) {
        const wood = id === 'wood-maple' ? texture(grain.t, uv()).r : null;
        m.colorNode = wood ? color.mul(wood.mul(1.5)).add(wood.mul(0.006)) : color;
        if (matt) m.roughnessNode = wood ? wood.mul(-0.3).add(0.78) : tsl.float(0.85);
        m.needsUpdate = true;
      }
      mesh.material = m;
      mesh.castShadow = mesh.receiveShadow = true;
      onto.add(mesh);
    };
    const rgb = (c: string) => {
      const q = new THREE.Color(c);
      return vec3(q.r, q.g, q.b);
    };
    await wear(
      this.tiles.mesh,
      'paper-carton-white',
      'steeple-tiles',
      texture(sheet.t, uv()).rgb.pow(1.2).mul(0.7),
      root,
      true,
    );
    await Promise.all(
      this.folk.map((f, i) =>
        wear(f.mesh, 'wood-maple', `steeple-folk-${i}`, vec3(PAINT[i][0], PAINT[i][1], PAINT[i][2]), root, true),
      ),
    );
    // The bag stands at the right end of the table, drawn shut with a cord, and the score lies at the left end
    const r = dice(5);
    const cloth = turned(
      [
        [0, 0],
        [0.047, 0.001],
        [0.058, 0.01],
        [0.061, 0.03],
        [0.055, 0.056],
        [0.034, 0.078],
        [0.019, 0.088],
        [0.017, 0.093],
        [0.023, 0.101],
        [0.031, 0.113],
        [0.027, 0.112],
        [0.012, 0.098],
        [0, 0.094],
      ],
      44,
    );
    const p = cloth.getAttribute('position');
    const wave = Array.from({ length: 5 }, () => r() * 6.28);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const y = p.getY(i);
      const z = p.getZ(i);
      const a = Math.atan2(z, x);
      const k =
        1 +
        0.035 * Math.sin(a * 5 + wave[0] + y * 30) +
        Math.min(1, y / 0.09) * 0.1 * Math.sin(a * 11 + wave[1]) +
        0.025 * Math.sin(a * 3 + wave[2]);
      p.setXYZ(i, x * k, y, z * k * 0.9);
    }
    cloth.computeVertexNormals();
    const weave = cloth.getAttribute('uv');
    for (let i = 0; i < weave.count; i++) weave.setXY(i, weave.getX(i) * 3, weave.getY(i) * 3);
    const cord = new THREE.TorusGeometry(0.0195, 0.0021, 8, 30).rotateX(Math.PI / 2).translate(0, 0.0905, 0);
    const sack = new Shapes().add('cloth-canvas-natural', cloth).add('cloth-duck-red', cord).group('steeple-bag');
    this.bag.add(...sack.children);
    this.bag.position.set(0.8, 0, -0.34);
    root.add(this.bag);
    await Promise.all(
      (this.bag.children as THREE.Mesh[]).map(m => wear(m, m.userData.material, '', undefined, this.bag)),
    );
    const board = canvas(564, 1044);
    const plate = new THREE.BoxGeometry(SCORE[0], 0.004, SCORE[1]).translate(0, 0.002, 0);
    const a = plate.getAttribute('uv');
    score(board.g);
    for (let i = 0; i < a.count; i++) if (plate.getAttribute('normal').getY(i) < 0.5) a.setXY(i, 0.01, 0.01);
    const track = new THREE.Mesh(plate);
    track.name = 'steeple-score';
    track.userData.lively = true;
    track.position.set(-0.81, 0, 0);
    await wear(track, 'paper-carton-white', 'steeple-score', texture(board.t, uv()).rgb);
    // Soft dark rims below things, the places where a tile fits, and where a meeple can stand
    const far = uv().sub(0.5).abs();
    const edge = tsl.max(far.x, far.y).mul(2);
    const round = uv().sub(0.5).length().mul(2);
    this.soft.mesh.renderOrder = -1;
    for (const [f, color, see] of [
      [this.soft, vec3(0), tsl.smoothstep(1, 0.8, edge).mul(0.2)],
      [
        this.marks,
        rgb('#f6ecd2'),
        tsl
          .smoothstep(0.86, 0.9, edge)
          .mul(tsl.smoothstep(0.99, 0.96, edge))
          .mul(0.85)
          .add(tsl.smoothstep(0.92, 0.9, edge).mul(0.13)),
      ],
      [
        this.spots,
        rgb('#fffbe8'),
        tsl.smoothstep(1, 0.92, round).mul(tsl.smoothstep(0.6, 0.7, round).mul(0.6).add(0.38)),
      ],
    ] as [Flock, any, any][]) {
      const m = flat(room, f.mesh.geometry, f.mesh.name, color, see);
      (f.mesh as any).material = m.material;
      root.add(f.mesh);
    }
    this.marks.mesh.renderOrder = 1;
    this.spots.mesh.renderOrder = 2;
    root.updateMatrixWorld(true);
    (world.kept.get('dining')?.group ?? world.scene).add(root);
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) world.view.include('dining', o as THREE.Mesh);
    });
  }
  /** Everything that was written since the last picture is drawn again. */
  stir(shadows: boolean) {
    this.root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) moved(o);
    });
    for (const f of [this.tiles, ...this.folk, this.soft, this.marks, this.spots])
      touch(f.mesh.material as THREE.Material);
    if (shadows) this.world.sky.shadows.touch();
  }
}
/** The cut side of the cardboard: gray board between two sheets of paper, with the fibers of its layers. */
function layers(g: CanvasRenderingContext2D, x: number, y: number, size: number) {
  const r = dice(31);
  g.fillStyle = '#b39c7a';
  g.fillRect(x, y, size, size);
  for (let i = 0; i < 26; i++) {
    g.fillStyle = i % 2 ? `rgb(120 98 70 / ${15 + r() * 30}%)` : `rgb(214 194 158 / ${15 + r() * 30}%)`;
    g.fillRect(x, y + ((i + r() * 0.6) * size) / 26, size, size / 40);
  }
  for (let i = 0; i < 700; i++) {
    g.fillStyle = r() < 0.5 ? 'rgb(96 78 54 / 30%)' : 'rgb(226 208 174 / 35%)';
    g.fillRect(x + r() * size, y + r() * size, 4 + r() * 12, 2);
  }
  g.fillStyle = '#e6dabd';
  g.fillRect(x, y, size, size * 0.06);
  g.fillStyle = '#5a6150';
  g.fillRect(x, y + size * 0.95, size, size * 0.05);
}
/** Stained wood: the stain sinks deeper into the soft bands of each year, and into the short pores between them. White is where it is thinnest. */
function fibers(g: CanvasRenderingContext2D) {
  const r = dice(17);
  const N = 512;
  g.fillStyle = '#a4a4a4';
  g.fillRect(0, 0, N, N);
  const wave = (x: number, y: number) =>
    x + Math.sin((y / N) * Math.PI * 2 + x * 0.013) * 9 + Math.sin((y / N) * Math.PI * 4 + 1) * 3;
  const way = (x: number) => {
    g.beginPath();
    for (let y = 0; y <= N; y += 16) g.lineTo(wave(x, y), y);
    g.stroke();
  };
  for (let x = -20; x < N + 20; x += 13 + r() * 22) {
    const w = 5 + r() * 10;
    for (let k = 0; k < 5; k++) {
      g.strokeStyle = `rgb(58 58 58 / ${9 + r() * 7}%)`;
      g.lineWidth = w * (1 - k / 5);
      way(x + k * 0.8);
    }
    g.strokeStyle = 'rgb(226 226 226 / 26%)';
    g.lineWidth = 2 + r() * 3;
    way(x + w);
  }
  for (let i = 0; i < 260; i++) {
    g.strokeStyle = `rgb(${r() < 0.6 ? '40 40 40' : '232 232 232'} / ${8 + r() * 16}%)`;
    g.lineWidth = 0.8 + r();
    way(r() * N);
  }
  for (let i = 0; i < 900; i++) {
    const x = r() * N;
    const y = r() * N;
    g.strokeStyle = `rgb(24 24 24 / ${25 + r() * 30}%)`;
    g.lineWidth = 1 + r() * 0.8;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + 1, y + 8 + r() * 22);
    g.stroke();
  }
}
/** The board with the score: fifty stepping stones up a hill. */
function score(g: CanvasRenderingContext2D) {
  const W = 564;
  const H = 1044;
  const K = W / SCORE[0];
  const at = (n: number): [number, number] => {
    const [x, y] = stone(n);
    return [W / 2 + x * K, H / 2 + y * K];
  };
  const r = dice(9);
  g.fillStyle = '#b9b48e';
  g.fillRect(0, 0, W, H);
  for (let i = 0; i < 500; i++) {
    g.fillStyle = r() < 0.5 ? 'rgb(84 67 47 / 16%)' : 'rgb(214 204 166 / 45%)';
    g.fillRect(r() * W, r() * H, 3, 9);
  }
  g.strokeStyle = '#54432f';
  g.lineWidth = 36;
  g.lineJoin = g.lineCap = 'round';
  g.beginPath();
  for (let n = 0; n < STONES; n++) {
    const [x, y] = at(n);
    if (n) g.lineTo(x, y);
    else g.moveTo(x, y);
  }
  g.stroke();
  g.strokeStyle = '#e2d6b8';
  g.lineWidth = 29;
  g.stroke();
  for (let n = 0; n < STONES; n++) {
    const [x, y] = at(n);
    const five = n % 5 === 0;
    g.fillStyle = five ? '#c79a7b' : '#ece2c8';
    g.strokeStyle = '#3d2f20';
    g.lineWidth = 4;
    g.beginPath();
    g.arc(x, y, 34, 0, 7);
    g.fill();
    g.stroke();
    g.fillStyle = '#3d2f20';
    g.font = '30px "Suburbia Title", Georgia, serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(String(n), x, y + 2);
  }
  for (const [k, w, c] of [
    [9, 18, '#3f4a3c'],
    [24, 4, '#a5854a'],
  ] as [number, number, string][]) {
    g.strokeStyle = c;
    g.lineWidth = w;
    g.strokeRect(k, k, W - 2 * k, H - 2 * k);
  }
}
