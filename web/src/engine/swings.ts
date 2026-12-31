// What hangs from the swing set. The breeze stirs it a little. Whoever sits on it swings it: W while it goes ahead and S while it goes back, as in life (pendulum.ts). The seat, its chains, and
// everybody on it move as one piece. What a seat and a person say about where they are always counts for the swing at rest, and `motion` brings them to where it is now.
import * as THREE from 'three/webgpu';
import type { PersonState } from './people';
import type { Player, Seat, Solid } from './player';
import { solid } from './player';
import { DRAG, EMPTY, GENTLE, HIGH, rack, reach, swing, type Rack } from './pendulum';
import type { World } from './world';

const RAD = Math.PI / 180;
const PACE = 2.3;
const START = 0.15;
const GLIDES = 24;
const NOD = 0.35; // START: how fast a swing goes from sitting down on it. GLIDES: how high the glider goes, in degrees. NOD: how much of the swing's turn the view follows
const KNOWN = 24;
const TAP = 0.5;
const TAPPED = 1.7;
const QUIET = 1.5 * RAD; // the hint about the keys goes at so many degrees. A tap on a phone pushes for so many seconds, and harder, because it only pushes ahead. QUIET: less than this counts as standing still
const X = new THREE.Vector3(1, 0, 0);
const UP = new THREE.Vector3(0, 1, 0);
const turn = new THREE.Quaternion();
const step = new THREE.Vector3();
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const round = (v: number) => Math.round(v * 1000) / 1000;

/** Parts the glider before its room is built: the seat, and both pairs of chains, which lean and turn on their own. */
export function part(glider: THREE.Object3D) {
  const all = ['body', 'front', 'back'].map(n => {
    const g = new THREE.Group();
    g.name = `${glider.name}-${n}`;
    const { name: _, ...data } = glider.userData;
    g.userData = data;
    return g;
  });
  const meshes = glider.children.filter(o => (o as THREE.Mesh).isMesh) as THREE.Mesh[];
  for (const m of meshes) {
    if (/^plastic-blue/.test((m.material as THREE.Material).name)) {
      all[0].add(m);
      continue;
    }
    m.updateMatrix();
    const g = m.geometry;
    const p = g.getAttribute('position');
    const lists: number[][] = [[], []];
    for (let k = 0; k < g.index!.count; k += 3) {
      const c = [0, 1, 2].map(j => g.index!.getX(k + j));
      lists[step.fromBufferAttribute(p as THREE.BufferAttribute, c[0]).applyMatrix4(m.matrix).z < 0 ? 0 : 1].push(...c);
    }
    lists.forEach((list, i) => {
      const own = new THREE.BufferGeometry();
      for (const [n, a] of Object.entries(g.attributes)) own.setAttribute(n, a);
      own.setIndex(list);
      const o = new THREE.Mesh(own, m.material);
      o.name = `${m.name}-${i}`;
      o.position.copy(m.position);
      o.quaternion.copy(m.quaternion);
      o.scale.copy(m.scale);
      all[i + 1].add(o);
    });
    m.removeFromParent();
  }
  glider.add(...all);
}
/** The glider, from the middle of its top (assets/swing-set-timber/build.py). */
const RACK: Rack = { up: 0.262, low: 0.43, deep: 1.399 };

class Swing {
  readonly name: string;
  angle = 0;
  speed = 0;
  readonly seats: {
    seat: Seat;
    /** 1: the seat looks the way the angle grows. */
    way: number;
    push: number;
    kick: number;
  }[] = [];
  /** From where things are at rest to where they are now, and the turn in it. */
  readonly motion = new THREE.Matrix4();
  readonly spin = new THREE.Quaternion();
  private readonly home: THREE.Matrix4;
  private readonly back: THREE.Matrix4;
  private readonly own: { o: THREE.Object3D; at: THREE.Matrix4 };
  private readonly glides: boolean;
  private readonly body = new THREE.Matrix4();
  private axis: THREE.Vector3;
  private time: number;
  private wind = 1;
  private slip = 0;
  private tilt = 0;
  readonly pivot: THREE.Vector3;
  long = 1.6;
  /** For whoever walks into it, only while it hangs still. */
  firm: Solid;
  private wide: number;
  /** Where it is at rest, for the characters to find their seat. */
  readonly rest: Solid;
  told = [0, 0, 0, 0];
  /** Which way it went last, for its sound. */
  went = 0;
  private since = 9;
  private was = 0;
  private static made = 0;

