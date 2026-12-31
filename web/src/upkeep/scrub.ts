// Scrubbing something with the eyes close to it, such as the grate of the grill or the inside of the boiler. The mouse or a finger moves the brush, and dirt goes only where the brush was. Some spots
// are stubborn and take more passes. When hardly anything is left, the last bits fade. Whoever only watches sees it get cleaner in the same patchy way.
import * as THREE from 'three/webgpu';
import { calm, touch as fingers, type Closeup } from '../engine/controls';
import { smooth } from '../engine/hands';
import type { Player } from '../engine/player';
import type { SoundName } from '../engine/sound';
import type { World } from '../engine/world';

const PASS = 0.62;
const STUBBORN = 3.4;
const ENOUGH = 0.1;
const FADE = 0.8;
const TELL = 1.5;
const WALKS = /^Key[WASD]$/; // how much of the dirt one pass takes, how many times harder the worst spots are, how much may be left at the end, seconds in which that fades, and between two news

export interface Surface {
  /** The middle of what gets clean, and its axes: to the right, away or up, and toward the eyes. */
  mid: THREE.Vector3;
  right: THREE.Vector3;
  up: THREE.Vector3;
  out: THREE.Vector3;
  wide: number;
  high: number;
  /** Into how many squares it is divided. */
  cols: number;
  rows: number;
  /** Half the size of the brush, in meters. */
  pad: [number, number];
  /** Where the eyes go, and the kind of thing the hand must hold. */
  eye: THREE.Vector3;
  kind: string;
  seed: number;
  /** What the prompt says before the visitor has begun, and at the end. */
  does: string;
  done: string;
  /** The sound while the brush moves, and one for single strokes. */
  sound: SoundName;
  beat?: SoundName;
  /** Moves the brush to a place. gone: how many meters it has moved so far. k: how far the hand has come there. */
  hold(p: THREE.Vector3, gone: number, k: number): void;
  /** Shows how much dirt is left in every square, from 0 to 1. The first row is the farthest or highest. */
  wear(left: Float32Array): void;
  /** This much is left. all: the job is done. */
  told(left: number, all: boolean): void;
}

export class Scrub implements Closeup {
  busy = false;
  paused = false;
  readonly left: Float32Array;
  private hard: Float32Array;
  private order: number[];
  private near = 0;
  private goal = new THREE.Vector2();
  private pad = new THREE.Vector2();
  private down = false;
  private spot = new THREE.Vector3();
  private camera: THREE.PerspectiveCamera | null = null;
  private bar = document.createElement('div');
  private turn: THREE.Quaternion;
  private gone = 0;
  private since = 0;
  private new_ = false;
  private over = 0;
  private loud = 0;
  private stroke = 0;
  private way = 0;
  constructor(
    private world: World,
    readonly on: Surface,
  ) {
    const n = on.cols * on.rows;
    const s = on.seed;
    this.left = new Float32Array(n).fill(1);
    this.hard = Float32Array.from({ length: n }, (_, i) => {
      const x = ((i % on.cols) / on.cols) * 6;
      const y = (Math.floor(i / on.cols) / on.rows) * 5;
      const v =
        0.5 + 0.28 * Math.sin(x * 1.7 + s) * Math.cos(y * 1.9 + s * 2) + 0.22 * Math.sin(x * 3.1 - y * 2.3 + s * 3);
      return 1 + (STUBBORN - 1) * THREE.MathUtils.smoothstep(v, 0.58, 0.85);
    });
    this.order = Array.from(this.left, (_, i) => i).sort((a, b) => this.hard[a] - this.hard[b] || a - b);
    this.turn = new THREE.Quaternion().setFromRotationMatrix(
      new THREE.Matrix4().lookAt(on.eye, on.mid, new THREE.Vector3(0, 1, 0)),
    );
    this.bar.className = 'wipes';
    this.bar.hidden = true;
    const b = document.createElement('button');
    b.textContent = 'Step back';
    b.onpointerdown = e => {
      e.preventDefault();
      if (!this.paused) this.leave();
    };
    this.bar.append(b);
    document.body.append(this.bar);
    world.closeup = this;
  }
  get mean() {
    let sum = 0;
    for (const v of this.left) sum += v;
    return sum / this.left.length;
  }
  open() {
    if (this.busy) return;
    this.busy = true;
    this.near = this.gone = this.since = this.over = this.loud = this.stroke = 0;
    this.new_ = false;
    this.goal.set(this.on.wide * 0.18, -this.on.high * 0.12);
    this.pad.copy(this.goal);
    this.page();
  }
  leave() {
    if (!this.busy) return;
    this.release();
    this.tell();
    if (this.over) {
      this.left.fill(0);
      this.on.wear(this.left);
    }
    this.busy = false;
    this.world.carry.pose = null;
    this.world.sounds.hold('scrubbing', this.on.sound, this.on.mid, false);
    this.page();
  }
  private page() {
    document.body.classList.toggle('wiping', this.busy);
    this.bar.hidden = !this.busy || !fingers;
  }

