// The pieces of a delivery as thin slabs that share one picture. The picture is painted when somebody comes near, because most of the time nobody sees any mail.
import * as THREE from 'three/webgpu';
import { MANY, SIZES, type Piece } from '../../server/mail';
import type { Room } from '../engine/materials';
import { touch as fingers } from '../engine/controls';
import { touch } from '../engine/still';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { Flock } from '../tiles/pieces';
import { back, face, inked, label } from './paint';

/** The picture in millimeters, how many pixels each has, and where on it the plain back side, white edges, and the two notes are. */
const WIDE = 492;
const HIGH = 930;
const FINE = fingers ? 2.5 : 4.2;
const GAP = 3;
const BACK = [2, 866, 120, 60];
const NOTES = [
  [130, 866, 78, 40],
  [214, 866, 78, 40],
];
export const MATERIAL = 'paper-carton-white',
  NOTE = [0.066, 0.034];
/** A slab of one unit that lies on y = 0. u is 0 to 1 on top, 2 to 3 below, and 4 at the edges. */
function slab() {
  const g = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0);
  const uv = g.getAttribute('uv');
  for (let i = 0; i < 24; i++) {
    const side = Math.floor(i / 4);
    if (side === 3) uv.setX(i, uv.getX(i) + 2);
    else if (side !== 2) uv.setX(i, 4);
  }
  return g;
}
/** Where something is: the middle of its lower side, and how it is turned. */
export interface Pose {
  at: THREE.Vector3;
  turn: THREE.Quaternion;
}
const m4 = new THREE.Matrix4();
const s3 = new THREE.Vector3();

export class Sheet {
  pieces: Piece[] = [];
  private canvas = document.createElement('canvas');
  private picture: THREE.CanvasTexture | null = null;
  private spots: number[][] = [];
  private shown = -1;
  private coming = false;
  private worn = new Map<Room, Map<string, THREE.Material>>();
  constructor(private world: World) {}
  /** Whether there is a picture yet. */
  get painted() {
    return !!this.picture;
  }
  /** Whether it shows these pieces. */
  ready(seed: number) {
    return this.shown === seed;
  }
  /** Paints it, unless that was done. */
  async paint(seed: number, pieces: Piece[]) {
    if (this.coming || this.shown === seed) return;
    this.coming = true;
    await inked();
    const c = this.canvas;
    const first = !this.picture;
    if (first) {
      c.width = Math.round(WIDE * FINE);
      c.height = Math.round(HIGH * FINE);
    }
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.setTransform(FINE, 0, 0, FINE, 0, 0);
    g.fillStyle = '#f4f2ec';
    g.fillRect(0, 0, WIDE, HIGH);
    // The highest first, in rows
    const order = pieces.map((_, i) => i).sort((a, b) => SIZES[pieces[b].shape][1] - SIZES[pieces[a].shape][1]);
    let x = 2;
    let y = 2;
    let row = 0;
    this.spots = [];
    for (const i of order) {
      const [w, h] = SIZES[pieces[i].shape];
      if (x + w > WIDE) {
        x = 2;
        y += row + GAP;
        row = 0;
      }
      this.spots[i] = [x, y, w, h];
      x += w + GAP;
      row = Math.max(row, h);
    }
    for (const [i, p] of pieces.entries()) {
      const [px, py] = this.spots[i];
      g.save();
      g.translate(px, py);
      face(g, p, (seed % 1000) + i);
      g.restore();
      if (i % 3 === 2) await new Promise(r => setTimeout(r));
    }
    for (const [[px, py, w, h], f] of [
      [BACK, () => back(g, BACK[2], BACK[3])],
      [NOTES[0], () => label(g, 78, 40, 'Keep', '#2c5a3a')],
      [NOTES[1], () => label(g, 78, 40, 'Junk', '#8c2f22')],
    ] as [number[], () => void][]) {
      g.save();
      g.translate(px, py);
      g.beginPath();
      g.rect(0, 0, w, h);
      g.clip();
      f();
      g.restore();
    }
    if (first) {
      const t = (this.picture = new THREE.CanvasTexture(c));
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 16;
    }
    this.picture!.needsUpdate = true;
    this.pieces = pieces;
    this.shown = seed;
    this.coming = false;
    for (const all of this.worn.values()) for (const m of all.values()) touch(m);
  }
  /** Paper with this picture, in the light of a room. */
  async wear(room: Room, own: string) {
    const m = (await this.world.materials.get(MATERIAL, { atlas: null, room, own } as any)) as any;
    if (!m.userData.mail && this.picture) {
      m.userData.mail = true;
      m.colorNode = tsl.texture(this.picture, tsl.uv()).rgb.pow(1.15).mul(0.72);
      m.roughnessNode = tsl.float(0.52);
      m.needsUpdate = true;
    }
    const all = this.worn.get(room) ?? new Map();
    this.worn.set(room, all.set(own, m));
    return m as THREE.Material;
  }
  private cut([x, y, w, h]: number[]) {
    return (u: number, v: number): [number, number] => {
      const [a, b, c, d] = u >= 4 ? [BACK[0] + 2, BACK[1] + 40, 1, 1] : u >= 2 ? BACK : [x, y, w, h];
      const k = u >= 4 ? 0.5 : u >= 2 ? u - 2 : u;
      return [(a + 0.3 + k * (c - 0.6)) / WIDE, 1 - (b + 0.3 + (1 - v) * (d - 0.6)) / HIGH];
    };
  }
  piece(i: number) {
    return this.cut(this.spots[i] ?? BACK);
  }
  note(k: number) {
    return this.cut(NOTES[k]);
  }
  /** Its size in meters. */
  size(i: number): [number, number, number] {
    const p = this.pieces[i];
    const [w, h, t] = p ? SIZES[p.shape] : SIZES.letter;
    return [w / 1000, h / 1000, t / 1000];
  }
}

/** Some of the pieces in one place, as one mesh. */
export class Stack {
  readonly flock: Flock;
  get mesh() {
    return this.flock.mesh;
  }
  constructor(
    private sheet: Sheet,
    name: string,
    box: THREE.Box3,
    most = MANY,
  ) {
    this.flock = new Flock(slab(), most, name, box);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.userData.material = MATERIAL;
    this.mesh.material = new THREE.MeshBasicMaterial({ name: MATERIAL });
  }
  /** narrow: a catalog bends a little where there is not enough room. */
  put(i: number, pose: Pose | null, narrow = 1) {
    if (!pose) {
      this.flock.set(i, null);
      return;
    }
    const [w, h, t] = this.sheet.size(i);
    this.flock.set(i, m4.compose(pose.at, pose.turn, s3.set(w * narrow, t, h)), this.sheet.piece(i));
  }
  note(slot: number, k: number, pose: Pose | null, grow = 1) {
    this.flock.set(
      slot,
      pose && m4.compose(pose.at, pose.turn, s3.set(NOTE[0] * grow, 0.0004, NOTE[1] * grow)),
      this.sheet.note(k),
    );
  }
  touch() {
    touch(this.mesh.material as THREE.Material);
  }
}
