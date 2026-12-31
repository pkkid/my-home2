// Keeps this visitor's house the same as everybody else's: doors, taken seats, the mower, and the cut grass.
import { HELD, POSES, type House, type Pose, type Together } from './together';
import type { PersonState } from './people';
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import type { Player } from './player';
import type { Job } from '../../server/floors';
import { GRASS, left, type Mown } from '../../server/lawn';
import { pieces } from './cut';
import type { World } from './world';

const THING = 'thing:';
const LOST = 3; // the name under which a thing is told to the others, and after how many seconds without its holder it goes home
const STRIDE = 0.18; // meters between two points of the mower's way that are told to the others

export class Share {
  private doors = new Map<string, number>();
  private seat = '';
  private mine: string | null = null;
  private way: number[] | null = null;
  private theirs: number[] | null = null;
  private later: House | null = null;
  private wait = 0;
  private plays = false;
  /** The last word about every thing that can be carried, and how long nobody has been seen with a thing that somebody took. */
  private things = new Map<string, string>();
  private missed = new Map<string, number>();
  /** The last word about the ladder. */
  private rungs = '0';
  private lost = 0;
  constructor(
    private world: World,
    private player: Player,
    private link: Together,
  ) {
    world.ringing = () => link.ring();
    world.taken = s => link.seats.has(s);
    world.dartroom.spot = who => {
      const p = link.others.get(who)?.now(performance.now() / 1000);
      return p ? { at: new THREE.Vector3(p.x, p.y, p.z), held: HELD[p.held] ?? '', yaw: p.yaw, pitch: p.pitch } : null;
    };
    world.strips = (job, n) => link.strip(job, n);
    world.finished = (job, part) => {
      if (link.on) link.whole(job, part);
    };
    world.home.ask = () => link.reset();
  }

  /** The whole house as it is now, for somebody who just came in. Rooms that are still loading get theirs later. */
  house(h: House) {
    this.alone();
    this.later = h;
    this.doors.clear();
    this.things.clear();
    this.settle();
    this.lawn(h);
    for (const [w, s] of h.sit) this.sit(w, s);
  }
  /** The main breaker was used. What the service kept stays, the rest goes home. */
  reset({ by, dark, set }: { by: number; dark: number; set: Record<string, number[]> }) {
    if (this.later) this.later.set = Object.fromEntries(Object.entries(this.later.set).filter(([n]) => n in set));
    this.world.home.now(by, dark, n => n in set || n === `${THING}${this.world.carry.held?.cfg.item}`);
    this.forget(n => !(n in set));
  }
  home(names: string[]) {
    for (const n of names) {
      this.world.home.send(n);
      delete this.later?.set[n];
    }
    this.forget(n => names.includes(n));
  }
  /** What went home is known to be there, so nobody has to be told. */
  private forget(gone: (name: string) => boolean) {
    for (const id of [...this.things.keys()])
      if (gone(this.world.shared.has(id) ? id : `${THING}${id}`)) this.things.delete(id);
    for (const id of [...this.doors.keys()]) if (gone(id)) this.doors.delete(id);
    if (gone('ladder')) this.rungs = '0';
  }
  private settle() {
    const h = this.later;
    if (!h) return;
    for (const [n, v] of Object.entries(h.set)) if (this.set(n, v, true)) delete h.set[n];
    if (!Object.keys(h.set).length) this.later = null;
  }

  /** Something another visitor changed. Returns false if that part of the house is not loaded yet. */
  set(name: string, value: number[], instant = false) {
    if (name === 'mower') {
      const { mower } = this.world;
      if (!mower) return false;
      mower.follow(value, instant);
      return true;
    }
    if (name === 'ladder') {
      const { ladder } = this.world;
      if (!ladder) return false;
      ladder.hear(value, this.link.who, instant);
      this.rungs = value.join();
      return true;
    }
    if (name === 'piano') {
      this.world.recital.hearMusic(value);
      return true;
    }
    if (name.startsWith(THING)) {
      const { carry } = this.world;
      const id = name.slice(THING.length);
      const { small } = this.world;
      const stays = !value[0] && small.knows(id);
      const t = carry.things.find(t => t.cfg.item === id) ?? (stays ? null : small.cut(id));
      if (!t) return stays;
      carry.hear(t, value, this.link.who);
      this.things.set(t.cfg.item, value.join());
      return true;
    }
    const extra = this.world.shared.get(name);
    if (extra) {
      this.things.set(name, value.join());
      extra.hear(value);
      return true;
    }
    const o = this.world.openings.find(q => q.cfg.id === name);
    if (!o) return false;
    if (o.cfg.cover?.fixed) return true;
    const to = value[0] ? 1 : 0;
    o.target = to;
    this.doors.set(name, to);
    if (instant) {
      o.t = to;
      o.place();
      this.world.stir();
    }
    return true;
  }
  /** The connection is gone: whoever was here is not here any more. */
  alone() {
    for (const w of [...this.sitting.keys()]) this.sit(w, '');
    this.seat = '';
    this.mine = null;
    if (this.world.mower) this.world.mower.driven = false;
    if (this.world.ladder) {
      this.world.ladder.crowded = false;
      if (this.world.ladder.holder >= 0) this.world.ladder.back();
    }
    for (const t of this.world.tools) if (t.holder >= 0) t.homeward();
  }
  gone(who: number) {
    this.sit(who, '');
  }
  private sitting = new Map<number, string>();
  /** Which seat somebody else has, or what else counts as one. */
  seatOf(who: number) {
    return this.sitting.get(who) ?? '';
  }
  sit(who: number, seat: string) {
    const old = this.sitting.get(who);
    if (old) this.world.holds.get(old)?.(false);
    if (seat) {
      this.sitting.set(who, seat);
      this.world.holds.get(seat)?.(true);
    } else this.sitting.delete(who);
  }

