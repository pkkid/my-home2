// A bulb that burned out in one of the lamps that stand around. The lamp stays dark, whatever its switch says. New bulbs are in a box on the shelf in the garage.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import { BULBS } from '../../server/upkeep.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { calm } from '../engine/controls';
import { smooth, type Steps } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, below, box, carried, settle, Shapes, turned } from '../yard/shapes';

const SHELF = [-2.2, 0.32, 0.92];
const NEW = 0;
const OLD = 1;
const NONE = 2;
const GAP = 0.066;
const LAST = 3.6; // in seconds, how long a bulb flickers before it is gone. Before that: the garage shelf, what is in the hand, and how far apart the bulbs stand in their box

/** An ordinary bulb, its screw base down. */
const bulb = (glass: string) =>
  new Shapes()
    .add(
      glass,
      turned(
        [
          [0.0132, 0.026],
          [0.0145, 0.034],
          [0.019, 0.047],
          [0.0265, 0.062],
          [0.0298, 0.077],
          [0.0285, 0.091],
          [0.0215, 0.102],
          [0.011, 0.1075],
          [0, 0.1085],
        ],
        28,
      ),
    )
    .add(
      'metal-aluminum-satin',
      turned(
        [
          [0, 0],
          [0.0045, 0.0005],
          [0.0065, 0.004],
          [0.0122, 0.006],
          ...Array.from({ length: 9 }, (_, i): [number, number] => [i % 2 ? 0.0122 : 0.0135, 0.0075 + i * 0.002]),
          [0.0135, 0.026],
          [0.0132, 0.0275],
        ],
        24,
      ),
    );

