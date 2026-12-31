// What needs do when nobody cares for them: a stomach that growls, a cough, a yawn, a grumbling house, dirt that others can see, and now and then the way to the bathroom. All of it is mild, passes as soon as
// the need is met, and keeps out of everything where it would get in the way: ladder, roofs, the mower, every game, and the tour. All numbers are in needs.ts.
import type { Need } from './needs';
import * as THREE from 'three/webgpu';
import { calm } from './engine/controls';
import { toThree } from './engine/coords';
import type { Player, Seat } from './engine/player';
import type { SoundName } from './engine/sound';
import type { Tap } from './engine/water';
import type { Usable, World } from './engine/world';
import { between, BLADDER, Breath, Hop, needs, NEEDS, slumber, WOES } from './needs';

/** Said once in a visit, when a need gets low and when it is empty. Each one says what helps. */
const FIRST: Record<Need, [string, string]> = {
  fed: [
    "That was your stomach. Eat something, and it'll stop talking.",
    'Too hungry to run or jump. The fridge is right where it always is.',
  ],
  hydrated: [
    "Dry cough. There's soda in the kitchen, and water in every tap.",
    'Out of breath already? Drink something.',
  ],
  clean: ["You've got smudges on you. A shower helps. With soap, mind.", 'You have flies now. Shower. Soap. Please.'],
  rested: [
    'That was a yawn. Go to bed for a while. Kids, that means your own.',
    "You're asleep on your feet. Go to bed.",
  ],
  relaxed: [
    "You're wound up. Sit down and watch some TV.",
    'Easy on the doors. They did nothing to you. Go watch some TV.',
  ],
};
/** Said again and again about what is empty, a different one each time. */
const NAGS: Partial<Record<Need, string[]>> = {
  fed: ["Still hungry? The fridge hasn't moved.", 'Your stomach is louder than the mower.', 'Eat. I mean it.'],
  hydrated: [
    'Drink something. The taps are free.',
    'You sound like an old gate. Water helps.',
    "There's a whole fridge of drinks down there.",
  ],
  clean: ['The flies brought friends. Shower.', 'I can smell you from the porch.', 'Soap. It comes in every bathroom.'],
  rested: ['Bed. Upstairs. You remember it.', "You're sleepwalking, and badly.", 'Go lie down before you fall down.'],
};
const FAINT: Partial<Record<Need, string>> = {
  fed: "You'll keel over if you don't eat. Soon.",
  hydrated: "You'll keel over if you don't drink. Soon.",
  rested: "You'll keel over if you don't sleep. Soon.",
};
const FELL: Partial<Record<Need, string>> = {
  fed: 'You fainted. Now eat something.',
  hydrated: 'You fainted. Now drink something.',
  rested: 'You fainted. Now go to bed. A real one.',
};
const SMELL = 'You can be followed by nose now. The shower has soap.';
const GO = ["You'll want a bathroom before long. Any of them.", "That's enough soda for now. Any toilet will do."];
const FLUSHED = 'Now wash your hands. Somebody always checks.';
const REMIND = ["Nobody flushed. It's one lever.", 'Still not flushed. Take your time.'];
const GRUMBLES = [
  'That clock is ticking on purpose.',
  'Who needs this many lamps?',
  'Everything squeaks today. Everything.',
  'Those stairs were shorter yesterday.',
  'The curtains are staring again.',
  "Somebody moved something. Can't say what.",
  "It's too quiet. Now it's too loud.",
  'That lawn grew just to spite you.',
  'Whoever hung that picture was in a hurry.',
  "There's a couch and a TV. It's not complicated.",
];
const SOUND: Partial<Record<Need, [SoundName, number]>> = {
  fed: ['growl', -0.55],
  hydrated: ['cough', -0.08],
  rested: ['yawn', -0.08],
};
/** Where the characters sleep: the two young ones only in their own rooms. */
const HEAD = 0.18;
const LIES = 2.6;
const DOWN = new THREE.Vector3(0, -1, 0); // how far the eyes are above what the head lies on, and the seconds until somebody lies flat
const BED = /^(primary-mattress|bedroom-[ab]-bed)#/;
const OWN: Record<number, RegExp> = { 2: /^bedroom-a-bed#/, 3: /^bedroom-b-bed#/ };
const NOT_YOURS = "That isn't your bed. Yours is in your own room.";
const SOFT = /sofa|chaise|massage-chair|bean-bag/;
const SEAT = { x: 0, y: -0.14, eye: 1.15, stand: 0.62 }; // where the eyes and the feet go on a toilet, from its own origin

export class Woes {
  /** Set by the page: whether something goes on in which nothing may disturb. */
  excused: () => boolean = () => false;
  private words = document.createElement('div');
  private lids = document.createElement('div');
  private queue: string[] = [];
  private left = 0;
  private told = new Set<string>();
  private due = new Map<Need, number>();
  private pause = 0;
  private grumble = -1;
  private breath = new Breath();
  private hop = new Hop();
  private time = 0;
  private panted = 0;
  private growled = -9;
  private free = true;
  private hungry = false;
  private angry = false;
  private rests = 0;
  private asleep = 0;
  private look = [0, 0];
  private yawning = 0;
  private hang = -1;
  private nagged = 0;
  private nags = 0;
  private nods = 0;
  private edge = document.createElement('div');
  /** Seconds with something at nothing at all, seconds since they fell or -1, and what it was. */
  private starved = 0;
  private fell = -1;
  private cause: Need = 'fed';
  private dark = document.createElement('div');
  /** Seconds of sleep so far, or -1, and how long they have lain still. */
  private slept = -1;
  private lain = 0;
  private bed = '';
  /** The toilet somebody sat on, and whether it still has to be flushed. */
  private on: Tap | null = null;
  private sat = 0;
  private owed: Tap | null = null;
  private reminded = 0;
  private later = 0;

  constructor(
    private world: World,
    private player: Player,
    private tour: () => boolean,
    private who: () => number,
  ) {
    this.words.id = 'mutter';
    this.words.setAttribute('role', 'status');
    document.getElementById('words')!.append(this.words);
    this.lids.id = 'lids';
    this.lids.setAttribute('aria-hidden', 'true');
    this.dark.id = 'slumber';
    this.dark.setAttribute('role', 'status');
    document.getElementById('view')!.after(this.edge, this.lids, this.dark);
    this.edge.id = 'ail';
    this.edge.setAttribute('aria-hidden', 'true');
    player.balks = () => {
      if (this.hop.may(this.time, this.hungry)) return false;
      if (this.time - this.growled > 2) {
        this.growled = this.time;
        this.sound('growl', -0.55);
      }
      return true;
    };
    world.slams = () => this.angry;
    world.offers.push(o => this.offer(o));
    world.perched = () => this.lever() ?? this.bedtime();
  }
  /** What the others are told: how icky this visitor is, and that the hands are clean. While something goes on, only the smudges stay. */
  get shown() {
    if (this.tour()) return 0;
    const d = Math.min(needs.dirt, this.free ? 3 : 1);
    return d && needs.cleanHands ? d + 4 : d;
  }
  /** The line that shows now. For tests. */
  get line() {
    return this.left > 0 ? (this.words.textContent ?? '') : '';
  }

  private sound(name: SoundName, low: number, loud = 1) {
    this.world.sounds.play(
      name,
      this.player.camera.position.clone().add(new THREE.Vector3(0, low, 0)),
      1 + (Math.random() - 0.5) * 0.12,
      loud,
    );
  }
  private say(text: string) {
    if (!this.queue.includes(text)) this.queue.push(text);
  }
  private once(text: string) {
    if (this.told.has(text)) return;
    this.told.add(text);
    this.say(text);
  }

  tick(dt: number, walks: boolean) {
    this.time += dt;
    const { player, world } = this;
    const tour = this.tour();
    const free = (this.free = !tour && !this.excused());
    const on = free && walks;
    const at = (n: Need) => (on ? needs.stage(n) : 0);
    this.speak(dt, on);
    for (const n of NEEDS) {
      const s = at(n);
      if (s) this.once(FIRST[n][s - 1]);
    }
    if (on && needs.dirt === 2) this.once(SMELL);
    const full = on ? needs.bathroom : 0;
    if (full) this.once(GO[full - 1]);
    if (this.queue.length)
      this.queue = this.queue.filter(q => !NEEDS.some(n => !needs.stage(n) && FIRST[n].includes(q))); // cared for meanwhile
    if (on) this.signs(dt);
    this.hungry = at('fed') === 2;
    this.angry = at('relaxed') === 2;
    world.carry.shake = this.angry && !calm ? WOES.relaxed.shake : 0;
    const hurries = player.fast && player.move.lengthSq() > 0.05 && !player.seated;
    const may = this.breath.tick(dt, hurries, at('hydrated') === 2);
    player.winded = !may || this.hungry || full === 2;
    if (this.breath.out) {
      if ((this.panted -= dt) < 0) {
        this.panted = 1.05;
        this.sound('pant', -0.08);
      }
    } else this.panted = 0;
    this.ail(on);
    player.load *= Math.max(
      WOES.empty.slowest,
      Math.min(
        (at('rested') === 2 ? WOES.rested.pace : 1) * (this.hungry ? WOES.fed.pace : 1),
        full === 2 ? BLADDER.pace : 1,
      ),
    );
    player.short = full === 2 ? BLADDER.stride : 1;
    if (!this.faint(dt, on) && !this.sleeps(dt, free, walks)) this.eyes(dt, at('rested'));
    this.bathroom(dt);
  }
  /** The edges of the picture get dark and throb, more so with every empty need. */
  private ail(on: boolean) {
    const { faint: f } = WOES;
    const n = on ? f.of.filter(q => needs.stage(q) === 2).length : 0;
    const near = n && this.starved > f.after - f.warns;
    const much = n ? Math.min(1, 0.3 + 0.2 * n + (near ? 0.25 : 0)) : 0;
    this.edge.style.setProperty('--much', String(much));
    this.edge.className = n ? (near ? 'up near' : 'up') : '';
  }
  /** With nothing left at all, they fall over and lie there for a moment. Nobody loses anything by it, and they get up with just enough to reach the kitchen or a bed. */
  private faint(dt: number, on: boolean) {
    const { player } = this;
    const f = WOES.faint;
    if (this.fell < 0) {
      const none = f.of.find(n => needs.level[n] <= 0);
      if (!none) {
        this.starved = 0;
        return false;
      }
      if (!on || player.seated || player.jumping || slumber.now) return false;
      const was = this.starved;
      this.starved += dt;
      if (was < f.after - f.warns && this.starved >= f.after - f.warns) this.say(FAINT[none]!);
      if (this.starved < f.after) return false;
      this.cause = none;
      this.fell = 0;
      player.lie();
      this.sound('yawn', -0.08, 0.7);
    }
    this.fell += dt;
    const t = this.fell;
    const over = f.falls + f.lasts;
    const shut = Math.min(1, Math.max(0, t < over ? t / f.falls : 1 - (t - over) / f.wakes));
    const dark = t > f.falls && t < over;
    player.load = 0;
    player.move.set(0, 0);
    this.lids.classList.add('up', 'sleep');
    this.lids.style.setProperty('--shut', String(shut));
    this.dark.style.opacity = String(shut * shut);
    if (dark !== !!this.dark.className) {
      this.dark.className = dark ? 'on' : '';
      if (dark) this.dark.textContent = 'You fainted';
    }
    if (on && t < over + f.wakes) return true;
    this.fell = -1;
    this.starved = 0;
    this.hang = -1;
    this.dark.className = '';
    this.dark.style.opacity = '0';
    this.lids.classList.remove('sleep');
    for (const n of f.of) if (needs.level[n] < f.gives) needs.give(n, f.gives - needs.level[n]);
    if (player.posture === 'tummy') player.jump();
    this.queue = [];
    this.say(FELL[this.cause]!);
    return false;
  }
  /** On the floor, for a moment. */
  get fainted() {
    return this.fell >= 0;
  }
  /** Now and then each low need makes itself heard, but never two at once. */
  private signs(dt: number) {
    this.pause -= dt;
    const empty = NEEDS.filter(n => NAGS[n] && needs.stage(n) === 2 && this.told.has(FIRST[n][1]));
    if (!empty.length) this.nagged = 0;
    else if (!this.queue.length && this.left <= 0 && (this.nagged += dt) > WOES.empty.nags) {
      this.nagged = 0;
      const k = this.nags++;
      const all = NAGS[empty[k % empty.length]]!;
      this.say(all[Math.floor(k / empty.length) % all.length]);
    }
    for (const n of NEEDS) {
      if (n === 'clean') continue;
      if (!needs.stage(n)) {
        this.due.delete(n);
        continue;
      }
      const wait = (this.due.get(n) ?? 1.5) - dt;
      this.due.set(n, wait);
      if (wait > 0 || this.pause > 0) continue;
      this.pause = 6;
      const { fed, hydrated, rested, relaxed } = WOES;
      this.due.set(
        n,
        between({ fed: fed.growl, hydrated: hydrated.cough, rested: rested.yawn, relaxed: relaxed.grumble }[n]) *
          (needs.stage(n) === 2 ? WOES.empty.sooner : 1),
      );
      const s = SOUND[n];
      if (s) this.sound(...s);
      if (n === 'rested') this.yawning = 1.7;
      if (n === 'relaxed' && this.told.has(FIRST.relaxed[0]) && !this.queue.length && this.left <= 0) {
        let k = Math.floor(Math.random() * GRUMBLES.length);
        if (k === this.grumble) k = (k + 1) % GRUMBLES.length;
        this.grumble = k;
        this.say(GRUMBLES[k]);
      }
    }
  }
  private speak(dt: number, on: boolean) {
    if (!on) {
      for (const q of this.queue) if (!REMIND.includes(q)) this.told.delete(q);
      this.queue = this.queue.filter(q => REMIND.includes(q));
      for (const q of [...this.told]) if (this.left > 0 && this.words.textContent === q) this.told.delete(q);
      if (this.left > 0) {
        this.left = 0;
        this.words.classList.remove('up');
      }
      return;
    } // cut short, it is said again later
    if (this.left > 0 && (this.left -= dt) <= 0) {
      this.words.classList.remove('up');
      this.left = -0.5;
    } else if (this.left < 0) this.left = Math.min(0, this.left + dt);
    if (!this.left && this.queue.length) {
      this.words.textContent = this.queue.shift()!;
      this.words.classList.add('up');
      this.left = WOES.words;
    }
  }

  /** Whether this visitor may sleep where they lie now. */
  private get mine() {
    const { player } = this;
    const seat = player.settled ? player.seatNow : null;
    const own = OWN[this.who()];
    return !!seat && BED.test(seat.id ?? '') && (!own || own.test(seat.id!));
  }
  private bedtime(): Usable | null {
    if (this.slept >= 0)
      return {
        label: () => 'Wake up',
        use: () => {
          this.slept = Math.max(this.slept, WOES.sleep.opens);
        },
      };
    return this.mine && this.free
      ? {
          label: () => 'Go to sleep',
          use: () => {
            this.slept = 0;
          },
        }
      : null;
  }
  /** A whole sleep in bed: the eyes get heavy and shut, it is dark for a while, and they open again. Getting up ends it, and what was slept until then counts. */
  private sleeps(dt: number, free: boolean, walks: boolean) {
    const { player, world } = this;
    const { still, below, shuts, opens, lasts } = WOES.sleep;
    const seat = player.settled ? player.seatNow : null;
    const id = seat && BED.test(seat.id ?? '') ? seat.id! : '';
    const { mine } = this;
    const stir = Math.abs(player.yaw - this.look[0]) + Math.abs(player.pitch - this.look[1]) > 0.004;
    if (id !== this.bed) {
      this.bed = id;
      this.lain = 0;
      if (id && !mine && free) this.say(NOT_YOURS);
    }
    if (this.slept < 0) {
      this.lain =
        !mine ||
        stir ||
        world.carry.held ||
        world.day.screens.some(
          s =>
            s.tv.on &&
            world.plan.zoneAt(player.camera.position) ===
              world.plan.zoneAt(this.spot.set(s.cfg.center[0], s.cfg.center[2], -s.cfg.center[1])),
        )
          ? 0
          : this.lain + dt;
      if (free && walks && this.lain > still && needs.level.rested < below) this.slept = 0;
      if (this.slept < 0) return false;
    }
    if (!mine || !free) {
      this.slept = -1;
      this.lain = 0;
      player.laid = 0;
      slumber.now = false;
      this.dark.className = '';
      this.dark.style.opacity = '0';
      this.lids.classList.remove('sleep');
      this.hang = -1;
      return false;
    }
    this.look = [player.yaw, player.pitch];
    this.slept += dt;
    const t = this.slept;
    const ease = (k: number) => {
      k = Math.min(1, Math.max(0, k));
      return k * k * (3 - 2 * k);
    };
    // Heavy lids come down in three goes, and lift again halfway in between. In the morning they blink once.
    const shut =
      t < shuts
        ? ease(t / shuts) -
          (calm ? 0 : 0.2 * Math.sin(Math.min(1, t / shuts) * Math.PI) * (0.5 + 0.5 * Math.cos(t * 4.2)))
        : t < opens
          ? 1
          : 1 -
            ease((t - opens) / (lasts - opens)) +
            (calm
              ? 0
              : 0.35 *
                Math.max(0, Math.sin(((t - opens) / (lasts - opens)) * Math.PI * 3)) *
                ((t - opens) / (lasts - opens)));
    const k = Math.min(1, Math.max(0, shut));
    slumber.now = t > shuts * 0.8 && t < opens;
    this.lids.classList.add('up', 'sleep');
    this.lids.style.setProperty('--shut', String(k));
    this.dark.style.opacity = String(ease((k - 0.15) / 0.85));
    const deep = t > shuts && t < opens;
    if (deep !== !!this.dark.className) {
      this.dark.className = deep ? 'on' : '';
      if (deep) this.dark.textContent = 'Sleeping';
    }
    // They lie down flat for it, with the head on the mattress or the pillow, and sit up a little again when they wake.
    const bed = seat!.eye;
    const under = player.laid
      ? null
      : world.picker.aim(new THREE.Ray(this.spot.copy(bed).setY(bed.y + 0.5), DOWN), 1.6);
    if (under) player.sinks = Math.min(0.5, Math.max(0, bed.y - under.point.y - HEAD));
    player.laid = Math.max(1e-3, t < opens ? ease(t / LIES) : 1 - ease(((t - opens) / (lasts - opens)) * 1.4));
    if (t < lasts) return true;
    player.laid = 0;
    this.slept = -1;
    this.lain = -1e9;
    this.lids.classList.remove('sleep');
    this.dark.style.opacity = '0';
    this.hang = -1;
    return false;
  }
  private spot = new THREE.Vector3();
  /** Asleep in bed. */
  get sleeping() {
    return this.slept >= 0;
  }

  /** Lids that hang, close for a yawn, and shut for a moment on a sofa or bed. The visitor keeps the reins: any move opens them again. */
  private eyes(dt: number, tired: number) {
    const { player } = this;
    const { rested: w } = WOES;
    const seat = player.settled ? player.seatNow : null;
    const soft = tired === 2 && !!seat && SOFT.test(seat.id ?? '');
    const stir =
      player.move.lengthSq() > 0.02 ||
      Math.abs(player.yaw - this.look[0]) + Math.abs(player.pitch - this.look[1]) > 0.004;
    this.look = [player.yaw, player.pitch];
    if (this.asleep > 0) {
      this.asleep -= dt;
      if (!soft || stir) {
        this.asleep = 0;
        this.rests = w.doze - w.again;
      } else if (this.asleep <= 0) {
        needs.give('rested', w.gives);
        this.rests = w.doze - w.again;
      }
    } else {
      this.rests = !soft ? Math.min(0, this.rests + dt) : stir ? Math.min(0, this.rests) : this.rests + dt;
      if (this.rests > w.doze) this.asleep = w.sleeps;
    }
    // On their feet, too, the eyes fall shut now and then
    if (tired < 2 || soft) this.nods = between(w.nods);
    else if ((this.nods -= dt) < -w.drops) this.nods = between(w.nods);
    this.yawning = Math.max(0, this.yawning - dt);
    const hang =
      this.asleep > 0 || (this.nods < 0 && tired === 2)
        ? 1
        : (tired === 2 ? w.lids : 0) + (tired && this.yawning > 0.5 && !calm ? 0.25 : 0);
    if (hang !== this.hang) {
      this.hang = hang;
      this.lids.style.setProperty('--shut', String(hang));
      this.lids.classList.toggle('up', hang > 0);
    }
  }
  /** Fast asleep, for a moment. */
  get dozes() {
    return this.asleep > 0;
  }

  // ---------------------------------------------- the bathroom
  private tap(o: THREE.Object3D | null) {
    const { world } = this;
    for (let q = o; q; q = q.parent)
      for (const t of world.taps)
        if (t.cfg.kind === 'flush') {
          const lid = !!t.cfg.lid && world.objects.get(t.cfg.lid) === q;
          if (lid || t.cfg.parts.some(p => /\/(seat|china|water)$/.test(p) && world.objects.get(p) === q))
            return { tap: t, lid };
        }
    return null;
  }
  /** The lever and the buttons still flush. Everything else of a toilet is there to sit on. */
  private offer(o: THREE.Object3D | null): Usable | null {
    const { world, player } = this;
    if (!o || player.seated || world.carry.busy) return null;
    const found = this.tap(o);
    if (!found) return null;
    const { tap } = found;
    const id = `${tap.cfg.item}/seat#0`;
    if (world.taken(id)) return null;
    const lid = found.lid ? world.openings.find(q => q.cfg.id === tap.cfg.lid) : null;
    return {
      label: () => 'Sit on the toilet',
      use: () => this.sit(tap, id),
      also: () =>
        lid
          ? {
              label: `${lid.target ? 'Close' : 'Open'} the lid`,
              use: () => {
                lid.target = 1 - lid.target;
              },
            }
          : { label: tap.label(), use: () => tap.use() },
    };
  }
  private sit(tap: Tap, id: string) {
    const { world, player } = this;
    const p = world.cfg.placed?.[tap.cfg.item];
    if (!p) return;
    const lid = world.openings.find(q => q.cfg.id === tap.cfg.lid);
    if (lid) lid.target = 1;
    const a = THREE.MathUtils.degToRad(p[3]);
    const way = [Math.sin(a), -Math.cos(a)];
    const spot = (far: number, high: number) => toThree([p[0] + way[0] * far, p[1] + way[1] * far, p[2] + high]);
    const seat: Seat = {
      id,
      eye: spot(-SEAT.y, SEAT.eye),
      way: new THREE.Vector3(way[0], 0, -way[1]),
      stand: spot(SEAT.stand, 0),
      lying: false,
    };
    seat.stand.y = player.feet.y;
    this.sat = 0;
    world.sit!(seat, () => {
      if (this.on === tap) this.on = null;
    });
    this.on = tap;
  }
  private bathroom(dt: number) {
    const { player, world, on } = this;
    if (on && player.settled) {
      const before = this.sat;
      this.sat += dt;
      const { sits, least } = BLADDER;
      const has = needs.bladder >= least && !this.tour();
      if (has && before < 0.7 && this.sat >= 0.7)
        world.sounds.play(needs.bathroom === 2 ? 'toot' : 'tinkle', toThree(on.cfg.at));
      if (has && needs.bathroom === 2 && before < 1.3 && this.sat >= 1.3)
        world.sounds.play('tinkle', toThree(on.cfg.at));
      if (has && this.sat >= sits) {
        needs.relieve();
        this.owed = on;
        this.reminded = 0;
        this.later = 0;
      }
    }
    const { owed } = this;
    if (!owed) return;
    if (owed.flushing) {
      this.owed = null;
      this.once(FLUSHED);
      return;
    }
    if (player.feet.distanceTo(toThree(owed.cfg.at)) < BLADDER.away || (this.later -= dt) > 0) return;
    if (this.reminded === REMIND.length) {
      this.owed = null;
      return;
    }
    this.say(REMIND[this.reminded++]);
    this.later = BLADDER.reminds;
  }
  /** Flushing without getting up. */
  private lever(): Usable | null {
    const { on, owed } = this;
    return on && on === owed && !on.flushing ? { label: () => 'Flush the toilet', use: () => on.use() } : null;
  }
}
