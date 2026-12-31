// The electric panel in the basement and what hangs on it. One place that knows whether a room has power: lamps, fans, TVs, PCs, clocks, motors, and machines ask it.
// The rules are in web/server/power.ts. Without the service this page runs them by itself.
import * as THREE from 'three/webgpu';
import { circuitOf, CIRCUITS, LATCHED, OFF, ON, Power, TRIPPED } from '../../server/power';
import { calm, touch } from './controls';
import { on } from '../house';
import { toThree } from './coords';
import { Held } from './held';
import { tsl } from './tsl';
import type { Usable, World } from './world';

export const DEAD = 'No power. The breaker is in the basement.';
const THROW = 0.84;
const HALF = 0.42;
const HOLD = 1.1;
const BLINK = 7; // how far a handle swings, in radians, and how far when it tripped; seconds to hold the big one, and that a clock blinks after an outage
const TOP = 0.165;
const ROW = 0.0345;
const COLUMN = 0.075;
const LIST = 0.195; // the list inside the door, from its hinge: its first line, level with the first breaker, how far the lines are apart, how wide a column is, and its left edge (assets/electric-panel-gray/build.py)
const UP = new THREE.Vector3(0, 1, 0);
const turn = new THREE.Quaternion();
interface Handle {
  object: THREE.Object3D;
  rest: THREE.Quaternion;
  way: number;
  now: number;
}

export class Breakers {
  /** Talks to the service. Null while there is none. */
  link: ((i: number) => void) | null = null;
  /** Something was tried without power, or cannot be done now: a line for the visitor. */
  say = '';
  private saying = 0;
  /** Another room lost its power, or has it again. */
  private heard: ((room: (r: string) => boolean) => void)[] = [];
  private own = new Power();
  private state: number[] = this.own.told();
  private handles: Handle[] = [];
  private big: Handle | null = null;
  private at = new THREE.Vector3();
  private pull = -1;
  private black = 0;
  private blinks = new Map<number, number>();
  private flicker = 0;
  private shaky = -1;
  private leds: { mesh: THREE.InstancedMesh; lit: boolean[]; t: number } | null = null;
  private hold = new Held();
  constructor(private world: World) {}

  // ------------------------------------------------ what the house asks

  /** Whether a room has power now. During the big reset nothing has. */
  has(room: string | undefined) {
    if (!on.breakers) return true;
    if (this.black > 0) return false;
    const i = room ? circuitOf(room) : -1;
    return i < 0 || this.state[i] === ON;
  }
  /** How bright the lamps of a room are because of a breaker that is about to go. */
  dim(room: string | undefined) {
    return this.flicker > 0 && !!room && circuitOf(room) === this.shaky
      ? Math.sin(this.flicker * 70) > -0.2
        ? 1
        : 0.15
      : 1;
  }
  /** Whether a clock with digits shows the time. After an outage it blinks for a while. */
  shows(room: string | undefined) {
    if (!this.has(room)) return false;
    const left = this.blinks.get(room ? circuitOf(room) : -1) ?? 0;
    return left <= 0 || left % 1 > 0.5;
  }
  get dark() {
    return this.black > 0;
  }
  /** Tries to switch something on. Says why nothing happens if there is no power. */
  try(room: string | undefined) {
    if (this.has(room)) return true;
    const i = room ? circuitOf(room) : -1;
    if (!this.dark) this.tell(i < 0 ? DEAD : `No power. Breaker ${i + 1} in the basement is off.`);
    return false;
  }
  tell(text: string) {
    this.say = text;
    this.saying = 3.2;
  }
  changed(f: (has: (r: string) => boolean) => void) {
    this.heard.push(f);
  }
  /** For the chore: 0 while a breaker waits, half when it was set to off, 1 when all is well. */
  get share() {
    return this.state.includes(TRIPPED) ? 0 : this.state.includes(LATCHED) ? 0.5 : 1;
  }
  /** This visitor brought the power back. */
  mended = () => {};

  // ------------------------------------------------ news

