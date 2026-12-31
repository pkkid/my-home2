// Toasting marshmallows over the fire pit, and grilling a burger. Both are a few steps that the visitor starts one by one, and both can burn.
import * as THREE from 'three/webgpu';
import type { Thing } from './carry';
import { toHouse, toThree } from './coords';
import type { Fire } from './fire';
import { type Hands, smooth, type Steps, upright } from './hands';
import type { Room } from './materials';
import type { DoesConfig } from './scene';
import { tsl } from './tsl';
const {
  attribute,
  cameraPosition,
  fract,
  modelWorldMatrixInverse,
  normalize,
  own,
  sin,
  smoothstep,
  uniform,
  varying,
  vec2,
  vec3,
  vec4,
} = tsl;

/** Something all visitors see the same: what it is now, how to hear about it, and what it is before anybody touched it. */
export interface Shared {
  start: string;
  news: () => number[];
  hear: (v: number[]) => void;
}
interface Does {
  reach?: number;
  label: () => string;
  use: () => void;
  also?: () => { label: string; use: () => void } | null;
}
interface House {
  seat: () => string;
  fire: (lamp: string) => Fire | undefined;
  lit: (lamp: string) => boolean;
  light: (lamp: string, on: boolean) => void;
  dry: (what: string) => string;
  shared: Map<string, Shared>;
  garden: Room;
  open: (item: string) => { target: number; t: number } | undefined;
}

const PIT = 'deck-fire-pit';
const SEAT = /^deck-(settee|chair-\d)#/;
const TIP = 0.632; // how far the marshmallow is from the hand
const WARM = 3.5;
const GOLDEN = 8;
const BURNT = 16; // seconds over the fire
const SEAR = 6;
const MELT = 3.5;
const CHAR = 26; // seconds on the grill
const ARM = 1.45; // how close to the grill one has to be to work there
const AHEAD = new THREE.Vector3(0, 0, -1);
const UP = new THREE.Vector3(0, 1, 0);

export class Cook {
  private over = false;
  private near = 0;
  private heat = 0;
  private skewers = new Set<Thing>();
  constructor(
    private hands: Hands,
    private house: House,
  ) {}
  private get carry() {
    return this.hands.carry;
  }
  private all(kind: string) {
    return this.carry.things.filter(t => t.cfg.kind === kind);
  }
  private free(kind: string) {
    return this.all(kind).find(t => t.holder < 0 && t !== this.carry.held && !t.state);
  }

  // ------------------------------------------------ s'mores

