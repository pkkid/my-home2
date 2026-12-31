// The 3D printer in the office. F goes through what it can make, E starts it, and about a minute later the thing stands on the bed and can be taken. Everything is printed in the purple of the spool
// beside it. The printer is one still shape in the house, so its bed, head, and door are cut out of that while it works, as with the elliptical, and joined again afterwards.
//
// Who started it counts the time, and every page follows: ["set", "printer", [works, model, number, step, who]]. The things themselves are carried like any other, see carry.ts. There are only
// POOL of them, and the one that was printed longest ago is used for the next.
import * as THREE from 'three/webgpu';
import type { Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { reshape } from '../engine/flat';
import { smooth, type Steps } from '../engine/hands';
import { moved } from '../engine/still';
import { tsl } from '../engine/tsl';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, box, carried, Shapes } from '../yard/shapes';
import { prints } from './prints';
const { texture, uv, normalWorldGeometry, positionWorld, vec3 } = tsl;

const ID = 'office-3d-printer';
const ROOM = 'office';
const POOL = 6;
const RISE = 4;
const PRINT = 52;
const SINK = 4;
const ALL = RISE + PRINT + SINK;
const BEAT = 3; // seconds to get ready, to print, and to come down again. BEAT: how often the others hear how far it is
const BED = [0, 0.1673, -0.0075];
const NOZZLE = [0.052, 0.284, -0.0195];
const HINGE = [-0.1755, 0, 0.1565];
const SHUT = 0.7;
const AJAR = 1.9; // where a thing stands, the tip of the nozzle at rest, the door's hinge, all in the printer's own axes. Seconds for the door, and how far it opens
const DOWN = 0.085; // how far the frame with the head comes down to print, or the window's upper edge would hide the thing while it grows
const SCREEN = [0.066, 0.0585];
const SPIN = 13;
const TURNS = 100;
const LEAN = 0.72;
const SPINS = 10; // the screen's size, seconds a top spins, how often a whistle can be blown, how a top lies, and what is added to its state while it spins
const GRIPS = [
  [0, 0.0105, -0.03],
  [0, 0.042, -0.024],
  [0.007, -0.004, 0],
  [0.021, 0.026, 0],
]; // where the hand is: the whistle and the stem of the top between two fingertips, the robin by its foot, and the pot by its rim
const WHISTLE = 1;
const TOP = 2;
const Y = new THREE.Vector3(0, 1, 0);
const X = new THREE.Vector3(1, 0, 0);
const Z = new THREE.Vector3(0, 0, 1);
const q = new THREE.Quaternion();
/** How bright things are in the light of the printer's own lamp, by the material they wear. The purple is that of the filament. */
const SHINE: Record<string, number[]> = {
  'metal-bronze-satin': [0.3, 0.19, 0.1],
  'plastic-gray-shell': [0.34, 0.35, 0.36],
  'metal-aluminum-satin': [0.42, 0.42, 0.43],
  'metal-chrome-polished': [0.5, 0.5, 0.52],
  'metal-brass': [0.45, 0.32, 0.12],
  'plastic-ivory-gloss': [0.6, 0.57, 0.5],
  'filament-purple': [0.17, 0.09, 0.46],
};
const DARK = [0.035, 0.036, 0.04];
type PartName = 'bed' | 'frame' | 'rail' | 'head' | 'hose' | 'door';

export class Printer implements Work {
  private root = new THREE.Group();
  private here = false;
  private things: Thing[] = [];
  private looks: { t: Thing; parts: THREE.Object3D[]; blown: number; spun: number; state: number }[] = [];
  private works = false;
  private model = 0;
  private count = 0;
  private time = 0;
  private who = 0;
  private told = [0, 0, 0, 0, 0];
  private paused = false;
  private parts = new Map<PartName, THREE.Group>();
  private taken: { index: THREE.BufferAttribute; mesh: THREE.Mesh; at: number[]; was: number[] }[] = [];
  private out = false;
  private hose: { p: THREE.BufferAttribute; rest: Float32Array }[] = [];
  private grown: THREE.Mesh | null = null;
  private lid: THREE.Mesh | null = null;
  private layer = -1;
  private pen = new THREE.Vector2();
  private open = 0;
  private goal = 0;
  private stay = 0;
  private was: Thing | null = null;
  private canvas: THREE.CanvasTexture | null = null;
  private screen: THREE.Mesh | null = null;
  private shown = '';
  private awake = 0;
  private dim = true;
  private lamp: THREE.Mesh | null = null;
  private readonly glow = tsl.uniform(0);
  private shines = new Map<string, THREE.Material>();
  private plain: [THREE.Mesh, THREE.Material][] = [];

