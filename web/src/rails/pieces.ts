// The things on the table: the board, wooden cars in four colors, the open cards, the two piles, and what glows below the pointer. Every kind is one shape that is written again when something moves.
import * as THREE from 'three/webgpu';
import { ANY } from '../../server/rails';
import type { Room } from '../engine/materials';
import { moved, touch } from '../engine/still';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { flat, Flock } from '../tiles/pieces';
import { BOARD, CAR } from './layout';
import { back, board, card, CARD } from './paint';

export { COLORS, NAMES } from '../tiles/pieces';
export const WIDE = 0.086,
  THICK = 0.0045,
  CARDS = 12,
  WAGONS = 180,
  GLOWS = 320,
  RINGS = 44;
/** Where the open cards, the pile of cards, the tickets, and the played cards lie, from the middle of the table. */
export const ROWS = (i: number): [number, number] => [0.431, -0.24 + i * 0.068],
  DECK: [number, number] = [0.592, -0.206],
  TICKETS: [number, number] = [0.592, -0.104],
  USED: [number, number] = [0.592, -0.002],
  LEFT = -0.155; // LEFT: where the middle of the board is
/** The paint of the cars, as light, like that of the meeples: deep, because the bright lamp over the table washes colors out. */
const PAINT = [
  [0.17, 0.001, 0.0008],
  [0, 0.012, 0.16],
  [0.36, 0.215, 0],
  [0.065, 0.0008, 0.11],
];
const COLS = 4;
const ROWS_ = 3;
const FACE = 512;

/** A little goods car: a body with soft edges on a narrower frame, lying along x. One unit is one meter. */
function wagon() {
  const s = new THREE.Shape();
  const [w, d] = CAR;
  const h = 0.0088;
  const a = w / 2;
  const r = 0.0014;
  s.moveTo(-a + r, 0.0018);
  s.lineTo(a - r, 0.0018);
  s.quadraticCurveTo(a, 0.0018, a, 0.0018 + r);
  s.lineTo(a, h - r * 1.6);
  s.quadraticCurveTo(a, h, a - r * 2, h);
  s.lineTo(-a + r * 2, h);
  s.quadraticCurveTo(-a, h, -a, h - r * 1.6);
  s.lineTo(-a, 0.0018 + r);
  s.quadraticCurveTo(-a, 0.0018, -a + r, 0.0018);
  const deep = d * 0.86;
  const body = new THREE.ExtrudeGeometry(s, {
    depth: deep - 0.0012,
    bevelEnabled: true,
    bevelThickness: 0.0006,
    bevelSize: 0.0006,
    bevelOffset: -0.0006,
    bevelSegments: 2,
    curveSegments: 4,
  }).translate(0, 0, -deep / 2 + 0.0006);
  const foot = new THREE.BoxGeometry(w * 0.82, 0.002, deep * 0.66).translate(0, 0.001, 0).toNonIndexed();
  const p: number[] = [];
  const n: number[] = [];
  for (const g of [body.index ? body.toNonIndexed() : body, foot]) {
    p.push(...g.getAttribute('position').array);
    n.push(...g.getAttribute('normal').array);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array((p.length / 3) * 2), 2));
  return g;
}
/** A card, or a pile of them, one unit thick: its picture above, and the cut paper at the sides. */
function sheet() {
  const g = new THREE.BoxGeometry(WIDE, 1, WIDE / CARD).translate(0, 0.5, 0);
  const uv = g.getAttribute('uv');
  const n = g.getAttribute('normal');
  for (let i = 0; i < uv.count; i++) if (n.getY(i) < 0.5) uv.setXY(i, -1, -1);
  return g;
}
/** Which picture a card shows: a color, 9 for the back of a card, 10 for that of a ticket. */
export const face =
  (k: number) =>
  (u: number, v: number): [number, number] => {
    const [x, y] = u < 0 ? [0.5, 0.012] : [u, 1 - v];
    return [((k % COLS) + 0.004 + x * 0.992) / COLS, 1 - (Math.floor(k / COLS) + 0.004 + y * 0.992) / ROWS_];
  };
export const tint = (who: number) => (): [number, number] => [(who + 0.5) / 4, 0.5];
const canvas = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  return { g: c.getContext('2d', { willReadFrequently: true })!, t };
};

