// The garbage bin stands on the pavers behind the garage, out of sight. A visitor wheels it to the curb, where it is emptied after a while, and then somebody brings it back.
// It is held like the other tools, with both hands, see tools.ts.
import * as THREE from 'three/webgpu';
import { BEGUN, FINISHED } from '../../server/chores.ts';
import { LEFT } from '../../server/housework.ts';
import { BIN, CURB, SOON } from '../../server/yard.ts';
import type { Chores } from '../chores';
import type { Act } from '../engine/carry';
import { around, blob, onBar, Tool, UP, type Holder } from '../engine/tools';
import { shove } from '../engine/player';
import { Square } from './marks';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import { Truck, type Load } from './truck';
import { at, below, box, settle, Shapes, tapered, turned } from './shapes';

const AHEAD = 0.68;
const NEAR = 0.5;
const BULK = 0.27;
const TIP = 0.36; // how far ahead of the feet its wheels are, how close they come when something is in the way, how wide it is there, and how far it leans back while it rolls
const AXLE = new THREE.Vector3(0, 0.115, -0.235);
const BAR = new THREE.Vector3(0, 0.945, -0.335);
const HINGE = new THREE.Vector3(0, 0.955, -0.27);
const UPON = 1.2;

const body = () => {
  const s = new Shapes();
  const P = 'plastic-graphite';
  s.add(P, tapered(0.4, 0.42, 0.52, 0.56, 0.86), at(0, 0.075, 0))
    .add(P, box(0.56, 0.045, 0.6), at(0, 0.945, 0))
    .add(P, box(0.5, 0.06, 0.012), at(0, 0.8, 0.268));
  for (const x of [-0.13, 0.13]) s.add(P, box(0.022, 0.6, 0.02), at(x, 0.42, 0.243, 0.08));
  for (const x of [-1, 1]) {
    s.add(
      'rubber-black',
      turned(
        [
          [0.02, -0.024],
          [0.106, -0.024],
          [0.115, -0.016],
          [0.115, 0.016],
          [0.106, 0.024],
          [0.02, 0.024],
        ],
        28,
      ),
      at(x * 0.235, AXLE.y, AXLE.z, 0, 0, Math.PI / 2),
    )
      .add(
        P,
        turned(
          [
            [0, -0.027],
            [0.07, -0.027],
            [0.075, -0.02],
            [0.075, 0.02],
            [0.07, 0.027],
            [0, 0.027],
          ],
          20,
        ),
        at(x * 0.235, AXLE.y, AXLE.z, 0, 0, Math.PI / 2),
      )
      .add(P, box(0.03, 0.05, 0.09), at(x * 0.2, BAR.y, -0.305));
  }
  return s
    .add(
      'metal-black',
      turned(
        [
          [0.009, -0.25],
          [0.009, 0.25],
        ],
        10,
      ),
      at(0, AXLE.y, AXLE.z, 0, 0, Math.PI / 2),
    )
    .add(
      P,
      turned(
        [
          [0, -0.215],
          [0.0145, -0.213],
          [0.0145, 0.213],
          [0, 0.215],
        ],
        16,
      ),
      at(BAR.x, BAR.y, BAR.z, 0, 0, Math.PI / 2),
    )
    .group('bin-body');
};
/** Seen from its hinge. */
const cover = () =>
  new Shapes()
    .add('plastic-green-pine', box(0.585, 0.022, 0.63), at(0, 0.024, 0.285))
    .add('plastic-green-pine', tapered(0.55, 0.56, 0.44, 0.42, 0.035), at(0, 0.034, 0.285))
    .add('plastic-green-pine', box(0.585, 0.045, 0.014), at(0, 0.006, 0.595))
    .group('bin-lid');
const sack = () => {
  const g = new THREE.SphereGeometry(1, 28, 16);
  const p = g.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    const [x, y, z] = [p.getX(i), p.getY(i), p.getZ(i)];
    const a = Math.atan2(z, x);
    const k = 1 + 0.05 * Math.sin(a * 9 + y * 5) * Math.sqrt(1 - Math.min(1, y * y));
    p.setXYZ(i, x * k * 0.235, y * 0.12, z * k * 0.255);
  }
  g.computeVertexNormals();
  return new Shapes().add('plastic-charcoal-shell', g).group('bin-sack');
};

