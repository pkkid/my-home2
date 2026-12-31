// Things that do something when one tries them: a globe that spins, a piggy bank that rattles, plush toys that squeak, and the water dispenser in the nook. Nothing here is a chore.
import * as THREE from 'three/webgpu';
import { NEAR, type Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import { reshape } from '../engine/flat';
import { moved } from '../engine/still';
import { Tap } from '../engine/water';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { needs } from '../needs';

// ------------------------------------------------ the toys
interface Toy {
  item: string;
  does: string;
  sound: 'coins' | 'squeak';
  rate: number;
}
const TOYS: Toy[] = [
  { item: 'bedroom-b-dresser-bank', does: 'Shake it', sound: 'coins', rate: 1 },
  { item: 'bedroom-a-panda-plush', does: 'Squeeze it', sound: 'squeak', rate: 0.74 },
  { item: 'bedroom-b-plush-duck', does: 'Squeeze it', sound: 'squeak', rate: 1.12 },
  { item: 'bedroom-b-plush-penguin', does: 'Squeeze it', sound: 'squeak', rate: 1.34 },
];
/** What a toy is worth, and how many seconds later it is worth something again. */
const FUN = 0.012;
const AGAIN = 6;

class Toys {
  private count = 0;
  private last = 0;
  private worth = 0;
  constructor(private world: World) {
    TOYS.forEach((t, i) => world.carry.works.set(t.item, () => ({ label: t.does, use: () => this.play(t, i) })));
    world.shared.set('toy', {
      start: '0,0',
      news: () => [this.count, this.last],
      hear: ([n, i]) => {
        const anew = n !== this.count;
        this.count = n;
        this.last = i;
        if (anew) this.other(i);
      },
    });
  }
  /** Somebody else does it. */
  private other(i: number) {
    const t = TOYS[i];
    const { carry, sounds } = this.world;
    const { spot } = this.world.dartroom;
    const holder = carry.things.find(q => q.cfg.item === t?.item)?.holder ?? -1;
    const p = holder >= 0 ? spot(holder) : null;
    if (!t || !p) return;
    const at = p.at.clone().setY(p.at.y + 1.1);
    this.sound(t, at);
    if (t.sound === 'coins') setTimeout(() => sounds.play('coins', at, 1.1), 260);
  }
  private sound(t: Toy, at: THREE.Vector3) {
    this.world.sounds.play(t.sound, at, t.rate * (0.96 + 0.08 * Math.random()));
  }
  private play(t: Toy, i: number) {
    const { world } = this;
    const hands = world.doing;
    const { carry } = world;
    const held = carry.held;
    if (!held) return;
    const from = carry.grip.getWorldPosition(new THREE.Vector3());
    const turn = carry.grip.getWorldQuaternion(new THREE.Quaternion());
    const cam = hands.camera();
    const local = cam.worldToLocal(from.clone()).divideScalar(NEAR);
    const own = cam.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(turn);
    const p = new THREE.Vector3();
    const q = new THREE.Quaternion();
    const e = new THREE.Euler();
    const size = held.root.scale.clone();
    this.count = (this.count + 1) % 1000;
    this.last = i;
    const put = (x: number, y: number, z: number, roll: number) =>
      hands.hold(
        cam.localToWorld(p.set(local.x + x, local.y + y, local.z + z)).clone(),
        cam
          .getWorldQuaternion(q)
          .multiply(own)
          .multiply(TILT.setFromEuler(e.set(0, 0, roll)))
          .clone(),
      );
    const self = this;
    const done = () => {
      held.root.scale.copy(size);
    };
    if (needs && performance.now() / 1000 - this.worth > AGAIN) {
      this.worth = performance.now() / 1000;
      needs.give('relaxed', FUN);
    }
    hands.run(
      (function* (): Steps {
        if (t.sound === 'coins') {
          yield* hands.over(0.18, k => put(-0.05 * smooth(k), 0.05 * smooth(k), 0, 0));
          for (let n = 0; n < 2; n++) {
            self.sound(t, from);
            yield* hands.over(0.26, k =>
              put(-0.05, 0.05 + 0.032 * Math.sin(k * Math.PI * 4), 0, 0.16 * Math.sin(k * Math.PI * 4 + 0.7)),
            );
          }
          yield* hands.over(0.18, k => put(-0.05 * (1 - smooth(k)), 0.05 * (1 - smooth(k)), 0, 0));
        } else {
          self.sound(t, from);
          yield* hands.over(0.42, k => {
            const s = Math.sin(Math.PI * Math.min(1, k * 1.25)) ** 0.8;
            put(0, 0, 0, 0);
            held.root.scale.set(size.x * (1 - 0.13 * s), size.y * (1 + 0.05 * s), size.z * (1 + 0.04 * s));
          });
        }
        done();
        carry.pose = null;
      })(),
      hands.eye,
      done,
    );
  }
}
const TILT = new THREE.Quaternion();

// ------------------------------------------------ the globe
/** The axis of the ball and its middle, in the axes of its asset (assets/globe-dark/build.py), and how the ball was turned when it was made. */
const AXIS = toThree([-0.3253, 0.2278, 0.9178]).normalize();
const MIDDLE = toThree([0, 0, 0.2395]);
const LEAN = new THREE.Matrix4()
  .makeRotationZ(THREE.MathUtils.degToRad(145))
  .multiply(new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(23.4)))
  .invert();
