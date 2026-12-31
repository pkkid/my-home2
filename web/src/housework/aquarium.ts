// Cleaning the aquariums. The front glass of both is wiped with a magnet (tank.ts). The large one also gets some new water: a hose lets a quarter of it run into a bucket, the bucket is emptied and filled
// again at the kitchen sink or the tub, and poured back. The line of the water really sinks and rises, for everybody, and the fish stay below it. How far it is: web/server/aquarium.ts.
import * as THREE from 'three/webgpu';
import { CLOUDY, LOW, step } from '../../server/aquarium.ts';
import { FINISHED } from '../../server/chores.ts';
import { LEFT, TANKS } from '../../server/housework.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import { reshape } from '../engine/flat';
import type { Room } from '../engine/materials';
import { moved } from '../engine/still';
import { wet, type Tap } from '../engine/water';
import type { Usable, World } from '../engine/world';
import { at, below, carried, settle, Shapes, show, turned, wire } from '../yard/shapes';
import type { Work } from './index';
import { Magnet, Pane, Tea } from './tank';

/** The tanks: the room they are seen from and a place in front of them, how high their water stands, and where the glass begins above the rim or the foot. */
const PLACES = [
  { zone: 'hall', eye: [0.05, 3, 1.2], water: 1.16, floor: 0.7505 },
  { zone: 'bedroom-a', eye: [-3.2, 5.4, 3.8], water: 3.809, floor: 3.611 },
];
const DROP = 0.102;
const DRAIN = 13;
const POUR = 6;
const FILL = 4.5;
const SPILL = 2.2;
const AWAY = 9; // how far the water sinks in meters, the seconds of each step, and from where on nobody sees it move
/** Beside the lamp, where the front lid is taken off for it: left and right, the front of the rim, and where the bucket stands. */
const X = 0.16;
const RIM = -4.54;
const STAND = -4.29;
/** Where buckets are emptied and filled: how far the bucket stands from the stream, and how high its lip is over the basin. */
const SINKS: { fits: (t: Tap) => boolean; way: number; lip: number }[] = [
  { fits: t => t.cfg.room === 'kitchen' && t.cfg.kind === 'stream', way: 0.07, lip: 1.02 },
  { fits: t => /^hall-bath-tub.*\/tub$/.test(t.cfg.id), way: 0.09, lip: 3.14 },
];
const EMPTY = 0;
const OLD = 1;
const CLEAN = 2;
const PIVOT = 0.235;
const LIP = [0.015, 0.132];
const HANDLE = 0.1; // what is in the bucket, how high its handle turns, its lip from there, and how high the handle stands
const CLOSET = [-1.43, 1.155];
const UP = new THREE.Vector3(0, 1, 0);

export class Aquarium implements Work {
  private panes: (Pane | null)[] = [];
  private magnet: Magnet;
  private bucket: Thing;
  private body: THREE.Object3D;
  private waters: THREE.Object3D[];
  private hose: THREE.Object3D;
  private streams = new Map<Room, THREE.Mesh>();
  private water: { mesh: THREE.Object3D; y: number }[] = [];
  private edge: { mesh: THREE.Mesh; at: THREE.BufferAttribute; which: { i: number; y: number }[] } | null = null;
  private lid: THREE.Object3D | undefined;
  private low = -1;
  private tea: THREE.Mesh | null = null;
  private high = 1;
  private shown = -1;
  private busy = false;
  private since = 1;
  private get tank() {
    return this.world.shoals.find(s => s.item === TANKS[0]);
  }

