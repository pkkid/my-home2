// The drinks fridge gets emptier, and new 12-packs of the usual soda are piled up beside the freezer in the garage. Which cans are missing follows from how many there are, so everybody sees the same.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import { CANS } from '../../server/upkeep.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import { toThree } from '../engine/coords';
import { reshape } from '../engine/flat';
import type { Room } from '../engine/materials';
import { tsl } from '../engine/tsl';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, below, box, carried, settle, Shapes, show, turned } from '../yard/shapes';

import art from './soda-box.webp';

/** Where the pile stands, how large a box is, how many lie under the one to take, and how much of a box is torn off to open it. */
const FRIDGE = 'kitchen-beverage-fridge';
const PILE = [-3.88, 5.6];
const SIZE = [0.4, 0.134, 0.124];
const UNDER = 2;
const TEAR = 0.1;
const FULL = 0;
const EMPTY = 1;
const PAPER = 'paper-carton-white';
const INNER = 'cardboard-gray';
/** In this order they are missing. The front ones of every kind stay the longest. */
const ORDER = [12, 11, 10, 9, 8, 7, 6, 5, 4, 3].map(n => `soda-${n}`).slice(0, CANS);
const ALL = /^(soda|orange|berry)-\d+$/;

/** Where the long side, the top, and an end are on the picture, in meters: left, top, wide, high. It is 0.4 m wide and high. */
const LONG = [0, 0, 0.4, 0.134];
const TOP = [0, 0.135, 0.4, 0.124];
const END = [0, 0.26, 0.124, 0.134];
/** A piece of the printed box: x0 to x1 and y0 to y1 of one of its sides, counted from its lower left corner. Gray inside. */
function side(s: Shapes, [px, py, w, h]: number[], place: THREE.Matrix4, x0 = 0, x1 = w, y0 = 0, y1 = h) {
  const mid = at((x0 + x1) / 2 - w / 2, (y0 + y1) / 2 - h / 2, 0);
  const g = new THREE.PlaneGeometry(x1 - x0, y1 - y0);
  const uv = g.getAttribute('uv');
  for (let i = 0; i < 4; i++)
    uv.setXY(i, (px + x0 + uv.getX(i) * (x1 - x0)) / 0.4, 1 - (py + h - y0 - uv.getY(i) * (y1 - y0)) / 0.4);
  s.add(PAPER, g, place.clone().multiply(mid)).add(
    INNER,
    box(x1 - x0, y1 - y0, 0.0008),
    place
      .clone()
      .multiply(mid)
      .multiply(at(0, 0, -0.0007)),
  );
}
/** What stays of the box, the corner that is torn off, and the flap that hangs there afterwards. */
function carton() {
  const [W, H, D] = SIZE;
  const body = new Shapes();
  const lid = new Shapes();
  const flap = new Shapes();
  const Q = Math.PI / 2;
  const front = at(0, H / 2, D / 2);
  const rear = at(0, H / 2, -D / 2, 0, Math.PI);
  const top = at(0, H, 0, -Q);
  const left = at(-W / 2, H / 2, 0, 0, -Q);
  const low = H * 0.42;
  side(body, LONG, front);
  side(body, LONG, rear);
  side(body, END, at(W / 2, H / 2, 0, 0, Q));
  side(body, TOP, top, TEAR);
  side(body, END, left, 0, D, 0, low);
  body.add(INNER, box(W, 0.0008, D), at(0, 0.0004, 0));
  side(lid, TOP, top, 0, TEAR);
  side(lid, END, left, 0, D, low);
  side(flap, TOP, at(TEAR - W / 2, H, 0, 0, 0, -1.9).multiply(at(W / 2 - TEAR, 0, 0, -Q)), 0, TEAR);
  return [body.group('soda-case'), lid.group('soda-case-lid'), flap.group('soda-case-flaps')];
}