class Bin extends Tool {
  readonly job = null;
  readonly name = 'garbage bin';
  protected readonly stands = true;
  private lid: THREE.Object3D;
  private sack: THREE.Object3D;
  private at_ = new THREE.Vector3();
  private head = 0;
  private lean = 0;
  private rolls = false;
  private good = new THREE.Vector3();
  private shade = blob(0.72, 0.8, 0.5);
  private lifted = 0;
  private hung: number | null = null;
  /** The truck, which nobody disturbs at its work. */
  truck: Truck | null = null;
  /** Its sack fell out a moment ago. */
  spilt = false;
  /** Between 0 and 1. */
  full = 0;
  /** Seconds in which its lid is open, while it is emptied. */
  open = 0;
  /** Whether there is any reason to take it. */
  wanted = false;
  constructor(world: World, z: number) {
    super(
      {
        kind: 'bin',
        item: 'garbage-bin',
        room: 'outside',
        at: [BIN[0], BIN[1], z],
        turn: BIN[2],
        parts: {},
        points: {},
      },
      world,
      [
        [-0.3, -0.33, 0],
        [0.3, 0.36, 1.02],
      ],
    );
    const g = new THREE.Group();
    g.position.copy(this.home.p);
    g.quaternion.copy(this.home.q);
    this.lid = cover();
    this.lid.position.copy(HINGE);
    this.sack = sack();
    this.sack.position.set(0, 0.93, 0.01);
    g.add(body(), this.lid, this.sack);
    g.updateMatrixWorld(true);
    this.piece([...g.children], new THREE.Vector3());
    world.scene.add(this.shade);
  }
  get load() {
    return 0.8;
  }
  protected get barred() {
    return null;
  }
  /** Hangs it in the arm of the truck. */
  hang(m: THREE.Matrix4 | null, lid = 0) {
    const { g, goal } = this.pieces[0];
    if (!m && this.hung === null) return;
    this.hung = m ? lid : null;
    if (m) m.decompose(g.position, g.quaternion, new THREE.Vector3());
    else if (!this.held) {
      g.position.copy(goal.p);
      g.quaternion.copy(goal.q);
    }
    g.updateMatrixWorld(true);
  }
  get stand() {
    const {
      goal: { p, q },
    } = this.pieces[0];
    return new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1));
  }
  get shape() {
    return settle(this.world, sack(), this.world.plan.outside);
  }
  usable() {
    return this.truck?.works ? null : this.wanted || this.rest ? super.usable() : null;
  }
  take() {
    super.take();
    this.rolls = false;
  }
  /** Whether it stands at the curb. */
  get out() {
    return !this.held && !!this.rest && Math.hypot(this.rest[0] - CURB[0], -this.rest[2] - CURB[1]) < UPON + 0.6;
  }
  get home_() {
    return !this.held && !this.rest;
  }
  get hint() {
    return (
      super.hint ||
      (this.mine && this.full > LEFT
        ? 'Wheel it to the glowing square at the curb, beside the driveway'
        : this.mine && !this.near
          ? 'It goes back to its place behind the garage'
          : '')
    );
  }
  get action(): Act | null {
    if (!this.mine) return null;
    if (this.near) return this.full > LEFT ? null : { label: 'Put the bin back', use: () => this.drop() };
    const { x, z } = this.at_;
    if (this.full <= LEFT || Math.hypot(x - CURB[0], z + CURB[1]) > UPON) return null;
    return {
      label: 'Leave it here for the garbage truck',
      use: () => {
        this.square();
        this.drop();
      },
    };
  }
  /** Exactly on its place at the curb, where the arm of the truck expects it. */
  square() {
    this.at_.set(CURB[0], below(this.world, CURB[0], CURB[1], this.at_.y + 0.6, 2)?.point.y ?? this.at_.y, -CURB[1]);
    this.head = THREE.MathUtils.degToRad(CURB[2]);
    this.rolls = true;
  }
  protected spot() {
    return !this.rolls || this.world.putting.passage(this.at_)
      ? null
      : [this.at_.x, this.at_.y, this.at_.z, this.head].map(v => Math.round(v * 1000) / 1000);
  }
  protected lie([x, y, z, head]: number[]) {
    this.at_.set(x, y, z);
    this.head = head;
    this.lean = 0;
    this.pose();
  }
  private pose() {
    const { p, q } = this.pieces[0].goal;
    q.setFromEuler(new THREE.Euler(-this.lean, this.head, 0, 'YZX'));
    p.copy(this.at_);
    p.y += AXLE.y;
    const a = AXLE.clone().setY(0).applyAxisAngle(UP, this.head);
    p.add(a).sub(AXLE.clone().applyQuaternion(q));
  }
  protected stays(zone: string, { feet }: Holder) {
    if (feet.y < 1 && (!zone || zone === 'outside')) {
      this.good.copy(feet);
      return null;
    }
    if (this.rolls && this.good.distanceTo(feet) < 1) {
      feet.copy(this.good);
      this.say('The garbage bin stays outside');
      return null;
    }
    return 'The garbage bin stays outside';
  }
  /** Ahead of the visitor on its two wheels, leaning toward them. */
  protected hold({ feet, yaw }: Holder, dt: number) {
    const anew = !this.rolls || Math.hypot(this.at_.x - feet.x, this.at_.z - feet.z) > 2.5;
    const near = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
    if (anew) {
      this.head = yaw + Math.PI;
      this.at_.y = feet.y;
      this.lean = 0;
      this.rolls = true;
    } else this.head += near(yaw + Math.PI - this.head) * (1 - Math.exp(-dt * 10));
    const way = new THREE.Vector3(Math.sin(this.head), 0, Math.cos(this.head));
    const from = new THREE.Vector3();
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const push = new THREE.Vector3();
    let far = AHEAD;
    for (const y of [0.3, 0.7])
      far = Math.min(far, this.ray(from.copy(feet).setY(feet.y + y), way, AHEAD + BULK) - BULK);
    const spot = feet.clone().addScaledVector(way, Math.max(NEAR, far));
    const base = Math.max(this.at_.y, feet.y - 0.1);
    for (let i = 0; i < 3; i++) {
      a.set(spot.x, base + 0.16 + BULK, spot.z);
      b.copy(a).setY(base + 0.75);
      let hit = false;
      for (const s of this.world.solids)
        if (s.reach > 0 && !this.own.includes(s) && shove(s, a, b, BULK, push)) {
          hit = true;
          push.y = 0;
          spot.add(push);
          a.add(push);
          b.add(push);
        }
      if (!hit) break;
    }
    const d = spot.clone().sub(feet).setY(0).dot(way);
    const less = NEAR - Math.min(d, far);
    if (this.mine && less > 0) feet.addScaledVector(way, -Math.min(less, 0.1));
    const down = this.ray(from.set(spot.x, feet.y + 0.5, spot.z), new THREE.Vector3(0, -1, 0), 1.2);
    const y = feet.y + 0.5 - down;
    const floor = y > feet.y - 0.69 ? y : feet.y;
    this.at_.set(spot.x, anew ? floor : THREE.MathUtils.damp(this.at_.y, floor, 18, dt), spot.z);
    this.lean += (TIP - this.lean) * (1 - Math.exp(-dt * 8));
    this.pose();
  }
  protected after(dt: number, h: Holder | null) {
    if (!h) this.rolls = false;
    const { g } = this.pieces[0];
    if (!this.held && this.proxy.position.distanceToSquared(g.position) > 1e-6) {
      this.proxy.position.copy(g.position);
      this.proxy.quaternion.copy(g.quaternion);
      this.proxy.updateMatrixWorld(true);
    }
    this.open = Math.max(0, this.open - dt);
    const full = this.full > LEFT;
    const goal = this.hung !== null ? this.hung : this.open > 0 ? 1.9 : full ? 0.17 : 0;
    if (Math.abs(goal - this.lifted) > 1e-3) {
      this.lifted = THREE.MathUtils.damp(this.lifted, goal, 6, dt);
      this.lid.rotation.x = -this.lifted;
      g.updateMatrixWorld(true);
      this.world.sky.shadows.touch();
    }
    this.sack.visible = full && !this.spilt;
    if (!full) this.spilt = false;
    this.shade.visible = this.hung === null;
    this.shade.position.copy(g.position).setY((this.held ? this.at_.y : g.position.y) + 0.006);
    this.shade.rotation.y = this.held ? this.head : new THREE.Euler().setFromQuaternion(g.quaternion, 'YXZ').y;
    if (this.hands.length) {
      const [l, r] = this.wrists(0);
      for (const [i, p] of [l, r].entries()) {
        this.hands[i].position.copy(p);
        const bar = new THREE.Vector3(i ? 1 : -1, 0, 0).applyQuaternion(g.quaternion);
        around(
          bar.negate(),
          new THREE.Vector3(-Math.sin(this.head), -0.5, -Math.cos(this.head)),
          this.hands[i].quaternion,
        );
      }
    }
  }
  private wrists(back: number) {
    const { g } = this.pieces[0];
    return [0.13, -0.13].map(x =>
      BAR.clone()
        .add(new THREE.Vector3(x, 0, -back))
        .applyQuaternion(g.quaternion)
        .add(g.position),
    );
  }
  protected make() {
    return [this.grip(true), this.grip()];
  }
  grasps() {
    return this.wrists(0.07);
  }
  bars() {
    const [l, r] = this.wrists(0);
    const right = r.clone().sub(l).normalize();
    return [onBar(l, right, true), onBar(r, right.clone().negate())];
  }
}