  /** feed: what feeding the fish offers at the same place. */
  constructor(
    private world: World,
    private chores: Chores,
    private feed: (o: THREE.Object3D | null, at: THREE.Vector3) => Usable | null,
  ) {
    const mesh = (n: string) => {
      let m: THREE.Mesh | null = null;
      world.objects.get(n)?.traverse(o => {
        if (!m && (o as THREE.Mesh).isMesh) m = o as THREE.Mesh;
      });
      return m as THREE.Mesh | null;
    };
    this.panes = TANKS.map((item, i) => {
      const m = mesh(`${item}/glass-front`);
      const p = PLACES[i];
      return m && world.rooms.get(p.zone) ? new Pane(world, i, m, p.zone, toThree(p.eye), p.water, p.floor) : null;
    });
    this.magnet = new Magnet(world, (i, set, all) => this.tell(all ? [[i, 0]] : set));
    world.closeup = this.magnet;
    const top = world.objects.get(`${TANKS[0]}/water`);
    if (top) this.water.push({ mesh: top, y: top.position.y });
    this.lid = world.objects.get(`${TANKS[0]}/lid-front-right`);
    const line = mesh(`${TANKS[0]}/glass-edges`);
    if (line) this.learn(line);
    const [front] = this.panes;
    const home = world.kept.get(PLACES[0].zone)?.group;
    if (top && front && home) {
      const space = new THREE.Box3().setFromObject(top);
      space.min.y = PLACES[0].floor;
      space.max.y = PLACES[0].water;
      this.tea = new Tea(space, front.film.out).mesh;
      this.high = this.tea.scale.y;
      home.add(this.tea);
      reshape();
    }
    // The bucket hangs in its handle, so that it can be tipped. Everything in it turns with it.
    const R = (y: number) => 0.0915 + (0.0355 * y) / 0.24;
    const body = new Shapes()
      .add(
        'plastic-white',
        turned(
          [
            [0, 0],
            [0.095, 0],
            [0.1, 0.004],
            [0.128, 0.24],
            [0.134, 0.241],
            [0.135, 0.248],
            [0.13, 0.25],
            [0.124, 0.247],
            [0.0955, 0.006],
            [0, 0.006],
          ],
          40,
        ),
        at(0, -PIVOT, 0),
      )
      .group('bucket-body');
    const disc = (material: string, name: string) => {
      const g = new Shapes().add(material, new THREE.CircleGeometry(1, 36).rotateX(-Math.PI / 2)).group(name);
      g.scale.setScalar(R(0.2));
      return g;
    };
    const handle = new Shapes()
      .add(
        'metal-aluminum-satin',
        wire(
          Array.from({ length: 13 }, (_, i) => {
            const a = (Math.PI * i) / 12;
            return [Math.cos(a) * 0.137, PIVOT + Math.sin(a) * HANDLE, 0];
          }),
          0.0022,
        ),
      )
      .add(
        'plastic-white',
        new THREE.CylinderGeometry(0.0085, 0.0085, 0.085, 14).rotateZ(Math.PI / 2),
        at(0, PIVOT + HANDLE - 0.001, 0),
      )
      .group('bucket-handle');
    const coil = new Shapes()
      .add(
        'plastic-milky',
        wire(
          Array.from({ length: 40 }, (_, i) => {
            const a = i * 0.52;
            const r = 0.076 - 0.01 * Math.sin(i * 1.7);
            return [Math.cos(a) * r, 0.016 + i * 0.0016, Math.sin(a) * r];
          }),
          0.006,
          8,
        ),
        at(0, -PIVOT, 0),
      )
      .group('bucket-hose');
    this.body = body;
    this.waters = [disc('liquid-lime', 'bucket-old'), disc('liquid-water', 'bucket-clean')];
    const inside = [...this.waters, coil];
    for (const o of [body, ...inside]) o.position.y = PIVOT;
    const floor = below(world, CLOSET[0], CLOSET[1], 0.6, 1)?.point.y ?? 0;
    this.bucket = carried(
      world,
      {
        item: 'aquarium-bucket',
        kind: 'bucket',
        say: 'bucket',
        room: 'closet-foyer-left',
        at: [CLOSET[0], CLOSET[1], floor],
        turn: 90,
        height: 0.25,
        grip: [0, 0, PIVOT + HANDLE],
        show: { 'bucket-old': { state: [OLD] }, 'bucket-clean': { state: [CLEAN] }, 'bucket-hose': { state: [EMPTY] } },
      },
      [body, handle, ...inside],
    );
    for (const o of inside) {
      o.position.y = 0;
      body.add(o);
    }
    this.fill(1);
    this.hose = settle(
      world,
      new Shapes()
        .add(
          'plastic-milky',
          wire(
            [
              [X, 0.955, -4.622],
              [X, 1.08, -4.622],
              [X, 1.195, -4.614],
              [X, 1.247, -4.586],
              [X, 1.2565, -4.553],
              [X, 1.232, -4.514],
              [X, 1.1, -4.488],
              [X, 0.75, -4.452],
              [X, 0.4, -4.36],
              [X, 0.2, STAND - 0.02],
              [X, 0.12, STAND + 0.01],
            ],
            0.0065,
            10,
          ),
        )
        .add(
          'plastic-milky',
          turned(
            [
              [0.0165, 0],
              [0.0165, 0.11],
              [0.008, 0.128],
            ],
            18,
          ),
          at(X, 0.85, -4.622),
        )
        .group('siphon'),
      world.plan.roomOf('foyer')!,
    );
    this.hose.visible = false;
    world.offers.unshift((o, p) => this.offer(o, p));
    world.carry.hints.set('bucket', t => this.hint(t));
  }

