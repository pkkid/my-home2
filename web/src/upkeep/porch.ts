// Leaves that the wind left on the front porch. A broom stands in the right closet of the foyer. Each heap goes over the front edge in three strokes.
import * as THREE from 'three/webgpu';
import { HEAPS } from '../../server/upkeep.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { Several } from '../housework/task';
import { eyesOf, USUAL } from '../engine/stature';
import { at, below, carried, dice, leaf, settle, Shapes, show, turned } from '../yard/shapes';

const EDGE = 1.9;
const LONG = 1.2;
const CLOSET = [1.215, 0.435];
const GROUPS = 5;
const STROKES = 3;
const R = 0.3; // how far the porch goes, from the hand to the floor along the broom, where it stands, into how many groups a heap falls apart, and how wide a heap is

export class Porch implements Work {
  private task: Several;
  private heaps: { o: THREE.Group; p: THREE.Vector3; bits: { o: THREE.Object3D; lag: number; side: number }[] }[];
  private broom: Thing;
  private busy = -1;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.task = new Several(chores, 'porch');
    const { outside } = world.plan;
    this.heaps = HEAPS.map(([x, y], i) => {
      const rnd = dice(91 + i);
      const o = new THREE.Group();
      const p = new THREE.Vector3(x, below(world, x, y, 0.4, 1)?.point.y ?? -0.2, -y);
      const bits = Array.from({ length: GROUPS }, (_, g) => {
        const s = new Shapes();
        for (let n = 0; n < 9; n++) {
          const r = R * Math.sqrt(rnd()) * (0.5 + 0.5 * rnd());
          const a = rnd() * 6.28;
          const kind = rnd();
          const l = 0.045 + rnd() * 0.035;
          s.add(
            kind < 0.5 ? 'bark-oak' : kind < 0.85 ? 'wood-tan-natural' : 'leaf-pea',
            leaf(l, l * (0.5 + 0.2 * rnd()), 0.1 + rnd() * 0.3, rnd() * 0.6),
            at(
              Math.cos(a) * r * 1.2,
              0.006 + 0.012 * rnd() * (1 - r / R),
              Math.sin(a) * r,
              (rnd() - 0.6) * 0.35,
              rnd() * 6.28,
              (rnd() - 0.5) * 0.4,
            ),
          );
        }
        const b = s.group(`porch-leaves-${g}`);
        o.add(b);
        return { o: b, lag: rnd(), side: rnd() - 0.5 };
      });
      o.position.copy(p);
      o.visible = false;
      settle(world, o, outside);
      return { o, p, bits };
    });
    const rnd = dice(17);
    const s = new Shapes().add(
      'wood-pine-honey',
      turned(
        [
          [0, -1.04],
          [0.0125, -1.04],
          [0.0125, 0.29],
          [0.011, 0.31],
          [0.006, 0.32],
          [0, 0.321],
        ],
        14,
      ),
    );
    s.add(
      'cloth-duck-red',
      turned(
        [
          [0.019, -1.04],
          [0.021, -1.01],
          [0.017, -0.97],
          [0.0125, -0.955],
        ],
        16,
      ),
    );
    for (const y of [0, 1, 2])
      s.add(
        'cloth-duck-red',
        new THREE.TorusGeometry(1, 0.05, 5, 24).rotateX(Math.PI / 2).scale(0.052 + y * 0.012, 0.03, 0.021 + y * 0.002),
        at(0, -1.052 - y * 0.024, 0),
      );
    for (let i = 0; i < 150; i++) {
      const u = rnd() + rnd() - 1;
      const v = (rnd() - 0.5) * 2;
      const a = new THREE.Vector3(u * 0.028, -0.99, v * 0.012);
      const b = new THREE.Vector3(u * 0.155, -LONG + 0.008 * rnd(), v * 0.027);
      const way = b.clone().sub(a);
      const g = new THREE.CylinderGeometry(0.0022, 0.0017, way.length(), 4, 1);
      s.add(
        'straw-braid',
        g,
        new THREE.Matrix4().compose(
          a.add(b).multiplyScalar(0.5),
          new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), way.normalize()),
          new THREE.Vector3(1, 1, 1),
        ),
      );
    }
    const floor = below(world, CLOSET[0], CLOSET[1], 0.6, 1)?.point.y ?? 0;
    this.broom = carried(
      world,
      {
        item: 'broom',
        kind: 'broom',
        say: 'broom',
        room: 'closet-foyer-right',
        at: [CLOSET[0], CLOSET[1], floor + LONG],
        turn: 90,
        height: 1.52,
        grip: [0, 0, 0],
      },
      [s.group('broom')],
    );
    const f = this.broom.foot;
    this.broom.lies = {
      x: f.x,
      z: -(f.low + f.high / 2),
      wide: f.wide,
      deep: f.high,
      high: f.deep,
      low: f.z - f.deep / 2,
      round: false,
    };
    world.offers.push((_, p) => this.offer(p));
    world.carry.hints.set('broom', () =>
      world.carry.busy || chores.tour
        ? ''
        : this.heaps.some((_, i) => this.task.need(i))
          ? 'Sweep the leaves off the front porch'
          : '',
    );
  }
  private offer(p: THREE.Vector3): Usable | null {
    const { world, task } = this;
    const { held } = world.carry;
    if (this.chores.tour || world.carry.busy || !world.fairly()) return null;
    const near = this.heaps
      .map((h, i) => ({ i, d: h.p.distanceTo(p) }))
      .filter(q => q.d < (held === this.broom ? 0.55 : 0.32) && task.need(q.i))
      .sort((a, b) => a.d - b.d)[0];
    if (!near) return null;
    return held === this.broom
      ? { label: () => 'Sweep the leaves away', reach: 2.15, use: () => this.sweep(near.i) }
      : held
        ? null
        : { label: () => 'Leaves. There is a broom in the closet by the door', reach: 2.15, use: () => {} };
  }
  private sweep(i: number) {
    const { world } = this;
    const { o, p, bits } = this.heaps[i];
    const hands = world.doing;
    const self = this;
    const far = EDGE - p.z + 0.35;
    const foot = new THREE.Vector3();
    const up = new THREE.Vector3(0, 1, 0);
    const turn = new THREE.Quaternion();
    const spin = new THREE.Quaternion();
    const way = new THREE.Vector3();
    let done = false;
    this.busy = i;
    const back = new THREE.Vector3(0, 0, 1).applyQuaternion(hands.level).z < 0 ? Math.PI : 0; // both sides of the broom are the same, and the arm has to come from the visitor
    const hold = (z: number, high: number, k: number) => {
      foot
        .set(p.x + 0.04 * Math.sin(z * 9), p.y + high, p.z + z)
        .sub(hands.eye)
        .setY(0)
        .clampLength(0, 1.45)
        .add(hands.eye)
        .setY(p.y + high);
      const small = 1 - eyesOf(world.who) / USUAL;
      const grip = new THREE.Vector3(-0.03 + small * 0.45, -0.46 + small * 0.2, -0.3)
        .applyQuaternion(hands.level)
        .add(hands.eye);
      way.copy(grip).sub(foot).normalize();
      turn.setFromUnitVectors(up, way).multiply(spin.setFromAxisAngle(up, back));
      hands.hold(foot.clone().addScaledVector(way, LONG), turn.clone(), k);
    };
    const lay = (z: number) => {
      for (const b of bits) {
        const by = Math.max(0, z * (0.82 + 0.36 * b.lag));
        const out = Math.max(0, p.z + by - EDGE);
        b.o.position.set(
          b.side * by * 0.35,
          (by ? 0.035 * Math.abs(Math.sin(by * 9 + b.lag * 6)) : 0) - 2.6 * out * out,
          by,
        );
        b.o.rotation.y = b.side * by * 1.6;
        b.o.scale.setScalar(Math.max(0.001, 1 - out * 2.2));
      }
    };
    const undo = () => {
      this.busy = -1;
      lay(0);
      if (!done) return;
      show(world, o, false);
    };
    hands.run(
      (function* (): Steps {
        yield* hands.over(0.4, k => hold(-R, 0.12 * (1 - smooth(k)), smooth(k)));
        let gone = 0;
        for (let n = 0; n < STROKES; n++) {
          const from = gone - R * (n ? 0.75 : 1);
          const to = (far * (n + 1)) / STROKES;
          world.sounds.play('brushing', p, 0.75 + 0.1 * Math.random(), 0.8);
          yield* hands.over(0.62, k => {
            const z = from + (to - from) * smooth(k);
            hold(Math.min(z, EDGE - p.z + 0.08), 0, 1);
            gone = Math.max(gone, z + 0.02);
            lay(gone);
          });
          if (n < STROKES - 1) {
            const back = gone - R * 0.75;
            yield* hands.over(0.38, k =>
              hold(Math.min(to + (back - to) * smooth(k), EDGE - p.z + 0.08), 0.11 * Math.sin(Math.PI * k), 1),
            );
          }
        }
        done = true;
        self.task.done(i);
        yield* hands.over(0.35, k => {
          hold(Math.min(far, EDGE - p.z + 0.08), 0.1 * smooth(k), 1 - smooth(k));
          lay(gone + 0.25 * k);
        });
        undo();
        world.carry.pose = null;
      })(),
      p,
      undo,
    );
  }
  tick() {
    this.task.settle();
    this.heaps.forEach(({ o }, i) => {
      if (i !== this.busy) show(this.world, o, !this.chores.tour && this.task.need(i) > 0);
    });
  }
}
