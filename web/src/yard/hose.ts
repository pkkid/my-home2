// The garden hose beside the raised beds. Whoever takes its nozzle pulls the hose along, and a squeeze lets the water out: over a dry bed, over the lawn, or over a friend, who gets wet and does not mind much.
import * as THREE from 'three/webgpu';
import { BEDS, WATER } from '../../server/yard.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { calm } from '../engine/controls';
import { PEOPLE } from '../engine/people';
import { tsl } from '../engine/tsl';
import { Ground, Hose as Line } from '../engine/washer';
import { wet } from '../engine/water';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import { Several } from '../housework/task';
import { needs } from '../needs';
import { at, below, carried, Shapes, turned, wire } from './shapes';
const {
  cameraPosition,
  cross,
  float,
  fract,
  hash,
  instanceIndex,
  length,
  mx_noise_float,
  positionGeometry,
  smoothstep,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
} = tsl;

const COIL = [0.07, 13.28];
const LONG = 13.5;
const BACK = [6.7, 7.2, 10.45];
const SPEED = 8.4;
const RISE = 1;
const G = 9.81;
const MOST = 1.7;
const SOAK = 2.2; // the middle of the coil, how far the hose goes from there, the back wall (beside the nook from this x on, y there, and y elsewhere), how fast the water leaves and how much of that goes up, how long it flies at most, and seconds until a bed has had enough
const MOUTH = new THREE.Vector3(0, 0.056, -0.118);
const TAIL = new THREE.Vector3(0, -0.085, 0.012);
const WET = 1.6; // of the nozzle, and seconds until the drops in front of somebody's eyes are gone

/** A pistol nozzle: the handle stands upright, and the barrel points ahead. */
function nozzle() {
  const s = new Shapes();
  const Q = Math.PI / 2;
  s.add(
    'plastic-black-satin',
    turned(
      [
        [0, -0.07],
        [0.0145, -0.07],
        [0.0155, -0.055],
        [0.0135, -0.02],
        [0.015, 0.02],
        [0.0165, 0.045],
        [0, 0.052],
      ],
      24,
    ).scale(0.92, 1, 1.12),
  ).add(
    'hose-green-teal',
    turned(
      [
        [0.0168, -0.03],
        [0.0174, -0.027],
        [0.0166, 0.002],
        [0.0152, 0.004],
      ],
      24,
    ).scale(0.92, 1, 1.12),
  );
  s.add(
    'plastic-black-satin',
    turned(
      [
        [0, 0],
        [0.013, 0],
        [0.0175, 0.012],
        [0.0165, 0.07],
        [0.0125, 0.105],
        [0.0125, 0.112],
        [0, 0.112],
      ],
      28,
    ),
    at(0, 0.056, 0.022, -Q),
  )
    .add(
      'hose-green-teal',
      turned(
        [
          [0.0155, 0],
          [0.021, 0.002],
          [0.0225, 0.01],
          [0.0225, 0.026],
          [0.02, 0.031],
          [0.0125, 0.032],
          [0.011, 0.027],
          [0, 0.027],
        ],
        28,
      ),
      at(0, 0.056, -0.086, -Q),
    )
    .add(
      'metal-brass-satin',
      turned(
        [
          [0, -0.0915],
          [0.0105, -0.0915],
          [0.0125, -0.09],
          [0.0125, -0.074],
          [0.011, -0.069],
        ],
        20,
      ),
    );
  s.add(
    'metal-chrome-polished',
    wire(
      [
        [0, 0.052, -0.052],
        [0, 0.03, -0.042],
        [0, -0.005, -0.034],
        [0, -0.035, -0.031],
        [0, -0.05, -0.036],
      ],
      0.0028,
      8,
    ),
  ).add(
    'metal-chrome-polished',
    wire(
      [
        [0, 0.066, 0.026],
        [0, 0.05, 0.034],
        [0, 0.02, 0.03],
      ],
      0.0018,
      6,
    ),
  );
  return s.group('garden-nozzle');
}

