// Coffee. The machine on the counter makes one mug at a time: it goes under the spout, the button is pressed, and it fills while it steams. Whoever drinks it is less tired for a while.
import * as THREE from 'three/webgpu';
import type { Thing } from '../engine/carry';
import { Around } from '../engine/around';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { carried, Shapes, turned, wire } from '../yard/shapes';

const MUGS = 4;
const TRAY = [-0.075, -0.045, 0.0438];
const BUTTON = [0.0285, -0.125, 0.2745];
const SPOUT = 0.226;
const BREW = 9;
const R = 0.0345;
const H = 0.088; // how many mugs there are, points of the machine, the seconds it takes, and the size of a mug

function mug() {
  const s = new Shapes()
    .add(
      'ceramic-navy',
      turned(
        [
          [0, 0.002],
          [R * 0.8, 0],
          [R * 0.93, 0.003],
          [R, 0.012],
          [R, H - 0.002],
          [R - 0.001, H],
        ],
        36,
      ),
    )
    .add(
      'ceramic-white',
      turned(
        [
          [R - 0.001, H],
          [R - 0.0025, H],
          [R - 0.0035, H - 0.003],
          [R - 0.004, 0.012],
          [R - 0.012, 0.007],
          [0, 0.006],
        ],
        36,
      ),
    )
    .add(
      'ceramic-navy',
      wire(
        [
          [R - 0.002, H * 0.8, 0],
          [R + 0.014, H * 0.84, 0],
          [R + 0.026, H * 0.66, 0],
          [R + 0.025, H * 0.4, 0],
          [R + 0.012, H * 0.22, 0],
          [R - 0.002, H * 0.2, 0],
        ],
        0.0046,
        10,
      ),
    );
  const coffee = new Shapes()
    .add(
      'drink-dark-brown',
      new THREE.CylinderGeometry(R - 0.0042, R - 0.0048, H - 0.02, 30).translate(0, (H - 0.02) / 2, 0),
    )
    .group('coffee-in-mug');
  coffee.position.y = 0.0075;
  coffee.userData.part = 'drink-coffee';
  return [s.group('coffee-mug'), coffee];
}

