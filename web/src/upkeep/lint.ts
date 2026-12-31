// The lint screen of the dryer. It sits in a slot at the bottom of the mouth, and gray fluff shows over its edge as soon as the door is open. A hand pulls it up, wipes it, and pushes it back in.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import type { Chores } from '../chores';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, box, dice, settle, Shapes, show, wire } from '../yard/shapes';

const DOOR = 'laundry-dryer/dryer';
const SLOT = new THREE.Vector3(0, 0.405, 0.285);
const UP = 0.2;
const WIDE = 0.2; // where the slot is, from the middle of the dryer's foot, how far the screen comes up, and how wide it is

/** Fluff: a soft uneven roll along x, or a thin sheet of it. */
function fluff(seed: number, long: number, thick: number, high: number) {
  const g = new THREE.SphereGeometry(0.5, 40, 22);
  const p = g.getAttribute('position');
  const rnd = dice(seed);
  const off = Array.from({ length: 6 }, () => rnd() * 6.28);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    const n =
      1 +
      0.16 * Math.sin(x * 21 + off[0]) * Math.cos(y * 9 + off[1]) +
      0.1 * Math.sin(x * 47 + y * 13 + off[2]) +
      0.07 * Math.sin(z * 31 + x * 60 + off[3]);
    const square = (1 / Math.max(0.62, Math.sqrt(1 - Math.min(0.99, 4 * x * x)))) * 0.72;
    p.setXYZ(i, x * long, y * high * n * square, z * thick * n * square);
  }
  g.computeVertexNormals();
  return g;
}