  /** axis: in the axes of Blender. stir: how far the breeze moves it, in degrees. */
  constructor(
    readonly object: THREE.Object3D,
    axis: number[],
    private stir: number,
    meshes: THREE.Mesh[],
  ) {
    this.name = object.userData.name ?? object.name;
    this.time = Swing.made++ * 7.3;
    this.axis = new THREE.Vector3(axis[0], axis[2], -axis[1]);
    object.updateWorldMatrix(true, true);
    this.glides = object.children.length === 3 && /glider/.test(this.name);
    this.home = object.matrixWorld.clone();
    this.back = this.home.clone().invert();
    object.updateMatrix();
    this.own = { o: object, at: object.matrix.clone() };
    this.pivot = new THREE.Vector3().setFromMatrixPosition(this.home);
    this.firm = solid(meshes, object);
    this.wide = this.firm.reach;
    this.rest = solid(meshes, null);
  }
  /** Whoever sits here faces this way. */
  add(seat: Seat, k: number) {
    const ahead = new THREE.Vector3(0, 0, -1).transformDirection(this.home);
    this.seats.push({ seat, way: Math.sign(ahead.dot(seat.way)) || 1, push: 0, kick: 0 });
    this.long = Math.max(1, this.glides ? RACK.deep : this.pivot.y - (seat.eye.y - 0.72));
    seat.drives = true;
    seat.hung = {
      carry: p => p.applyMatrix4(this.motion),
      lean: yaw => this.tilt * NOD * this.seats[k].way * Math.cos(wrap(yaw - Math.atan2(-seat.way.x, -seat.way.z))),
    };
  }
  get high() {
    return reach(this, this.long);
  }
  get most() {
    return this.glides ? GLIDES : HIGH;
  }

  /** Something another visitor said about it. mine: this visitor sits on it as well, so both agree on something in between. */
  hear([k, angle, speed, push]: number[], mine: number) {
    const s = this.seats[k];
    if (s && k !== mine) s.push = push;
    const by = mine >= 0 ? 0.4 : 1;
    const was = this.angle;
    if (!angle && !speed && !push) return;
    this.angle += (angle - this.angle) * by;
    this.speed += (speed - this.speed) * by;
    this.slip += was - this.angle;
  }

  /** sat: whether somebody sits on each seat. mine: the one this visitor has, or -1, and push what they do there. Returns true while it moves enough for its shadow to matter. */
  tick(dt: number, sat: boolean[], mine: number, push: number, calm: boolean) {
    const ridden = sat.includes(true);
    let all = 0;
    this.time += dt;
    this.seats.forEach((s, k) => {
      if (k === mine) s.push = push;
      else if (!sat[k]) s.push = 0;
      all += s.push * s.way;
      s.kick = THREE.MathUtils.damp(s.kick, THREE.MathUtils.clamp(s.push, -1, 1), 5, dt);
    });
    swing(this, dt, this.long, all, ridden ? DRAG : EMPTY, (calm && mine >= 0 ? GENTLE : this.most) * RAD);
    if (!ridden && this.high < 0.05 * RAD) this.angle = this.speed = 0;
    this.slip *= Math.exp(-6 * dt);
    this.wind = THREE.MathUtils.damp(this.wind, ridden || calm ? 0 : 1, 1.2, dt);
    const t = this.time;
    const idle =
      calm && this.wind < 0.01
        ? 0
        : this.stir *
          0.4 *
          (0.5 + 0.5 * Math.sin(t * 0.21)) *
          Math.sin(t * PACE * 0.97 + Math.sin(t * 0.13) * 2) *
          RAD *
          this.wind;
    this.pose(this.angle + this.slip + idle);
    return ridden || this.high > QUIET;
  }
  private pose(a: number) {
    const { body } = this;
    if (this.glides) {
      const r = rack(RACK, a);
      const [low, ...chains] = this.object.children;
      this.tilt = r.tilt;
      turn.setFromAxisAngle(X, r.tilt);
      step.set(0, -RACK.deep, 0).applyQuaternion(turn);
      low.quaternion.copy(turn);
      low.position.set(0, r.high - RACK.deep - step.y, -r.side - step.z);
      body.compose(low.position, low.quaternion, step.set(1, 1, 1));
      chains.forEach((g, i) => {
        const z = i ? RACK.up : -RACK.up;
        g.quaternion.setFromAxisAngle(X, r.chains[i]);
        step.set(0, 0, z).applyQuaternion(g.quaternion);
        g.position.set(-step.x, -step.y, z - step.z);
      });
    } else {
      this.tilt = a;
      body.makeRotationFromQuaternion(turn.setFromAxisAngle(this.axis, a));
      this.own.o.matrix.multiplyMatrices(this.own.at, body);
      this.own.o.matrix.decompose(this.own.o.position, this.own.o.quaternion, this.own.o.scale);
    }
    this.motion.multiplyMatrices(this.home, body).multiply(this.back);
    this.spin.setFromRotationMatrix(this.motion);
  }
  /** It stops whoever walks into it again once it hangs still and nobody stands in it. Its shape moves out of the way until then. */
  settle(ridden: boolean, inside: (s: Solid) => boolean) {
    const { firm } = this;
    const open = firm.reach < 0;
    if (ridden || this.high > 3 * RAD) firm.reach = -1e9;
    else if (open) {
      firm.reach = this.wide;
      if (inside(firm)) firm.reach = -1e9;
    }
  }
  /** Whether something new has to be told: another push, or the lowest point, about once a second while it swings. */
  news(dt: number, mine: number) {
    this.since += dt;
    const low = Math.sign(this.angle) !== Math.sign(this.was) && this.high > 2 * RAD;
    this.was = this.angle;
    const { push } = this.seats[mine];
    const other = push !== this.told[3] || this.told[0] !== mine;
    if (low || (other && this.since > 0.1)) this.tell(mine);
  }
  tell(k: number) {
    this.since = 0;
    this.told = [k, round(this.angle), round(this.speed), round(this.seats[k].push)];
  }
}