  private get seated() {
    return SEAT.test(this.house.seat());
  }
  /** What somebody at the fire pit can do with empty hands. */
  toast(): Does | null {
    const { carry } = this;
    if (carry.busy || carry.held || !this.seated) return null;
    const t = this.free('skewer');
    if (!t) return null;
    const dry = this.house.lit(PIT) ? '' : this.house.dry(PIT);
    if (dry) return { label: () => dry, use: () => {} };
    return {
      label: () => 'Toast a marshmallow',
      use: () => {
        if (!this.skewers.has(t)) {
          this.skewers.add(t);
          carry.works.set(t.cfg.item, () => this.turn(t));
        }
        carry.take(t);
        t.state = 1;
        carry.look(t);
        this.heat = 0;
        this.over = false;
        if (!this.house.lit(PIT)) this.house.light(PIT, true);
      },
    };
  }
  /** At the fire pit, what is in the hand comes first: the skewer, a s'more, or a drink. */
  held(): Does | null {
    const { carry } = this;
    const w = this.seated ? carry.action : null;
    return w && { label: () => w.label, use: w.use };
  }
  /** What the skewer in the hand is good for now. */
  private turn(t: Thing) {
    if (!this.seated || !this.house.fire(PIT)) return null;
    const done = t.state >= 3;
    const look = ['', 'Still white', 'Not quite', 'Golden', 'Well, that one is burnt'][t.state];
    if (this.over)
      return {
        label: `Take it off the fire<small>${look}</small>`,
        use: () => {
          this.over = false;
        },
      };
    const dry = done || this.house.lit(PIT) ? '' : this.house.dry(PIT);
    if (dry) return { label: dry, use: () => {} };
    return done
      ? { label: `Make a s'more<small>${look}</small>`, use: () => this.assemble(t) }
      : {
          label: 'Hold it over the fire',
          use: () => {
            this.over = true;
            if (!this.house.lit(PIT)) this.house.light(PIT, true);
          },
        };
  }
  private assemble(t: Thing) {
    const { hands, carry } = this;
    const s = this.free('smore');
    if (!s) return;
    const burnt = t.state === 4;
    const from = hands.eye;
    hands.run(
      (function* (): Steps {
        const start = carry.pose?.at.clone() ?? hands.camera().localToWorld(t.kind.at.clone());
        const turn = hands.level;
        yield* hands.over(0.45, k => hands.hold(start.clone().lerp(hands.below, smooth(k)), turn, 1));
        carry.put(null);
        carry.pose = null;
        const p = hands.below;
        hands.sounds.play('bite', p, 1.25, 0.6);
        yield* hands.over(0.35);
        hands.sounds.play('thud', p, 1.4, 0.35);
        yield* hands.over(0.3);
        s.state = burnt ? 2 : 1;
        s.used = 0;
        hands.fetch(s);
      })(),
      from,
      () => {},
    );
  }
  /** Takes the skewer back from the fire, because the visitor gets up. Returns whether it is still on its way. */
  lift() {
    this.over = false;
    return this.near > 0;
  }
  /** Moves the skewer over the flames, always with the marshmallow at the same place above them. */
  private roast(dt: number) {
    const t = this.carry.held;
    const fire = this.house.fire(PIT);
    if (t?.cfg.kind !== 'skewer' || !fire || !this.seated) {
      this.over = false;
      if (this.near) {
        this.near = 0;
        if (!this.carry.busy) this.carry.pose = null;
      }
      return;
    }
    if (this.carry.busy) {
      this.near = 0;
      return;
    }
    this.near = THREE.MathUtils.clamp(this.near + (this.over ? dt : -dt) / 0.6, 0, 1);
    if (!this.near) {
      this.carry.pose = null;
      return;
    }
    const cam = this.hands.camera();
    const hand = cam.localToWorld(t.kind.at.clone());
    const tip = fire.mesh.position
      .clone()
      .add(new THREE.Vector3(0, 0.185 + 0.004 * Math.sin(this.heat * 2.1), 0))
      .addScaledVector(upright(hand.clone().sub(fire.mesh.position)), 0.03);
    const way = tip.clone().sub(hand).normalize();
    const k = smooth(this.near);
    this.hands.hold(tip.clone().addScaledVector(way, -TIP), new THREE.Quaternion().setFromUnitVectors(AHEAD, way), k);
    if (this.over && this.near === 1 && this.house.lit(PIT)) {
      this.heat += dt;
      const s = this.heat > BURNT ? 4 : this.heat > GOLDEN ? 3 : this.heat > WARM ? 2 : 1;
      if (s > t.state) {
        t.state = s;
        this.carry.look(t);
        if (s === 4) this.hands.sounds.play('ignite', tip, 1.5, 0.4);
      }
    }
  }

  // ------------------------------------------------ the grill