/** Water in a high arc: a stream that falls apart on its way, drops around it, and a splash where it lands. */
class Arc {
  readonly group = new THREE.Group();
  private from: any = uniform(new THREE.Vector3());
  private v: any = uniform(new THREE.Vector3());
  private to: any = uniform(new THREE.Vector3());
  private last: any = uniform(1);
  private power: any = uniform(0);
  private time: any = uniform(0);
  constructor({ plan: { outside }, sky }: World) {
    const { from, v, to, last, power, time } = this;
    const sun = vec3(sky.light)
      .mul(sky.shadows.quick(vec3(sky.shadows.uDir), 0.05))
      .mul(0.24 / Math.PI);
    const lit = (m: any, white: any) => {
      m.colorNode = m.colorNode.add(sun.mul(white));
      return m;
    };
    const path = (t: any) => from.add(v.mul(t)).add(vec3(0, t.mul(t).mul(-G / 2), 0));
    const way = (t: any) => v.add(vec3(0, t.mul(-G), 0));
    const k = uv().y;
    const t = k.mul(last);
    const c = path(t);
    const side = cross(way(t), cameraPosition.sub(c)).normalize();
    const wide = t.mul(0.016).add(0.0034);
    const loose = smoothstep(0.15, 0.9, t);
    const born = time.sub(t);
    const lumps = mx_noise_float(vec2(uv().x.mul(3), born.mul(17)))
      .mul(0.5)
      .add(0.5);
    const body = lumps.mul(0.5).add(0.22).toVar();
    const m = lit(
      wet(
        outside,
        body,
        power
          .mul(smoothstep(0.5, 0.2, uv().x.sub(0.5).abs()))
          .mul(float(1).sub(loose.mul(smoothstep(0.35, 0.65, lumps).oneMinus())))
          .mul(float(1).sub(loose.mul(0.55))),
      ),
      body.mul(0.8),
    );
    m.positionNode = c.add(side.mul(positionGeometry.x.mul(wide).mul(2))).add(
      side.mul(
        mx_noise_float(vec2(born.mul(9), 3))
          .mul(t)
          .mul(0.02),
      ),
    );
    this.group.add(new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 2, 60), m));
    const cloud = (n: number, make: (seed: (k: number) => any) => { at: any; way: any; seen: any; size: any }) => {
      const o = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), undefined as any, n);
      const one = new THREE.Matrix4();
      for (let i = 0; i < n; i++) o.setMatrixAt(i, one);
      const { at, way, seen, size } = make(q => hash(instanceIndex.add(q * 7919)));
      const mat = lit(
        wet(outside, float(0.6), varying(seen).mul(smoothstep(0.5, 0.1, length(uv().sub(0.5))))),
        float(0.6),
      );
      const across = cross(way, cameraPosition.sub(at)).normalize();
      mat.positionNode = at.add(way.mul(positionGeometry.y.mul(0.01))).add(across.mul(positionGeometry.x.mul(size)));
      o.material = mat;
      this.group.add(o);
    };
    cloud(420, seed => {
      const a = fract(time.div(last).add(seed(1))).mul(last);
      const off = vec3(seed(2).sub(0.5), seed(3).sub(0.5), seed(4).sub(0.5)).mul(seed(5).add(0.2)).mul(0.95);
      return {
        at: path(a).add(off.mul(a)),
        way: way(a).add(off),
        seen: power.mul(smoothstep(0, 0.12, a)),
        size: seed(6).mul(0.0035).add(0.0022),
      };
    });
    cloud(240, seed => {
      const long = seed(1).mul(0.22).add(0.14);
      const a = fract(time.div(long).add(seed(2))).mul(long);
      const w = seed(3).mul(Math.PI * 2);
      const q = vec3(tsl.cos(w), 0, tsl.sin(w))
        .mul(seed(4).mul(1.3).add(0.2))
        .add(vec3(0, seed(5).mul(1.9).add(0.4), 0));
      return {
        at: to
          .add(vec3(seed(6).sub(0.5), 0, seed(7).sub(0.5)).mul(0.16))
          .add(q.mul(a))
          .add(vec3(0, a.mul(a).mul(-4.9), 0)),
        way: q.add(vec3(0, a.mul(-G), 0)),
        seen: power,
        size: seed(8).mul(0.003).add(0.002),
      };
    });
    this.group.traverse(o => {
      o.frustumCulled = false;
      o.castShadow = o.receiveShadow = false;
      o.renderOrder = 4;
      o.userData.lively = true;
    });
    this.group.visible = false;
  }
  tick(dt: number, on: boolean, from?: THREE.Vector3, v?: THREE.Vector3, to?: THREE.Vector3, last = 1) {
    this.power.value = THREE.MathUtils.clamp(this.power.value + (on ? dt / 0.12 : -dt / 0.18), 0, 1);
    this.group.visible = this.power.value > 0;
    this.time.value = (this.time.value + dt) % 600;
    if (!from) return;
    this.from.value.copy(from);
    this.v.value.copy(v!);
    this.to.value.copy(to!);
    this.last.value = last;
  }
}

