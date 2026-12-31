// Two gutters fill up with leaves, needles, and the seeds of the maple. From the ground they show over the rim. From the ladder, or from the roof behind it, a hand scoops them out: they fall, lie
// below for a moment, and are gone. One reaches about a meter to each side, so the ladder has to move once.
import * as THREE from 'three/webgpu';
import { GUTTERS, PARTS } from '../../server/yard.ts';
import type { Chores } from '../chores';
import { smooth } from '../engine/hands';
import { reshape } from '../engine/flat';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { Several } from '../housework/task';
import { at, below, dice, leaf, settle, Shapes, turned, wire } from './shapes';

const REACH = 1.05;
const G = 9.81;
const LIES = 7;
const WIDE = 0.1; // meters to each side of the visitor, how fast it falls, how many seconds it lies on the ground, and how wide the gutter is inside
const twig = (rnd: () => number, long: number) =>
  wire(
    [
      [0, 0, -long / 2],
      [(rnd() - 0.5) * 0.02, 0.006, 0],
      [0, 0, long / 2],
    ],
    0.0016,
    4,
  );
/** A heap of leaves, needles, and seeds: long along x, and flat enough to lie in a gutter. */
function heap(seed: number, long: number, wide: number, high: number) {
  const rnd = dice(seed);
  const s = new Shapes();
  const body = turned(
    [
      [0.5, 0],
      [0.47, 0.35],
      [0.33, 0.75],
      [0, 1],
    ],
    18,
  );
  const p = body.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const z = p.getZ(i);
    const n = 1 + 0.25 * Math.sin(x * 9 + seed) * Math.cos(z * 7 + seed * 2);
    p.setXYZ(i, x * long, p.getY(i) * high * n, z * wide);
  }
  body.computeVertexNormals();
  s.add('soil-mulch', body);
  const spot = (up: number) => {
    const x = (rnd() - 0.5) * 0.94;
    const z = (rnd() - 0.5) * 0.9 * Math.sqrt(1 - x * x);
    return at(
      x * long,
      high * (1 - 1.6 * (x * x + z * z)) * 0.85 + up,
      z * wide,
      (rnd() - 0.5) * 0.7,
      rnd() * 6.28,
      (rnd() - 0.5) * 0.9,
    );
  };
  const n = Math.round(long * 34);
  for (let i = 0; i < n; i++) {
    const kind = rnd();
    const l = 0.028 + rnd() * 0.022;
    s.add(
      kind < 0.55 ? 'bark-oak' : kind < 0.8 ? 'wood-tan-natural' : 'leaf-pea',
      leaf(l, l * (kind < 0.8 ? 0.62 : 0.55), 0.25 + rnd() * 0.5, rnd() * 0.5),
      spot(0.004),
    );
  }
  for (let i = 0; i < n; i++) s.add('wood-tan-natural', leaf(0.032, 0.01, 0.1, 0.1), spot(0.003));
  for (let i = 0; i < n / 2; i++) s.add('bark-twig-gray', twig(rnd, 0.05 + rnd() * 0.09), spot(0.006));
  return s.group('gutter-leaves');
}