  constructor(private world: World) {
    const home = world.cfg.placed?.[ID];
    if (!home) return;
    this.here = true;
    const { root } = this;
    root.name = 'printer';
    root.position.copy(toThree(home));
    root.rotation.y = THREE.MathUtils.degToRad(home[3]);
    world.scene.add(root);
    root.updateMatrixWorld(true);
    for (let i = 0; i < POOL; i++) {
      const parts = prints().map((p, k) => {
        const m = new THREE.Mesh(p.geometry, new THREE.MeshBasicMaterial({ name: 'filament-purple' }));
        m.userData = { lively: true, material: 'filament-purple' };
        m.castShadow = m.receiveShadow = true;
        const g = new THREE.Group();
        g.name = `print-${k + 1}`;
        g.add(m);
        if (k + 1 === WHISTLE)
          g.add(
            ...new Shapes()
              .add('plastic-black-matte', box(0.0036, 0.0085, 0.0003), at(0.0071, 0.00825, 0.03105))
              .add('plastic-black-matte', box(0.0003, 0.0095, 0.0024), at(0.0056, 0.00825, 0.0098))
              .meshes(),
          );
        return g;
      });
      // Its home is far below the ground, because it is nowhere until it is printed, and nobody may put it back there by accident.
      const show = Object.fromEntries(
        parts.map((p, k) => [p.name, { state: k + 1 === TOP ? [TOP, TOP + SPINS] : [k + 1] }]),
      );
      const t = carried(
        world,
        {
          item: `print-${i + 1}`,
          kind: 'thing',
          say: 'print',
          room: ROOM,
          at: [home[0], home[1], home[2] - 40],
          turn: home[3],
          height: 0.045,
          show,
        },
        parts,
        () => false,
      );
      t.kind.made = t.kind.resets = true;
      world.carry.look(t);
      this.things.push(t);
      this.looks.push({ t, parts, blown: 0, spun: 0, state: -1 });
      world.carry.works.set(t.cfg.item, () =>
        t.state === TOP ? { label: 'Spin the top', use: () => this.spin(t) } : null,
      );
    }
    world.shared.set('printer', { start: '0,0,0,0,0', news: () => this.told, hear: v => this.hear(v) });
    world.offers.unshift((o, p) => this.lying(o) ?? this.offer(p));
  }
  /** One of them that somebody left somewhere. */
  private lying(o: THREE.Object3D | null): Usable | null {
    if (this.world.carry.held) return null;
    for (; o; o = o.parent) {
      const t = this.things.find(t => t.root === o);
      if (t)
        return t === this.standing()
          ? null
          : { label: () => `Take the ${t.cfg.say}`, use: () => this.world.carry.take(t) };
    }
    return null;
  }
  private point([x, y, z]: number[]) {
    return this.root.localToWorld(new THREE.Vector3(x, y, z));
  }
  /** The thing on the bed. */
  private standing() {
    const p = this.point(BED);
    return (
      this.things.find(
        t => t.state && t.put && t.holder < 0 && t !== this.world.carry.held && t.root.position.distanceTo(p) < 0.03,
      ) ?? null
    );
  }