const FACING = 36;
const GLOBE = 'globe';
const PUSH = 9;
const DRAG = 0.42;
const PLACES: [string, number, number][] = [
  ['Greenland', 72, -41],
  ['Iceland', 65, -18],
  ['Norway', 62, 9],
  ['Ireland', 53, -8],
  ['Spain', 40, -4],
  ['Italy', 43, 12],
  ['Greece', 39, 22],
  ['Poland', 52, 19],
  ['Turkey', 39, 35],
  ['Egypt', 27, 30],
  ['Morocco', 32, -6],
  ['the Sahara', 23, 8],
  ['Ghana', 8, -1],
  ['Nigeria', 9, 8],
  ['Kenya', 0, 38],
  ['Congo', -2, 23],
  ['Tanzania', -6, 35],
  ['Namibia', -22, 17],
  ['South Africa', -30, 24],
  ['Madagascar', -19, 47],
  ['Saudi Arabia', 24, 45],
  ['Iran', 32, 54],
  ['India', 21, 78],
  ['Nepal', 28, 84],
  ['Kazakhstan', 48, 67],
  ['Siberia', 62, 100],
  ['Mongolia', 46, 104],
  ['China', 34, 105],
  ['Japan', 36, 138],
  ['Thailand', 15, 101],
  ['Vietnam', 16, 107],
  ['the Philippines', 12, 122],
  ['Borneo', 1, 114],
  ['Indonesia', -5, 105],
  ['New Guinea', -6, 143],
  ['Australia', -25, 134],
  ['Tasmania', -42, 147],
  ['New Zealand', -42, 173],
  ['Fiji', -18, 178],
  ['Hawaii', 20, -156],
  ['Tahiti', -17, -149],
  ['Easter Island', -27, -109],
  ['Alaska', 64, -152],
  ['Canada', 56, -106],
  ['Quebec', 52, -72],
  ['the Rocky Mountains', 42, -110],
  ['Kansas', 38, -98],
  ['Florida', 28, -82],
  ['Mexico', 23, -102],
  ['Cuba', 22, -79],
  ['Costa Rica', 10, -84],
  ['Colombia', 4, -73],
  ['Ecuador', -1, -78],
  ['the Galapagos', -0.5, -91],
  ['Peru', -10, -75],
  ['Brazil', -10, -52],
  ['Bolivia', -17, -65],
  ['Chile', -33, -71],
  ['Argentina', -36, -65],
  ['Patagonia', -47, -71],
  ['Antarctica', -80, 0],
  ['Antarctica', -78, 120],
  ['Antarctica', -78, -110],
  ['the North Pole', 88, 0],
];
const SEAS: [string, number, number][] = [
  ['the Pacific', 0, -140],
  ['the Pacific', 30, -160],
  ['the Pacific', -35, -120],
  ['the Pacific', 15, 165],
  ['the Pacific', 35, 165],
  ['the Atlantic', 30, -45],
  ['the Atlantic', 0, -25],
  ['the Atlantic', -35, -15],
  ['the Indian Ocean', -20, 80],
  ['the Indian Ocean', 5, 65],
  ['the Southern Ocean', -60, 90],
  ['the Southern Ocean', -60, -60],
  ['the Southern Ocean', -60, -150],
  ['the Arctic Ocean', 80, 150],
];
const towards = (lat: number, lon: number) => {
  const a = THREE.MathUtils.degToRad(lat);
  const b = THREE.MathUtils.degToRad(lon - FACING);
  return new THREE.Vector3(Math.sin(b) * Math.cos(a), -Math.cos(b) * Math.cos(a), Math.sin(a));
};

