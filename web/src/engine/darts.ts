// A dart board to play at: take the darts, step back to the line, throw, and collect them again.
// The sight drifts, and a dart lands exactly where it was at the moment of the throw.
import * as THREE from 'three/webgpu';
import type { Contest } from './contest';

const ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]; // clockwise from the top
export const RADIUS = 0.2255,
  LINE = 2.37,
  REACH = 2.1; // a standard board, thrown at from the standard distance, in meters
const DRIFT = 0.0286; // how far the sight wanders, in radians

/** What a dart is worth, from its distance to the middle of the board: x to the right and y up, in meters. */
export function score(x: number, y: number): { points: number; name: string } {
  const r = Math.hypot(x, y) * 1000;
  const n = ORDER[Math.floor(((Math.atan2(x, y) / (2 * Math.PI) + 1) * 20 + 0.5) % 20)];
  if (r <= 6.35) return { points: 50, name: 'Bullseye!' };
  if (r <= 15.9) return { points: 25, name: 'Outer bull' };
  if (r > 170) return { points: 0, name: 'Off the board' };
  return r >= 162
    ? { points: 2 * n, name: `Double ${n}` }
    : r >= 99 && r <= 107
      ? { points: 3 * n, name: `Triple ${n}` }
      : { points: n, name: `${n}` };
}

function picture() {
  const c = document.createElement('canvas');
  const S = (c.width = c.height = 1024);
  const g = c.getContext('2d', { willReadFrequently: true })!;
  const k = S / 2 / RADIUS / 1000;
  const black = '#1d1c1b';
  const cream = '#e6d8b8';
  const red = '#b3292b';
  const green = '#1f7443';
  g.fillStyle = black;
  g.fillRect(0, 0, S, S);
  g.translate(S / 2, S / 2);
  g.strokeStyle = '#a9aaab';
  g.lineWidth = 2.2;
  const ring = (i: number, r: number, color: string) => {
    const a = ((i - 0.5) * Math.PI) / 10 - Math.PI / 2;
    g.beginPath();
    g.moveTo(0, 0);
    g.arc(0, 0, r * k, a, a + Math.PI / 10);
    g.closePath();
    g.fillStyle = color;
    g.fill();
    g.stroke();
  };
  for (let i = 0; i < 20; i++) {
    const dark = i % 2 === 0;
    ring(i, 170, dark ? red : green);
    ring(i, 162, dark ? black : cream);
    ring(i, 107, dark ? red : green);
    ring(i, 99, dark ? black : cream);
  }
  for (const [r, color] of [
    [15.9, green],
    [6.35, red],
  ] as const) {
    g.beginPath();
    g.arc(0, 0, r * k, 0, 7);
    g.fillStyle = color;
    g.fill();
    g.stroke();
  }
  g.fillStyle = '#eceae4';
  g.font = `600 ${27 * k}px system-ui, sans-serif`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  ORDER.forEach((n, i) => {
    const a = (i * Math.PI) / 10;
    g.fillText(String(n), Math.sin(a) * 197 * k, -Math.cos(a) * 197 * k);
  });
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/** A dart with its tip at the origin, pointing along +Z. */
function dart() {
  const g = new THREE.Group();
  const add = (geo: THREE.BufferGeometry, color: number, z: number) => {
    const m = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide }));
    m.position.z = -z;
    g.add(m);
  };
  const rod = (r: number, length: number) => new THREE.CylinderGeometry(r, r, length, 8).rotateX(Math.PI / 2);
  add(new THREE.CylinderGeometry(0.0012, 0.0002, 0.034, 6).rotateX(-Math.PI / 2), 0xb9bcc0, 0.017);
  add(rod(0.0036, 0.05), 0x8c8f94, 0.059);
  add(rod(0.002, 0.04), 0x2a2a2c, 0.104);
  for (const a of [0, Math.PI / 2])
    add(new THREE.PlaneGeometry(0.036, 0.036).rotateX(Math.PI / 2).rotateZ(a + Math.PI / 4), 0xb3292b, 0.136);
  return g;
}

const BACK = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
const TURN = new THREE.Quaternion();
const smooth = (x: number) => {
  const k = Math.min(1, Math.max(0, x));
  return k * k * (3 - 2 * k);
};

/** face: the middle of the board. way: where it looks. sheet, parts: the cloth behind it, and the cabinet with its doors. */
export interface DartConfig {
  item: string;
  room: string;
  face: number[];
  way: number[];
  floor: number;
  darts: string[];
  sheet: string[];
  parts: string[];
  chunk?: string;
}

