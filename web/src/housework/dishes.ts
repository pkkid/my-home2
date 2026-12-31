// The dishes. Dirty ones stand beside and in the kitchen sink. Each is rinsed at the faucet and put into the dishwasher, which runs once it is closed. Clean ones go into the cupboards,
// where visitors take them again: every glass and bowl that somebody used is dirty afterwards. What `state` says is in engine/tableware.ts.
import * as THREE from 'three/webgpu';
import { DISHES, SPARE, UNLOAD, WASH } from '../../server/housework.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import type { Opening } from '../engine/openings';
import { moved } from '../engine/still';
import {
  BUILT,
  CLEAN,
  inBowl,
  isDirty,
  isDrink,
  RACK,
  RINSED,
  USED,
  USED_WATER,
  WASHED,
  WATER,
} from '../engine/tableware';
import type { Tap } from '../engine/water';
import type { Usable, World } from '../engine/world';
import type { Work } from './index';
import { Several } from './task';

const RINSE = 1.7;
const FILL = 1.5;
const PATIENCE = 6; // seconds under the water, and how long the service may take to confirm that one is clean
const MACHINE = 'kitchen-dishwasher';
const UPPERS = 'kitchen-uppers-back';
const BASE = 'kitchen-base-back';
const ONE = new THREE.Vector3(1, 1, 1);
type Turns = [number[], number][];
interface Rack {
  rack: string;
  at: number[];
  turns: Turns;
}
/** Where one stands clean: in which cabinet, behind which door, where from the cabinet's own origin, and turned how far. */
interface Shelf {
  box: string;
  behind: string;
  at: number[];
  turn?: number;
}
const upper = (x: number, y: number): Rack => ({ rack: 'rack-upper', at: [x, y, 0.688], turns: [[[1, 0, 0], 180]] });
const glasses = (x: number, y: number): Shelf => ({ box: UPPERS, behind: 'glass cupboard', at: [x, y, 0.019] });
const plates = (k: number): Shelf => ({
  box: UPPERS,
  behind: 'plate cupboard',
  at: [0.485, 0.008, 0.0562 + 0.0062 * k],
});
const PITCH = 0.0135;
const BOWLS: Shelf = { box: UPPERS, behind: 'plate cupboard', at: [0.735, 0.02, 0.019] }; // bowls stand in each other
/** Where each stands in the machine, in the machine's own axes while it is closed, as in Blender: the rack, the place, and turns around an axis, one after the other. shelf: its place in the cupboard, if it was built somewhere else. dirty: where it waits beside or in the sink, in the axes of the house. */
const PLACES: Record<string, { rack?: Rack; shelf?: Shelf; dirty?: number[] }> = {
  'kitchen-plate-1': {
    rack: { rack: 'rack-lower', at: [-0.168, 0.02, 0.319], turns: [[[0, 1, 0], 80]] },
    shelf: plates(0),
  },
  'kitchen-plate-2': {
    rack: { rack: 'rack-lower', at: [-0.118, 0.02, 0.319], turns: [[[0, 1, 0], 80]] },
    shelf: plates(1),
  },
  'kitchen-bowl': { rack: { rack: 'rack-upper', at: [0.03, -0.1, 0.648], turns: [[[1, 0, 0], 192]] }, shelf: BOWLS },
  'kitchen-tumbler-1': { rack: upper(-0.195, -0.16), shelf: glasses(1.095, -0.005) },
  'kitchen-tumbler-2': { rack: upper(-0.195, -0.075), shelf: glasses(1.175, -0.005) },
  'kitchen-pan': {
    rack: { rack: 'rack-lower', at: [0.108, 0.108, 0.268], turns: [[[0, 1, 0], 195]] },
    shelf: { box: BASE, behind: 'pot cupboard', at: [-1.27, 0.075, 0.101], turn: 4 },
  },
  'cupboard-glass-1': { rack: upper(-0.195, 0.01), dirty: [2.7, 6.06, 0.914] },
  'cupboard-glass-2': { rack: upper(-0.195, 0.095), dirty: [2.78, 6.06, 0.914] },
  'cupboard-glass-3': { rack: upper(-0.115, -0.16), dirty: [2.86, 6.06, 0.914] },
  'cupboard-glass-4': { rack: upper(-0.115, -0.075), dirty: [3.02, 6.06, 0.914] },
  'cupboard-glass-5': { rack: upper(-0.115, 0.01), dirty: [3.17, 6.06, 0.914] },
  'cupboard-glass-6': { rack: upper(-0.115, 0.095), dirty: [3.24, 6.06, 0.914] },
  'cupboard-bowl-1': {
    rack: { rack: 'rack-upper', at: [0.03, 0.075, 0.648], turns: [[[1, 0, 0], 192]] },
    shelf: BOWLS,
    dirty: [3.8, 5.91, 0.714],
  },
  'cupboard-bowl-2': {
    rack: { rack: 'rack-upper', at: [0.205, -0.1, 0.625], turns: [[[0, 1, 0], -75]] },
    shelf: BOWLS,
    dirty: [3.84, 5.745, 0.7166],
  },
  'cupboard-bowl-3': {
    rack: { rack: 'rack-upper', at: [0.205, 0.075, 0.625], turns: [[[0, 1, 0], -75]] },
    shelf: BOWLS,
    dirty: [3.64, 5.73, 0.7148],
  },
  'cupboard-pan': { dirty: [4.23, 5.8, 0.914] }, // too large for the machine: it is washed at the sink
};
interface Home {
  parent: THREE.Object3D;
  at: THREE.Vector3;
  turn: THREE.Quaternion;
  behind: string;
}
interface Dish {
  i: number;
  t: Thing;
  fixed: boolean;
  rack: { object: THREE.Object3D; at: THREE.Vector3; turn: THREE.Quaternion } | null;
  clean: Home;
  dirty: Home;
  now: string;
  odd: number;
  was: boolean;
}
const flat = (t: Thing) => t.foot.high < 0.08;
const inMachine = (s: number) => s === RACK || s === WASHED;