  hear(state: number[]) {
    if (!on.breakers || !Array.isArray(state) || state.length !== CIRCUITS.length) return;
    const was = this.state;
    this.state = [...state];
    if (was.join() === state.join()) return;
    state.forEach((s, i) => {
      if (s === TRIPPED && was[i] === ON && !calm && this.sees(i)) {
        this.shaky = i;
        this.flicker = 0.7;
      }
      if (s === ON && was[i] !== ON) this.blinks.set(i, BLINK);
    });
    this.pass();
  }
  /** Somebody pulled the big one. */
  reset(dark: number) {
    if (!on.breakers) return;
    this.black = dark / 1000;
    if (!this.link) {
      this.own.start();
      this.state = this.own.told();
    }
    this.world.sounds.play('breaker', this.at, 0.7, 1.4);
    this.pass();
  }
  refused(seconds: number) {
    const minutes = Math.ceil(seconds / 60);
    this.tell(`It was used a moment ago. Try again in ${minutes} ${minutes === 1 ? 'minute' : 'minutes'}.`);
  }
  /** The service is gone: this page goes on with what it last heard. */
  lost() {
    this.link = null;
    this.own.load({
      state: this.state.filter(s => s >= TRIPPED).length > 1 ? CIRCUITS.map(() => ON) : this.state,
      due: false,
    });
  }
  private pass() {
    for (const f of this.heard) f(r => this.has(r));
    this.world.stir();
  }
  private sees(i: number) {
    const z = this.world.plan.roomAt(this.world.eyes.position);
    const { zone_of } = this.world.cfg;
    return !!z && CIRCUITS[i].rooms.some(r => this.world.rooms.get(zone_of?.[r] ?? r) === z);
  }

  // ------------------------------------------------ the panel