export class SwingSet {
  readonly all: Swing[] = [];
  private mine: { swing: Swing; k: number } | null = null;
  private tap = 0;
  private known = false;
  private fell = { t: 0, high: 0, at: new THREE.Vector3() };
  private turned = 0;
  private stands = new Map<THREE.Object3D, { p: THREE.Vector3; q: THREE.Quaternion }>();
  /** Where the seats are at rest, for the characters. */
  readonly rests: Solid[] = [];
  /** On a phone. */
  touch = false;
  constructor(private world: World) {}

  hang(object: THREE.Object3D, axis: number[], stir: number, meshes: THREE.Mesh[]) {
    const s = new Swing(object, axis, stir, meshes);
    this.all.push(s);
    this.world.solids.push(s.firm);
    this.rests.push(s.rest);
    this.world.shared.set(`swing:${s.name}`, {
      start: '0,0,0,0',
      news: () => s.told,
      hear: v => {
        s.told = [...v];
        s.hear(v, this.mine?.swing === s ? this.mine.k : -1);
      },
    });
  }
  /** The seats of a swing, or nothing if this is none. */
  seat(object: THREE.Object3D, seats: Seat[]) {
    const s = this.all.find(s => s.object === object);
    if (s) seats.forEach((q, k) => s.add(q, k));
  }

  /** On a swing, sitting still or on the way down. */
  get on() {
    return !!this.mine;
  }
  /** How it is done, until it is going well. */
  get hint() {
    return !this.mine || this.known
      ? ''
      : this.touch
        ? 'Tap as you swing ahead to go higher'
        : '<kbd>W</kbd>on the way ahead<kbd>S</kbd>on the way back';
  }
  /** On a phone, a tap pushes ahead. */
  get action() {
    return this.mine && this.touch
      ? {
          label: () => (this.known ? 'Push' : this.hint),
          use: () => {
            this.tap = TAP;
          },
        }
      : null;
  }

  /** Before the player looks out of the eyes, so that both move in the same frame. push: what the keys or the stick say. */
  tick(dt: number, player: Player, calm: boolean) {
    const { world } = this;
    const seat = world.perch();
    let here: { swing: Swing; k: number } | null = null as { swing: Swing; k: number } | null;
    for (const swing of this.all) {
      const k = seat ? swing.seats.findIndex(s => s.seat === seat) : -1;
      if (k >= 0) here = { swing, k };
    }
    const { mine } = this;
    if (mine && (mine.swing !== here?.swing || mine.k !== here.k)) {
      this.fell = { t: 0.8, high: mine.swing.high, at: mine.swing.seats[mine.k].seat.stand.clone() };
      const s = mine.swing.seats[mine.k];
      s.push = 0;
      if (mine.swing.seats.every(q => q === s || !world.taken(q.seat.id!))) mine.swing.speed *= 0.6;
      mine.swing.tell(mine.k);
      this.mine = null;
    }
    if (here && !this.mine) {
      this.mine = here;
      this.tap = 0;
      this.known = false;
      if (!calm && here.swing.high < 3 * RAD) {
        here.swing.speed += START * here.swing.seats[here.k].way;
        here.swing.tell(here.k);
      }
    }
    this.tap = Math.max(0, this.tap - dt);
    const push =
      !this.mine || !player.settled
        ? 0
        : this.tap
          ? TAPPED
          : Math.abs(player.move.y) < 0.25
            ? 0
            : THREE.MathUtils.clamp(player.move.y, -1, 1);
    const step = Math.round(push * 4) / 4; // a stick is never quite still, and every change is told
    for (const s of this.all) {
      const own = this.mine?.swing === s ? this.mine.k : -1;
      const sat = s.seats.map((q, k) => k === own || world.taken(q.seat.id!));
      if (s.tick(dt, sat, own, step, calm)) world.sky.shadows.touch();
      s.settle(sat.includes(true), world.blocked);
      if (own >= 0) s.news(dt, own);
      this.sound(s, sat.includes(true), own >= 0);
    }
    if (this.mine) {
      if (this.mine.swing.high > (calm ? GENTLE * 0.6 : (this.mine.swing.most * KNOWN) / HIGH) * RAD) this.known = true;
    }
    if (this.fell.t > 0 && (this.fell.t -= dt) <= 0 && this.fell.high > 8 * RAD)
      player.trod?.(1.5 + this.fell.high * 3, null);
  }

