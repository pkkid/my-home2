// The cushions of the deck: eight of them, two for each seat. They lie piled up in the corner of the craft room, and nobody sits down at the fire pit before they are out there. Where they are is kept with the
// chore of making s'mores, one number for each seat. What is on its way in somebody's arms is a thing like any other, and which of the four pairs that is makes no difference.
import * as THREE from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { FINISHED } from '../../server/chores.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { below, carried, settle, show } from './shapes';

const CHORE = 'smores';
const CLOTH = 'fabric-outdoor-beige';
const PILE = [4.555, 10.085];
const WIDE = 0.53;
const HIGH = 0.118;
const FLAT = 0.108;
const STEP = 0.1; // FLAT: how thick one is under others. STEP: how much of the chore a pair is
/** Which seats of the deck, and how far each is to the side on what it belongs to. */
const SEATS: [item: string, part: string, aside: number][] = [
  ['deck-settee', 'settee', -0.27],
  ['deck-settee', 'settee', 0.27],
  ['deck-chair-1', 'chair', 0],
  ['deck-chair-2', 'chair', 0],
];
const COUNT = SEATS.length;

/** One thick square cushion with a welt around its middle, a little fuller in the middle than at the corners. */
function cushion(seed: number, long = WIDE) {
  const g = new THREE.BoxGeometry(2, 2, 2, 26, 10, 26);
  const p = g.getAttribute('position');
  const uv = g.getAttribute('uv');
  const n = 7;
  const e = 2.7;
  const sums = new Map<string, THREE.Vector3>();
  const key = (i: number) =>
    `${Math.round(p.getX(i) * 1e4)},${Math.round(p.getY(i) * 1e4)},${Math.round(p.getZ(i) * 1e4)}`;
  const round = (x: number, z: number) => (Math.abs(x) ** n + Math.abs(z) ** n) ** (1 / n);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    const flat = round(x, z);
    const s = 1 / (flat ** e + Math.abs(y) ** e) ** (1 / e);
    const X = x * s;
    const Y = y * s;
    const Z = z * s;
    const full = 0.8 + 0.2 * (1 - X * X) * (1 - Z * Z) + 0.025 * Math.sin(5 * X + seed) * Math.cos(4 * Z + 2 * seed);
    const pull = 1 - 0.018 * (X * X * Z * Z) - 0.006 * Math.cos(9 * X + seed) * Math.cos(9 * Z);
    p.setXYZ(i, ((X * WIDE) / 2) * pull, ((Y * HIGH) / 2) * full, ((Z * long) / 2) * pull);
    const [nx, ny] = [Math.abs(g.getAttribute('normal').getX(i)), Math.abs(g.getAttribute('normal').getY(i))];
    uv.setXY(
      i,
      (uv.getX(i) * (nx > 0.5 ? long : WIDE)) / 0.271 + seed * 0.37,
      (uv.getY(i) * (ny > 0.5 ? long : HIGH)) / 0.271 + seed * 0.21,
    );
  }
  g.computeVertexNormals();
  const q = g.getAttribute('normal');
  for (let i = 0; i < p.count; i++) {
    const k = key(i);
    let v = sums.get(k);
    if (!v) sums.set(k, (v = new THREE.Vector3()));
    v.add(new THREE.Vector3().fromBufferAttribute(q as THREE.BufferAttribute, i));
  }
  for (let i = 0; i < p.count; i++) {
    const v = sums.get(key(i))!.clone().normalize();
    q.setXYZ(i, v.x, v.y, v.z);
  }
  const rim = Array.from({ length: 72 }, (_, i) => {
    const a = (i / 72) * Math.PI * 2;
    const x = Math.sin(a);
    const z = Math.cos(a);
    const r = 1 / round(x, z);
    return new THREE.Vector3(x * r * (WIDE / 2 - 0.0005), 0, z * r * (long / 2 - 0.0005));
  });
  const welt = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(rim, true), 144, 0.0042, 7, true);
  const t = welt.getAttribute('uv');
  for (let i = 0; i < t.count; i++) t.setXY(i, (t.getX(i) * WIDE * 4) / 0.271, t.getY(i) * 0.1);
  return mergeGeometries([g, welt])!;
}
const lies = (y: number, turn = 0) =>
  new THREE.Matrix4().compose(
    new THREE.Vector3(0, y, 0),
    new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), turn),
    new THREE.Vector3(1, FLAT / HIGH, 1),
  );