  private grate: { cfg: DoesConfig; at: THREE.Vector3; patty: THREE.Vector3; smoke: Smoke } | null = null;
  /** 0: nothing, 1: raw side down, 2: turned, 3: with cheese. since: for how long. */
  private step = 0;
  private since = 0;
  private burnt = false;
  grill(cfg: DoesConfig, group: THREE.Object3D) {
    const smoke = new Smoke(toThree(cfg.points.smoke), this.house.garden);
    group.add(smoke.mesh);
    this.grate = { cfg, at: toThree(cfg.at), patty: toThree(cfg.points.patty), smoke };
    this.house.shared.set('grill', {
      start: '0,0',
      news: () => [this.step, this.burnt ? 1 : 0],
      hear: ([step, burnt]) => {
        if (step !== this.step) this.since = 0;
        this.step = step;
        this.burnt = !!burnt;
        this.serve();
      },
    });
  }
  /** What is missing for a burger: everything has to lie close to the grill, on the table or on the tray. */
  private get missing() {
    const { held } = this.carry;
    const at = this.grate!.at;
    return this.all('pack')
      .filter(t => {
        const tray = t.on;
        if (t === held || t.holder >= 0 || (tray && (tray === held || tray.holder >= 0))) return true;
        const p = t.root.getWorldPosition(new THREE.Vector3());
        return Math.hypot(p.x - at.x, p.z - at.z) > 2.1 || Math.abs(p.y - at.y) > 1.6;
      })
      .map(t => t.cfg.say);
  }
  /** lid: opening and closing it, which always works. */
  offer(lid: Does | null): Does | null {
    const { carry, step, since, house } = this;
    if (carry.busy || !this.grate) return null;
    const open = house.open(this.grate.cfg.item);
    const is = !!open?.target;
    const { held } = carry;
    const also = () => (lid ? { label: lid.label(), use: lid.use } : null);
    const note = (text: string): Does | null => lid && { ...lid, label: () => `${lid.label()}<small>${text}</small>` };
    if (!step) {
      const dry = house.dry('grill');
      if (dry) return lid ? note(dry) : { label: () => dry, use: () => {} };
      const { missing: m } = this;
      if (m.length)
        return note(
          `A burger still needs ${m.length > 1 ? `${m.slice(0, -1).join(', ')} and ${m.at(-1)}` : m[0]} on the table here`,
        );
      if (held) return note('Put that down to grill a burger');
      return this.free('burger')
        ? { reach: ARM, label: () => 'Grill a burger', use: () => this.act(this.start()), also }
        : lid;
    }
    if (!is) return lid;
    if (held) return note('Put that down first');
    const wait = step === 1 ? SEAR : step === 2 ? SEAR * 0.7 : MELT;
    const ready = since > wait;
    const what = ['', 'Flip the burger', 'Put the cheese on', 'Take it off the grill'][step];
    const say = this.burnt
      ? 'It is black'
      : ready
        ? ''
        : ['', 'Give it a moment', 'The other side now', 'Let it melt'][step];
    return {
      reach: ARM,
      label: () => what + (say ? `<small>${say}</small>` : ''),
      use: () => {
        if (ready || this.burnt) this.act(step === 1 ? this.flip() : step === 2 ? this.cheese() : this.done());
      },
      also,
    };
  }
  /** Whether the visitor is so busy with a fire that nobody thinks of putting things down. */
  get absorbed() {
    const g = this.grate?.patty;
    return this.carry.held?.cfg.kind === 'skewer'
      ? this.seated
      : this.cooking && !!g && g.distanceTo(this.hands.eye) < 2;
  }
  /** How many burgers were started. */
  started = 0;
  /** Something lies on the grate. */
  get cooking() {
    return this.step > 0;
  }
  private act(steps: Steps) {
    this.hands.run(steps, this.grate!.patty, () => this.serve());
  }
  private to(step: number) {
    if (step === 1) this.started++;
    this.step = step;
    this.since = 0;
    this.serve();
  }
  /** Shows what lies on the grate. */
  private serve() {
    const t = this.all('patty')[0];
    if (!t) return;
    const { step, since, burnt } = this;
    const s = !step ? 0 : burnt ? (step === 3 ? 7 : 6) : step === 1 ? 1 : step === 2 ? 3 : since > MELT * 0.6 ? 5 : 4;
    if (t.state !== s) {
      t.state = s;
      this.carry.look(t);
      this.carry.laid(t);
    }
    t.root.position.copy(this.grate!.patty);
    t.root.quaternion.identity();
  }
  private *start(): Steps {
    const { hands, grate } = this;
    const open = this.house.open(grate!.cfg.item);
    const p = grate!.patty;
    if (open && !open.target) {
      open.target = 1;
      yield* hands.over(0.75);
    }
    yield* hands.reach(p.clone().add(new THREE.Vector3(0, 0.035, 0)), hands.level, 'burger', () => {
      this.burnt = false;
      this.to(1);
      hands.sounds.play('sizzle', p, 1.2, 1.6);
    });
  }
  /** Slides the turner under the patty. lift: what happens then, with how far it is, from 0 to 1. */
  private *turner(seconds: number, lift: (k: number, up: number) => void): Steps {
    const { hands, carry, grate } = this;
    const t = this.all('tool')[0];
    const p = grate!.patty;
    if (!t) return;
    hands.fetch(t);
    const way = upright(p.clone().sub(hands.eye));
    const turn = new THREE.Quaternion()
      .setFromUnitVectors(AHEAD, way)
      .premultiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3().crossVectors(way, UP), -0.4));
    const blade = new THREE.Vector3(0, -0.033, -0.292);
    const at = (back: number, up: number) =>
      p
        .clone()
        .addScaledVector(way, -back)
        .add(new THREE.Vector3(0, up + 0.004, 0))
        .sub(blade.clone().applyQuaternion(turn));
    yield* hands.over(0.4, k =>
      hands.hold(at(0.075 + 0.1 * (1 - k), 0.05 * (1 - smooth(k))), turn, smooth(Math.min(1, k * 1.4))),
    );
    hands.sounds.play('click', p, 0.7, 0.8);
    yield* hands.over(seconds, k => {
      /* only as far under it as the hand, which is drawn in front of everything, does not cover it */ const up =
        0.06 * Math.sin((Math.min(1, k * 1.4) * Math.PI) / 1.4);
      hands.hold(at(0.075, up), turn);
      lift(k, up);
    });
    yield* hands.over(0.3, k => hands.hold(at(0.075, 0.06 * (1 - k)).lerp(hands.below, smooth(k)), turn));
    carry.put(null);
    carry.pose = null;
  }
  private *flip(): Steps {
    const t = this.all('patty')[0];
    const p = this.grate!.patty;
    const axis = upright(p.clone().sub(this.hands.eye));
    if (!this.burnt) {
      t.state = 2;
      this.carry.look(t);
    }
    let down = false;
    yield* this.turner(0.62, (k, up) => {
      if (k >= 1) {
        if (!down) {
          down = true;
          this.to(2);
          this.hands.sounds.play('sizzle', p, 1.15, 1.7);
        }
        return;
      }
      const a = Math.PI * smooth(THREE.MathUtils.clamp((k - 0.2) / 0.7, 0, 1));
      t.root.quaternion.setFromAxisAngle(axis, a);
      t.root.position
        .copy(p)
        .add(new THREE.Vector3(0, up + 0.11 * Math.sin(Math.PI * k) + (0.0155 * (1 - Math.cos(a))) / 2, 0));
    });
  }
  private *cheese(): Steps {
    const p = this.grate!.patty;
    yield* this.hands.reach(p.clone().add(new THREE.Vector3(0, 0.055, 0)), this.hands.level, 'burger', () =>
      this.to(3),
    );
  }
  private *done(): Steps {
    const { hands, grate } = this;
    const b = this.free('burger');
    if (!b) return;
    const { burnt } = this;
    const t = this.all('patty')[0];
    let off = false;
    yield* this.turner(0.5, (k, up) => {
      if (k < 1) t.root.position.copy(grate!.patty).add(new THREE.Vector3(0, up + 0.004, 0));
      else if (!off) {
        off = true;
        this.burnt = false;
        this.to(0);
      }
    });
    yield* hands.over(0.45);
    hands.sounds.play('thud', grate!.patty, 1.3, 0.3);
    b.state = burnt ? 2 : 1;
    b.used = 0;
    hands.fetch(b);
  }

  tick(dt: number) {
    this.roast(dt);
    if (!this.grate) return;
    const on = this.step > 0;
    const { smoke, patty } = this.grate;
    this.hands.sounds.hold('grill', 'sizzle', patty, on);
    smoke.tick(dt, on ? (this.burnt ? 1 : 0.42) : 0);
    if (!on) return;
    const before = this.since;
    this.since += dt;
    if (this.carry.busy) return;
    if (!this.burnt && this.since > CHAR) {
      this.burnt = true;
      this.serve();
    } else if (this.step === 3 && before <= MELT * 0.6 && this.since > MELT * 0.6) this.serve();
  }
}