export class Lint implements Work {
  private all = new THREE.Group();
  private screen!: THREE.Group;
  private roll!: THREE.Object3D;
  private sheet!: THREE.Object3D;
  private busy = false;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const home = world.cfg.placed?.['laundry-dryer'];
    if (!home) return;
    const room = world.plan.roomOf('laundry');
    const { all } = this;
    all.position.copy(toThree(home));
    all.rotation.y = THREE.MathUtils.degToRad(home[3]);
    const housing = new Shapes();
    for (const z of [-0.0135, 0.0135])
      housing.add('enamel-white-warm', box(WIDE + 0.05, 0.075, 0.011), at(0, SLOT.y - 0.0385, SLOT.z + z));
    for (const s of [-1, 1])
      housing.add('enamel-white-warm', box(0.014, 0.075, 0.03), at(s * (WIDE / 2 + 0.018), SLOT.y - 0.0385, SLOT.z));
    const s = new Shapes();
    const H = 0.235;
    for (const x of [-1, 1]) s.add('plastic-white', box(0.009, H, 0.009), at(x * (WIDE / 2 - 0.0045), -H / 2, 0));
    for (const y of [0, -H / 2, -H]) s.add('plastic-white', box(WIDE, 0.009, 0.009), at(0, y, 0));
    s.add('steel-perforated-gray', box(WIDE - 0.012, H, 0.0014), at(0, -H / 2, 0));
    s.add(
      'plastic-white',
      wire(
        [
          [-0.032, 0, 0],
          [-0.026, 0.017, 0],
          [0, 0.02, 0],
          [0.026, 0.017, 0],
          [0.032, 0, 0],
        ],
        0.0036,
        8,
      ),
    );
    this.screen = s.group('lint-screen');
    this.screen.position.copy(SLOT);
    this.roll = new Shapes().add('fleece-heather', fluff(5, WIDE * 1.02, 0.036, 0.034)).group('lint-roll');
    this.sheet = new Shapes().add('fleece-heather', fluff(9, WIDE * 0.94, 0.011, 0.2)).group('lint-sheet');
    this.screen.add(this.sheet, this.roll);
    all.add(housing.group('lint-slot'), this.screen);
    settle(world, all, room);
    this.rest();
    world.offers.push((o, p) => this.offer(o, p));
  }
  private get due() {
    const s = this.chores.state('lint');
    return !!s && !this.chores.tour && s[1] !== FINISHED;
  }
  private get door() {
    return this.world.openings.find(o => o.cfg.id === DOOR);
  }
  private rest() {
    const { roll, sheet, screen, due } = this;
    screen.position.copy(SLOT);
    roll.position.set(0, 0.007, 0.004);
    roll.scale.setScalar(1);
    sheet.position.set(0, -0.105, 0.006);
    sheet.scale.set(1, 1, 1);
    roll.visible = sheet.visible = due;
  }

  private offer(_: THREE.Object3D | null, p: THREE.Vector3): Usable | null {
    const { world, door } = this;
    const { carry } = world;
    if (!this.due || !door?.target || door.t < 0.8 || carry.busy || carry.held) return null;
    const q = this.all.worldToLocal(p.clone());
    if (Math.abs(q.x) > 0.2 || q.y < 0.3 || q.y > 0.56 || q.z < -0.25 || q.z > 0.46) return null;
    return {
      label: () => 'Clean the lint screen',
      reach: 2,
      use: () => this.clean(),
      also: () => ({
        label: 'Close the dryer',
        use: () => {
          door.target = 0;
        },
      }),
    };
  }
  private clean() {
    const { world, all, screen, roll, sheet } = this;
    const hands = world.doing;
    const self = this;
    const turn = hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.35, 0, -0.15)));
    const p = new THREE.Vector3();
    const spot = (x: number, y: number, z: number) => all.localToWorld(p.set(x, SLOT.y + y, SLOT.z + z)).clone();
    const top = 0.024;
    const slot = spot(0, 0, 0);
    let did = false;
    this.busy = true;
    hands.run(
      (function* (): Steps {
        const from = hands.below;
        const grab = spot(0.01, top, 0.012);
        world.carry.come(from, turn);
        yield* hands.over(0.45, k => hands.hold(p.lerpVectors(from, grab, smooth(k)).clone(), turn, 1, 'dart'));
        world.sounds.play('click', slot, 0.8, 0.6);
        world.sounds.play('scrape', slot, 1.4, 0.35);
        yield* hands.over(0.6, k => {
          screen.position.y = SLOT.y + UP * smooth(k);
          hands.hold(spot(0.01, top + UP * smooth(k), 0.012), turn, 1, 'dart');
        });
        // The fingers push the fluff up from below, and it gathers in front of them.
        const low = spot(0, UP - 0.2, 0.05);
        const high = spot(0, UP + 0.03, 0.05);
        yield* hands.over(0.35, k =>
          hands.hold(p.lerpVectors(grab.clone().setY(grab.y + UP), low, smooth(k)).clone(), turn, 1, 'open'),
        );
        world.sounds.play('swish', slot, 0.6, 0.9);
        yield* hands.over(0.9, k => {
          const q = smooth(k);
          hands.hold(p.lerpVectors(low, high, q).clone(), turn, 1, 'open');
          sheet.scale.y = Math.max(0.02, 1 - q);
          sheet.position.y = -0.105 + 0.1 * q;
          roll.scale.set(1 - 0.25 * q, 1 + 0.9 * q, 1 + 0.8 * q);
          roll.position.set(0, 0.007 + 0.02 * q, 0.004 + 0.012 * q);
        });
        sheet.visible = false;
        did = true;
        self.chores.work('lint', 1 - self.chores.state('lint')![0]);
        const away = hands.below;
        const start = roll.getWorldPosition(new THREE.Vector3());
        yield* hands.over(0.5, k => {
          hands.hold(p.lerpVectors(high, away, smooth(k)).clone(), turn, 1, 'open');
          roll.position.copy(screen.worldToLocal(p.lerpVectors(start, away, smooth(k)).clone()));
          roll.scale.setScalar(1 - 0.35 * k);
        });
        roll.visible = false;
        const push = spot(0.01, top + UP, 0.012);
        yield* hands.over(0.35, k => hands.hold(p.lerpVectors(hands.below, push, smooth(k)).clone(), turn, 1, 'dart'));
        yield* hands.over(0.4, k => {
          screen.position.y = SLOT.y + UP * (1 - smooth(k));
          hands.hold(spot(0.01, top + UP * (1 - smooth(k)), 0.012), turn, 1, 'dart');
        });
        world.sounds.play('latch', slot, 1.4, 0.4);
        yield* hands.over(0.3, k => hands.hold(p.lerpVectors(grab, hands.below, smooth(k)).clone(), turn, 1, 'dart'));
        world.carry.pose = null;
        self.busy = false;
        self.rest();
      })(),
      slot,
      () => {
        this.busy = false;
        void did;
        this.rest();
      },
    );
  }
  tick() {
    if (!this.screen) return;
    const { door } = this;
    const near = !!door && door.t > 0;
    show(this.world, this.all, near);
    if (near && !this.busy && this.roll.visible !== this.due) this.rest();
  }
}