  /** Before getting off: somewhere clear ahead of the swing, or beside or behind it if something stands there. */
  land(room: (p: THREE.Vector3) => number | null) {
    const { mine } = this;
    if (!mine) return;
    const { seat } = mine.swing.seats[mine.k];
    const ahead = seat.way.clone().setY(0).normalize();
    const side = ahead.clone().cross(UP);
    const from = new THREE.Vector3(seat.eye.x, seat.stand.y, seat.eye.z);
    for (const [a, b] of [
      [1.35, 0],
      [1.75, 0],
      [1.35, 0.7],
      [1.35, -0.7],
      [-1.35, 0],
      [-1.75, 0],
    ]) {
      const p = from.clone().addScaledVector(ahead, a).addScaledVector(side, b);
      const y = room(p);
      if (y !== null) {
        seat.stand.copy(p).y = y;
        return;
      }
    }
  }

  /** Around what the characters do in a frame: first back to where they sit on a swing at rest, and afterwards along with it. */
  carry(people: { root: THREE.Object3D; state: PersonState }[], out: boolean) {
    if (!out) {
      for (const { root, state } of people) {
        const r = this.stands.get(root);
        if (r && state.pose === 'swing') {
          root.position.copy(r.p);
          root.quaternion.copy(r.q);
        }
      }
      this.stands.clear();
      return;
    } // whoever gets off starts from where the swing was
    for (const { root, state } of people) {
      if (state.pose !== 'swing') continue;
      let best: { swing: Swing; k: number } | null = null;
      let near = 0.25;
      for (const swing of this.all)
        swing.seats.forEach(({ seat }, k) => {
          const d = Math.hypot(seat.eye.x - state.feet.x, seat.eye.z - state.feet.z);
          if (d < near) {
            near = d;
            best = { swing, k };
          }
        });
      if (!best) continue;
      const { swing, k } = best as { swing: Swing; k: number };
      this.stands.set(root, { p: root.position.clone(), q: root.quaternion.clone() });
      root.position.applyMatrix4(swing.motion);
      root.quaternion.premultiply(swing.spin);
      const { kick } = swing.seats[k];
      for (const side of ['l', 'r']) {
        const shin = root.getObjectByName(`shin_${side}`);
        const foot = root.getObjectByName(`foot_${side}`);
        shin?.quaternion.multiply(turn.setFromAxisAngle(X, (kick > 0 ? 45 : 26) * kick * RAD));
        foot?.quaternion.multiply(turn.setFromAxisAngle(X, -14 * Math.max(0, kick) * RAD));
      }
      root.updateMatrixWorld(true);
    }
  }

  /** The hooks creak softly where a swing turns around, and whoever sits on it hears the air. */
  private sound(s: Swing, ridden: boolean, own: boolean) {
    const { sounds } = this.world;
    const id = `air ${s.name}`;
    const fast = Math.abs(s.speed) * s.long;
    if (sounds.holds(id) || (own && fast > 0.8)) {
      const on = own && s.high > 6 * RAD;
      sounds.hold(id, 'rush', null, on);
      if (on) sounds.tune(id, null, 0.75 + fast * 0.09, Math.min(1, (fast / 5) ** 2), 0.08);
    }
    const way = Math.sign(s.speed);
    if (way && way !== s.went) {
      if (s.went && ridden && s.high > 5 * RAD && performance.now() - this.turned > 200) {
        this.turned = performance.now();
        sounds.play(
          'hook',
          s.pivot,
          (way > 0 ? 1 : 0.88) * (0.96 + Math.random() * 0.08),
          Math.min(1, 0.25 + s.high / (45 * RAD)),
        );
      }
      s.went = way;
    }
  }
}
