// Sorting the mail on a table: every piece comes up close, one after the other, and goes on one of two piles. The mouse alone is enough, or a finger that drags the piece to its side.
import * as THREE from 'three/webgpu';
import { MANY } from '../../server/mail';
import { calm, touch as fingers, type Closeup } from '../engine/controls';
import { type Choice, Choices } from '../engine/choices';
import { reshape } from '../engine/flat';
import { smooth } from '../engine/hands';
import type { Player } from '../engine/player';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { flat, Flock } from '../tiles/pieces';
import { NOTE, Stack, type Pose, type Sheet } from './sheet';

const FOV = 46;
const HIGH = 0.5;
const OFF = 0.34;
const PILE = 0.168;
const SIDE = 0.16;
const FLIES = 0.42;
const TIP =
  '<svg viewBox="0 0 22 26"><path d="M2 1v19l5-4.5 3.5 8 3.5-1.5-3.5-7.7H17z" fill="#fff" stroke="#111" stroke-width="1.6"/></svg>'; // how high the eyes are above the table and how far back, where the piles lie, from where on the mouse means a side (1 is the edge of the picture), and seconds until a piece lies there
const UP = new THREE.Vector3(0, 1, 0);
const X = new THREE.Vector3(1, 0, 0);
const m4 = new THREE.Matrix4();
const q4 = new THREE.Quaternion();
const s3 = new THREE.Vector3();
const askew = (k: number) => {
  const v = Math.sin(k * 127.1 + 3.7) * 43758.5;
  return (v - Math.floor(v) - 0.5) * 2;
};
/** Where the mail is spread out: the middle, and which way whoever sorts it looks, as a yaw. */
export interface Desk {
  at: THREE.Vector3;
  yaw: number;
}