export class Pieces {
  readonly root = new THREE.Group();
  readonly cars: Flock;
  readonly cards: Flock;
  readonly soft: Flock;
  readonly glow: Flock;
  readonly rings: Flock;
  private room: Room;
  private flocks: Flock[];
  constructor(
    private world: World,
    center: THREE.Vector3,
    readonly turn: number,
  ) {
    this.root.name = 'rails';
    this.root.position.copy(center);
    this.root.rotation.y = turn;
    this.root.visible = false;
    this.room = world.rooms.get('dining') ?? world.plan.roomOf('dining');
    const box = new THREE.Box3(new THREE.Vector3(-0.96, 0, -0.51), new THREE.Vector3(0.96, 0.3, 0.51));
    const plane = () => new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    this.cars = new Flock(wagon(), WAGONS, 'rails-cars', box);
    this.cards = new Flock(sheet(), CARDS, 'rails-cards', box);
    this.soft = new Flock(plane(), WAGONS + CARDS, 'rails-soft', box);
    this.glow = new Flock(plane(), GLOWS, 'rails-glow', box);
    this.rings = new Flock(plane(), RINGS, 'rails-rings', box);
    this.flocks = [this.cars, this.cards, this.soft, this.glow, this.rings];
  }
  async build() {
    const { world, root, room } = this;
    const { materials } = world;
    const { texture, uv, vec3 } = tsl;
    await Promise.all(
      ['40px "Suburbia Title"', '600 20px "Suburbia Text"'].map(f => document.fonts.load(f).catch(() => null)),
    );
    const wide = Math.min(3072, innerWidth < 700 ? 2048 : 3072);
    const map = canvas(wide, Math.round((wide * BOARD[1]) / BOARD[0]));
    const faces = canvas(COLS * FACE, Math.round((ROWS_ * FACE) / CARD));
    board(map.g, wide);
    await new Promise(r => setTimeout(r));
    for (let k = 0; k <= ANY + 2; k++) {
      faces.g.save();
      faces.g.translate((k % COLS) * FACE, (Math.floor(k / COLS) * FACE) / CARD);
      if (k <= ANY) card(faces.g, k, 0, 0, FACE);
      else back(faces.g, 0, 0, FACE, k === 10);
      faces.g.restore();
    }
    const wear = async (mesh: THREE.Mesh, id: string, own: string, color: any, rough: number) => {
      const m = (await materials.get(id, { atlas: null, room, own } as any)) as any;
      m.colorNode = color;
      m.roughnessNode = tsl.float(rough);
      m.needsUpdate = true;
      mesh.material = m;
      mesh.castShadow = mesh.receiveShadow = true;
      root.add(mesh);
    };
    const plate = new THREE.BoxGeometry(BOARD[0], THICK, BOARD[1]).translate(LEFT, THICK / 2, 0);
    const a = plate.getAttribute('uv');
    for (let i = 0; i < a.count; i++) if (plate.getAttribute('normal').getY(i) < 0.5) a.setXY(i, 0.002, 0.5);
    const base = new THREE.Mesh(plate);
    base.name = 'rails-board';
    base.userData.lively = true;
    const colors = new THREE.DataTexture(
      new Float32Array(PAINT.flatMap(p => [...p, 1])),
      4,
      1,
      THREE.RGBAFormat,
      THREE.FloatType,
    );
    colors.needsUpdate = true;
    await wear(base, 'paper-carton-white', 'rails-board', texture(map.t, uv()).rgb.pow(1.45).mul(0.74), 0.88);
    await wear(this.cars.mesh, 'wood-maple', 'rails-cars', texture(colors, uv()).rgb, 0.42);
    await wear(this.cards.mesh, 'paper-carton-white', 'rails-cards', texture(faces.t, uv()).rgb.pow(1.3).mul(0.8), 0.8);
    const far = uv().sub(0.5).abs();
    const edge = tsl.max(far.x, far.y).mul(2);
    const round = uv().sub(0.5).length().mul(2);
    for (const [f, color, see] of [
      [this.soft, vec3(0), tsl.smoothstep(1, 0.7, edge).mul(0.3)],
      [this.glow, vec3(1, 0.62, 0.05), tsl.smoothstep(1, 0.8, edge).mul(0.8)],
      [this.rings, vec3(1, 0.86, 0.3), tsl.smoothstep(1, 0.92, round).mul(tsl.smoothstep(0.62, 0.72, round))],
    ] as [Flock, any, any][]) {
      const m = flat(room, f.mesh.geometry, f.mesh.name, color.mul(f === this.soft ? 1 : 1.6), see);
      (f.mesh as any).material = m.material;
      root.add(f.mesh);
    }
    this.soft.mesh.renderOrder = 1;
    this.glow.mesh.renderOrder = 2;
    this.rings.mesh.renderOrder = 3;
    root.updateMatrixWorld(true);
    (world.kept.get('dining')?.group ?? world.scene).add(root);
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) world.view.include('dining', o as THREE.Mesh);
    });
  }
  /** Everybody sees the map the right way up: it is turned on the own page only. */
  face(front: boolean) {
    this.root.rotation.y = this.turn + (front ? 0 : Math.PI);
    this.root.updateMatrixWorld(true);
    this.stir(true);
  }
  /** Everything that was written since the last picture is drawn again. */
  stir(shadows: boolean) {
    this.root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) moved(o);
    });
    for (const f of this.flocks) touch(f.mesh.material as THREE.Material);
    if (shadows) this.world.sky.shadows.touch();
  }
}
