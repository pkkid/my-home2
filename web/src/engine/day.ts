// The time of day, and which lamps, fans, and screens are on.
import * as THREE from 'three/webgpu';
import { DEAD } from './breakers';
import { type World, type Lever, type Screen } from './world';

/** What is on for those who come in the dark: the foyer, the stairs with the upper hall, the kitchen, and both lamps beside the big bed. */
const WELCOME = [
  'foyer-flush-light',
  'stairs-chandelier',
  'kitchen-lights',
  'primary-lamp-bath-side',
  'primary-lamp-window-side',
];
export interface Fan {
  room: string;
  object: THREE.Object3D;
  rest: THREE.Quaternion;
  on: boolean;
  speed: number;
  angle: number;
}

/** How many seconds the light takes from one time of day to the next when the day goes by. */
const DUSK = 45;
const spin = new THREE.Quaternion();
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);

export class Day {
  constructor(readonly world: World) {}
  lamps = new Map<string, { on: boolean; level: number; color: THREE.Color; chosen: boolean }>();

  /** Whether the switch of a lamp is on. */
  isLit(name: string) {
    return !!this.lamps.get(name)?.on;
  }
  switches: Lever[] = [];
  fans = new Map<string, Fan>();
  readonly screens: Screen[] = [];
  time = { from: '', to: '', k: 1, next: '' };

  get changing() {
    return this.time.k < 1 || !!this.time.next;
  }

  /** Whether there are stars now. */
  get night() {
    return !!this.world.cfg.times[this.timeName].stars;
  }

  // ------------------------------------------------ time, lamps, doors

  get timeName() {
    return this.time.next || this.time.to;
  }
  hasty = false;
  /** slow: the day goes by. Nobody asked for it, so nobody should see it happen. */
  slow = false;
  suits = '';
  /** Meanwhile light and reflections take turns, or the reflections would wait until the end. */
  turn_ = 0;

  setTime(name: string, instant = false, slow = false) {
    if (name === this.timeName && !instant) return;
    this.hasty = instant;
    if (instant ? !this.world.loading.ready.has(name) : this.time.k < 1 || !this.lit_by(name)) {
      this.time.next = name;
      this.slow = slow;
      return;
    } // finish this change, or loading, first
    this.time = { from: instant ? name : this.time.to, to: name, k: instant ? 1 : 0, next: '' };
    this.world.light.falls = 1;
    if (!instant) {
      const place = this.world.plan.roomAt(this.world.camera.position) ? 'in' : 'out';
      this.world.light.falls =
        this.world.cfg.times[this.time.from].exposure[place] / this.world.cfg.times[name].exposure[place];
    }
    this.world.light.mixed = this.world.light.mix();
    this.world.dirty = true;
    this.slow = slow;
    this.suits = slow ? name : '';
    if (!slow) {
      if (!instant || !this.world.clock?.runs || this.world.clock.due !== name)
        this.world.clock?.set(name, instant ? 0 : 3);
      this.suit(name, instant);
    }
  }

  /** Whether the light of a time of day is in for every room in sight. */
  lit_by(time: string) {
    return this.world.loading.ready.has(time) && this.world.loading.around.every(c => c.have.has(time));
  }

  /** Each time of day starts with its own lamps on. A lamp the visitor switched stays the way they left it. */
  suit(time: string, instant: boolean) {
    if (time === 'early') this.greets = false;
    for (const [n, l] of this.lamps) {
      const at = this.world.cfg.lamps[n].on_at;
      if (at && !l.chosen && !this.world.cfg.lamps[n].inside && !this.world.cfg.lamps[n].with)
        this.setLamp(n, at.includes(time) || (this.greets && WELCOME.includes(n)), instant);
    }
  }
  /** Somebody came at night, or just before. Then a few lights are on in the house until the morning. */
  greets = false;

  choose(name: string, on: boolean) {
    if (on && this.world.dry(name)) return;
    this.lamps.get(name)!.chosen = true;
    if (on && !this.fed(name)) this.world.power.tell(DEAD);
    this.setLamp(name, on);
  }

  /** Whether a lamp has power. Flames and the light of the sky need none. */
  fed(name: string) {
    const l = this.world.cfg.lamps[name];
    return !!l.fire || name === 'basement-moon' || this.world.power.has(l.room);
  }