  /** All of the cut grass anew: for somebody who came in, and now and then while it grows back. */
  lawn(all: Mown) {
    this.theirs = null;
    const { cut } = this.world.materials;
    cut?.start(this.world.renderer);
    this.mow(all.cut, all.old);
    for (const [part, age] of all.whole ?? []) cut?.finish(part, left(age), true);
  }
  /** Cut grass: x, y, heading, and 1 where the blades came down anew, again and again. */
  mow(n: number[], old: Mown['old'] = []) {
    const { cut } = this.world.materials;
    const ages = old.flatMap(([many, age]) => Array<number>(many).fill(age));
    if (!cut) return;
    const { all, last } = pieces(GRASS, n, this.theirs, k => left(ages[k] ?? 0));
    this.theirs = last;
    cut.mow(this.world.renderer, all);
  }

  /** What somebody vacuumed or washed: more of it, or all of it. */
  strip(job: Job, n: number[]) {
    this.world.grime?.hear(job, n);
  }
  strips(job: Job, all: Mown) {
    this.world.grime?.set(job, all);
  }
  whole(job: Job | 'lawn', part: number) {
    (job === 'lawn' ? this.world.materials.cut : this.world.grime?.cuts[job])?.finish(part);
  }

  /** Tells the others what this visitor did since the last frame. */
  update(dt: number, me: Pose) {
    const { world, player, link } = this;
    if (!link.on || link.who < 0) return;
    if (this.later && (this.wait -= dt) < 0) {
      this.wait = 0.5;
      this.settle();
    }
    for (const o of world.openings) {
      const id = o.cfg.id;
      const last = this.doors.get(id) ?? o.cfg.start;
      if (o.target !== last && !(this.later && id in this.later.set)) {
        this.doors.set(id, o.target);
        link.set(id, [o.target]);
      }
    }
    for (const [id, q] of world.shared) {
      const value = q.news();
      const text = value.join();
      if (text !== (this.things.get(id) ?? q.start) && !(this.later && id in this.later.set)) {
        this.things.set(id, text);
        link.set(id, value);
      }
    } // fires, and what is on the grill
    const { carry } = world;
    for (const t of carry.things) {
      if (t.kind.prop) continue;
      const id = t.cfg.item;
      const value = carry.news(t, link.who).map(v => Math.round(v * 1000) / 1000);
      const text = value.join();
      if (text !== (this.things.get(id) ?? '0,0,0,0,0,0,0,0') && !(this.later && `${THING}${id}` in this.later.set)) {
        this.things.set(id, text);
        link.set(`${THING}${id}`, value);
      }
      // Whoever had it left the house, or lost the connection.
      const has =
        t.holder < 0 || link.others.get(t.holder)?.now(performance.now() / 1000)?.held === HELD.indexOf(t.cfg.kind);
      const gone = has ? 0 : (this.missed.get(id) ?? 0) + dt;
      this.missed.set(id, gone);
      if (gone > LOST) carry.home(t);
    }
    const seat = player.seatNow?.id ?? '';
    if (seat !== this.seat) {
      this.seat = seat;
      link.sit(seat);
    }
    const { ladder } = world;
    if (ladder) {
      const value = ladder.news(link.who);
      const text = value.join();
      if (text !== this.rungs && !(this.later && 'ladder' in this.later.set)) {
        this.rungs = text;
        link.set('ladder', value);
      }
      const now = performance.now() / 1000;
      const has = ladder.holder >= 0 ? link.others.get(ladder.holder)?.now(now) : null;
      if (has?.held === HELD.indexOf('ladder')) {
        this.lost = 0;
        ladder.led(new THREE.Vector3(has.x, has.y, has.z), has.yaw, dt);
      } else if (ladder.holder >= 0 && (this.lost += dt) > LOST) {
        this.lost = 0;
        ladder.back();
      }
      ladder.crowded = [...link.others.values()].some(o => {
        const p = o.now(now);
        return !!p && ladder.aloft(p);
      });
    }
    const { piano } = world.recital;
    if (piano && (piano.mine || this.plays)) {
      this.plays = piano.mine || piano.playing;
      const tune = piano.news();
      if (tune) link.set('piano', tune);
    } // also once more after getting up
    const { mower } = world;
    if (mower?.riding || mower?.towed) {
      const p = mower.pose;
      const text = p.map(v => v.toFixed(3)).join();
      if (text !== this.mine) {
        this.mine = text;
        link.set('mower', p);
      }
      if (p[7] && !mower.towed) {
        const now = [p[0], -p[2], p[3]];
        const far = this.way ? Math.hypot(now[0] - this.way[0], now[1] - this.way[1]) : Infinity;
        if (far > STRIDE) {
          link.mow([...now.map(v => Math.round(v * 100) / 100), this.way ? 0 : 1]);
          this.way = now;
        }
      } else this.way = null;
    } else this.way = null;
    if (mower?.trimmer.told.length) {
      link.mow(mower.trimmer.told.splice(0));
      if (this.way) link.mow([...this.way.map(v => Math.round(v * 100) / 100), 1]);
    } // the way of the mower goes on from where it was
    link.update(dt, me);
  }
}