export class Sorting implements Closeup {
  busy = false;
  paused = false;
  private root = new THREE.Group();
  private stack: Stack;
  private soft: Flock;
  private choices = new Choices();
  private tip = document.createElement('div');
  private bar = document.createElement('div');
  private undoing = document.createElement('button');
  private desk: Desk = { at: new THREE.Vector3(), yaw: 0 };
  private near = 0;
  private spot = new THREE.Vector3();
  private view = new THREE.Quaternion();
  private cursor = new THREE.Vector2();
  private goal = new THREE.Vector2();
  private lean = new THREE.Vector2();
  private camera: THREE.PerspectiveCamera | null = null;
  private piles: [number[], number[]] = [[], []];
  private last: number[] = [];
  private now = -1;
  private came = 0;
  private fly = new Map<number, { from: Pose; t: number }>();
  private over = 0;
  private down = false;
  private dressed = '';
  private ready = false;
  /** told: a piece went on the pile to keep (0) or the one for junk (1), or back into the hand (-1). */
  constructor(
    private world: World,
    private sheet: Sheet,
    private told: (i: number, side: number) => void,
  ) {
    const box = new THREE.Box3(new THREE.Vector3(-0.8, -0.1, -0.8), new THREE.Vector3(0.8, 0.9, 0.8));
    this.stack = new Stack(sheet, 'mail-table', box, MANY + 2);
    this.soft = new Flock(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), MANY + 2, 'mail-soft', box);
    this.root.name = 'mail-sorting';
    this.root.visible = false;
    world.scene.add(this.root);
    this.tip.hidden = true;
    this.tip.innerHTML = TIP;
    this.tip.setAttribute('aria-hidden', 'true');
    this.tip.style.cssText =
      'position:fixed;left:0;top:0;z-index:3;width:26px;height:31px;pointer-events:none;filter:drop-shadow(0 1px 2px #000a)';
    document.body.append(this.tip);
    const quit = document.createElement('button');
    quit.textContent = 'Step back';
    this.undoing.textContent = 'Take the last one back';
    for (const [b, f] of [
      [quit, () => this.leave()],
      [this.undoing, () => this.undo()],
    ] as [HTMLButtonElement, () => void][])
      b.onpointerdown = e => {
        e.preventDefault();
        if (!this.paused) f();
      };
    this.bar.className = 'wipes';
    this.bar.hidden = true;
    this.bar.append(quit, this.undoing);
    document.body.append(this.bar);
  }

  /** at: where every piece is: 0 in the hand, 1 to keep, 2 junk, and the rest are gone. */
  async open(desk: Desk, at: number[]) {
    if (this.busy) return;
    this.busy = true;
    this.desk = desk;
    this.near = 0;
    this.over = 0;
    this.fly.clear();
    this.last = [];
    this.piles = [[], []];
    at.forEach((v, i) => {
      if (v === 1 || v === 2) this.piles[v - 1].push(i);
    });
    this.rest = at.flatMap((v, i) => (v === 0 ? [i] : []));
    this.now = this.rest.shift() ?? -1;
    this.came = 0;
    this.lean.set(0, 0);
    this.goal.set(0, 0);
    this.cursor.set(innerWidth / 2, innerHeight * 0.55);
    this.world.closeup = this;
    document.body.classList.add('board');
    this.bar.hidden = !fingers;
    const { world, root } = this;
    const room = world.rooms.get(world.plan.zoneAt(desk.at.clone().setY(desk.at.y + 0.3)) ?? '') ?? world.plan.outside;
    root.position.copy(desk.at);
    root.rotation.y = desk.yaw;
    root.updateMatrixWorld(true);
    this.write();
    if (this.dressed !== room.name) {
      this.ready = false;
      this.stack.mesh.material = await this.sheet.wear(room, 'mail-table');
      const far = tsl.uv().sub(0.5).abs();
      const edge = tsl.max(far.x, far.y).mul(2);
      (this.soft.mesh as any).material = flat(
        room,
        this.soft.mesh.geometry,
        'mail-soft',
        tsl.vec3(0, 0, 0),
        tsl.smoothstep(1, 0.7, edge).mul(0.26),
      ).material;
      this.soft.mesh.renderOrder = -1;
      root.add(this.stack.mesh, this.soft.mesh);
      this.dressed = room.name;
    }
    this.ready = true;
    if (this.busy) {
      root.visible = true;
      reshape();
    }
  }
  private rest: number[] = [];
  leave() {
    if (!this.busy) return;
    this.busy = false;
    this.now = -1;
    this.root.visible = false;
    reshape();
    this.world.sky.shadows.touch();
    this.world.carry.pose = null;
    document.body.classList.remove('board');
    this.bar.hidden = true;
    this.tip.hidden = true;
    this.choices.show([]);
  }

  // ---------------------------------------------- putting pieces down

  /** Which side the mouse means: 0 to keep, 1 junk, or -1 in the middle. */
  private get side() {
    return this.now < 0 || (this.goal.x > -SIDE && this.goal.x < SIDE) ? -1 : this.goal.x < 0 ? 0 : 1;
  }
  private lay(side: number) {
    const i = this.now;
    if (i < 0 || side < 0 || this.came < 0.5) return;
    this.fly.set(i, { from: this.held(i), t: 0 });
    this.piles[side].push(i);
    this.last.push(i);
    this.told(i, side);
    this.now = this.rest.shift() ?? -1;
    this.came = 0;
    this.world.sounds.play('rug', this.desk.at, 1.9, 0.5);
    if (!fingers) return;
    this.goal.set(0, 0);
  }
  private undo() {
    const i = this.last.pop();
    if (i === undefined || this.over > 0.7) return;
    this.piles = this.piles.map(p => p.filter(n => n !== i)) as [number[], number[]];
    this.fly.delete(i);
    if (this.now >= 0) this.rest.unshift(this.now);
    this.now = i;
    this.came = this.over = 0;
    this.told(i, -1);
  }

  private pile(side: number, k: number): Pose {
    let y = 0.0006;
    for (let n = 0; n < k; n++) y += this.sheet.size(this.piles[side][n])[2] + 0.0003;
    const i = this.piles[side][k];
    return {
      at: new THREE.Vector3((side ? PILE : -PILE) + askew(i + 1) * 0.006, y, 0.035 + askew(i + 5) * 0.006),
      turn: new THREE.Quaternion().setFromAxisAngle(UP, askew(i + 9) * 0.07),
    };
  }
  /** Close to the eyes, turned to them, and as large as it can be. */
  private held(i: number): Pose {
    const [w, h] = this.sheet.size(i);
    const slim = (this.camera?.aspect ?? 1.7) < 1;
    const t = Math.tan(THREE.MathUtils.degToRad(this.fov) / 2);
    const aspect = this.camera?.aspect ?? 1.7;
    const d = Math.min(this.far * 0.76, Math.max(0.2, h / (0.6 * 2 * t), w / ((slim ? 0.8 : 0.42) * 2 * t * aspect)));
    const { eye, look } = this.frame;
    const right = X.clone();
    const up = right.clone().cross(look).normalize();
    const k = smooth(Math.min(1, this.came));
    const { lean } = this;
    const at = eye
      .clone()
      .addScaledVector(look, d)
      .addScaledVector(right, lean.x * d * t * aspect * 0.55)
      .addScaledVector(up, (lean.y * 0.22 + (slim ? 0.1 : 0.02)) * d * t - (1 - k) * 0.34);
    const y = look.clone().negate();
    const z = up.clone().negate();
    const turn = new THREE.Quaternion().setFromRotationMatrix(m4.makeBasis(right, y, z));
    turn.multiply(q4.setFromAxisAngle(UP, -lean.x * 0.16));
    return { at, turn };
  }
  /** The eyes and which way they look, seen from the middle of the desk. */
  private get slim() {
    return (this.camera?.aspect ?? 1.7) < 1;
  }
  private get fov() {
    return this.slim ? 60 : FOV;
  }
  private get frame() {
    const s = this.slim ? 1.25 : 1;
    const eye = new THREE.Vector3(0, HIGH * s, OFF * s);
    const look = new THREE.Vector3(0, 0, -0.02).sub(eye).normalize();
    return { eye, look };
  }
  private get far() {
    return this.frame.eye.length();
  }

  private write() {
    const { stack, soft } = this;
    let s = 0;
    const shade = (p: THREE.Vector3, turn: THREE.Quaternion, w: number, h: number) =>
      soft.set(s++, m4.compose(new THREE.Vector3(p.x, 0.0004, p.z), turn, s3.set(w * 1.16, 1, h * 1.22)));
    for (let i = 0; i < MANY; i++) {
      const side: number = this.piles[0].includes(i) ? 0 : this.piles[1].includes(i) ? 1 : -1;
      if (side < 0) {
        stack.put(i, i === this.now ? this.held(i) : null);
        continue;
      }
      const to = this.pile(side, this.piles[side].indexOf(i));
      const f = this.fly.get(i);
      const [w, h] = this.sheet.size(i);
      if (f) {
        const k = smooth(f.t);
        const at = f.from.at.clone().lerp(to.at, k);
        at.y += 0.05 * Math.sin(Math.PI * k) * (1 - k);
        stack.put(i, { at, turn: f.from.turn.clone().slerp(to.turn, k) });
      } else {
        stack.put(i, to);
        shade(to.at, to.turn, w, h);
      }
    }
    for (const k of [0, 1]) {
      const x = k ? PILE : -PILE;
      const on = this.side === k;
      const at = new THREE.Vector3(x, 0.0005, -0.155);
      const turn = q4.setFromAxisAngle(UP, k ? -0.05 : 0.06).clone();
      stack.note(MANY + k, k, { at, turn }, on ? 1.25 : 1);
      shade(at, turn, NOTE[0], NOTE[1]);
    }
    while (s < soft.most) soft.set(s++, null);
    stack.touch();
  }

  // ---------------------------------------------- see Closeup in controls.ts

  key(code: string, down: boolean, again = false) {
    if (!down) return true;
    if (/^(Escape|Key[MNT]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/.test(code)) return false;
    if (code === 'KeyW' || code === 'KeyS') {
      this.leave();
      return false;
    }
    if (again) return true;
    if (code === 'KeyA' || code === 'ArrowLeft') this.lay(0);
    else if (code === 'KeyD' || code === 'ArrowRight') this.lay(1);
    else if (/^(KeyE|Enter|Space)$/.test(code)) this.lay(this.side);
    else if (code === 'KeyF' || code === 'Backspace') this.undo();
    else if (/^Key[QG]$/.test(code)) this.leave();
    return true;
  }
  release() {
    this.down = false;
  }
  stick() {
    /* nobody walks meanwhile */
  }
  press(down: boolean) {
    if (!down || !this.busy || this.near < 0.5) return;
    if (!this.choices.press(this.cursor.x, this.cursor.y)) this.lay(this.side);
  }
  private move() {
    this.goal.set((this.cursor.x / innerWidth) * 2 - 1, 1 - (this.cursor.y / innerHeight) * 2);
  }
  slide(dx: number, dy: number) {
    this.cursor.set(
      THREE.MathUtils.clamp(this.cursor.x + dx, 1, innerWidth - 4),
      THREE.MathUtils.clamp(this.cursor.y + dy, 1, innerHeight - 6),
    );
    this.choices.hover(this.cursor.x, this.cursor.y);
    this.move();
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (!this.busy) return;
    if (!fingers) {
      if (what !== 'up') {
        this.cursor.set(x, y);
        this.move();
      }
      if (what === 'down') this.press(true);
      return;
    }
    if (what === 'up') {
      if (this.down) {
        this.lay(this.side);
        this.goal.set(0, 0);
      }
      this.down = false;
      return;
    }
    this.down = true;
    this.cursor.set(x, y);
    this.move();
  }
  get line() {
    const n = this.rest.length + +(this.now >= 0);
    return `<span>${this.now < 0 ? 'All sorted' : `${this.side === 0 ? 'Keep it' : this.side === 1 ? 'Junk' : fingers ? 'Drag it to the left to keep it, to the right if it is junk' : 'Click on the left to keep it, on the right if it is junk'}<small>${n === 1 ? 'The last one' : `${n} to go`}</small>`}</span>`;
  }

  aim(player: Player, dt: number) {
    if (!this.busy) return;
    if (player.jumping || (player.seated && !this.seated)) {
      this.leave();
      return;
    }
    if (!this.near) {
      this.spot.copy(player.camera.position);
      this.seated = player.seated;
    }
    const c = this.desk.at;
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
  private seated = false;
  look(camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    if (!this.near && !this.busy) return null;
    this.near = calm ? +this.busy : THREE.MathUtils.clamp(this.near + (this.busy ? dt : -dt) / 0.7, 0, 1);
    if (!this.near && !this.busy) return null;
    this.spot.copy(camera.position);
    const k = smooth(this.near);
    const { eye, look } = this.frame;
    const at = this.root.localToWorld(eye.clone());
    const to = this.root.localToWorld(eye.clone().add(look));
    this.view.setFromRotationMatrix(m4.lookAt(at, to, UP));
    camera.position.lerp(at, k);
    camera.quaternion.slerp(this.view, k);
    return THREE.MathUtils.lerp(usual, this.fov, k);
  }
  tick(dt: number) {
    if (!this.busy) return;
    const { world } = this;
    const hip = new THREE.Vector3(0.3, -0.35, 0.4);
    world.carry.pose = {
      at: this.root.localToWorld(hip),
      turn: new THREE.Quaternion().setFromAxisAngle(UP, this.desk.yaw),
      k: smooth(Math.min(1, this.near * 2)),
    }; // the hand with the rest of the mail stays below the table
    if (this.near > 0.6 && this.ready) this.came = Math.min(1, this.came + dt / (calm ? 0.05 : 0.38));
    const f = 1 - Math.exp(-dt * 14);
    this.lean.lerp(this.goal, f);
    for (const [i, w] of this.fly) if ((w.t += dt / (calm ? 0.05 : FLIES)) >= 1) this.fly.delete(i);
    if (this.ready) {
      this.write();
      world.sky.shadows.touch();
    }
    if (this.now < 0 && (this.over += dt) > 1.3) {
      this.leave();
      return;
    }
    this.undoing.hidden = !this.last.length;
    this.choices.show(
      this.now < 0 && !this.last.length
        ? []
        : [
            ...(this.now < 0
              ? []
              : ([
                  ['Keep it', () => this.lay(0)],
                  ['Junk', () => this.lay(1)],
                ] as Choice[])),
            ...(this.last.length ? [['Take the last one back', () => this.undo()] as Choice] : []),
            ['Step back', () => this.leave()],
          ],
    );
    const hide = fingers || this.near < 0.6;
    if (this.tip.hidden !== hide) this.tip.hidden = hide;
    if (!hide) this.tip.style.transform = `translate(${this.cursor.x}px, ${this.cursor.y}px)`;
  }
}