  // ---------------------------------------------- how far it is

  private get state() {
    return this.chores.state('aquarium');
  }
  /** How much one of its numbers needs it. A finished chore needs nothing until it is on the list again. */
  private need(i: number) {
    const s = this.state;
    return !s || this.chores.tour || s[1] === FINISHED || s[2 + i] <= LEFT ? 0 : s[2 + i];
  }
  private tell(set: [number, number][]) {
    const s = this.state;
    if (!s || s[1] === FINISHED) return;
    const { add, set: all } = step(s, set);
    this.chores.work('aquarium', add, all);
  }
  /** What the bucket is good for now. */
  private hint(t: Thing) {
    if (this.world.carry.busy) return '';
    if (t.state === OLD) return 'Empty it into the kitchen sink or the tub';
    if (!this.need(CLOUDY)) return t.state ? 'The aquarium has enough water. Pour it out at the sink' : '';
    if (t.state === CLEAN) return 'Pour it into the aquarium in the foyer';
    return this.low > 0.95
      ? 'Fill it at the kitchen sink or the tub'
      : 'Let some water out of the aquarium in the foyer';
  }

  private offer(o: THREE.Object3D | null, p: THREE.Vector3): Usable | null {
    const { world, bucket } = this;
    const { carry } = world;
    if (carry.busy || this.magnet.busy || (carry.held && carry.held !== bucket) || !world.fairly()) return null;
    if (carry.held) return this.serve(p);
    const i = this.panes.findIndex(
      (q, k) =>
        q &&
        Math.abs(p.clone().sub(q.middle).dot(q.right)) < q.wide / 2 + 0.03 &&
        Math.abs(p.y - q.middle.y) < q.high / 2 + 0.1 &&
        Math.abs(p.clone().sub(q.middle).dot(q.film.out)) < (k ? 0.28 : 0.5),
    );
    const pane = this.panes[i];
    if (!pane || world.doing.eye.sub(pane.middle).dot(pane.film.out) < 0.15) return null;
    const food = this.feed(o, p);
    const also = () => {
      const f = food ?? world.usual(o, p);
      return f && { label: f.label(), use: f.use };
    }; // the tank is also the switch of its lamp
    if (this.need(i)) return { label: () => 'Clean the glass', reach: 2, use: () => this.magnet.open(pane), also };
    return !i && this.need(CLOUDY) && !food
      ? {
          label: () => 'It needs some new water. The bucket is in the left closet by the front door',
          use: () => {},
          also,
        }
      : null;
  }
  /** What can be done with the bucket here. */
  private serve(p: THREE.Vector3): Usable | null {
    const { world, bucket } = this;
    const { state } = bucket;
    const tank = this.panes[0];
    if (
      tank &&
      Math.abs(p.x - tank.middle.x) < 0.7 &&
      p.y < 1.5 &&
      Math.abs(p.z - tank.middle.z) < 0.5 &&
      this.need(CLOUDY)
    ) {
      if (state === CLEAN && this.low > 0.02)
        return { label: () => 'Pour the water in', reach: 2, use: () => this.pour() };
      if (state === EMPTY && this.low < 0.95)
        return { label: () => 'Let some water out', reach: 2, use: () => this.drain() };
      return null;
    }
    for (const s of SINKS) {
      const tap = world.taps.find(s.fits);
      if (!tap) continue;
      const [x, y, z] = tap.cfg.at;
      if (Math.hypot(p.x - x, p.z + y) > 0.45 || p.y > z + 0.35 || p.y < z - 0.6) continue;
      const also = () => ({ label: tap.label(), use: () => tap.use() });
      if (state) return { label: () => 'Empty the bucket', use: () => this.empty(tap, s), also };
      return this.need(CLOUDY) && this.low > 0.02
        ? { label: () => 'Fill the bucket', use: () => this.refill(tap, s), also }
        : null;
    }
    return null;
  }