class Globe {
  private thing: Thing | null = null;
  private balls: { m: THREE.Mesh; p: THREE.Vector3; q: THREE.Quaternion }[] = [];
  private angle = 0;
  private speed = 0;
  private count = 0;
  private found = '';
  private told = 0;
  constructor(private world: World) {
    world.shared.set('globe', {
      start: '0',
      news: () => [this.count],
      hear: ([n]) => {
        if (n !== this.count) {
          this.count = n;
          this.push();
        }
      },
    });
    world.offers.push((_, p) => this.offer(p));
  }
  /** Its ball by itself. Null while the room is on its way. */
  private ready() {
    if (this.thing) return this.thing;
    const t = this.world.small.keep(GLOBE);
    if (!t) return null;
    this.thing = t;
    t.root.updateWorldMatrix(true, true);
    const back = t.root.matrixWorld.clone().invert();
    const maps: THREE.Mesh[] = [];
    t.root.traverse(o => {
      const m = o as THREE.Mesh;
      if (m.isMesh && m.userData.material === 'globe-map-dark') maps.push(m);
    });
    for (const m of maps) {
      const own = back.clone().multiply(m.matrixWorld);
      const p = new THREE.Vector3();
      const q = new THREE.Quaternion();
      own.decompose(p, q, m.scale);
      t.root.add(m);
      m.position.copy(p);
      m.quaternion.copy(q);
      m.updateMatrixWorld(true);
      this.balls.push({ m, p, q });
    }
    reshape();
    return t;
  }
  private push() {
    if (!this.ready()) return;
    this.found = '';
    this.speed = Math.min(16, this.speed + PUSH);
    const at = this.middle();
    if (at) this.world.sounds.play('swish', at, 1.5, 0.6);
  }
  private middle() {
    return this.thing ? this.thing.root.localToWorld(MIDDLE.clone()) : null;
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry } = world;
    const home = world.cfg.placed?.[GLOBE];
    if (!home || carry.held || carry.busy) return null;
    const t = this.thing;
    if (t && (t.holder >= 0 || !t.root.visible)) return null;
    const mid = this.middle() ?? toThree(home).add(MIDDLE);
    if (p.distanceTo(mid) > 0.27 || p.y < mid.y - 0.26) return null;
    const take = () => {
      const t = this.ready();
      if (t) carry.take(t);
    };
    const also = () => ({ label: 'Take the globe', use: take });
    return this.speed > 0.6
      ? { label: () => 'Put a finger on it', reach: 1.9, use: () => this.stop(p.clone()) }
      : {
          label: () => (this.found ? `${this.found}. Spin again` : 'Spin the globe'),
          reach: 1.9,
          use: () => this.spin(),
          also,
        };
  }
  private spin() {
    const { world } = this;
    const mid = this.middle() ?? toThree(world.cfg.placed![GLOBE]).add(MIDDLE);
    const hands = world.doing;
    const side = hands.eye.sub(mid).setY(0).normalize();
    const to = mid
      .clone()
      .addScaledVector(side, 0.15)
      .add(new THREE.Vector3(0, -0.02, 0));
    hands.run(
      hands.reach(
        to,
        hands.level,
        'open',
        () => {
          this.count = (this.count + 1) % 1000;
          this.push();
        },
        0.06,
      ),
      mid,
      () => {},
    );
  }
  /** Stops it with a finger, and reads what is below it. */
  private stop(p: THREE.Vector3) {
    const mid = this.middle();
    if (!mid) return;
    const { world } = this;
    const hands = world.doing;
    const out = hands.eye.sub(mid).normalize();
    const at = mid.clone().addScaledVector(out, 0.14);
    hands.run(
      hands.reach(
        at
          .clone()
          .add(new THREE.Vector3(0.004, -0.09, 0))
          .addScaledVector(out, 0.02),
        hands.level,
        'open',
        () => {
          this.speed = 0;
          world.sounds.play('thud', p, 2, 0.25);
          this.found = this.name(out);
          this.told = 9;
          needs.give('relaxed', 0.01);
        },
        0.45,
      ),
      mid,
      () => {},
    );
  }
  private name(out: THREE.Vector3) {
    const d = out
      .clone()
      .applyQuaternion(this.thing!.root.getWorldQuaternion(new THREE.Quaternion()).invert())
      .applyAxisAngle(AXIS, -this.angle);
    const v = new THREE.Vector3(d.x, -d.z, d.y).applyMatrix4(LEAN);
    const best = (list: typeof PLACES) =>
      list.map(([n, a, b]) => ({ n, far: v.angleTo(towards(a, b)) })).sort((a, b) => a.far - b.far)[0];
    const land = best(PLACES);
    const sea = best(SEAS);
    return land.far < 0.17 || land.far < sea.far * 0.55
      ? `Your finger is on ${land.n}`
      : `Your finger is in ${sea.n}. Splash`;
  }
  tick(dt: number) {
    if (this.told > 0 && (this.told -= dt) <= 0) this.found = '';
    if (!this.speed) return;
    this.speed = this.speed < 0.05 ? 0 : this.speed * Math.exp(-dt * DRAG) - Math.min(this.speed * 0.5, 0.12 * dt);
    this.angle = (this.angle + this.speed * dt) % (Math.PI * 2);
    const turn = TILT.clone().setFromAxisAngle(AXIS, this.angle);
    for (const { m, p, q } of this.balls) {
      m.position.copy(p).sub(MIDDLE).applyQuaternion(turn).add(MIDDLE);
      m.quaternion.copy(turn).multiply(q);
      m.updateMatrixWorld(true);
      moved(m);
    }
  }
}