const leans = (y: number, z: number, a: number) => new THREE.Matrix4().makeRotationX(a).setPosition(0, y, z);
const pair = (seed: number) =>
  mergeGeometries([
    cushion(seed).applyMatrix4(lies(FLAT / 2, 0.02 * Math.sin(seed * 5))),
    cushion(seed + 1).applyMatrix4(lies(FLAT * 1.5, -0.025 * Math.cos(seed * 3))),
  ])!;
/** One to sit on and one to lean against, in the axes of the seat: they follow its slats, see assets/kit/deckset.py. */
const laid = (seed: number) =>
  mergeGeometries([
    cushion(seed).applyMatrix4(leans(0.406, 0.08, -0.0784)),
    cushion(seed + 1, 0.5).applyMatrix4(leans(0.708, -0.214, 1.279)),
  ])!;
const mesh = (g: THREE.BufferGeometry) => {
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ name: CLOTH }));
  m.userData.lively = true;
  m.userData.material = CLOTH;
  m.castShadow = m.receiveShadow = true;
  const out = new THREE.Group();
  out.name = 'deck-cushions';
  out.add(m);
  return out;
};

interface Place {
  id: string;
  at: THREE.Vector3;
  group: THREE.Group;
  object: THREE.Object3D;
}
export class Cushions implements Work {
  private seats: Place[] = [];
  private pile: THREE.Group[] = [];
  private pairs: Thing[] = [];
  private floor = 0;
  private asking = false;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const { cfg } = world;
    const room = world.plan.roomOf('family-room');
    this.floor = below(world, PILE[0], PILE[1], 0.3, 0.6)?.point.y ?? 0;
    SEATS.forEach(([item, part, aside], i) => {
      const home = cfg.placed?.[item];
      const object = world.objects.get(`${item}/${part}`);
      if (!home || !object) return;
      const group = mesh(laid(i * 2 + 1));
      const turn = THREE.MathUtils.degToRad(home[3]);
      group.rotation.y = turn;
      group.position.copy(toThree(home)).add(new THREE.Vector3(aside, 0, 0).applyQuaternion(group.quaternion));
      group.updateMatrixWorld(true);
      group.visible = false;
      settle(world, group, world.plan.outside);
      world.picker.add(group, [], [group.children[0] as THREE.Mesh]);
      this.seats.push({
        id: `${item}#${SEATS.slice(0, i).filter(s => s[0] === item).length}`,
        at: group.localToWorld(new THREE.Vector3(0, 0.5, 0.05)),
        group,
        object,
      });
    });
    for (let i = 0; i < COUNT; i++) {
      const g = mesh(pair(i * 2 + 1));
      g.position.copy(toThree([PILE[0] - 0.006 * (i % 2), PILE[1], this.floor + i * FLAT * 2]));
      g.rotation.y = 0.02 * Math.sin(i * 4 + 1);
      settle(world, g, room);
      world.picker.add(g, [], [g.children[0] as THREE.Mesh]);
      this.pile.push(g);
      this.pairs.push(
        carried(
          world,
          {
            item: `deck-cushions-${i + 1}`,
            kind: 'cushions',
            say: 'cushions',
            room: 'family-room',
            at: [...PILE, this.floor + 0.3],
            turn: 0,
            height: FLAT * 2,
            grip: [WIDE / 2 - 0.01, 0, 0.012],
          },
          [mesh(pair(i * 2 + 1))],
        ),
      );
    }
    for (const s of world.seatsOf(/^deck-(settee|chair-\d)$/)) s.eye.addScaledVector(s.way, 0.1).setY(s.eye.y + 0.085); // on the cushions, and in front of one
    world.offers.unshift((o, p) => this.offer(o, p));
    world.carry.hints.set('cushions', () =>
      world.carry.busy ? '' : 'They belong on the bench and the chairs at the fire pit',
    );
    this.tick();
  }
  private get state() {
    return this.chores.tour ? null : this.chores.state(CHORE);
  }
  private out(i: number) {
    const s = this.state;
    return !s || s[2 + i] > 0.5;
  }
  private get away() {
    return this.pairs.filter(t => !this.world.carry.athome(t)).length;
  }
  /** Adds to the chore, or takes something off again, until there are s'mores. */
  private set(i: number, on: boolean) {
    const s = this.state!;
    this.chores.work(CHORE, s[1] === FINISHED ? 0 : on ? Math.min(STEP, COUNT * STEP - s[0]) : -Math.min(STEP, s[0]), [
      [i, on ? 1 : 0],
    ]);
  }

  private offer(o: THREE.Object3D | null, p: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry } = world;
    if (!o || this.asking || carry.busy || world.seated()) return null;
    const under = (top: THREE.Object3D) => {
      for (let q: THREE.Object3D | null = o; q; q = q.parent) if (q === top) return true;
      return false;
    };
    const has = carry.held && this.pairs.includes(carry.held) ? carry.held : null;
    if (this.pile.some(under))
      return !this.state
        ? null
        : has
          ? { label: () => 'Put them on the pile', reach: 2.6, use: () => carry.put(null) }
          : carry.held
            ? null
            : {
                label: () => 'Take two cushions',
                reach: 2.6,
                use: () => this.take(this.pile[Math.max(0, this.stack - 1)]),
              };
    const near = this.seats.filter(s => under(s.object) || under(s.group));
    if (!near.length) return null;
    const all = has ? near.filter(s => !this.out(this.seats.indexOf(s))) : near;
    const seat = (all.length ? all : near).reduce((a, b) => (a.at.distanceTo(p) < b.at.distanceTo(p) ? a : b));
    const i = this.seats.indexOf(seat);
    if (has)
      return this.out(i)
        ? null
        : {
            label: () => 'Put the cushions here',
            reach: 2.3,
            use: () => {
              carry.put(null);
              this.set(i, true);
              this.tick();
              world.sounds.play('thud', seat.at, 1.5, 0.45);
            },
          };
    if (!this.out(i)) return { label: () => 'It needs its cushions first', reach: 2, use: () => {} };
    this.asking = true;
    const sit = world.usable(seat.object, p);
    this.asking = false;
    if (!sit || !this.state || carry.held || world.taken(seat.id)) return sit;
    return {
      ...sit,
      also: () => ({
        label: 'Take the cushions',
        use: () => {
          this.set(i, false);
          this.take(seat.group);
        },
      }),
    };
  }
  private take(from: THREE.Group) {
    const { carry } = this.world;
    const t = this.pairs.find(t => carry.athome(t));
    if (!t) return;
    t.root.position.copy(t.root.parent!.worldToLocal(from.position.clone()));
    t.root.quaternion.copy(from.quaternion);
    carry.take(t);
    t.state = 1;
    carry.look(t);
    this.tick();
  }
  /** How many pairs lie on the pile. */
  private get stack() {
    return Math.max(0, COUNT - this.away - this.seats.filter((_, i) => this.out(i)).length);
  }
  tick() {
    const { world } = this;
    const { stack } = this;
    this.pile.forEach((g, i) => show(world, g, i < stack));
    this.seats.forEach((s, i) => show(world, s.group, this.out(i)));
    const s = this.state;
    if (s && s[1] !== FINISHED && world.carry.held?.cfg.kind === 'smore' && !world.carry.held.used) {
      this.chores.work(CHORE, 1 - s[0]);
      world.sounds.play('chime', world.doing.eye, 1.5, 0.35);
    }
  }
}