  // ---------------------------------------------- the bucket

  /** How full it is, from 0 to 1, and how far it is tipped. The water in it stays level. */
  private fill(k: number, tip = 0) {
    const y = 0.02 + 0.185 * k;
    this.body.rotation.x = -tip;
    for (const o of this.waters) {
      const r = 0.0915 + (0.0355 * y) / 0.24;
      o.position.y = y - PIVOT;
      o.rotation.x = tip;
      o.scale.set(r, r, r * Math.max(0.2, Math.cos(tip)));
    }
    this.body.updateMatrixWorld(true);
  }
  private becomes(state: number) {
    this.bucket.state = state;
    this.world.carry.look(this.bucket);
  }
  private puts(point: THREE.Vector3) {
    const { carry } = this.world;
    carry.put({ point, yaw: 0, parent: this.world.scene });
    carry.pose = null;
  }
  /** Water that falls from here to there. */
  private stream(from: THREE.Vector3 | null, to = 0) {
    if (!from) {
      for (const m of this.streams.values()) m.visible = false;
      return;
    }
    const room = this.world.plan.roomAt(from) ?? this.world.plan.outside;
    let m = this.streams.get(room);
    if (!m) {
      m = new THREE.Mesh(new THREE.CylinderGeometry(1, 0.6, 1, 14, 6, true).translate(0, -0.5, 0), wet(room, 0.34));
      m.name = 'pour';
      m.castShadow = m.receiveShadow = m.frustumCulled = false;
      m.renderOrder = 3;
      m.userData.lively = true;
      this.world.scene.add(m);
      this.streams.set(room, m);
    }
    m.visible = true;
    m.position.copy(from);
    m.scale.set(0.017, Math.max(0.01, from.y - to), 0.007);
    m.quaternion.copy(this.world.doing.level);
    m.updateMatrixWorld(true);
  }
  /** Tips the bucket so that its lip is right here, and pours until it is empty. f hears how much is gone. */
  private *tips(lip: THREE.Vector3, down: () => number, seconds: number, f: (k: number) => void): Steps {
    const self = this;
    const { world } = this;
    const hands = world.doing;
    const face = hands.level;
    const back = new THREE.Vector3(0, 0, 1).applyQuaternion(face);
    const grip = (tip: number, up: number) =>
      lip
        .clone()
        .addScaledVector(back, LIP[0] * Math.sin(tip) + LIP[1] * Math.cos(tip))
        .addScaledVector(UP, HANDLE - LIP[0] * Math.cos(tip) + LIP[1] * Math.sin(tip) + up);
    yield* hands.over(0.75, k => hands.hold(grip(0, 0.04 + 0.12 * (1 - smooth(k))), face, smooth(k)));
    yield* hands.over(0.6, k => {
      const a = 0.75 * smooth(k);
      self.fill(1, a);
      hands.hold(grip(a, 0.04 * (1 - smooth(k))), face, 1);
    });
    yield* hands.over(seconds, k => {
      const a = 0.75 + 1.05 * k;
      const end = Math.max(0, (k - 0.93) / 0.07);
      self.fill(1 - k, a);
      hands.hold(grip(a, 0), face, 1);
      self.stream(end < 1 ? lip : null, down());
      world.sounds.hold('bucket', 'pour', lip, k < 0.95);
      world.sounds.tune('bucket', lip, 0.8 + 0.25 * k, 1.5);
      f(k);
    });
    self.stream(null);
    world.sounds.hold('bucket', 'pour', null, false);
    self.becomes(EMPTY);
    yield* hands.over(0.5, k => {
      const a = 1.8 * (1 - smooth(k));
      self.fill(0, a);
      hands.hold(grip(a, 0.06 * k), face, 1 - 0.5 * smooth(k));
    });
    self.fill(1);
  }
  private quiet(tap?: Tap) {
    this.busy = false;
    this.stream(null);
    this.world.sounds.hold('bucket', 'pour', null, false);
    this.world.sounds.hold('siphon', 'pour', null, false);
    show(this.world, this.hose, false);
    if (this.lid) show(this.world, this.lid, true);
    this.fill(1);
    if (tap?.on) tap.use();
  }