export class GardenHose implements Work {
  private thing: Thing;
  private line: Line;
  private arc: Arc;
  private task: Several;
  private soak = 0;
  private bed = -1;
  private wet = 0;
  private splashed = 0;
  private drops = document.createElement('div');
  private sounded = false;
  constructor(
    private world: World,
    chores: Chores,
  ) {
    this.task = new Several(chores, 'garden');
    const y = below(world, COIL[0], COIL[1], 0.6, 1.2)?.point.y ?? -0.25;
    const top = Math.max(
      y,
      ...[-0.12, -0.06, 0, 0.06, 0.12].map(
        d => below(world, COIL[0] - 0.02 + d, COIL[1] - 0.24, 0.6, 1.2)?.point.y ?? y,
      ),
    );
    this.thing = carried(
      world,
      {
        item: 'garden-nozzle',
        kind: 'nozzle',
        say: 'garden hose',
        room: 'exterior',
        at: [COIL[0] - 0.02, COIL[1] - 0.24, top + 0.03],
        turn: 0,
        height: 0.15,
        grip: [0, 0, -0.061],
      },
      [nozzle()],
    );
    const { thing } = this;
    thing.home.turn.setFromEuler(new THREE.Euler(0, 0.9, Math.PI / 2 - 0.12, 'YXZ'));
    world.carry.home(thing);
    world.carry.works.set('garden-nozzle', () => ({
      label: thing.state ? 'Turn the water off' : 'Turn the water on',
      use: () => {
        thing.state = thing.state ? 0 : 1;
        world.sounds.play('click', world.eyes.position, 0.8, 0.8);
      },
    }));
    const ground = new Ground(
      () => -0.3,
      (x, y) => world.grass?.height(x, y) ?? -0.3,
    );
    this.line = new Line(ground);
    this.line.reel.set(COIL[0], y + 0.16, -COIL[1]);
    this.line.unit.set(COIL[0], y, -COIL[1]);
    this.arc = new Arc(world);
    world.scene.add(this.line.mesh, this.arc.group);
    void world.materials.get('hose-green-teal', { atlas: null, room: world.plan.outside }).then(m => {
      this.line.mesh.material = m;
    });
    this.drops.id = 'soaked';
    this.drops.setAttribute('aria-hidden', 'true');
    this.drops.style.cssText = 'position:fixed;inset:0;pointer-events:none;opacity:0;z-index:1';
    for (let i = 0; i < 26; i++) {
      const s = 14 + 46 * (((i * 37) % 23) / 23);
      const d = document.createElement('i');
      d.style.cssText = `position:absolute;left:${(i * 61.8) % 100}%;top:${(i * 38.2 + 7) % 96}%;width:${s}px;height:${s * 1.25}px;border-radius:46% 46% 50% 50%/40% 40% 60% 60%;background:radial-gradient(circle at 35% 28%,#ffffffb0 0 7%,#ffffff20 22%,#9fc3d822 60%,#1c34444d 96%);backdrop-filter:blur(2px)`;
      this.drops.append(d);
    }
    document.body.append(this.drops);
  }
  /** Where the water goes from here: how long it flies, and where it lands. */
  private flight(from: THREE.Vector3, v: THREE.Vector3, but: number) {
    const { world } = this;
    const a = from.clone();
    const b = new THREE.Vector3();
    const d = new THREE.Vector3();
    const step = 0.05;
    const others = PEOPLE.map((_, i) => (i === but ? null : world.dartroom.spot(i))).filter(p => !!p);
    const p = (t: number, out: THREE.Vector3) =>
      out
        .copy(from)
        .addScaledVector(v, t)
        .setY(from.y + v.y * t - (G / 2) * t * t);
    for (let t = step; t <= MOST; t += step) {
      p(t, b);
      const far = d.subVectors(b, a).length();
      const hit = world.picker.aim(new THREE.Ray(a.clone(), d.clone().divideScalar(far)), far);
      if (hit) return { T: t - step + (step * hit.distance) / far, to: hit.point.clone(), solid: true };
      for (const o of others)
        if (t > 0.1 && Math.hypot(b.x - o!.at.x, b.z - o!.at.z) < 0.24 && b.y > o!.at.y && b.y < o!.at.y + 1.75)
          return { T: t, to: b.clone(), solid: false };
      a.copy(b);
    }
    return { T: MOST, to: b.clone(), solid: false };
  }
  /** Whether the hose gets there: not through the house, and not farther than it is long. */
  private reaches(p: THREE.Vector3) {
    const y = -p.z;
    return (
      Math.hypot(p.x - COIL[0], y - COIL[1]) < LONG &&
      y > (p.x > BACK[0] ? BACK[1] : BACK[2]) &&
      (this.world.plan.zoneAt(p) || 'outside') === 'outside'
    );
  }