  // ------------------------------------------------ using it
  private offer(p: THREE.Vector3): Usable | null {
    const { world, root } = this;
    const { carry } = world;
    const v = root.worldToLocal(p.clone());
    if (carry.busy || Math.abs(v.x) > 0.205 || Math.abs(v.z) > 0.2 || v.y < 0.004 || v.y > 0.475) return null;
    const say = (text: string): Usable => ({ label: () => text, use: () => {} });
    if (this.works)
      return say(
        this.paused
          ? 'The printer waits for power'
          : this.time < RISE
            ? 'The printer warms up'
            : `Printing the ${prints()[this.model].say}, ${Math.min(99, Math.floor(((this.time - RISE) / PRINT) * 100))}%`,
      );
    const there = this.standing();
    if (there)
      return carry.held
        ? say(`A purple ${there.cfg.say} is ready`)
        : { label: () => `Take the ${there.cfg.say}`, use: () => this.take(there) };
    if (!world.power.has(ROOM)) return say('The office has no power');
    this.awake = 15;
    return {
      label: () => `Print a ${prints()[this.model].say}`,
      use: () => this.start(),
      also: () => ({
        label: `Print a ${prints()[(this.model + 1) % prints().length].say} instead`,
        use: () => {
          this.model = (this.model + 1) % prints().length;
          world.sounds.play('click', this.point([-0.15, 0.44, 0.17]), 1.5, 0.5);
          this.tell();
        },
      }),
    };
  }
  private tell() {
    this.told = [+this.works, this.model, this.count, Math.floor(this.time / BEAT), this.who];
  }
  private start() {
    const { world } = this;
    const free = [...this.things.keys()]
      .map(k => (this.count + k) % POOL)
      .find(k => {
        const t = this.things[k];
        return t.holder < 0 && t !== world.carry.held;
      });
    if (free === undefined) return;
    const t = this.things[free];
    if (t.state) world.carry.home(t);
    this.count = free;
    this.works = true;
    this.time = 0;
    this.who = world.who;
    this.tell();
    world.sounds.play('ready', this.point(BED), 1.5, 0.3);
  }
  private hear(v: number[]) {
    const [works, model, count, step, who] = v;
    const time = (step || 0) * BEAT;
    this.told = [works || 0, model || 0, count || 0, step || 0, who || 0];
    if (!this.works || !works || Math.abs(this.time - time - BEAT / 2) > BEAT * 1.5) this.time = time;
    this.works = !!works;
    this.model = THREE.MathUtils.clamp(Math.floor(model || 0), 0, prints().length - 1);
    this.count = Math.max(0, Math.floor(count || 0)) % POOL;
    this.who = who || 0;
    this.awake = 15;
  }
  private take(t: Thing) {
    const { world } = this;
    const hands = world.doing;
    const { carry } = world;
    const self = this;
    this.swing(true);
    hands.run(
      (function* (): Steps {
        yield* hands.over(SHUT * 0.8);
        if (t.holder < 0 && t.state && t.put) carry.take(t);
        yield* hands.over(0.1);
      })(),
      this.point(BED),
      () => {
        self.goal = 0;
      },
    );
  }
  private swing(on: boolean) {
    if (on && !this.goal) this.world.sounds.play('click', this.point([0.15, 0.2, 0.18]), 0.8, 0.6);
    this.goal = +on;
    this.stay = 1.1;
  }

  // ------------------------------------------------ what was printed
  /** Puts the top down where the visitor looks, and lets it spin. */
  private spin(t: Thing) {
    const { world } = this;
    const cam = world.eyes;
    const eye = cam.getWorldPosition(new THREE.Vector3());
    const way = cam.getWorldDirection(new THREE.Vector3());
    world.putting.drop(new THREE.Ray(eye, way), Math.atan2(-way.x, -way.z));
    if (t === world.carry.held || !t.put) return;
    t.state = TOP + SPINS;
    world.carry.look(t);
    world.sounds.play('click', t.root.position, 1.7, 0.5);
  }
  private tend(dt: number, bed: Thing | null) {
    const { world } = this;
    const { carry, sounds } = world;
    for (const l of this.looks) {
      const { t, parts } = l;
      const held = t === carry.held;
      const hand = held || t.holder >= 0;
      const kind = t.state % SPINS;
      const spins = t.state > SPINS;
      if (spins && (hand || !t.put)) {
        t.state = kind;
        carry.look(t);
      }
      if (kind !== l.state) {
        l.state = kind;
        l.blown = t.used;
        if (kind) this.suit(t, kind);
      }
      if (!kind) continue;
      const o = parts[kind - 1];
      const gone = t === bed && !!this.grown?.visible;
      if (o.visible === gone) {
        o.visible = !gone;
        reshape();
      }
      o.position.set(0, 0, 0);
      o.quaternion.identity();
      if (kind === WHISTLE) {
        if (hand) {
          o.quaternion.setFromAxisAngle(Z, Math.PI / 2);
          o.position.set(0.00825, 0.0112, 0);
        }
        if (t.used !== l.blown) {
          l.blown = t.used;
          const who = t.holder >= 0 ? world.dartroom.spot(t.holder) : null;
          if (who) sounds.play('whistle', who.at.clone().setY(who.at.y + 1.4));
        }
        if (held && t.used >= TURNS - 1) {
          t.used = l.blown = 0;
        }
      }
      if (kind === TOP && !hand && t !== bed) {
        if (spins) {
          l.spun += dt;
          const s = l.spun;
          const left = SPIN - s;
          const near = left > 0;
          sounds.hold(`top-${t.cfg.item}`, 'whirr', t.root.position, near);
          if (near) {
            sounds.tune(`top-${t.cfg.item}`, t.root.position, 0.5 + (1.3 * left) / SPIN, (0.35 * left) / SPIN);
            this.wobble(o, s);
          } else {
            l.spun = 0;
            t.state = TOP;
            carry.look(t);
            sounds.play('click', t.root.position, 0.8, 0.5);
          }
        }
        if (t.state === TOP) o.quaternion.setFromAxisAngle(X, LEAN);
      }
      if (!spins && l.spun) {
        l.spun = 0;
        sounds.hold(`top-${t.cfg.item}`, 'whirr', t.root.position, false);
      }
      if (spins) world.sky.shadows.touch();
      o.updateMatrixWorld(true);
    }
  }
  /** It leans a little at first, stands up, and in the end leans further and further until it lies on its rim. */
  private wobble(o: THREE.Object3D, s: number) {
    const left = SPIN - s;
    const fall = THREE.MathUtils.clamp(1 - (left - 0.7) / 4.5, 0, 1);
    const lean = 0.13 * Math.exp(-s / 1.1) + 0.02 + (LEAN - 0.02) * fall ** 2.4;
    const round = 1.1 * left ** 1.35;
    const spin = this.world.calm ? 0.8 * left : (55 * SPIN * (1 - (left / SPIN) ** 1.6)) / 1.6;
    o.quaternion
      .setFromAxisAngle(Y, round)
      .multiply(q.setFromAxisAngle(X, lean))
      .multiply(q.setFromAxisAngle(Y, spin * Math.min(1, left)));
  }
  /** Its name, its size, and how the hand holds it. */
  private suit(t: Thing, kind: number) {
    const { say, foot } = prints()[kind - 1];
    const on = kind === WHISTLE;
    t.cfg.say = say;
    const flat = kind === TOP ? 0.0355 : kind === TOP + 2 ? 0.055 : 0;
    t.foot = { x: 0, z: 0, wide: flat || foot.wide, deep: flat || foot.deep, high: foot.high, low: 0, round: !!flat }; // round things between these two sizes find no place, see fits() in landing.ts
    t.kind.hand = kind <= TOP ? 'dart' : 'edge';
    t.grip.set(...(GRIPS[kind - 1] as [number, number, number]));
    t.kind.at = kind <= TOP ? new THREE.Vector3(0.17, -0.165, -0.42) : new THREE.Vector3(0.18, -0.19, -0.42);
    t.kind.lift = on ? new THREE.Vector3(0.012, -0.075, -0.2) : new THREE.Vector3();
    t.kind.lean = on ? 0.12 : undefined;
    t.kind.portions = on ? { count: TURNS, say: 'Blow the whistle', empty: '', sound: 'whistle' } : undefined;
  }