// ------------------------------------------------ the water dispenser
const DISPENSER = 'nook-water-dispenser';
const OUTLET = [0, -0.095, 0.683];
const RUNS = 6;
class Dispenser {
  private tap: Tap | null = null;
  private left = 0;
  constructor(private world: World) {
    const home = world.cfg.placed?.[DISPENSER];
    const room = world.plan.roomOf('nook');
    if (!home || !room) return;
    const [x, y, z] = OUTLET;
    const a = THREE.MathUtils.degToRad(home[3]);
    const c = Math.cos(a);
    const s = Math.sin(a);
    this.tap = new Tap(
      {
        id: `${DISPENSER}/water`,
        item: DISPENSER,
        say: 'cold water',
        room: 'nook',
        kind: 'stream',
        at: [home[0] + x * c - y * s, home[1] + x * s + y * c, home[2] + z],
        way: [0, 0, -1],
        radius: 0.0042,
        levers: [],
        parts: [],
        valve: [],
      },
      room,
      world.scene,
      n => world.objects.get(n)!,
      (ray, far) => world.picker.aim(ray, far),
      world.sounds,
      () => false,
    );
    world.taps.push(this.tap);
    world.offers.push((_, p) => this.offer(p));
  }
  private offer(p: THREE.Vector3): Usable | null {
    const { tap, world } = this;
    if (!tap || world.carry.held || world.carry.busy) return null;
    const [x, y, z] = world.cfg.placed![DISPENSER];
    if (Math.abs(p.x - x) > 0.18 || Math.abs(-p.z - y) > 0.21 || p.y < z + 0.5 || p.y > z + 1.02) return null;
    return {
      quick: true,
      label: () => tap.label(),
      use: () => {
        world.sounds.play('click', toThree(tap.cfg.at), 1.1);
        tap.use();
        this.left = RUNS;
      },
    };
  }
  /** Nobody's floor gets wet: it stops by itself. */
  tick(dt: number) {
    const { tap } = this;
    if (tap?.on && !this.world.carry.busy && (this.left -= dt) <= 0) tap.use();
  }
}

export class Playthings implements Work {
  private globe: Globe;
  private water: Dispenser;
  constructor(world: World) {
    new Toys(world);
    this.globe = new Globe(world);
    this.water = new Dispenser(world);
  }
  tick(dt: number) {
    this.globe.tick(dt);
    this.water.tick(dt);
  }
}