export class Trash implements Work {
  private bin: Bin | null = null;
  private truck: Truck | null = null;
  private wait = 0;
  private late = 0;
  private brought = false;
  private square: Square;
  private ends = [new THREE.Vector3(), new THREE.Vector3()];
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.square = new Square(world);
    void this.open();
  }
  private async open() {
    const { world } = this;
    const z = below(world, BIN[0], BIN[1], 0.8, 2)?.point.y ?? -0.2;
    const bin = new Bin(world, z);
    await bin.dress();
    world.tools.push(bin);
    world.shared.set('tool:bin', { start: '0', news: () => bin.news(), hear: v => bin.hear(v) });
    this.bin = bin;
    const load: Load = {
      get waits() {
        return bin.out && bin.full > LEFT;
      },
      get pose() {
        return bin.stand;
      },
      hang: (m, lid) => bin.hang(m, lid),
      spill: () => {
        bin.spilt = true;
      },
      sack: () => bin.shape,
      emptied: () => this.emptied(),
    };
    bin.truck = this.truck = new Truck(world, load);
    this.ends[0].set(BIN[0], z, -BIN[1]);
    this.ends[1].set(CURB[0], below(world, CURB[0], CURB[1], 1, 3)?.point.y ?? -0.9, -CURB[1]);
  }
  private emptied() {
    const s = this.chores.state('trash');
    if (s && !this.chores.tour && s[2] > LEFT) this.chores.work('trash', Math.max(0, 0.5 - s[0]), [[0, 0]]);
  }
  tick(dt: number) {
    this.truck?.tick(dt);
    const { bin, chores, world, truck } = this;
    const s = chores.state('trash');
    if (!bin || !s) return;
    const full = chores.tour ? 0 : s[2];
    bin.full = full;
    bin.wanted = !chores.tour && s[1] !== FINISHED;
    this.square.tick(
      dt,
      bin.held && !chores.tour ? this.ends[full > LEFT ? 1 : 0] : null,
      full > LEFT ? 0 : Math.PI / 2,
    );
    if (bin.mine) this.brought = true;
    if (!bin.wanted) {
      this.brought = false;
      return;
    }
    if (bin.out && full > LEFT && truck?.ready) {
      if (truck.idle && (this.wait += dt) > SOON + world.who * 1.5) {
        this.wait = 0;
        truck.come();
      }
    } else if (bin.out && full > LEFT) {
      if ((this.wait += dt) > SOON + 16 + world.who * 1.5) {
        this.wait = 0;
        bin.open = 1.6;
        this.emptied();
        const p = bin.meshes[0].getWorldPosition(new THREE.Vector3());
        world.sounds.play('clatter', p, 0.6, 0.8);
        world.sounds.play('thud', p, 0.6, 1);
      }
    } else this.wait = 0;
    if (bin.home_ && full <= LEFT && s[1] === BEGUN) {
      if (this.brought || (this.late += dt) > 6 + world.who) {
        this.brought = false;
        this.late = 0;
        chores.work('trash', 1 - s[0]);
      }
    } else this.late = 0;
  }
}