  // ------------------------------------------------ the machine
  tick(dt: number, eye: { x: number; y: number; z: number }) {
    if (!this.here) return;
    const { world, root } = this;
    const near =
      Math.hypot(eye.x - root.position.x, eye.z - root.position.z) < 9 && Math.abs(eye.y - root.position.y) < 3.5;
    const bed = this.standing();
    this.tend(dt, bed);
    this.awake = Math.max(0, this.awake - dt);
    // Whoever takes something out opens the door, and the others see that too.
    if (this.was && !bed && (this.was.holder >= 0 || this.was === world.carry.held)) this.swing(true);
    this.was = bed;
    if (this.goal && (this.stay -= dt) < 0) {
      this.goal = 0;
      world.sounds.play('click', this.point([0.15, 0.2, 0.18]), 0.6, 0.5);
    }
    this.open = THREE.MathUtils.clamp(this.open + (this.goal ? dt : -dt) / SHUT, 0, 1);
    this.paused = this.works && !world.power.has(ROOM);
    if (this.works && !this.paused) {
      this.time = Math.min(ALL, this.time + dt);
      const mine = this.who === world.who || !world.dartroom.spot(this.who);
      if (mine) {
        this.who = world.who;
        this.tell();
      }
      if (this.time >= ALL && mine) {
        const t = this.things[this.count];
        const p = this.point(BED);
        world.carry.renew(t);
        world.carry.hear(t, [1, p.x, p.y, p.z, root.rotation.y, 0, 0, this.model + 1], world.who);
        this.works = false;
        this.time = 0;
        this.count = (this.count + 1) % POOL;
        this.tell();
        world.sounds.play('ready', p, 1.25, 0.4);
      }
    }
    if (near && world.kept.has(ROOM) && !this.canvas) void this.light();
    if (near) this.draw();
    const runs = this.works && !this.paused;
    world.sounds.hold('printer', 'stepper', this.point(BED), runs && near);
    if (runs && near)
      world.sounds.tune(
        'printer',
        this.point(BED),
        this.time < RISE ? 0.8 : 0.96 + 0.08 * Math.sin(this.time * 1.7),
        this.time < RISE || this.time > RISE + PRINT ? 0.55 : 1,
      );
    const lit = !!(this.works || bed) && world.power.has(ROOM);
    this.glow.value = THREE.MathUtils.damp(this.glow.value, +lit, 9, dt);
    const busy = (this.works || this.open > 0 || !!bed || this.glow.value > 0.01) && near && world.kept.has(ROOM);
    if (busy && !this.parts.size) this.split();
    if (busy !== this.out && this.parts.size) this.apart(busy);
    if (busy) this.place(dt);
    else if (this.grown?.visible) {
      this.grown.visible = this.lid!.visible = false;
      reshape();
    }
  }
  /** Its lamp is on while it works and while something stands in it. It is a strip high up on the left wall, and lights only what is in the printer. */
  private shine(id: string) {
    const had = this.shines.get(id);
    if (had) return had;
    const m = new THREE.MeshBasicNodeMaterial();
    const { x, y, z } = this.point([-0.16, 0.372, 0.01]);
    const to = vec3(x, y, z).sub(positionWorld);
    const far = to.length();
    const up = normalWorldGeometry;
    // The strip itself, and what the pale bed and walls throw back.
    m.colorNode = vec3(...((SHINE[id] ?? DARK) as [number, number, number]))
      .mul(
        up
          .dot(to.div(far))
          .max(0)
          .mul(tsl.float(0.055).div(far.mul(far).add(0.02)))
          .add(up.y.mul(0.12).add(0.3)),
      )
      .mul(this.glow)
      .mul(this.world.putting.outline.light);
    m.name = `printer-${id}`;
    this.shines.set(id, m);
    return m;
  }
  /** Where the bed, the head, and the door are now, and how much of the thing is there. */
  private place(dt: number) {
    const { parts, works } = this;
    const bed = works ? null : this.standing();
    const time = bed ? ALL : this.time;
    const p = prints()[bed ? bed.state - 1 : this.model];
    const done = THREE.MathUtils.clamp((time - RISE) / PRINT, 0, 1) * p.layers;
    const layer = Math.min(p.layers, Math.floor(done));
    const all = done >= p.layers;
    const clear = NOZZLE[1] - DOWN - BED[1];
    const get = (n: PartName) => parts.get(n);
    // The bed stands so low that the nozzle just touches the newest layer.
    const high = clear - Math.min(p.high, ((layer + 1) * p.high) / p.layers) - 0.0003;
    const up = !works
      ? 0
      : time < RISE
        ? high * smooth(time / RISE)
        : all
          ? high * (1 - smooth((time - RISE - PRINT) / SINK))
          : high;
    const [x, z] = p.nozzle(Math.min(layer, p.layers - 1), done % 1);
    const ready = !works
      ? 0
      : time < RISE
        ? smooth(Math.max(0, (time / RISE) * 2 - 1))
        : all
          ? 1 - smooth(Math.min(1, ((time - RISE - PRINT) / SINK) * 2))
          : 1;
    // Every few seconds the head wipes itself at the side, as real ones do, and one can see what is there so far.
    const wipes = works && ready === 1 && time % 4.6 > 3.3;
    const goal = [wipes ? -0.155 : (BED[0] + x - NOZZLE[0]) * ready, (BED[2] + z - NOZZLE[2]) * ready];
    const ease = 1 - Math.exp(-dt * (wipes ? 11 : 26));
    this.pen.x += (goal[0] - this.pen.x) * ease;
    this.pen.y += (goal[1] - this.pen.y) * ease;
    const dx = this.pen.x;
    const dz = this.pen.y;
    const dy =
      -DOWN * (!works ? 0 : time < RISE ? smooth(time / RISE) : all ? 1 - smooth((time - RISE - PRINT) / SINK) : 1);
    get('bed')?.position.set(0, up, 0);
    get('frame')?.position.set(0, dy, 0);
    get('rail')?.position.set(0, dy, dz);
    get('head')?.position.set(dx, dy, dz);
    get('door')?.position.set(...(HINGE as [number, number, number]));
    get('door')?.rotation.set(0, -AJAR * smooth(this.open), 0);
    for (const { p, rest } of this.hose) {
      for (let i = 0; i < rest.length; i += 3) {
        const k = THREE.MathUtils.smoothstep(rest[i], -0.1, 0.05);
        p.setXYZ(i / 3, rest[i] + dx * k, rest[i + 1] + dy * k, rest[i + 2] + dz * k);
      }
      p.needsUpdate = true;
    }
    for (const g of parts.values()) g.updateMatrixWorld(true);
    if (!this.grown) {
      const piece = (g: THREE.BufferGeometry) => {
        const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial());
        m.userData.lively = true;
        m.userData.material = 'filament-purple';
        m.visible = false;
        m.receiveShadow = true;
        m.castShadow = false;
        m.frustumCulled = false;
        return m;
      };
      const empty = new THREE.BufferGeometry();
      p.lid(1, empty);
      this.grown = piece(new THREE.BufferGeometry());
      this.lid = piece(empty);
      this.dress();
    }
    const { grown, lid } = this as unknown as { grown: THREE.Mesh; lid: THREE.Mesh };
    const shows = (works || !!bed) && layer > 0;
    const key = prints().indexOf(p) * 1000 + layer;
    if (grown.visible !== shows) {
      grown.visible = shows;
      reshape();
    }
    const top = shows && !all;
    if (lid.visible !== top) {
      lid.visible = top;
      reshape();
    }
    const off = this.glow.value < 0.02 && !works;
    if (this.plain.length && off !== this.dim) {
      this.dim = off;
      for (const [m, own] of this.plain) m.material = off ? own : this.shine(m.userData.material);
      reshape();
    }
    if (this.lamp) this.lamp.visible = !off;
    if (shows && key !== this.layer) {
      this.layer = key;
      const g = grown.geometry;
      if (g.index !== p.geometry.index) {
        for (const n of ['position', 'normal', 'uv']) g.setAttribute(n, p.geometry.getAttribute(n));
        g.setIndex(p.geometry.index);
        g.boundingBox = p.geometry.boundingBox;
        g.boundingSphere = p.geometry.boundingSphere;
      }
      g.setDrawRange(0, p.counts[layer]);
      if (!all) p.lid(layer, lid.geometry);
    }
    for (const m of [grown, lid]) {
      m.position.set(BED[0], BED[1] + up, BED[2]);
      m.updateMatrixWorld(true);
    }
  }
  private dress() {
    const { world, root } = this;
    const { grown, lid } = this as unknown as { grown: THREE.Mesh; lid: THREE.Mesh };
    root.add(grown, lid);
    root.updateMatrixWorld(true);
    grown.geometry = prints()[0].geometry.clone();
    const strip = (this.lamp = new THREE.Mesh(
      new THREE.BoxGeometry(0.009, 0.0095, 0.171),
      new THREE.MeshBasicNodeMaterial(),
    ));
    (strip.material as any).colorNode = vec3(1.5, 1.55, 1.6).mul(this.glow).mul(world.putting.outline.light);
    strip.position.set(-0.164, 0.3775, 0.0115);
    strip.userData.lively = true;
    root.add(strip);
    root.updateMatrixWorld(true);
    for (const m of [grown, lid, strip]) world.view.include(ROOM, m);
    for (const m of [grown, lid]) m.material = this.shine('filament-purple');
    this.layer = -1;
    reshape();
  }
  /** What a part of the machine is, by where it is and how large. Everything else stays. */
  private what(b: THREE.Box3): PartName | null {
    const c = b.getCenter(new THREE.Vector3());
    const s = b.getSize(new THREE.Vector3());
    const back = -c.z - 0.0195;
    if (back < -0.1695 && c.y > 0.045 && c.y < 0.385 && b.min.x > -0.1735 && b.max.x < 0.1595) return 'door';
    if (
      Math.abs(Math.abs(c.x) - 0.154) < 0.006 &&
      c.y > 0.345 &&
      c.y < 0.385 &&
      s.y < 0.02 &&
      (s.z > 0.2 || (s.x < 0.02 && s.z < 0.02))
    )
      return 'frame';
    if (c.y > 0.41 || c.y < 0.13 || back > 0.14) return null;
    if (c.y < 0.1685 && s.y < 0.03) return 'bed';
    if (s.x > 0.25 && s.y < 0.01 && Math.abs(c.y - 0.352) < 0.006 && s.z < 0.02) return 'rail';
    if (Math.abs(Math.abs(c.x) - 0.158) < 0.004 && s.z > 0.045 && s.z < 0.06 && s.y > 0.02 && s.y < 0.03) return 'rail';
    if (s.x > 0.12 && s.x < 0.25 && s.y > 0.03 && c.y > 0.33) return 'hose';
    return b.min.x > 0.015 && b.max.x < 0.09 && back > -0.09 && back < 0.04 && c.y > 0.27 && c.y < 0.4 ? 'head' : null;
  }
  /** Cuts the moving parts out of the joined shapes of the room. A part is what hangs together. */
  private split() {
    const { world, root } = this;
    const kept = world.kept.get(ROOM)!;
    const back = root.matrixWorld.clone().invert();
    const v = new THREE.Vector3();
    const n = new THREE.Matrix3();
    for (const mesh of kept.meshes) {
      const g = mesh.geometry;
      const index = g.index;
      if (!index || mesh.userData.role === 'blocker') continue;
      const ix = index.array;
      const m = back.clone().multiply(mesh.matrixWorld);
      const pos = g.getAttribute('position');
      const names = new Map<string, number>();
      const up: number[] = [];
      const boxes: THREE.Box3[] = [];
      const mine: number[] = [];
      const ids: number[] = [];
      const top = (i: number) => {
        while (up[i] !== i) i = up[i] = up[up[i]];
        return i;
      };
      const known = new Map<number, number>();
      const id = (i: number) => {
        let k = known.get(i);
        if (k !== undefined) return k;
        v.fromBufferAttribute(pos as THREE.BufferAttribute, i).applyMatrix4(m);
        if (Math.abs(v.x) > 0.2 || v.y < 0.002 || v.y > 0.47 || Math.abs(v.z) > 0.2) k = -1;
        else {
          const key = `${Math.round(v.x * 1e4)},${Math.round(v.y * 1e4)},${Math.round(v.z * 1e4)}`;
          k = names.get(key);
          if (k === undefined) {
            k = up.length;
            names.set(key, k);
            up.push(k);
            boxes.push(new THREE.Box3(v.clone(), v.clone()));
          }
        }
        known.set(i, k);
        return k;
      };
      for (let i = 0; i < ix.length; i += 3) {
        const a = id(ix[i]);
        if (a < 0) continue;
        const b = id(ix[i + 1]);
        const c = id(ix[i + 2]);
        if (b < 0 || c < 0) continue;
        mine.push(i);
        ids.push(a);
        up[top(b)] = top(a);
        up[top(c)] = top(a);
      }
      if (!mine.length) continue;
      boxes.forEach((b, i) => {
        const r = top(i);
        if (r !== i) boxes[r].union(b);
      });
      const lists = new Map<PartName, number[]>();
      const at: number[] = [];
      mine.forEach((i, k) => {
        const w = this.what(boxes[top(ids[k])]);
        if (!w) return;
        at.push(i);
        lists.set(w, [...(lists.get(w) ?? [])]);
        lists.get(w)!.push(i);
      });
      if (!at.length) continue;
      this.taken.push({ index, mesh, at, was: at.flatMap(i => [ix[i], ix[i + 1], ix[i + 2]]) });
      for (const [part, list] of lists) {
        const mid = part === 'door' ? HINGE : [0, 0, 0];
        const to = new THREE.Matrix4().makeTranslation(-mid[0], -mid[1], -mid[2]).multiply(m);
        n.getNormalMatrix(to);
        let group = this.parts.get(part);
        if (!group) {
          this.parts.set(part, (group = new THREE.Group()));
          root.add(group);
        }
        const seen = new Map<number, number>();
        const index2 = list
          .flatMap(i => [ix[i], ix[i + 1], ix[i + 2]])
          .map(q => {
            let k = seen.get(q);
            if (k === undefined) seen.set(q, (k = seen.size));
            return k;
          });
        const small = new THREE.BufferGeometry();
        for (const [name, a] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) {
          const size = a.itemSize;
          const data = new Float32Array(seen.size * size);
          let k = 0;
          for (const q of seen.keys()) {
            if (name === 'position' || name === 'normal') {
              v.fromBufferAttribute(a, q);
              if (name === 'position') v.applyMatrix4(to);
              else v.applyMatrix3(n).normalize();
              v.toArray(data, k);
            } else for (let c = 0; c < size; c++) data[k + c] = a.getComponent(q, c);
            k += size;
          }
          small.setAttribute(name, new THREE.BufferAttribute(data, size));
        }
        small.setIndex(new THREE.BufferAttribute(new (seen.size > 65535 ? Uint32Array : Uint16Array)(index2), 1));
        small.computeBoundingBox();
        small.computeBoundingSphere();
        if (part === 'hose') {
          const p = small.getAttribute('position') as THREE.BufferAttribute;
          this.hose.push({ p, rest: (p.array as Float32Array).slice() });
        }
        const one = new THREE.Mesh(small, mesh.material);
        one.name = `printer-${part}`;
        one.userData = {
          ...mesh.userData,
          name: one.name,
          lively: true,
          spot: undefined,
          spans: undefined,
          cuts: undefined,
        };
        one.receiveShadow = true;
        one.castShadow = false;
        one.renderOrder = mesh.renderOrder;
        one.visible = false;
        group.add(one);
        one.updateMatrixWorld(true);
        if (part !== 'door') {
          one.userData.material = (mesh.material as THREE.Material).userData.id ?? '';
          this.plain.push([one, mesh.material as THREE.Material]);
        }
        world.view.include(ROOM, one);
        if (one.userData.spot) one.userData.spot.pad = 0.35;
      }
    }
  }
  /** The parts by themselves, or joined with the room again. Only their own triangles are blanked, because small things of the room that somebody takes are blanked in the same list. */
  private apart(on: boolean) {
    this.out = on;
    for (const { index, mesh, at, was } of this.taken) {
      const a = index.array as Uint32Array;
      at.forEach((i, k) => {
        for (let c = 0; c < 3; c++) a[i + c] = on ? was[k * 3] : was[k * 3 + c];
      });
      index.needsUpdate = true;
      moved(mesh);
    }
    for (const g of this.parts.values()) for (const m of g.children) m.visible = on;
    reshape();
  }

  // ------------------------------------------------ its small screen
  private async light() {
    const c = document.createElement('canvas');
    c.width = 264;
    c.height = 234;
    const t = (this.canvas = new THREE.CanvasTexture(c));
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    const { world, root } = this;
    const m = new THREE.MeshBasicNodeMaterial();
    m.colorNode = texture(t, uv()).rgb.mul(world.putting.outline.light);
    m.polygonOffset = true;
    m.polygonOffsetFactor = m.polygonOffsetUnits = -4;
    // As in the asset: tipped back by 52 degrees and turned by 5, a touch above the glass.
    const s = (this.screen = new THREE.Mesh(new THREE.PlaneGeometry(...(SCREEN as [number, number])), m));
    const z = new THREE.Matrix4()
      .makeRotationX(-Math.PI / 2)
      .multiply(new THREE.Matrix4().makeTranslation(-0.152, -0.1605, 0.4315))
      .multiply(new THREE.Matrix4().makeRotationX(THREE.MathUtils.degToRad(52)))
      .multiply(new THREE.Matrix4().makeRotationZ(THREE.MathUtils.degToRad(-5)))
      .multiply(new THREE.Matrix4().makeTranslation(0, 0.00225, 0.0103));
    z.decompose(s.position, s.quaternion, s.scale);
    s.name = 'printer-screen';
    s.visible = false;
    s.userData.lively = true;
    root.add(s);
    s.updateMatrixWorld(true);
    world.view.include(ROOM, s);
    reshape();
  }
  private draw() {
    const { screen, canvas, works, model } = this;
    if (!screen || !canvas) return;
    const on = this.world.power.has(ROOM) && (works || this.awake > 0);
    if (screen.visible !== on) {
      screen.visible = on;
      reshape();
    }
    if (!on) return;
    const k = works ? THREE.MathUtils.clamp((this.time - RISE) / PRINT, 0, 1) : 1;
    const left = works ? Math.ceil(ALL - this.time) : 0;
    const key = `${works} ${model} ${left}`;
    if (key === this.shown) return;
    this.shown = key;
    const g = (canvas.image as HTMLCanvasElement).getContext('2d')!;
    const line = prints()[model].drawing;
    const x = line.map(p => p[0]);
    const y = line.map(p => p[1]);
    const low = [Math.min(...x), Math.min(...y)];
    const size = [Math.max(...x) - low[0], Math.max(...y) - low[1]];
    const s = Math.min(140 / size[0], 128 / size[1]);
    g.fillStyle = '#10141a';
    g.fillRect(0, 0, 264, 234);
    const path = () => {
      g.beginPath();
      line.forEach(([a, b], i) => {
        const X = 132 + (a - low[0] - size[0] / 2) * s;
        const Y = 86 - (b - low[1] - size[1] / 2) * s;
        if (i) g.lineTo(X, Y);
        else g.moveTo(X, Y);
      });
      g.closePath();
    };
    path();
    g.fillStyle = '#39404b';
    g.fill();
    g.save();
    path();
    g.clip();
    g.fillStyle = '#9a6be0';
    const high = size[1] * s;
    g.fillRect(0, 86 + high / 2 - high * k, 264, high * k);
    g.restore();
    if (works) {
      g.fillStyle = '#39404b';
      g.fillRect(24, 172, 216, 8);
      g.fillStyle = '#9a6be0';
      g.fillRect(24, 172, 216 * k, 8);
    }
    g.fillStyle = '#d9dde3';
    g.font = '600 24px sans-serif';
    g.textAlign = 'center';
    g.fillText(works ? (this.time < RISE ? 'Warming up' : `${left} s`) : prints()[model].say, 132, works ? 214 : 200);
    canvas.needsUpdate = true;
  }
}