  /** What the house says is left. Somebody else may be at it, or it got dirty again. */
  hear(left: number) {
    if (this.busy) return;
    const { mean } = this;
    if (Math.abs(left - mean) < (left && left < 1 ? 0.06 : 1e-4)) return;
    if (left > mean) this.left.fill(1);
    let over = (this.mean - left) * this.left.length;
    for (const i of this.order) {
      if (over <= 0) break;
      const v = Math.min(over, this.left[i]);
      this.left[i] -= v;
      over -= v;
    }
    if (!left) this.left.fill(0);
    this.on.wear(this.left);
  }

  private get touches() {
    return this.busy && this.near > 0.9 && (!fingers || this.down) && !this.over;
  }
  key(code: string, down: boolean, again = false) {
    if (!down) return true;
    if (/^(Escape|Key[MTRH]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/.test(code)) return false;
    if (WALKS.test(code)) {
      this.leave();
      return false;
    }
    if (!again && /^Key[QEG]$/.test(code)) this.leave();
    return true;
  }
  release() {
    this.down = false;
  }
  press(down: boolean) {
    this.down = down;
  }
  slide(dx: number, dy: number) {
    if (!this.busy || this.near < 0.6) return;
    const k = (2 * this.far * Math.tan(THREE.MathUtils.degToRad(this.fov) / 2)) / innerHeight;
    this.move(this.goal.x + dx * k, this.goal.y - dy * k);
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (what === 'up') {
      this.release();
      return;
    }
    if (!this.camera || !this.busy || !fingers) return;
    const r = new THREE.Raycaster();
    const { mid, right, up, out } = this.on;
    r.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), this.camera);
    const p = r.ray.at(mid.clone().sub(r.ray.origin).dot(out) / r.ray.direction.dot(out), new THREE.Vector3()).sub(mid);
    this.move(p.dot(right), p.dot(up));
    if (what === 'down') {
      this.pad.copy(this.goal);
      this.down = true;
    }
  }
  stick() {
    /* nobody walks meanwhile */
  }
  private move(x: number, y: number) {
    const { wide, high } = this.on;
    this.goal.set(THREE.MathUtils.clamp(x, -wide / 2, wide / 2), THREE.MathUtils.clamp(y, -high / 2, high / 2));
  }
  get line() {
    return this.over
      ? `<span>${this.on.done}</span>`
      : `${this.gone < 1 ? `<span>${fingers ? `${this.on.does} with a finger` : `Move the mouse back and forth to ${this.on.does[0].toLowerCase()}${this.on.does.slice(1)}`}</span>` : ''}${fingers ? '' : '<kbd>Q</kbd>Step back'}`;
  }

  aim(player: Player, dt: number) {
    if (!this.busy) return;
    if (player.jumping || player.seated || this.world.carry.held?.cfg.kind !== this.on.kind) {
      this.leave();
      return;
    }
    if (!this.near) this.spot.copy(player.camera.position);
    const c = this.on.mid;
    const x = c.x - this.spot.x;
    const z = c.z - this.spot.z;
    if (Math.hypot(x, z) < 0.05) return;
    const k = calm ? 1 : 1 - Math.exp(-dt * 6);
    const yaw = Math.atan2(-x, -z);
    const pitch = Math.atan2(c.y - this.spot.y, Math.hypot(x, z));
    player.yaw += Math.atan2(Math.sin(yaw - player.yaw), Math.cos(yaw - player.yaw)) * k;
    player.pitch += (pitch - player.pitch) * k;
    player.tip = 0;
  }
  private get far() {
    return this.on.eye.distanceTo(this.on.mid);
  }
  /** Wide enough for all of it. Upright phones see more around it. */
  private get fov() {
    return Math.min(
      88,
      THREE.MathUtils.radToDeg(
        2 * Math.atan(Math.max(this.on.high * 0.72, (this.on.wide * 0.66) / (this.camera?.aspect ?? 1.7)) / this.far),
      ),
    );
  }
  look(camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    this.spot.copy(camera.position);
    if (!this.near && !this.busy) return null;
    this.near = calm ? +this.busy : THREE.MathUtils.clamp(this.near + (this.busy ? dt : -dt) / 0.7, 0, 1);
    if (!this.near && !this.busy) return null;
    const k = smooth(this.near);
    camera.position.lerp(this.on.eye, k);
    camera.quaternion.slerp(this.turn, k);
    return THREE.MathUtils.lerp(usual, this.fov, k);
  }

  private tell() {
    if (!this.new_ || this.over) return;
    this.new_ = false;
    const { mean } = this;
    const all = mean < ENOUGH;
    this.on.told(mean, all);
    if (all) {
      this.over = 1e-3;
      this.world.sounds.play('chime', this.on.mid, 1.5, 0.35);
    }
  }
  /** The brush went from one place to another. */
  private rub(ax: number, ay: number, bx: number, by: number) {
    const {
      cols,
      rows,
      wide,
      high,
      pad: [hx, hy],
    } = this.on;
    const d = Math.hypot(bx - ax, by - ay);
    const n = Math.max(1, Math.ceil(d / 0.02));
    const pass = (d / n / (hx + hy)) * PASS;
    for (let k = 1; k <= n; k++) {
      const x = ax + ((bx - ax) * k) / n;
      const y = ay + ((by - ay) * k) / n;
      for (let i = 0; i < this.left.length; i++) {
        const v = this.left[i];
        if (!v) continue;
        const u = Math.abs((((i % cols) + 0.5) / cols - 0.5) * wide - x) / hx;
        const w = Math.abs((0.5 - (Math.floor(i / cols) + 0.5) / rows) * high - y) / hy;
        const near = 1 - THREE.MathUtils.smoothstep(Math.max(u, w), 0.8, 1.15);
        if (near) this.left[i] = Math.max(0, v - (pass * near) / this.hard[i]);
      }
    }
  }
  tick(dt: number) {
    if (!this.busy) return;
    const { on, pad, goal, world } = this;
    const x = pad.x;
    const y = pad.y;
    if (!this.over) pad.lerp(goal, 1 - Math.exp(-dt * 24));
    const d = Math.hypot(pad.x - x, pad.y - y);
    const rubs = this.touches && d > 1e-5;
    if (rubs) {
      this.rub(x, y, pad.x, pad.y);
      this.gone += d;
      this.new_ = true;
      on.wear(this.left);
      const way = Math.sign(Math.abs(pad.y - y) > Math.abs(pad.x - x) ? pad.y - y : pad.x - x);
      this.stroke += d;
      if (way !== this.way && this.stroke > 0.06) {
        this.way = way;
        this.stroke = 0;
        if (on.beat) world.sounds.play(on.beat, on.mid, 1.5 + 0.3 * Math.random(), 0.22);
      }
    }
    this.loud = rubs ? 0.18 : this.loud - dt;
    world.sounds.hold('scrubbing', on.sound, on.mid, this.loud > 0);
    const p = on.mid
      .clone()
      .addScaledVector(on.right, pad.x)
      .addScaledVector(on.up, pad.y)
      .addScaledVector(on.out, this.touches ? 0 : 0.03 + 0.1 * (1 - this.near));
    on.hold(p, this.gone, smooth(this.near));
    if ((this.since += dt) > TELL || (this.new_ && this.mean < ENOUGH)) {
      this.since = 0;
      this.tell();
    }
    if (this.over) {
      for (let i = 0; i < this.left.length; i++) this.left[i] = Math.max(0, this.left[i] - (dt / FADE) * 0.7);
      on.wear(this.left);
      if ((this.over += dt) > 1.5) this.leave();
    }
  }
}