/** What the others and the mirrors see of this visitor. */
export function pose(world: World, player: Player, held: string, using: boolean, dirt = 0): Pose {
  if (world.ladder?.busyHere) {
    const { feet: f, climbing } = world.ladder;
    return {
      x: f.x,
      y: f.y,
      z: f.z,
      yaw: player.yaw,
      pitch: player.pitch,
      ahead: 0,
      side: 0,
      pose: climbing ? 6 : 5,
      eye: player.high,
      held: 0,
      using: false,
      dirt,
    };
  }
  const { seatNow: s } = player;
  const e = player.camera.position;
  const driving = !!world.mower?.riding;
  const pace = s ? { ahead: 0, side: 0 } : player.pace;
  const feet = s?.stands
    ? (s.feet ?? s.stand)
    : s && !driving
      ? { x: s.eye.x, y: s.stand.y, z: s.eye.z }
      : driving
        ? { x: s?.eye.x ?? e.x, y: world.mower!.pose[1], z: s?.eye.z ?? e.z }
        : player.feet;
  return {
    x: feet.x,
    y: feet.y,
    z: feet.z,
    yaw: player.yaw,
    pitch: player.pitch,
    ...pace,
    pose: driving
      ? 2
      : s && !s.stands
        ? s.lying
          ? 3
          : /swing/.test(s.id ?? '')
            ? 4
            : 1
        : player.jumping
          ? 5
          : player.posture
            ? POSES.indexOf(player.posture)
            : 0,
    ...(player.posture && !s ? { way: player.facing } : {}),
    eye: s && !s.stands ? player.perch - feet.y : player.tall,
    held: Math.max(0, (HELD as readonly string[]).indexOf(held)),
    using,
    dirt,
  };
}
/** The seat of the mower is given by the eyes of whoever drives. The seat itself is this far below. */
const AHEAD = 0.12;
const EYES = new THREE.Vector3(0, -0.74, 0);
/** The same for the character that is drawn. way: where the seat faces, known only for this visitor's own seat. */
export function state(world: World, p: Pose, way?: number): PersonState {
  const tool = world.tools.find(t => t.cfg.kind === HELD[p.held] && t.held);
  const rails = HELD[p.held] === 'ladder' && world.ladder?.mode === 1;
  const { mower } = world;
  const { piano } = world.recital;
  const kind = POSES[p.pose] ?? 'stand';
  const keys =
    kind === 'chair' && piano && Math.hypot(p.x - piano.stage.position.x, p.z - piano.stage.position.z) < 0.75
      ? piano.wrists()
      : HELD[p.held] === 'ladder' && world.ladder?.mode === 1
        ? world.ladder.grasps()
        : (tool?.grasps() ?? null);
  const climb = kind === 'climb' && world.ladder?.stands ? world.ladder.holds(p.y, p.eye) : null;
  if (climb) way = world.ladder!.facing;
  const { trainer } = world;
  const limbs =
    kind === 'stand' &&
    trainer &&
    Math.hypot(p.x - trainer.at.x, p.z - trainer.at.z) < 0.1 &&
    Math.abs(p.y - trainer.at.y) < 0.2
      ? trainer.limbs()
      : null;
  const feet = new THREE.Vector3(p.x, p.y, p.z);
  if (limbs) {
    way = trainer!.facing;
    feet.x -= Math.sin(way) * AHEAD;
    feet.z -= Math.cos(way) * AHEAD;
  } // on the walker, hands and feet hold on as on a ladder, whose climbers stand back from it. Here the hips belong above the plates
  return {
    keys,
    climb: climb ?? limbs,
    holds: climb
      ? world.ladder!.bars(p.y, p.eye)
      : limbs
        ? trainer!.bars()
        : rails
          ? world.ladder!.rails()
          : (tool?.bars() ?? null),
    plates: limbs ? trainer!.plates() : null,
    upright: !!limbs,
    feet,
    yaw: p.yaw,
    pitch: p.pitch,
    ahead: p.ahead,
    side: p.side,
    pose: limbs ? 'climb' : kind,
    eye: p.eye,
    held: HELD[p.held] ?? '',
    using: p.using,
    dirt: p.dirt,
    way: way ?? p.way,
    ride:
      kind === 'drive' && mower
        ? { root: mower.root, seat: toThree(mower.cfg.seat).add(EYES), steer: mower.pose[6] }
        : undefined,
  };
}