export interface DartSpot {
  name: string;
  item?: string;
  distance: number;
  action?: string;
  use?: () => void;
  far?: boolean;
  note?: string;
  lean?: boolean;
  also?: { label: string; use: () => void };
} // lean: the view moves in a little to aim. also: the second thing on offer
interface Place {
  face: THREE.Vector3;
  turn: number;
  floor: number; // middle of the board's front, which way it faces, and the floor below
  items: string[]; // what catches darts: the cabinet, its doors, and the sheet behind it
  rack: THREE.Object3D;
  isOpen: () => boolean; // the door that carries the darts
  /** Real darts and a real board, instead of the plain ones made here. Tips at the origin, pointing along +Z. */
  darts?: THREE.Object3D[];
  /** The visitor's hand around a dart, with the same origin as the dart but pointing along -Z. */
  hand?: THREE.Object3D;
  /** Called after a throw has landed, with how it went. */
  landed?: (at: THREE.Vector3, stuck: boolean) => void;
  hit: (ray: THREE.Ray, far: number) => { item?: string; distance: number } | null;
}

export class Darts {
  /** rest: in the rack. out: in the hand, in the air, or in the board. */
  state: 'rest' | 'out' = 'rest';
  left = 3;
  landed: { points: number; name: string }[] = [];
  /** The games for one or two, where there are any. stopped: the turn is over, even with darts in the hand. */
  contest: Contest | null = null;
  stopped = false;
  readonly darts: THREE.Object3D[];
  private racked: { parent: THREE.Object3D; at: THREE.Vector3; turn: THREE.Quaternion }[] | null = null;
  private flight: {
    dart: THREE.Object3D;
    from: THREE.Vector3;
    to: THREE.Vector3;
    t: number;
    time: number;
    result: { points: number; name: string };
    falls: boolean;
  } | null = null;
  private line: THREE.Mesh;
  private board: THREE.Mesh;
  private time = 0;
  private walked = 0;
  private last = new THREE.Vector3();
  readonly toBoard: THREE.Matrix4;
  readonly fromBoard: THREE.Matrix4;
  private thrown = 1; // seconds since the last throw