  build(parts: string[], at: number[], find: (n: string) => THREE.Object3D) {
    this.at.copy(toThree(at));
    const handle = (o: THREE.Object3D, way: number): Handle => ({ object: o, rest: o.quaternion.clone(), way, now: 0 });
    for (const n of parts) {
      const o = find(n);
      const k = /breaker-(main|\d+)$/.exec(n)?.[1];
      if (!k) continue;
      if (k === 'main') {
        this.big = handle(o, 1);
        this.world.useOf(o, () => this.main);
        continue;
      }
      const i = Number(k) - 1;
      this.handles[i] = handle(o, i % 2 ? 1 : -1);
      const it: Usable = { quick: true, label: () => this.label(i), use: () => this.flip(i) };
      this.world.useOf(o, () => it);
    }
    this.mark(find(parts[0].replace(/[^/]+$/, 'door')));
    for (const h of this.handles) if (h) h.now = NaN;
  }
  private label(i: number) {
    const s = this.state[i];
    const name = `Breaker ${i + 1}, ${CIRCUITS[i].name}`;
    this.aimed = i;
    this.aiming = 0.12;
    return s === TRIPPED
      ? `${name}: it tripped<small>Push it all the way off, then on again</small>`
      : s === LATCHED
        ? `${name}: now switch it on`
        : `${name}: switch ${s === ON ? 'off' : 'on'}`;
  }
  // The line of the one that is aimed at is marked on the list inside the door, as if with a yellow pen. One that tripped has a red line there and a red frame around its number.
  private aimed = -1;
  private aiming = 0;
  private marks: { yellow: THREE.Mesh; red: THREE.Mesh; frame: THREE.Mesh } | null = null;
  private beat = 0;
  private mark(door: THREE.Object3D) {
    const flat = (w: number, h: number, frame = 0) => {
      const s = new THREE.Shape(
        [
          [-w, -h],
          [w, -h],
          [w, h],
          [-w, h],
        ].map(([x, y]) => new THREE.Vector2(x / 2, y / 2)),
      );
      if (frame)
        s.holes.push(
          new THREE.Path(
            [
              [-1, -1],
              [-1, 1],
              [1, 1],
              [1, -1],
            ].map(([x, y]) => new THREE.Vector2(x * (w / 2 - frame), y * (h / 2 - frame))),
          ),
        );
      return new THREE.ShapeGeometry(s);
    };
    const make = (name: string, g: THREE.BufferGeometry, color: number[], strong: number) => {
      const m: any = new THREE.MeshBasicNodeMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        polygonOffset: true,
        polygonOffsetFactor: -2,
        polygonOffsetUnits: -4,
      });
      m.name = name;
      m.colorNode = tsl.vec3(...(color as [number, number, number])).mul(this.world.putting.outline.light);
      m.opacity = strong;
      const o = new THREE.Mesh(g, m);
      o.name = name;
      o.visible = false;
      o.userData.lively = true;
      o.renderOrder = 4;
      return o;
    };
    // A frame, and so little color inside it that the words can be read in the dark too
    const row = (name: string, color: number[]) => {
      const o = make(name, flat(COLUMN - 0.0045, ROW - 0.0025), color, 0.13);
      const edge = make(`${name}-edge`, flat(COLUMN - 0.0045, ROW - 0.0025, 0.0013), color, 0.9);
      edge.position.z = 0.0002;
      edge.visible = true;
      o.add(edge);
      return o;
    };
    const yellow = row('breaker-line', [1, 0.7, 0.04]);
    const red = row('breaker-tripped-line', [1, 0.05, 0.03]);
    const frame = make('breaker-tripped', flat(0.0215, 0.0185, 0.0022), [1, 0.05, 0.03], 0.95);
    yellow.rotation.y = red.rotation.y = Math.PI;
    door.add(yellow, red);
    this.marks = { yellow, red, frame };
    for (const m of [yellow, red, frame]) m.traverse(o => this.world.view.include('basement', o as THREE.Mesh));
  }
  private line(o: THREE.Mesh, i: number) {
    o.visible = i >= 0;
    if (i >= 0) o.position.set(LIST - COLUMN * ((i % 2) + 0.5), TOP - ROW * Math.floor(i / 2), -0.0031);
  }
  private point(dt: number) {
    const { marks } = this;
    if (!marks) return;
    if ((this.aiming -= dt) <= 0) this.aimed = -1;
    const bad = this.state.findIndex(s => s >= TRIPPED);
    const h = this.handles[bad];
    const near = this.world.eyes.position.distanceTo(this.at) < 8;
    const { frame } = marks;
    this.line(marks.yellow, near && this.aimed !== bad ? this.aimed : -1);
    this.line(marks.red, near ? bad : -1);
    frame.visible = near && !!h;
    if (!frame.visible) return;
    if (frame.parent !== h.object.parent) h.object.parent!.add(frame);
    frame.quaternion.copy(h.rest);
    frame.position
      .copy(h.object.position)
      .add(new THREE.Vector3((bad % 2 ? 1 : -1) * 0.0243, 0, 0.0014).applyQuaternion(h.rest));
    frame.updateMatrixWorld(true);
    this.beat += dt;
    (frame.material as THREE.Material).opacity = calm ? 0.95 : 0.65 + 0.3 * Math.sin(this.beat * 5);
  }
  private flip(i: number) {
    const done = this.state[i] === LATCHED;
    const to = [OFF, ON, LATCHED, ON][this.state[i]];
    this.world.sounds.play('breaker', this.at, to === ON ? 1.1 : 0.95);
    this.own.load({ state: this.state, due: false });
    const next = [...this.state];
    next[i] = to;
    this.hear(next);
    if (this.link) this.link(i);
    else this.own.flip(i);
    if (done) this.mended();
  }
  private main: Usable = {
    label: () =>
      this.pull >= 0
        ? touch
          ? 'Tap to stop'
          : 'Keep holding'
        : `${touch ? 'Reset' : 'Hold to reset'} the whole house<small>Every room has power again, and everything goes back to its place. ${this.world.home.chores() ? 'All chores are done, so they start over too' : 'Finished chores stay done'}</small>`,
    use: () => {
      if (this.dark) return;
      this.pull = 0;
      this.hold.begin();
    },
  };
  private fire() {
    this.pull = -1;
    this.world.home.reset();
  }

  // ------------------------------------------------ the small lights on the network boxes

  board(points: Record<string, number[]>, turned: number, group: THREE.Object3D) {
    const at = Object.keys(points)
      .filter(k => k.startsWith('led-'))
      .map(k => toThree(points[k]));
    const mesh = new THREE.InstancedMesh(
      new THREE.CircleGeometry(0.0021, 10),
      new THREE.MeshBasicNodeMaterial({ color: new THREE.Color(0.012, 0.05, 0.018) }),
      at.length,
    );
    const q = new THREE.Quaternion().setFromAxisAngle(UP, THREE.MathUtils.degToRad(turned));
    const m = new THREE.Matrix4();
    const one = new THREE.Vector3(1, 1, 1);
    at.forEach((p, i) => mesh.setMatrixAt(i, m.compose(p, q, one)));
    mesh.name = 'network lights';
    mesh.frustumCulled = false;
    group.add(mesh);
    this.leds = { mesh, lit: at.map(() => true), t: 0 };
    this.world.view.include('basement', mesh);
    this.places = at;
    this.facing = q;
  }
  private places: THREE.Vector3[] = [];
  private facing = new THREE.Quaternion();
  private blink(dt: number) {
    const { leds } = this;
    if (!leds) return;
    leds.t -= dt;
    const on = this.has('basement');
    leds.mesh.visible = on;
    if (
      !on ||
      calm ||
      leds.t > 0 ||
      leds.mesh.getWorldPosition(new THREE.Vector3()).distanceTo(this.world.eyes.position) > 60
    )
      return;
    const off = leds.lit.indexOf(false);
    const i = off >= 0 ? off : Math.floor(Math.random() * leds.lit.length);
    leds.lit[i] = off >= 0;
    leds.t = off >= 0 ? 0.8 + 3.5 * Math.random() : 0.06 + 0.1 * Math.random();
    const s = leds.lit[i] ? 1 : 0;
    leds.mesh.setMatrixAt(i, new THREE.Matrix4().compose(this.places[i], this.facing, new THREE.Vector3(s, s, 1)));
    leds.mesh.instanceMatrix.needsUpdate = true;
  }

  tick(dt: number) {
    if (!on.breakers) return;
    if ((this.saying -= dt) < 0) this.say = '';
    if (this.flicker > 0) {
      this.flicker -= dt;
      this.world.stir();
    }
    if (this.black > 0 && (this.black -= dt) <= 0) {
      for (let i = 0; i < CIRCUITS.length; i++) this.blinks.set(i, BLINK);
      this.world.sounds.play('breaker', this.at, 1, 1.2);
      this.pass();
    }
    for (const [i, t] of this.blinks)
      if (t > dt) this.blinks.set(i, t - dt);
      else this.blinks.delete(i);
    if (this.pull >= 0) {
      if (!this.hold.on || this.world.eyes.position.distanceTo(this.at) > 2.6) this.pull = -1;
      else if ((this.pull += dt) >= HOLD) this.fire();
    }
    this.handles.forEach((h, i) =>
      this.move(h, this.state[i] === ON ? 0 : this.state[i] === TRIPPED ? HALF : THROW, dt),
    );
    if (this.big) this.move(this.big, this.dark ? THROW : (Math.max(0, this.pull) / HOLD) * THROW, dt);
    this.blink(dt);
    this.point(dt);
  }
  private move(h: Handle, goal: number, dt: number) {
    if (!h || h.now === goal) return;
    h.now = Number.isNaN(h.now) ? goal : h.now + Math.sign(goal - h.now) * Math.min(Math.abs(goal - h.now), dt * 9);
    h.object.quaternion.copy(h.rest).multiply(turn.setFromAxisAngle(UP, h.way * h.now));
    h.object.updateMatrixWorld(true);
  }
}