export class Dishes implements Work {
  private task: Several;
  private all: Dish[] = [];
  private machine: Opening | null = null;
  private box = new THREE.Box3();
  private since = 0;
  private shown = -1;
  private run = 0;
  private idle = 0;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.task = new Several(chores, 'dishes', DISHES.length);
    const { carry } = world;
    const o = world.openings.find(o => o.cfg.id.startsWith(`${MACHINE}/`));
    const home = world.cfg.placed?.[MACHINE];
    if (!o || !home) return;
    this.machine = o;
    const base = this.stands(MACHINE)!;
    const [x, y, z] = home;
    this.box.setFromPoints([toThree([x - 0.31, y - 1.05, z]), toThree([x + 0.31, y + 0.3, z + 0.87])]);
    for (const [i, id] of [...DISHES, ...SPARE].entries()) {
      const t = carry.things.find(t => t.cfg.item === id);
      const place = PLACES[id];
      if (!t || !place) continue;
      const built: Home = { ...t.home, behind: t.behind };
      const fixed = i < DISHES.length;
      let rack: Dish['rack'] = null;
      const part = place.rack && o.parts.find(p => p.object === world.objects.get(`${MACHINE}/${place.rack!.rack}`));
      if (part) {
        const { parent } = part.object;
        const turn = new THREE.Quaternion();
        parent!.updateWorldMatrix(true, false);
        for (const [axis, deg] of place.rack!.turns)
          turn.premultiply(new THREE.Quaternion().setFromAxisAngle(toThree(axis), THREE.MathUtils.degToRad(deg)));
        const m = new THREE.Matrix4()
          .compose(part.at, part.rest, ONE)
          .premultiply(parent!.matrixWorld)
          .invert()
          .multiply(base)
          .multiply(new THREE.Matrix4().compose(toThree(place.rack!.at), turn, ONE));
        rack = { object: part.object, at: new THREE.Vector3(), turn: new THREE.Quaternion() };
        m.decompose(rack.at, rack.turn, new THREE.Vector3());
      }
      const shelf = place.shelf && this.stands(place.shelf.box);
      const clean: Home = shelf
        ? {
            parent: built.parent,
            at: toThree(place.shelf!.at).applyMatrix4(shelf),
            turn:
              place.shelf!.turn === undefined
                ? built.turn
                : new THREE.Quaternion().setFromAxisAngle(
                    new THREE.Vector3(0, 1, 0),
                    THREE.MathUtils.degToRad(place.shelf!.turn),
                  ),
            behind: `${place.shelf!.box}/${place.shelf!.behind}`,
          }
        : built;
      this.all.push({
        i,
        t,
        fixed,
        rack,
        clean,
        dirty: place.dirty ? { parent: built.parent, at: toThree(place.dirty), turn: built.turn, behind: '' } : built,
        now: fixed ? 'dirty' : 'built',
        odd: 0,
        was: true,
      });
    }
    world.offers.push((o, at) => this.offer(o, at));
    carry.emptied = t => {
      const d = this.of(t);
      if (d) this.task.soil(d.i);
    };
    for (const kind of ['plate', 'bowl', 'tumbler', 'pan']) carry.hints.set(kind, t => this.hint(t));
  }
  /** Where a piece of furniture stands. */
  private stands(id: string) {
    const p = this.world.cfg.placed?.[id];
    return p
      ? new THREE.Matrix4().compose(
          toThree(p.slice(0, 3)),
          new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), THREE.MathUtils.degToRad(p[3] ?? 0)),
          ONE,
        )
      : null;
  }
  private of(t: Thing | null) {
    return t ? (this.all.find(d => d.t === t) ?? null) : null;
  }
  private get faucet() {
    return this.world.taps.find(t => t.cfg.room === 'kitchen' && t.cfg.kind === 'stream') ?? null;
  }
  /** Whether something can be poured into it. */
  empty(t: Thing) {
    const { state } = t;
    return state === CLEAN || state === WASHED || state === RINSED || (state === BUILT && !this.of(t)?.fixed);
  }
  /** Whether it has to be washed. */
  private soiled({ t: { state }, fixed }: Dish) {
    return isDirty(state) || (state === BUILT && fixed);
  }
  private hint(t: Thing) {
    const d = this.of(t);
    const { state, kind, cfg } = t;
    if (!d || this.world.carry.busy || kind.ready?.(state)) return '';
    if (this.soiled(d)) return 'Rinse it at the kitchen sink';
    if (state === RINSED) return 'Rinsed. Now it goes into the dishwasher';
    if (cfg.kind === 'tumbler') return 'Fill it at a faucet, or with milk or juice from the fridge';
    if (cfg.kind !== 'bowl') return '';
    if (!inBowl(state)) return 'Put it down and get cereal from the pantry';
    const q = (state - 20) % 5;
    return q === 4 ? 'It needs cereal first' : (state - 20) % 10 < 5 ? 'It needs milk first' : 'Get a spoon first';
  }

  private offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const { carry, doing, taps } = this.world;
    const t = carry.held;
    const d = this.of(t);
    if (carry.busy) return null;
    // Bowls stand in each other, so the one on top is taken, whichever of them the visitor looks at.
    if (!t) {
      let b: Dish | null = null;
      for (let q = o; q && !b; q = q.parent) b = this.all.find(d => d.t.root === q) ?? null;
      if (b && b.now.startsWith('clean') && b.t.cfg.kind === 'bowl' && carry.athome(b.t)) {
        const top = this.stack.reduce((a, c) => (c.t.root.position.y > a.t.root.position.y ? c : a), b).t;
        return { label: () => 'Take the bowl', use: () => carry.take(top) };
      }
    }
    if (t && d) {
      const { say } = t.cfg;
      const { state } = t;
      const full = isDrink(state) || inBowl(state);
      const tap = taps.find(q => {
        const [x, y, z] = q.cfg.at;
        return (
          q.cfg.kind === 'stream' &&
          q.cfg.radius <= 0.009 &&
          Math.hypot(at.x - x, at.z + y) < 0.45 &&
          at.y < z + 0.35 &&
          at.y > z - 0.5
        );
      });
      const also = tap && (() => ({ label: tap.label(), use: () => tap.use() }));
      const fill = tap &&
        t.cfg.kind === 'tumbler' &&
        (this.empty(t) || state === USED_WATER) && {
          label: () => 'Fill the glass with water',
          use: () => this.fill(t, tap),
          also,
        };
      if (fill && !(state === USED_WATER && tap === this.faucet)) return fill; // a glass that held water can have more of it, but at the kitchen sink it is rinsed first
      if (tap && tap === this.faucet && (full || this.soiled(d)))
        return {
          label: () => `${full ? 'Empty' : 'Rinse'} the ${say}`,
          use: () => this.rinse(d, tap),
          also: fill ? () => ({ label: fill.label(), use: fill.use }) : also,
        };
    }
    const { machine } = this;
    const { eye } = doing;
    if (!machine?.target) return null;
    const washed = this.all.filter(d => d.t.state === WASHED);
    const loads = !!d?.rack && t!.state === RINSED;
    if (!loads && (t || !washed.length)) return null;
    const hit = new THREE.Ray(eye, at.clone().sub(eye).normalize()).intersectBox(this.box, new THREE.Vector3());
    if (!hit || hit.distanceTo(eye) > eye.distanceTo(at) + 0.05) return null;
    const also = () => ({
      label: 'Close the dishwasher',
      use: () => {
        machine.target = 0;
      },
    });
    return loads
      ? { label: () => `Put the ${t!.cfg.say} into the dishwasher`, use: () => this.load(d!), also }
      : {
          label: () => 'Put the clean dishes away',
          use: () => {
            this.away();
            this.world.sounds.play('clink', at, 0.8, 0.8);
          },
          also,
        };
  }

  /** The hand holds it under a faucet, which it turns on for that. during: gets how much of the time is over. A thing that is washed turns a little from side to side. */
  private under(t: Thing, tap: Tap, seconds: number, sway: boolean, during: (k: number) => void) {
    const { world } = this;
    const hands = world.doing;
    const [x, y, z] = tap.cfg.at;
    const { high } = t.foot;
    const under = toThree([x, y, z - (sway ? 0.17 : 0.03 + high / 2)]);
    const face = hands.level;
    const side = new THREE.Vector3(1, 0, 0);
    const front = new THREE.Vector3(0, 0, 1);
    let mine = false;
    const middle = t.grip.clone().sub(new THREE.Vector3(0, t.foot.low + high * 0.5, 0));
    const shut = () => {
      if (mine && tap.on) tap.use();
      mine = false;
    };
    const hold = (k: number, s: number) => {
      const turn = face.clone();
      if (sway)
        turn
          .multiply(new THREE.Quaternion().setFromAxisAngle(side, flat(t) ? 0.42 + 0.1 * Math.sin(s * 5) : 0.25))
          .multiply(new THREE.Quaternion().setFromAxisAngle(front, 0.13 * Math.sin(s * 7)));
      hands.hold(under.clone().add(middle.clone().applyQuaternion(turn)), turn, k);
    };
    const steps = function* (): Steps {
      yield* hands.over(0.5, k => hold(smooth(k), 0));
      if (!tap.on) {
        tap.use();
        mine = true;
      }
      yield* hands.over(seconds, k => {
        hold(1, k * seconds * smooth(Math.min(1, k * 4)));
        during(k);
      });
      shut();
      yield* hands.over(0.3, k => hold(1 - smooth(k) * 0.7, seconds));
    };
    hands.run(steps(), under, () => {
      shut();
      if (t.level < 1) {
        t.level = 1;
        t.rising = '';
        world.carry.look(t);
      }
    });
  }
  private rinse(d: Dish, tap: Tap) {
    const { t } = d;
    let done = false;
    this.under(t, tap, RINSE, true, k => {
      if (k < 0.6 || done) return;
      done = true;
      this.task.soil(d.i);
      t.used = 0;
      t.state = RINSED;
      if (!d.rack) {
        t.state = CLEAN;
        this.task.done(d.i);
      }
      this.world.carry.look(t);
    });
  }
  private fill(t: Thing, tap: Tap) {
    const { carry } = this.world;
    this.under(t, tap, FILL, false, k => {
      t.state = WATER;
      t.used = 0;
      t.rising = 'drink-water';
      t.level = Math.max(0.001, k);
      if (k >= 1) t.rising = '';
      carry.look(t);
    });
  }

  private load(d: Dish) {
    const { world, task } = this;
    const hands = world.doing;
    const { t } = d;
    const { object, at, turn: rest } = d.rack!;
    object.updateWorldMatrix(true, false);
    const there = new THREE.Matrix4().compose(at, rest, ONE).premultiply(object.matrixWorld);
    const turn = new THREE.Quaternion().setFromRotationMatrix(there);
    const to = t.grip.clone().applyMatrix4(there);
    const above = new THREE.Vector3(0, 0.16, 0);
    const steps = function* (): Steps {
      yield* hands.over(0.6, k =>
        hands.hold(
          to.clone().addScaledVector(above, 1 - smooth(Math.max(0, k * 2 - 1))),
          turn,
          smooth(Math.min(1, k * 1.5)),
        ),
      );
      t.state = RACK;
      world.carry.stow(t, object, at, rest);
      world.sounds.play('clink', to, 0.9, 0.7);
      hands.carry.pose = null;
      task.done(d.i);
    };
    hands.run(steps(), to, () => {});
  }
  private away() {
    for (const { t } of this.all) if (t.state === WASHED) t.state = CLEAN;
  }
  /** The clean bowls in the cupboard. */
  private get stack() {
    return this.all.filter(d => d.t.cfg.kind === 'bowl' && d.now.startsWith('clean') && this.world.carry.athome(d.t));
  }

  /** The machine runs as soon as it is closed with something dirty in it. Everybody's own does, and they are ready at about the same moment. */
  private wash(dt: number) {
    const {
      machine,
      world: { sounds },
    } = this;
    const dirty = this.all.some(d => d.t.state === RACK);
    const runs = dirty && !machine!.t;
    const mid = this.box.getCenter(new THREE.Vector3());
    if (runs !== this.run > 0) sounds.hold('dishwasher', 'washing', mid, runs);
    this.run = runs ? this.run + dt : 0;
    if (this.run > WASH) {
      this.run = 0;
      sounds.hold('dishwasher', 'washing', mid, false);
      sounds.play('ready', mid);
      for (const { t } of this.all) if (t.state === RACK) t.state = WASHED;
    }
    this.idle = !dirty && !machine!.t && this.all.some(d => d.t.state === WASHED) ? this.idle + dt : 0;
    if (this.idle > UNLOAD) this.away();
  }

  tick(dt: number) {
    if ((this.since += dt) > 1) {
      this.since = 0;
      this.task.settle();
    }
    const { machine, world, task } = this;
    const { carry } = world;
    if (!machine || !this.chores.state('dishes')) return;
    const open = machine.t;
    const slid = open !== this.shown;
    this.shown = open;
    this.wash(dt);
    let level = 0;
    for (const d of this.all) {
      const { t, i, fixed } = d;
      const need = task.need(i) > 0;
      const idle = t.holder < 0 && t !== carry.held;
      if (idle && !t.put) {
        // New dishes, or clean ones that the chore did not hear of. And the other way around: dirty ones when somebody came in, and the ones that others have finished.
        if (t.state === BUILT && (fixed ? !need : task.has(i))) {
          t.state = fixed ? CLEAN : USED;
          carry.look(t);
        }
        d.odd = fixed && need && t.state === CLEAN ? d.odd + dt : 0;
        if (d.odd && (!d.was || d.odd > PATIENCE)) {
          t.state = BUILT;
          d.odd = 0;
          carry.look(t);
        }
      }
      d.was = need;
      const stowed = !!d.rack && inMachine(t.state);
      const clean = !this.soiled(d) && !stowed && (t.state === CLEAN || t.state === BUILT || t.state === WASHED);
      const bowl = t.cfg.kind === 'bowl';
      const now = stowed ? 'rack' : clean ? `clean${bowl ? level : ''}` : 'dirty';
      if (clean && bowl && idle && !t.put) level++;
      if (now !== d.now) {
        d.now = now;
        if (!stowed) {
          const h = clean ? d.clean : d.dirty;
          t.home = { parent: h.parent, at: h.at.clone(), turn: h.turn };
          if (clean && bowl) t.home.at.y += PITCH * Number(now.slice(5));
          t.behind = h.behind;
          if (idle && !t.put) {
            carry.home(t);
            carry.look(t);
          }
        }
      }
      if (!stowed || !idle) continue;
      const { object, at, turn } = d.rack!;
      if (t.root.parent !== object || !t.root.userData.stowed) {
        carry.stow(t, object, at, turn);
        t.root.visible = !open;
      }
      if (open > 0 !== t.root.visible) {
        t.root.visible = open > 0;
        carry.laid(t);
        world.sky.shadows.touch();
      }
      world.picker.skip.add(t.root);
      if (slid) for (const m of t.meshes) moved(m);
    }
  }
}