export class Sodas implements Work {
  private crate: Thing;
  private inside: THREE.Object3D[];
  private gone = 0;
  private busy = false;
  private pile: THREE.Object3D[] = [];
  private asked = false;
  private print: THREE.Texture | null = null;
  private printed: THREE.Material | null = null;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const [W, H] = SIZE;
    const garage = world.plan.roomOf('garage')!;
    const floor = below(world, PILE[0], PILE[1], 0.42, 0.8)?.point.y ?? -0.18;
    for (let i = 0; i < UNDER; i++) {
      const g = new THREE.Group();
      g.name = 'soda-pile';
      g.add(...carton().slice(0, 2));
      g.position.copy(toThree([PILE[0] + 0.006 * i, PILE[1], floor + i * H]));
      g.rotation.y = 0.02 - 0.05 * i;
      this.pile.push(g);
      settle(world, g, garage);
    }
    this.crate = carried(
      world,
      {
        item: 'soda-case',
        kind: 'crate',
        say: '12-pack of soda',
        room: 'garage',
        at: [PILE[0], PILE[1], floor + UNDER * H],
        turn: 2,
        height: H,
        grip: [W / 2 - 0.004, 0, 0.055],
        show: { 'soda-case-lid': { state: [FULL] }, 'soda-case-flaps': { state: [EMPTY] } },
      },
      carton(),
    );
    // The new cans lie in the open box, two on top of each other. Each goes when the hand takes it, those at the opening first.
    this.inside = ORDER.map((_, i) => {
      const g = new Shapes()
        .add('can-art-citrus', new THREE.CylinderGeometry(0.0322, 0.0322, 0.108, 24, 1, true))
        .add(
          'metal-zinc-gray',
          turned(
            [
              [0, -0.056],
              [0.025, -0.057],
              [0.0322, -0.054],
            ],
            24,
          ),
        )
        .add(
          'metal-zinc-gray',
          turned(
            [
              [0.0322, 0.054],
              [0.0275, 0.0595],
              [0.0255, 0.0595],
              [0.0245, 0.0555],
              [0, 0.0555],
            ],
            24,
          ),
        )
        .group('can-in-case');
      settle(world, g, world.plan.roomOf('kitchen')!);
      g.visible = false;
      this.crate.root.add(g);
      g.position.set(0.1665 - Math.floor(i / 2) * 0.0665, 0.034 + (i % 2) * 0.0655, 0);
      g.rotation.set(Math.PI / 2, i * 1.7, 0, 'XYZ');
      return g;
    });
    world.offers.push((_, p) => this.offer(p));
    const was = world.carry.absent;
    world.carry.absent = t => {
      const i = ORDER.indexOf(t.cfg.item);
      return was(t) || (i >= 0 && i < this.gone);
    };
    world.carry.hints.set('crate', t =>
      world.carry.busy
        ? ''
        : t.state === EMPTY
          ? 'It is empty. Put it away'
          : this.missing
            ? 'The cans go into the drinks fridge in the kitchen'
            : 'The drinks fridge is still full',
    );
  }
  /** The print on the boxes: those in the pile are lit by the garage, the one to take by the room it is in. */
  private async dress(light: Room) {
    this.print = await new THREE.TextureLoader().loadAsync(art);
    this.print.colorSpace = THREE.SRGBColorSpace;
    this.print.anisotropy = 16;
    const { world, print } = this;
    const paper = async (room: Room, own: string) => {
      const m = (await world.materials.get(PAPER, { atlas: null, room, own } as any)) as any;
      m.colorNode = tsl.texture(print, tsl.uv()).rgb.mul(0.85);
      m.roughnessNode = tsl.float(0.42);
      m.needsUpdate = true;
      return m as THREE.Material;
    };
    const still = await paper(world.plan.roomOf('garage')!, 'soda-pile');
    for (const g of this.pile) this.wear(g, still);
    this.printed = await paper(light, 'soda-box');
  }
  private wear(g: THREE.Object3D, m: THREE.Material) {
    g.traverse(o => {
      const q = o as THREE.Mesh;
      if (q.isMesh && q.userData.material === PAPER && q.material !== m) {
        q.material = m;
        q.visible = true;
        reshape();
      }
    });
  }

  /** How many cans are missing. A finished chore is a full fridge until it is on the list again. */
  private get missing() {
    const s = this.chores.state('sodas');
    return !s || this.chores.tour || s[1] === FINISHED ? 0 : Math.min(ORDER.length, Math.round(s[2]));
  }
  private get door() {
    return this.world.openings.find(o => o.cfg.id.startsWith(`${FRIDGE}/`));
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world, crate, door } = this;
    const { carry } = world;
    const home = world.cfg.placed?.[FRIDGE];
    if (
      !home ||
      !door ||
      carry.held !== crate ||
      crate.state === EMPTY ||
      carry.busy ||
      Math.abs(p.x - home[0]) > 0.24 ||
      p.y < home[2] ||
      p.y > home[2] + 0.87 ||
      -p.z < home[1] - 0.75 ||
      -p.z > home[1] + 0.32
    )
      return null;
    return this.missing
      ? { label: () => 'Put the cans in', reach: 2.2, use: () => this.fill() }
      : { label: () => 'It is full. No room for more', use: () => {} };
  }
  /** The case stands on the floor, and one can after the other goes in, the last ones in the back first. */
  private fill() {
    const { world, crate, chores } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const home = world.cfg.placed![FRIDGE];
    const self = this;
    const front = new THREE.Vector3(home[0], 0, -home[1] + 0.62);
    const level = hands.level;
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(level);
    const floor = below(world, front.x + 0.42, -front.z, 0.6, 1)?.point.y ?? 0;
    const stand = front.clone().addScaledVector(right, 0.42).setY(floor);
    const door = this.door!;
    const p = new THREE.Vector3();
    const cans = ORDER.slice(0, this.missing)
      .reverse()
      .map(n => carry.things.find(t => t.cfg.item === n))
      .filter((t): t is Thing => !!t && carry.athome(t));
    const left = (n: number) => this.inside.forEach((g, i) => show(world, g, i < n));
    const end = () => {
      this.busy = false;
      left(0);
      for (const t of cans) t.root.position.copy(t.home.at);
      carry.shut();
    };
    this.busy = true;
    hands.gaze = front.clone().setY(home[2] + 0.42);
    hands.run(
      (function* (): Steps {
        if (!door.target) {
          door.target = 1;
          yield* hands.over(0.6);
        }
        yield* hands.over(0.45, k =>
          hands.hold(
            stand
              .clone()
              .add(new THREE.Vector3(0, 0.3 * (1 - k), 0))
              .addScaledVector(right, SIZE[0] / 2),
            level,
            smooth(k),
          ),
        );
        carry.put({ point: stand, yaw: Math.atan2(-right.z, right.x), parent: world.scene });
        crate.state = EMPTY;
        carry.look(crate);
        left(cans.length);
        carry.laid(crate);
        carry.pose = null;
        sounds.play('clatter', stand, 0.8, 0.3);
        yield* hands.over(0.35);
        const from = stand
          .clone()
          .addScaledVector(right, -SIZE[0] / 2 + 0.03)
          .add(new THREE.Vector3(0, 0.1, 0));
        const all = self.gone;
        let n = 0;
        for (const t of cans) {
          self.gone = Math.max(0, all - n - 1);
          carry.shut();
          left(cans.length - n - 1);
          const to = t.home.parent.localToWorld(t.home.at.clone());
          const quick = Math.max(0.2, 0.42 - n * 0.025);
          const lift = new THREE.Vector3(0, 0.045, 0);
          const last = to
            .clone()
            .add(new THREE.Vector3(0, 0, 0.36))
            .add(lift);
          yield* hands.over(quick, k => {
            const q = smooth(k);
            if (q < 0.6) p.lerpVectors(from, last, q / 0.6);
            else p.lerpVectors(last, to, (q - 0.6) / 0.4);
            t.root.position.copy(t.home.parent.worldToLocal(p.clone()));
            t.root.updateMatrixWorld(true);
            hands.hold(p.clone().add(new THREE.Vector3(0, 0.05, 0)), level, 1, 'drink');
          });
          t.root.position.copy(t.home.at);
          t.root.updateMatrixWorld(true);
          sounds.play('clink', to, 0.9 + 0.25 * Math.random(), 0.7);
          n++;
          chores.work('sodas', Math.min(0.9 / Math.max(1, cans.length), 0.95 - chores.state('sodas')![0]), [
            [0, Math.max(0, all - n)],
          ]);
          yield* hands.over(quick * 0.6, k =>
            hands.hold(p.lerpVectors(last, from, smooth(k)).clone(), level, 1, 'open'),
          );
        }
        chores.work('sodas', 1 - chores.state('sodas')![0], [[0, 0]]);
        self.gone = 0;
        for (const t of carry.things)
          if (ALL.test(t.cfg.item) && t !== carry.held && t.holder < 0 && t.used > 0) {
            carry.renew(t);
            carry.home(t);
          } // and the empty ones that lie around are gone
        carry.pose = null;
        self.busy = false;
        carry.shut();
        sounds.play('chime', stand, 1.5, 0.3);
        carry.take(crate);
      })(),
      front.clone().setY(hands.eye.y),
      end,
    );
  }
  tick() {
    const { light } = this.crate;
    if (light && !this.asked) {
      this.asked = true;
      void this.dress(light as unknown as Room);
    }
    if (this.printed) this.wear(this.crate.root, this.printed);
    if (this.busy) return;
    const { missing, door } = this;
    if (missing !== this.gone && (!door || !door.t || missing < this.gone)) {
      this.gone = missing;
      this.world.carry.shut();
    }
  }
}