  /** A room lost its power: what somebody has to switch on again goes off. */
  cut() {
    for (const s of this.screens) if (s.tv.on && !this.fed(s.cfg.lamp)) this.setLamp(s.cfg.lamp, false);
    this.world.desks.cut();
    if (!this.world.power.has('living')) this.world.headset.cut();
  }

  get lit() {
    return [...this.lamps].filter(([, l]) => l.on).map(([n]) => n);
  }

  setLamp(name: string, on: boolean, instant = false) {
    const l = this.lamps.get(name);
    if (!l || (on && this.world.cfg.lamps[name].tv && !this.fed(name))) return;
    l.on = on;
    if (instant) l.level = on ? 1 : 0;
    this.world.dirty = true;
    if (this.world.cfg.lamps[name].tv) {
      if (on) for (const s of this.screens) if (s.cfg.lamp !== name && s.tv.on) this.setLamp(s.cfg.lamp, false);
      this.screens.find(s => s.cfg.lamp === name)?.tv.turn(on);
    } // one TV at a time
    for (const s of this.switches) if (s.lamps.includes(name)) s.on = s.lamps.some(n => this.lamps.get(n)?.on);
  }
  /** The TV that is on, or was last, or any. */
  private lastScreen?: Screen;

  get screen() {
    const on = this.screens.find(s => s.tv.on);
    if (on) this.lastScreen = on;
    return on ?? this.lastScreen ?? this.screens[0];
  }

  get tv() {
    return this.screen?.tv;
  }

  tick(dt: number) {
    this.pass(dt);
    this.glow(dt);
    this.turn(dt);
  }

  /** The time of day moves on, or the next one begins. */
  private pass(dt: number) {
    if (this.time.k < 1) {
      this.time.k = Math.min(1, this.time.k + dt / (this.time.next ? 0.8 : this.slow ? DUSK : 3));
      if (this.time.k === 1 || !(++this.world.light.beat % (this.slow ? 18 : 3))) this.world.dirty = true;
      if (this.suits && this.time.k > 0.5) {
        this.suit(this.suits, false);
        this.suits = '';
      }
    } // a step in every third frame looks just as smooth
    else if (this.time.next && this.lit_by(this.time.next)) {
      const n = this.time.next;
      this.time.next = '';
      this.setTime(n, this.hasty, this.slow);
    } else if (
      !this.time.next &&
      this.world.clock?.runs &&
      this.world.clock.due !== this.time.to &&
      this.world.cfg.times[this.world.clock.due]
    )
      this.setTime(this.world.clock.due, false, true);
  }

  /** Lamps that come on by themselves, and all of them getting brighter or darker. */
  private glow(dt: number) {
    for (const [n, l] of this.lamps) {
      const inside = this.world.cfg.lamps[n].inside;
      if (inside) {
        const on = this.world.openings.some(o => o.t > 0.03 && o.cfg.id.startsWith(`${inside}/`));
        if (on !== l.on) this.setLamp(n, on);
      }
      const after = this.world.cfg.lamps[n].with;
      const run = after && this.world.runs.find(m => m.name === after.door);
      if (run) {
        const on = run.since < after!.seconds;
        if (on !== l.on) this.setLamp(n, on);
      }
      const goal = l.on && this.fed(n) && !this.world.burnt(n) ? this.world.power.dim(this.world.cfg.lamps[n].room) : 0;
      if (l.level !== goal) {
        l.level += Math.sign(goal - l.level) * Math.min(Math.abs(goal - l.level), dt / 0.15);
        this.world.dirty = true;
      }
    }
  }

  /** The levers of the switches, and the fans. */
  private turn(dt: number) {
    for (const s of this.switches)
      if (s.lever) {
        const goal = (s.fan ? s.fan.on : s.on) ? s.down : s.off;
        s.at = THREE.MathUtils.damp(s.at, goal, 30, dt);
        s.lever.quaternion.copy(s.rest).multiply(spin.setFromAxisAngle(X, s.at));
      }
    for (const f of this.fans.values())
      if (f.on || f.speed > 0.02) {
        const runs = f.on && this.world.power.has(f.room);
        f.speed += ((runs ? 5.2 : 0) - f.speed) * (1 - Math.exp(-dt * (runs ? 1 : 0.6)));
        if (!runs && f.speed < 0.02) continue;
        f.angle = (f.angle + f.speed * dt) % (Math.PI * 2);
        f.object.quaternion.copy(f.rest).multiply(spin.setFromAxisAngle(Y, f.angle));
        this.world.sky.shadows.touch();
      }
  }
}