export class Coffee implements Work {
  private mugs: Thing[] = [];
  private brew: { t: Thing; k: number } | null = null;
  private stream: THREE.Mesh | null = null;
  private tray = new THREE.Vector3();
  private turn = 0;
  private time = 0;
  constructor(private world: World) {
    const home = world.cfg.placed?.['kitchen-coffee-maker'];
    if (!home) return;
    this.turn = THREE.MathUtils.degToRad(home[3]);
    this.tray = this.point(TRAY);
    for (let i = 0; i < MUGS; i++) {
      const [x, y] = [this.tray.x + (i % 2) * 0.07, -this.tray.z - 0.05 * Math.floor(i / 2)];
      this.mugs.push(
        carried(
          world,
          {
            item: `coffee-mug-${i + 1}`,
            kind: 'mug',
            say: 'coffee',
            room: 'kitchen',
            at: [x, y, this.tray.y],
            turn: home[3] - 60,
            height: H,
            grip: [0, 0, 0.045],
            show: { 'coffee-in-mug': { state: [1] } },
          },
          mug(),
          t => t !== this.brew?.t,
        ),
      );
    }
    const light = new Around(world.plan.roomOf('kitchen'));
    const s = (this.stream = new THREE.Mesh(
      new THREE.CylinderGeometry(0.0024, 0.0017, 1, 8, 1, true).translate(0, -0.5, 0),
    ));
    s.visible = s.castShadow = s.receiveShadow = false;
    s.userData.lively = true;
    void world.carry.lit(s, 'drink-dark-brown', this.tray, light).then(() => world.scene.add(s));
    world.offers.push((_, p) => this.offer(p));
  }
  /** A point of the machine in the house. */
  private point([x, y, z]: number[]) {
    const [hx, hy, hz, turn] = this.world.cfg.placed!['kitchen-coffee-maker'];
    return new THREE.Vector3(x, z, -y)
      .applyAxisAngle(new THREE.Vector3(0, 1, 0), THREE.MathUtils.degToRad(turn))
      .add(toThree([hx, hy, hz]));
  }
  private standing() {
    return (
      this.mugs.find(
        t =>
          t.put && t.state && t.holder < 0 && t.root.getWorldPosition(new THREE.Vector3()).distanceTo(this.tray) < 0.06,
      ) ?? null
    );
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry } = world;
    const home = world.cfg.placed!['kitchen-coffee-maker'];
    const q = p
      .clone()
      .sub(toThree(home))
      .applyAxisAngle(new THREE.Vector3(0, 1, 0), -this.turn);
    if (carry.busy || Math.abs(q.x) > 0.13 || Math.abs(q.z) > 0.17 || q.y < 0.01 || q.y > 0.41) return null;
    const { held } = carry;
    const say = (text: string): Usable => ({ label: () => text, use: () => {} });
    if (this.brew) return say('The coffee is running');
    if (held && this.mugs.includes(held)) return null;
    const there = this.standing();
    if (there) return held ? null : { label: () => 'Take the coffee', use: () => carry.take(there) };
    if (held) return null;
    if (!world.power.has('kitchen')) return say('The kitchen has no power');
    const full = 8;
    const t = this.mugs.find(t => !t.state) ?? this.mugs.find(t => t.holder < 0 && t !== held && t.used >= full);
    return t ? { label: () => 'Make coffee', reach: 2, use: () => this.make(t) } : say('All mugs are in use');
  }
  private make(t: Thing) {
    const { world, tray } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const level = hands.level;
    const self = this;
    const out = new THREE.Vector3(0, 0, 0.17).applyAxisAngle(new THREE.Vector3(0, 1, 0), this.turn);
    const grip = new THREE.Vector3(0, t.grip.y, 0);
    const button = this.point(BUTTON);
    const p = new THREE.Vector3();
    t.used = 0;
    t.level = 0;
    t.state = 1;
    let runs = false;
    hands.run(
      (function* (): Steps {
        hands.fetch(t);
        yield* hands.over(0.3);
        const front = tray.clone().add(out).add(grip);
        const there = tray.clone().add(grip);
        yield* hands.over(0.45, k => hands.hold(front, level, smooth(k)));
        yield* hands.over(0.35, k => hands.hold(p.lerpVectors(front, there, smooth(k)).clone(), level, 1));
        carry.put({ point: tray.clone(), yaw: self.turn - 1.05, parent: world.scene });
        t.level = 0;
        carry.look(t);
        carry.pose = null;
        yield* hands.reach(
          button.clone().add(new THREE.Vector3(-0.012, -0.075, 0.03)),
          level,
          'open',
          () => {
            sounds.play('click', button);
            runs = true;
            self.brew = { t, k: 0 };
          },
          0.15,
        );
      })(),
      tray,
      () => {
        if (!runs) {
          t.level = 1;
          if (t === carry.held) carry.put(null);
          else carry.home(t);
        }
      },
    );
  }

  tick(dt: number) {
    const { brew: b, stream, tray, world } = this;
    this.time += dt;
    if (!stream) return;
    const { sounds, carry } = world;
    if (b) {
      if (!world.power.has('kitchen') || b.t.holder >= 0 || b.t === carry.held || !b.t.put) {
        this.brew = null;
        b.t.level = 1;
        stream.visible = false;
        sounds.hold('coffee', 'pour', tray, false);
        return;
      }
      b.k = Math.min(1, b.k + dt / BREW);
      const run = Math.min(1, Math.max(0, (b.k - 0.12) / 0.8));
      const on = run > 0 && run < 1;
      const top = this.point([TRAY[0], TRAY[1], SPOUT]);
      const high = tray.y + 0.0075 + (H - 0.02) * run;
      b.t.level = Math.max(0.001, run);
      carry.look(b.t);
      stream.visible = on;
      const thin = run > 0.92 ? 0.5 : 0.9 + 0.1 * Math.sin(this.time * 31);
      stream.position.copy(top);
      stream.scale.set(thin, Math.max(0.001, (top.y - high) * Math.min(1, run * 25)), thin);
      stream.updateMatrixWorld();
      sounds.hold('coffee', 'pour', tray, on);
      if (on) sounds.tune('coffee', tray, 0.75 + 0.35 * run, 0.35);
      if (b.k === 1) {
        this.brew = null;
        b.t.level = 1;
        carry.look(b.t);
        carry.laid(b.t);
        stream.visible = false;
        sounds.hold('coffee', 'pour', tray, false);
        sounds.play('ready', tray, 1.25, 0.35);
      }
    }
  }
}