  constructor(
    private scene: THREE.Scene,
    public camera: THREE.PerspectiveCamera,
    private place: Place,
    private calm: boolean,
  ) {
    this.darts = place.darts ?? [dart(), dart(), dart()];
    if (place.darts)
      this.racked = place.darts.map(d => ({ parent: d.parent!, at: d.position.clone(), turn: d.quaternion.clone() }));
    this.board = new THREE.Mesh(
      new THREE.CircleGeometry(RADIUS, 72),
      new THREE.MeshLambertMaterial({ map: picture() }),
    );
    this.board.position.copy(place.face);
    this.board.rotation.y = place.turn;
    this.board.updateMatrixWorld();
    this.fromBoard = this.board.matrixWorld.clone();
    this.toBoard = this.fromBoard.clone().invert();
    const out = this.out();
    this.line = new THREE.Mesh(
      new THREE.PlaneGeometry(0.61, 0.038).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: 0xf4f1ea }),
    );
    this.line.position
      .copy(place.face)
      .addScaledVector(out, LINE)
      .setY(place.floor + 0.004);
    this.line.rotation.y = place.turn;
    this.line.visible = false;
    this.board.visible = !place.darts;
    scene.add(this.board, this.line);
    if (!place.darts) scene.add(...this.darts);
    this.rest();
  }

  private out() {
    return new THREE.Vector3(Math.sin(this.place.turn), 0, Math.cos(this.place.turn));
  }
  get holding() {
    return this.state === 'out' && this.left > 0 && !this.stopped;
  }
  get ground() {
    return this.place.floor;
  }
  get total() {
    return this.landed.reduce((s, d) => s + d.points, 0);
  }

  /** Out of the rack, for somebody else who throws. */
  free(d: THREE.Object3D) {
    if (this.racked) this.scene.attach(d);
  }
  take() {
    if (this.racked) for (const d of this.darts) this.scene.attach(d);
    this.state = 'out';
    this.left = 3;
    this.landed = [];
    this.flight = null;
    this.stopped = false;
    this.last.copy(this.camera.position);
  }
  rest() {
    this.racked?.forEach((r, i) => {
      const d = this.darts[i];
      r.parent.add(d);
      d.position.copy(r.at);
      d.quaternion.copy(r.turn);
      d.visible = true;
    });
    this.state = 'rest';
    this.left = 3;
    this.landed = [];
    this.flight = null;
    this.stopped = false;
  }

  /** Where the sight is now, away from the middle of the view: to the right and up, in radians. */
  sight(t = this.time): [number, number] {
    return this.calm
      ? [0, 0]
      : [
          DRIFT * (Math.sin(t * 1.7) + 0.6 * Math.sin(t * 2.9 + 1)),
          DRIFT * (Math.sin(t * 1.3 + 2) + 0.6 * Math.sin(t * 3.3)),
        ];
  }

  private ray(x: number, y: number) {
    const c = this.camera;
    c.updateMatrixWorld();
    return new THREE.Ray(
      new THREE.Vector3().setFromMatrixPosition(c.matrixWorld),
      new THREE.Vector3(Math.tan(x), Math.tan(y), -1).transformDirection(c.matrixWorld),
    );
  }
  private hand(i = 0) {
    const step = this.calm ? 0 : Math.sin((this.walked / 0.78) * Math.PI) * 0.006;
    const real = !!this.place.hand?.children.length;
    const v = real
      ? new THREE.Vector3(0.13 + step, -0.11 - Math.abs(step), -0.5)
      : new THREE.Vector3(0.18 + i * 0.024 + step, -0.17 - i * 0.026 - Math.abs(step), -0.5 + i * 0.03);
    v.z *= Math.tan(0.611) / Math.tan((this.camera.fov * Math.PI) / 360);
    return v;
  } // stays the same size while the view leans in

  throw() {
    if (!this.holding || this.flight) return;
    this.send(this.ray(...this.sight()));
  }

  /** Lets one dart go along this line. */
  send(ray: THREE.Ray) {
    const { place } = this;
    const local = ray.clone().applyMatrix4(this.toBoard);
    const k = -local.origin.z / local.direction.z;
    const on = local.at(k, new THREE.Vector3());
    const to = new THREE.Vector3();
    let result = { points: 0, name: 'Off the board' };
    let falls = false;
    if (k > 0 && Math.hypot(on.x, on.y) < RADIUS) {
      result = score(on.x, on.y);
      ray.at(k, to);
    } else {
      const h = place.hit(ray, 12);
      ray.at(h?.distance ?? 6, to);
      falls = !h?.item || !place.items.includes(h.item);
      if (falls) result.name = 'Missed';
    } // only cloth, wood, and the board hold a dart
    this.left--;
    this.thrown = 0;
    const from = this.camera.localToWorld(this.hand());
    this.flight = {
      dart: this.darts[2 - this.left],
      from,
      to,
      t: 0,
      time: 0.14 + from.distanceTo(to) * 0.11,
      result,
      falls,
    };
  }

  update(dt: number) {
    this.time += dt;
    const c = this.camera;
    const step = Math.hypot(c.position.x - this.last.x, c.position.z - this.last.z);
    if (step < 0.5) this.walked += step;
    this.last.copy(c.position);
    const open = this.place.isOpen();
    this.line.visible = this.state === 'out';
    c.updateMatrixWorld();
    this.thrown += dt;
    this.wave(c);
    this.darts.forEach((d, i) => {
      if (this.state === 'rest') {
        if (this.racked) return;
        d.visible = open;
        this.place.rack.updateMatrixWorld();
        d.position.copy(this.place.rack.localToWorld(new THREE.Vector3(-0.09 - i * 0.045, 0.2, -0.026)));
        d.rotation.set(Math.PI / 2, 0, 0);
      } else if (i >= 3 - this.left) {
        const n = i - (3 - this.left);
        const real = this.place.hand;
        if (real?.children.length) {
          d.visible = n === 0 && this.thrown > 0.45;
          d.position.copy(real.position);
          d.quaternion.copy(real.quaternion).multiply(BACK);
          return;
        }
        d.visible = true;
        d.position.copy(c.localToWorld(this.hand(n)));
        d.lookAt(c.localToWorld(this.hand(n).add(new THREE.Vector3(-0.12, 0.09, -1))));
      }
    });
    const f = this.flight;
    if (!f) return;
    f.t += dt;
    const rise = (9.81 * f.time * f.time) / 8;
    const at = (k: number) =>
      f.from
        .clone()
        .lerp(f.to, k)
        .setY(f.from.y + (f.to.y - f.from.y) * k + 4 * rise * k * (1 - k));
    const k = Math.min(1, f.t / f.time);
    const before = at(Math.max(0, k - 0.02));
    const now = at(k);
    const way = now.clone().sub(before).normalize();
    if (k < 1 || !f.falls) {
      if (k > 0.02) {
        f.dart.position.copy(now);
        if (k === 1) f.dart.position.addScaledVector(way, 0.012);
        f.dart.lookAt(f.dart.position.clone().add(way));
      }
      if (k < 1) return;
    } else {
      // it bounces off and drops to the floor
      const s = f.t - f.time;
      const drop = Math.max(this.place.floor + 0.012, f.to.y - 4.9 * s * s);
      const back = f.from.clone().sub(f.to).setY(0).normalize();
      const far = Math.min(s, 0.7) * 0.5;
      f.dart.position
        .copy(f.to)
        .addScaledVector(back, 0.03 + far)
        .setY(drop);
      const flat = drop <= this.place.floor + 0.012;
      f.dart.lookAt(f.dart.position.clone().add(flat ? way.clone().setY(0) : way));
      if (!flat) return;
    }
    this.landed.push(f.result);
    this.flight = null;
    this.place.landed?.(f.to, !f.falls);
  }

  /** The hand holds the dart level, snaps forward with a throw, sinks out of view, and comes back with the next one. */
  private wave(c: THREE.PerspectiveCamera) {
    const o = this.place.hand;
    if (!o) return;
    const t = this.thrown;
    const more = this.left > 0;
    o.visible = this.state === 'out' && (more || t < 0.45);
    if (!o.visible) return;
    const snap = Math.sin(Math.PI * Math.min(1, t / 0.3));
    const down = t < 0.45 ? smooth((t - 0.18) / 0.27) : more ? 1 - smooth((t - 0.45) / 0.35) : 1;
    const v = this.hand();
    v.y -= down * 0.34 - snap * 0.03;
    v.z -= snap * 0.07;
    o.position.copy(c.localToWorld(v));
    o.quaternion.copy(c.quaternion).multiply(TURN.setFromEuler(new THREE.Euler(0.09 - snap * 0.55, 0.12, 0)));
    o.updateMatrixWorld(true);
  }

  /** Whether the visitor stands behind the line. */
  private get behind() {
    return this.camera.position.clone().sub(this.place.face).dot(this.out()) >= LINE - 0.06;
  }
  /** What the visitor can do while pointing here, or null to leave everything as it is. */
  aim(target: DartSpot | null): DartSpot | null {
    if (!target?.item || !this.place.items.includes(target.item)) return null;
    const near = target.distance < REACH;
    const sheet = target.item === this.place.items[0];
    const same = { name: target.name, item: target.item, distance: target.distance };
    const last = this.landed.at(-1);
    if (this.contest) {
      const now = this.contest.aim(
        target.item,
        target.distance,
        target.item === this.place.items[1],
        this.behind,
        !!this.flight,
      );
      if (now !== undefined) return now;
    }
    if (this.state === 'rest')
      return near && this.place.isOpen() && target.item === this.place.items[1]
        ? { ...same, action: 'Take the darts', use: () => this.take() }
        : null;
    const lean = this.behind;
    if (this.flight) return { ...same, name: 'Dart board', lean };
    const said =
      last &&
      (last.points
        ? `${last.name}${/\d$/.test(last.name) && last.points === +last.name ? '' : `, ${last.points} points`}`
        : last.name);
    if (!this.left) {
      const note = `${this.landed.map(d => d.points).join(' + ')}. ${near ? '' : 'Walk up to collect the darts'}`;
      return near
        ? { ...same, action: 'Pick up the darts', note: `You scored ${this.total}`, use: () => this.take() }
        : { ...same, name: `${last!.points === 50 ? 'Bullseye! ' : ''}You scored ${this.total}`, note, lean };
    }
    if (near)
      return sheet
        ? { ...same, name: 'Step back to the line' }
        : { ...same, action: 'Put the darts back', use: () => this.rest(), note: 'Or step back to the line to throw' };
    if (!lean) return { ...same, name: 'Step back to the line', note: said };
    return {
      ...same,
      action: 'Throw',
      far: true,
      lean,
      use: () => this.throw(),
      note: `${said ? `${said}. ` : ''}${this.left} ${this.left === 1 ? 'dart' : 'darts'} left`,
    };
  }
}