  /** The hose goes over the rim into the bucket on the floor, and the water runs down by itself. */
  private drain() {
    const { world, bucket } = this;
    const hands = world.doing;
    const self = this;
    const stand = new THREE.Vector3(X, 0, STAND);
    const from = Math.max(0, this.low);
    stand.y = below(world, X, -STAND, 0.55, 1)?.point.y ?? 0;
    const top = new THREE.Vector3(X, 1.255, RIM - 0.01);
    const rim = top.clone().setZ(RIM + 0.1);
    this.busy = true;
    let ran = 0;
    const steps = function* (): Steps {
      const over = stand.clone().addScaledVector(UP, PIVOT + HANDLE);
      yield* hands.over(0.6, k =>
        hands.hold(over.clone().addScaledVector(UP, 0.25 * (1 - smooth(k))), new THREE.Quaternion(), smooth(k)),
      );
      self.puts(stand);
      self.becomes(OLD);
      self.fill(0);
      world.sounds.play('thud', stand, 1.4, 0.4);
      if (self.lid) show(world, self.lid, false);
      yield* hands.reach(
        top,
        hands.level,
        'dart',
        () => {
          show(world, self.hose, true);
          world.sounds.play('squirt', rim, 0.8, 0.7);
        },
        0.5,
      );
      world.sounds.hold('siphon', 'pour', stand, true);
      let told = from;
      yield* hands.over(DRAIN * (1 - from), k => {
        ran = k;
        self.level(from + (1 - from) * k);
        self.fill(Math.max(0.04, k));
        world.sounds.tune('siphon', stand, 0.62 + 0.3 * k, 0.9);
        if (self.low - told > 0.24 && k < 1) {
          told = self.low;
          self.tell([[LOW, told]]);
        }
      });
      self.tell([[LOW, 1]]);
      self.quiet();
      yield* hands.over(0.2);
      world.carry.take(bucket);
    };
    hands.run(steps(), new THREE.Vector3(X, 1, RIM), () => {
      if (ran > 0) this.tell([[LOW, this.low]]);
      this.becomes(ran > 0.1 ? OLD : EMPTY);
      this.quiet();
    });
  }
  private pour() {
    const { world } = this;
    const hands = world.doing;
    const self = this;
    const from = this.low;
    const lip = new THREE.Vector3(X, 1.285, RIM - 0.075);
    this.busy = true;
    if (this.lid) show(world, this.lid, false);
    const steps = function* (): Steps {
      let told = from;
      yield* self.tips(
        lip,
        () => PLACES[0].water - DROP * self.low,
        POUR,
        k => {
          self.level(from * (1 - k));
          if (told - self.low > 0.24 && k < 0.95) {
            told = self.low;
            self.tell([[LOW, told]]);
          }
        },
      );
      self.tell([
        [CLOUDY, 0],
        [LOW, 0],
      ]);
      self.quiet();
      world.carry.pose = null;
      world.sounds.play('chime', lip, 1.5, 0.35);
    };
    hands.run(steps(), new THREE.Vector3(X, 1, RIM), () => {
      this.tell([[LOW, this.low]]);
      this.quiet();
    });
  }
  private basin(tap: Tap, way: number) {
    const [x, y, z] = tap.cfg.at;
    return new THREE.Vector3(x, below(this.world, x, y - way, z - 0.02, 0.75)?.point.y ?? z - 0.4, way - y);
  }
  private empty(tap: Tap, { way, lip }: { way: number; lip: number }) {
    const { world } = this;
    const hands = world.doing;
    const self = this;
    const spot = this.basin(tap, way);
    const at = spot.clone().setY(lip);
    this.busy = true;
    if (tap.on) tap.use();
    hands.run(
      (function* (): Steps {
        yield* self.tips(
          at,
          () => spot.y,
          SPILL,
          () => {},
        );
        self.quiet();
        world.carry.pose = null;
      })(),
      at,
      () => this.quiet(),
    );
  }
  private refill(tap: Tap, { way }: { way: number }) {
    const { world, bucket } = this;
    const hands = world.doing;
    const self = this;
    const spot = this.basin(tap, way).addScaledVector(UP, 0.002);
    const over = spot.clone().addScaledVector(UP, PIVOT + HANDLE);
    this.busy = true;
    const steps = function* (): Steps {
      yield* hands.over(0.7, k =>
        hands.hold(
          over
            .clone()
            .addScaledVector(UP, 0.2 * (1 - smooth(k)))
            .add(new THREE.Vector3(0, 0, Math.sign(way) * 0.12 * (1 - smooth(k)))),
          new THREE.Quaternion(),
          smooth(k),
        ),
      );
      self.puts(spot);
      self.becomes(CLEAN);
      self.fill(0);
      if (!tap.on) tap.use();
      yield* hands.over(FILL, k => self.fill(Math.max(0.02, k)));
      self.quiet(tap);
      yield* hands.over(0.35);
      world.carry.take(bucket);
    };
    hands.run(steps(), over, () => {
      this.becomes(EMPTY);
      this.quiet(tap);
    });
  }