/** A little smoke: soft puffs that rise, drift, and spread. */
export class Smoke {
  readonly mesh: THREE.Mesh;
  private time = uniform(0);
  private much = own(0);
  constructor(at: THREE.Vector3, room: Room) {
    const N = 11;
    const p: number[] = [];
    const q: number[] = [];
    const index: number[] = [];
    for (let i = 0; i < N; i++) {
      for (const [x, y] of [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ]) {
        p.push(x * 0.2, 0.45 + y * 0.45, 0);
        q.push(x, y, i / N);
      }
      const k = i * 4;
      index.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('puff', new THREE.Float32BufferAttribute(q, 3));
    g.setIndex(index);
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.45, 0), 0.8);
    g.boundingBox = new THREE.Box3(new THREE.Vector3(-0.3, 0, -0.3), new THREE.Vector3(0.3, 0.95, 0.3));
    const puff = attribute('puff', 'vec3');
    const life = fract(this.time.mul(0.27).add(puff.z));
    const seed = puff.z.mul(43.7);
    const eye = modelWorldMatrixInverse.mul(vec4(cameraPosition, 1)).xyz;
    const middle = vec3(
      sin(seed)
        .mul(0.035)
        .add(life.mul(life).mul(0.16))
        .add(sin(life.mul(5).add(seed)).mul(0.022)),
      life.mul(0.85),
      sin(seed.mul(1.7))
        .mul(0.03)
        .add(sin(life.mul(4.1).add(seed.mul(2.3))).mul(0.03)),
    );
    const away = normalize(middle.sub(eye));
    const side = normalize(vec3(away.z.negate(), 0, away.x));
    const up = side.cross(away);
    const wide = life.mul(0.135).add(0.028);
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
    m.positionNode = middle.add(side.mul(puff.x).mul(wide)).add(up.mul(puff.y).mul(wide)) as any;
    const c = varying(vec2(puff.x, puff.y));
    const age = varying(life);
    const s = varying(seed);
    const wisp = sin(
      c.x
        .mul(4.3)
        .add(s)
        .add(sin(c.y.mul(3.7).add(age.mul(6))).mul(1.3)),
    )
      .mul(0.22)
      .add(0.78);
    const house = toHouse(tsl.positionWorld);
    const light = room.volume
      .irradiance(house, toHouse(vec3(0, 1, 0)))
      .add(room.volume.irradiance(house, toHouse(vec3(0, -1, 0))))
      .mul(0.5 / Math.PI);
    m.colorNode = light.mul(0.82) as any;
    m.opacityNode = smoothstep(1, 0.1, c.length())
      .mul(wisp)
      .mul(smoothstep(0, 0.14, age))
      .mul(smoothstep(1, 0.35, age))
      .mul(this.much)
      .mul(0.36) as any;
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.name = 'smoke';
    this.mesh.position.copy(at);
    this.mesh.visible = false;
    this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.userData.lively = true;
  }
  tick(dt: number, much: number) {
    this.much.value = THREE.MathUtils.damp(this.much.value, much, 0.9, dt);
    const on = this.much.value > 0.01;
    if (on !== this.mesh.visible) this.mesh.visible = on;
    if (on) this.time.value = (this.time.value + dt) % 3600;
  }
}