export class Bulb implements Work {
  private spare: Thing;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const y = below(world, SHELF[0], SHELF[1], SHELF[2], 0.8)?.point.y ?? 0.47;
    const pack = new Shapes();
    const W = GAP * 4 + 0.008;
    const D = GAP + 0.008;
    const H = 0.06;
    for (const s of [-1, 1])
      pack
        .add('cardboard-gray', box(W, H, 0.002), at(0, H / 2, (s * D) / 2))
        .add('cardboard-gray', box(0.002, H, D), at((s * W) / 2, H / 2, 0));
    pack.add('cardboard-gray', box(W, 0.002, D), at(0, 0.001, 0));
    for (const k of [-0.5, 0.5, 1.5])
      pack.add('cardboard-gray', box(0.0015, H * 0.8, D), at((k - 0.5) * GAP, H * 0.4, 0));
    const g = pack.group('bulb-box');
    for (const k of [-0.5, 0.5, 1.5]) {
      const b = bulb('ceramic-white-satin').group('bulb-in-box');
      b.position.set(k * GAP, 0.002, 0);
      g.add(b);
    }
    g.position.set(SHELF[0], y, -SHELF[1]);
    settle(world, g, world.plan.roomOf('garage'));
    this.spare = carried(
      world,
      {
        item: 'light-bulb',
        kind: 'bulb',
        say: 'new light bulb',
        room: 'garage',
        at: [SHELF[0] - 1.5 * GAP, SHELF[1], y + 0.002],
        turn: 0,
        height: 0.11,
        grip: [0, 0, 0.02],
        show: { 'bulb-new': { state: [NEW] }, 'bulb-old': { state: [OLD] } },
      },
      [bulb('ceramic-white-satin').group('bulb-new'), bulb('glass-lid-smoke').group('bulb-old')],
    );
    world.offers.unshift((o, p) => this.offer(o, p));
    world.burnt = n => n === this.lamp && !this.gasps;
    chores.room = id => (id === 'bulb' && this.lamp ? (world.cfg.lamps[this.lamp].room ?? '') : '');
    world.carry.hints.set('bulb', t =>
      world.carry.busy
        ? ''
        : t.state === OLD
          ? 'The old one is done for. Put it away'
          : this.lamp
            ? 'One lamp in the house stays dark'
            : '',
    );
  }
  /** The lamp that stays dark now, or nothing. */
  get lamp() {
    const s = this.chores.state('bulb');
    return s && !this.chores.tour && s[1] !== FINISHED ? BULBS[s[2]] : '';
  }

  private offer(o: THREE.Object3D | null, p: THREE.Vector3): Usable | null {
    const { world, lamp, spare } = this;
    const { carry } = world;
    if (!lamp || !o || carry.busy) return null;
    const parts = (world.cfg.lamps[lamp]?.touch ?? []).map(n => world.objects.get(n));
    let on = false;
    for (let q: THREE.Object3D | null = o; q; q = q.parent) if (parts.includes(q)) on = true;
    if (!on) return null;
    if (carry.held === spare && spare.state === NEW)
      return { label: () => 'Change the bulb', reach: 2.2, use: () => this.change(lamp) };
    const base = world.usual(o, p);
    return (
      base && { ...base, label: () => `${base.label()}<small>The bulb burned out. New ones are in the garage</small>` }
    );
  }
  private change(lamp: string) {
    const { world, spare, chores } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const touch = world.cfg.lamps[lamp].touch!;
    const part = world.objects.get(touch.find(n => /\/bulb(-1)?$/.test(n)) ?? touch[0])!;
    const box = new THREE.Box3().setFromObject(part);
    const mid = box.getCenter(new THREE.Vector3());
    const base = mid.clone().setY(box.min.y - 0.012);
    const p = new THREE.Vector3();
    const up = new THREE.Vector3(0, 1, 0);
    const level = hands.level;
    const swing = (a: number) => level.clone().multiply(new THREE.Quaternion().setFromAxisAngle(up, a));
    const hold = (high: number, a: number, k: number) =>
      hands.hold(
        p
          .copy(base)
          .setY(base.y + high + spare.grip.y)
          .clone(),
        swing(a),
        k,
      );
    const look = (state: number) => {
      spare.state = state;
      carry.look(spare);
    };
    /** Three turns, for which the hand has to let go and grip again. way: 1 loosens. */
    const twist = function* (way: number): Steps {
      for (let n = 0; n < 3; n++) {
        sounds.play('ratchet', mid, 0.75 + 0.05 * n, 0.4);
        yield* hands.over(0.34, k => hold((way > 0 ? n + k : 3 - n - k) * 0.004, way * (0.5 - smooth(k)) * 1.3, 1));
        if (n < 2)
          yield* hands.over(0.16, k => hold((way > 0 ? n + 1 : 2 - n) * 0.004, way * (smooth(k) - 0.5) * 1.3, 1));
      }
    };
    hands.run(
      (function* (): Steps {
        const out = function* (seconds: number, state: number, there: number): Steps {
          yield* hands.over(seconds, k => hold(0.014 + 0.1 * k, 0, 1 - smooth(k)));
          look(state);
          yield* hands.over(0.12);
          yield* hands.over(0.45, k => hold(0.014 + 0.1 * (1 - k), 0, smooth(k) * there));
        };
        look(NONE);
        yield* hands.over(0.5, k => hold(0.05 * (1 - smooth(k)), 0, smooth(k)));
        part.visible = false;
        look(OLD);
        yield* twist(1);
        yield* out(0.4, NEW, 1);
        yield* twist(-1);
        look(NONE);
        part.visible = true;
        chores.work('bulb', 1 - chores.state('bulb')![0]);
        sounds.play('click', mid, 1.2, 0.8);
        world.day.setLamp(lamp, true);
        yield* hands.over(0.45, k => hold(0.05 * smooth(k), 0, 1 - smooth(k)));
        look(OLD);
        carry.pose = null;
        carry.laid(spare);
      })(),
      mid,
      () => {
        part.visible = true;
        look(this.lamp ? NEW : OLD);
      },
    );
  }
  /** Its last seconds: it flickers, a little longer dark every time. */
  private dying = 0;
  private was: string | null = null;
  private age = 0;
  private get gasps() {
    const t = LAST - this.dying;
    return this.dying > 0 && Math.sin(t * 23) + Math.sin(t * 9.7 + 1) > (t / LAST) * 2.6 - 1.7;
  }
  tick(dt: number) {
    const { lamp, world } = this;
    this.age += dt;
    if (this.dying > 0) this.dying -= dt;
    if (this.age > 10 && this.was === '' && lamp && !calm) this.dying = LAST;
    if (this.dying > 0 && this.dying <= dt && world.day.isLit(lamp)) {
      const p = world.cfg.lamps[lamp]?.touch?.[0];
      const o = p && world.objects.get(p);
      if (o) world.sounds.play('click', o.getWorldPosition(new THREE.Vector3()), 1.6, 0.4);
    }
    this.was = lamp;
  }
}