interface Part {
  i: number;
  heap: THREE.Object3D;
  mid: THREE.Vector3;
  out: THREE.Vector3;
  along: THREE.Vector3;
}
export class Gutters implements Work {
  private parts: Part[] = [];
  private task: Several;
  private clump: { o: THREE.Object3D; v: number; floor: number | null; age: number } | null = null;
  private lies: THREE.Object3D;

  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.task = new Several(chores, 'gutters');
    this.lies = settle(world, heap(77, 0.34, 0.24, 0.07), world.plan.outside);
    this.lies.visible = false;
    const { ladder } = world;
    if (!ladder) return;
    GUTTERS.forEach((q, g) => {
      const e = ladder.cfg.eaves.find(e => e.id === q.eave);
      if (!e) return;
      const lip = ladder.lip(e);
      const long = (q.to - q.from) / PARTS;
      const out = new THREE.Vector3(e.out[0], 0, -e.out[1]);
      for (let k = 0; k < PARTS; k++) {
        const x = q.from + long * (k + 0.5);
        const mid = new THREE.Vector3(x, lip.y, -e.from[1]).addScaledVector(out, lip.off - 0.02 - WIDE / 2);
        const o = heap(11 + g * PARTS + k, long * 1.06, WIDE, 0.085);
        o.position.copy(mid);
        o.visible = false;
        this.parts.push({
          i: g * PARTS + k,
          heap: settle(world, o, world.plan.outside),
          mid,
          out,
          along: new THREE.Vector3(1, 0, 0),
        });
      }
    });
    world.offers.push((_, p) => this.offer(p));
  }
  /** The nearest full part that the visitor reaches from the rungs or the roof. */
  private offer(p: THREE.Vector3): Usable | null {
    const { world, task } = this;
    const { ladder, carry } = world;
    const eye = world.doing.eye;
    if (
      !ladder ||
      !world.fairly() ||
      carry.busy ||
      !(ladder.climbing || ladder.aloft({ x: eye.x, y: eye.y - 1.65, z: eye.z }))
    )
      return null;
    const near = this.parts.filter(
      q =>
        Math.abs(eye.x - q.mid.x) < REACH &&
        Math.abs(eye.z - q.mid.z) < 1.5 &&
        eye.y > q.mid.y + 0.1 &&
        eye.y < q.mid.y + 3.2 &&
        p.distanceTo(q.mid) < (ladder.climbing ? 1.7 : 1),
    );
    if (!near.length) return null;
    const full = near.filter(q => task.need(q.i)).sort((a, b) => a.mid.distanceTo(p) - b.mid.distanceTo(p))[0];
    if (!full) return null;
    return { label: () => 'Scoop out the gutter', reach: 3, use: () => this.scoop(full) };
  }
  private scoop(q: Part) {
    const { world, lies } = this;
    const hands = world.doing;
    if (world.carry.held) world.putting.aside();
    const self = this;
    const eye = hands.eye;
    const reach = q.mid.clone().add(new THREE.Vector3(THREE.MathUtils.clamp(eye.x - q.mid.x, -0.2, 0.2), 0.05, 0));
    const away = q.mid
      .clone()
      .addScaledVector(q.out, 0.32)
      .setY(q.mid.y + 0.16);
    let took = false;
    const turn = hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.5, 0, -0.5)));
    const p = new THREE.Vector3();
    hands.run(
      (function* () {
        const from = hands.below;
        world.carry.come(from, turn);
        yield* hands.over(0.35, k => hands.hold(p.lerpVectors(from, reach, smooth(k)), turn, 1, 'open'));
        world.sounds.play('swish', q.mid, 0.7, 0.8);
        yield* hands.over(0.3, k => {
          hands.hold(
            p
              .copy(reach)
              .addScaledVector(q.along, 0.14 * Math.sin(k * Math.PI))
              .setY(reach.y - 0.02),
            turn,
            1,
            'open',
          );
          q.heap.scale.setScalar(1 - 0.7 * k);
        });
        q.heap.visible = false;
        reshape();
        took = true;
        lies.scale.setScalar(1);
        lies.visible = true;
        self.clump = { o: lies, v: 0, floor: null, age: 0 };
        self.clump.floor = -1e9;
        yield* hands.over(0.3, k => {
          hands.hold(p.lerpVectors(reach, away, smooth(k)), turn, 1, 'open');
          if (self.clump) lies.position.copy(p).y -= 0.03;
        });
        if (self.clump) {
          const s = below(world, away.x, -away.z, away.y - 0.25, 6);
          self.clump.floor = s?.point.y ?? 0;
        }
        self.task.done(q.i);
        world.sounds.play('swish', away, 0.55, 0.5);
        yield* hands.over(0.35, k => hands.hold(p.lerpVectors(away, hands.below, smooth(k)), turn, 1, 'open'));
      })(),
      q.mid.clone().setY((q.mid.y + eye.y) / 2),
      () => {
        if (took) self.task.done(q.i);
        if (self.clump && self.clump.floor === -1e9)
          self.clump.floor = below(world, lies.position.x, -lies.position.z, lies.position.y - 0.25, 6)?.point.y ?? 0;
      },
    );
  }
  tick(dt: number) {
    this.task.settle();
    const raw = this.chores.tour ? [] : (this.chores.state('gutters')?.slice(2) ?? []);
    for (const q of this.parts) {
      const v = raw[q.i] ?? 0;
      const s = v < 0.12 ? 0 : 0.35 + 0.65 * v;
      if (this.world.carry.busy && q.heap.visible && v) continue;
      if (q.heap.visible !== s > 0) {
        q.heap.visible = s > 0;
        reshape();
        this.world.sky.shadows.touch();
      }
      if (s) {
        q.heap.scale.set(1, s, 1);
        q.heap.position.y = q.mid.y - 0.035 - 0.03 * (1 - s);
      }
    }
    const c = this.clump;
    if (!c || c.floor === null || c.floor < -1e8) return;
    if (c.o.position.y > c.floor) {
      c.v += G * dt;
      c.o.position.y = Math.max(c.floor, c.o.position.y - c.v * dt);
      c.o.rotation.y += dt * 2;
      if (c.o.position.y === c.floor) this.world.sounds.play('thud', c.o.position, 1.7, 0.25);
      return;
    }
    c.age += dt;
    if (c.age > LIES) c.o.scale.setScalar(Math.max(0.01, 1 - (c.age - LIES) / 1.5));
    if (c.age > LIES + 1.5) {
      c.o.visible = false;
      reshape();
      this.clump = null;
    }
  }
}