  tick(dt: number) {
    const { world, thing: t, line, arc, task } = this;
    const { carry, sounds } = world;
    const mine = carry.held === t;
    const p = mine ? null : t.holder >= 0 ? world.dartroom.spot(t.holder) : null;
    if (this.wet > 0 && !(p && t.state)) {
      this.wet = Math.max(0, this.wet - dt / WET);
      this.drops.style.opacity = String(calm ? 0 : Math.min(1, this.wet) * 0.9);
    }
    if (!mine && t.holder < 0 && t.put) {
      carry.home(t);
      sounds.play('thud', line.reel, 1.4, 0.3);
    }
    if (!mine && !p) {
      if (t.state) t.state = 0;
      if (line.mesh.visible) line.away();
      arc.tick(dt, false);
      if (this.sounded) sounds.hold('hose', 'shower', line.reel, (this.sounded = false));
      this.soak = 0;
      return;
    }
    const eye = mine ? world.eyes.position : p!.at.clone().setY(p!.at.y + 1.5);
    const feet = mine ? eye.clone().setY(eye.y - carry.eyes()) : p!.at;
    const way = new THREE.Vector3();
    let yaw = p?.yaw ?? 0;
    if (mine) {
      world.eyes.getWorldDirection(way);
      yaw = Math.atan2(-way.x, -way.z);
      if (!this.reaches(eye)) {
        t.state = 0;
        carry.put(null);
        return;
      }
    } else
      way
        .setFromEuler(new THREE.Euler(p!.pitch, yaw, 0, 'YXZ'))
        .set(-Math.sin(yaw) * Math.cos(p!.pitch), Math.sin(p!.pitch), -Math.cos(yaw) * Math.cos(p!.pitch));
    const ahead = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
    const right = new THREE.Vector3(-ahead.z, 0, ahead.x);
    const hand = mine
      ? t.root.localToWorld(TAIL.clone())
      : feet
          .clone()
          .addScaledVector(ahead, 0.3)
          .addScaledVector(right, 0.2)
          .setY(feet.y + 1.0);
    line.pull(hand, feet, yaw);
    line.draw();
    if (!t.state) {
      arc.tick(dt, false);
      if (this.sounded) sounds.hold('hose', 'shower', hand, (this.sounded = false));
      this.soak = 0;
      return;
    }
    const from = mine
      ? t.root.localToWorld(MOUTH.clone())
      : hand
          .clone()
          .addScaledVector(ahead, 0.12)
          .setY(hand.y + 0.14);
    const v = way.clone().multiplyScalar(SPEED);
    v.y += RISE;
    const f = this.flight(from, v, mine ? world.who : t.holder);
    arc.tick(dt, true, from, v, f.to, Math.max(0.05, f.T));
    if (!this.sounded) sounds.hold('hose', 'shower', f.to, (this.sounded = true));
    sounds.tune('hose', f.to.clone().lerp(from, 0.5), 1.15, 0.7);
    if (mine) {
      const x = f.to.x;
      const y = -f.to.z;
      const i = BEDS.findIndex(([x0, y0, x1, y1]) => x > x0 - 0.1 && x < x1 + 0.1 && y > y0 - 0.1 && y < y1 + 0.1);
      if (i !== this.bed) {
        this.bed = i;
        this.soak = 0;
      }
      if (i >= 0 && world.fairly() && task.need(WATER + i) && (this.soak += dt) > SOAK) {
        this.soak = 0;
        task.done(WATER + i);
        sounds.play('chime', f.to, 1.5, 0.3);
      }
    } else {
      // it may hit this visitor
      const me = world.eyes.position;
      const q = new THREE.Vector3();
      let near = Infinity;
      for (let s = 0.05; s <= f.T + 0.05; s += 0.04) {
        q.copy(from).addScaledVector(v, s);
        q.y = from.y + v.y * s - (G / 2) * s * s;
        near = Math.min(near, Math.hypot(q.x - me.x, q.z - me.z) + Math.max(0, Math.abs(q.y - me.y + 0.6) - 0.75));
      }
      if (near < 0.42) {
        this.wet = Math.min(1.4, this.wet + dt * 3);
        this.drops.style.opacity = String(calm ? 0 : Math.min(1, this.wet) * 0.9);
        needs.give('clean', 0.01 * dt);
        needs.give('relaxed', 0.012 * dt);
        if ((this.splashed -= dt) <= 0) {
          this.splashed = 0.45 + 0.3 * Math.random();
          sounds.play('swish', me, 1.3 + 0.4 * Math.random(), 0.8);
        }
      } else if (this.wet > 0) {
        this.wet = Math.max(0, this.wet - dt / WET);
        this.drops.style.opacity = String(calm ? 0 : Math.min(1, this.wet) * 0.9);
      }
    }
  }
}