  // ---------------------------------------------- the line of the water

  /** Finds the bright line where the water meets the glass, so that it can move too. It is part of the edges of the tank. */
  private learn(mesh: THREE.Mesh) {
    const old = mesh.geometry.getAttribute('position');
    const p = new THREE.Vector3();
    const which: { i: number; y: number }[] = [];
    mesh.updateWorldMatrix(true, false);
    for (let i = 0; i < old.count; i++) {
      p.fromBufferAttribute(old, i).applyMatrix4(mesh.matrixWorld);
      if (Math.abs(p.y - PLACES[0].water) < 0.0025) which.push({ i, y: p.y });
    }
    if (!which.length) return;
    const all = new Float32Array(old.count * 3);
    for (let i = 0; i < old.count; i++) p.fromBufferAttribute(old, i).toArray(all, i * 3);
    const at = new THREE.BufferAttribute(all, 3);
    mesh.geometry.setAttribute('position', at);
    this.edge = { mesh, at, which };
  }
  /** low: 0 is where it belongs, 1 a quarter lower. */
  private level(low: number) {
    if (Math.abs(low - this.low) < 4e-4 && (low === this.low || (low > 0 && low < 1))) return;
    this.low = low;
    const by = low * DROP;
    const p = new THREE.Vector3();
    const { edge } = this;
    if (this.tea) {
      this.tea.scale.y = this.high - by;
      moved(this.tea);
    }
    for (const { mesh, y } of this.water) {
      const s = mesh.parent!.getWorldScale(p).y;
      mesh.position.y = y - by / s;
      mesh.updateMatrixWorld(true);
      mesh.traverse(moved);
    }
    if (edge) {
      const { mesh, at, which } = edge;
      const k = mesh.matrixWorld;
      const back = k.clone().invert();
      for (const { i, y } of which) {
        p.fromBufferAttribute(at, i)
          .applyMatrix4(k)
          .setY(y - by)
          .applyMatrix4(back);
        at.setXYZ(i, p.x, p.y, p.z);
      }
      at.needsUpdate = true;
      moved(mesh);
    }
    this.tank?.shoal.lower(by);
  }

  tick(dt: number, eye: { x: number; y: number; z: number }) {
    const s = this.state;
    if (!s) return;
    this.magnet.tick(dt);
    this.since += dt;
    const look = this.since > 0.7;
    if (look) this.since = 0;
    if (!this.busy) {
      const goal = this.need(CLOUDY) ? s[2 + LOW] : 0;
      const far = !this.tank || this.tank.at.distanceTo(eye as THREE.Vector3) > AWAY;
      if (goal !== this.low)
        this.level(
          this.low < 0 || far
            ? goal
            : this.low + Math.sign(goal - this.low) * Math.min(Math.abs(goal - this.low), dt / 8),
        );
    }
    this.panes.forEach((p, i) => {
      if (!p) return;
      const [a, c] = p.levels;
      const ease = (now: number, goal: number) =>
        Math.abs(goal - now) < 0.003 ? goal : now + (goal - now) * (1 - Math.exp(-dt * 1.6));
      const algae = ease(a, s[2 + i]);
      const cloud = i ? 0 : ease(c, s[2 + CLOUDY] * (1 - 0.35 * Math.max(0, this.low)));
      if (algae !== a || cloud !== c || (!i && this.low !== this.shown))
        p.show(algae, cloud, i ? 0 : Math.max(0, this.low) * DROP);
      if (look) {
        if (algae > LEFT) p.hear(s.slice(2));
        if (Math.hypot(p.middle.x - eye.x, p.middle.z - eye.z) < AWAY) p.lit();
      }
    });
    this.shown = this.low;
  }
}
