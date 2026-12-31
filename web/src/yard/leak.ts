// A leak in the roof. Indoors it drips into a bucket below a damp spot, in another room every time. Right above that, on the roof, a few shingles stand up on a dark patch. Somebody brings the
// ladder and the can of roof tar, spreads it there, and the dripping ends. The tar stays until the next leak.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import { LEAKS, TAR } from '../../server/yard.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import { solid, type Solid } from '../engine/player';
import { tsl } from '../engine/tsl';
import { wet } from '../engine/water';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, below, box, carried, dice, settle, Shapes, show, turned, wire } from './shapes';
const { float, length, mix, mx_noise_float, positionGeometry, smoothstep, uniform, vec3 } = tsl;

const EVERY = 2.7;
const LEVEL = 0.07;
const SPREAD = 5.4;
const NEAR = 0.85;
const G = 9.81; // seconds between two drops, how high the water in the bucket stands, how long spreading the tar takes, and how close to the spot one has to look
const UP = new THREE.Vector3(0, 1, 0);

/** A dark patch with a soft uneven edge. It multiplies what is below it. */
function damp(wide: number, dark: any, ring: number) {
  const m: any = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.CustomBlending,
    blendSrc: THREE.DstColorFactor,
    blendDst: THREE.ZeroFactor,
    blendSrcAlpha: THREE.ZeroFactor,
    blendDstAlpha: THREE.OneFactor,
  });
  const at = positionGeometry.xz.div(wide);
  const r = length(at.mul(2))
    .add(mx_noise_float(at.mul(3.1).add(3)).mul(0.3))
    .add(mx_noise_float(at.mul(9).add(7)).mul(0.07));
  const k = smoothstep(0.92, 0.55, r)
    .mul(1 - ring)
    .add(
      smoothstep(0.92, 0.8, r)
        .mul(smoothstep(0.5, 0.8, r))
        .mul(ring),
    );
  m.colorNode = mix(vec3(1), vec3(0.34, 0.24, 0.13), k.mul(dark));
  m.opacityNode = float(1);
  m.isTint = true;
  m.fog = false;
  m.polygonOffset = true;
  m.polygonOffsetFactor = -3;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(wide, wide).rotateX(-Math.PI / 2), m);
  o.renderOrder = 1;
  o.userData.lively = true;
  return o;
}
const bucket = () =>
  new Shapes()
    .add(
      'steel-galvanized',
      turned([
        [0, 0],
        [0.095, 0],
        [0.128, 0.24],
        [0.134, 0.243],
        [0.13, 0.25],
        [0.124, 0.243],
        [0.091, 0.006],
        [0, 0.006],
      ]),
    )
    .add(
      'metal-black',
      wire(
        Array.from({ length: 9 }, (_, i) => {
          const a = (Math.PI * i) / 8;
          return [Math.cos(a) * 0.132, 0.235 - Math.sin(a) * 0.1, Math.sin(a) * 0.1];
        }),
        0.0025,
      ),
    )
    .group('leak-bucket');
/** Tar as a trowel leaves it: a thin uneven cake. */
function cake() {
  const rnd = dice(41);
  const g = new THREE.CircleGeometry(0.27, 40, 0, Math.PI * 2).rotateX(-Math.PI / 2);
  const h = turned(
    [
      [0.27, 0],
      [0.262, 0.006],
      [0.2, 0.0095],
      [0.09, 0.011],
      [0, 0.0115],
    ],
    40,
  );
  const off = Array.from({ length: 5 }, () => rnd() * 6.28);
  for (const q of [g, h]) {
    const p = q.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const z = p.getZ(i);
      const a = Math.atan2(z, x);
      const k =
        0.86 + 0.09 * Math.sin(2 * a + off[0]) + 0.06 * Math.sin(3 * a + off[1]) + 0.04 * Math.sin(7 * a + off[2]);
      p.setXYZ(i, x * k, p.getY(i) * (1 + 0.35 * Math.sin(x * 34 + off[3]) * Math.cos(z * 27)), z * k);
    }
    q.computeVertexNormals();
  }
  return new Shapes().add('lacquer-black-gloss', h).group('roof-tar');
}

export class Leak implements Work {
  private inside = new THREE.Group();
  private roof = new THREE.Group();
  private flaps: { o: THREE.Object3D; up: number; y: number }[] = [];
  private tar = cake();
  private bucket = bucket();
  private wall: Solid;
  private drop: THREE.Mesh;
  private pool: THREE.Mesh;
  private stain: any = uniform(0.34);
  private patch: any = uniform(0.6);
  private drip = 0;
  private known = '';
  private spot: { roof: THREE.Vector3; top: THREE.Vector3; floor: THREE.Vector3 } | null = null;
  private k = 0;
  private busy = false;
  private can: Thing;
  private trowel: Thing;

  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const { scene } = world;
    const { outside } = world.plan;
    settle(world, this.bucket, outside);
    this.wall = {
      ...solid([new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.1, 0.25, 10).translate(0, 0.125, 0))], this.inside),
      reach: -1e9,
    };
    world.solids.push(this.wall);
    this.drop = new THREE.Mesh(new THREE.SphereGeometry(0.0042, 8, 8).scale(1, 1.7, 1), wet(outside, float(0.5)));
    this.drop.userData.lively = true;
    this.pool = new THREE.Mesh(
      new THREE.CircleGeometry(0.103, 24).rotateX(-Math.PI / 2).translate(0, LEVEL, 0),
      wet(outside, float(0.12)),
    );
    this.pool.userData.lively = true;
    const spot = damp(0.7, this.stain, 0.55);
    spot.name = 'stain';
    this.inside.add(this.bucket, this.pool, this.drop, spot);
    this.inside.visible = false;
    scene.add(this.inside);
    const rnd = dice(23);
    const low = damp(1.15, this.patch, 0);
    low.position.y = 0.014;
    this.roof.add(low, settle(world, this.tar, outside));
    this.tar.position.y = 0.012;
    for (let row = 0; row < 3; row++)
      for (let i = 0; i < 2 + (row % 2); i++) {
        const one = new Shapes()
          .add('shingle-architectural-charcoal', box(0.3, 0.005, 0.17), at(0, 0.0025, 0.085))
          .group('loose-shingle');
        const up = 0.13 + rnd() * 0.3;
        one.position.set(
          (i - (row % 2 ? 1 : 0.5)) * 0.31 + (rnd() - 0.5) * 0.05,
          0.006 + (2 - row) * 0.002,
          -0.24 + row * 0.143,
        );
        one.rotation.set(-up, (rnd() - 0.5) * 0.2, (rnd() - 0.5) * 0.1);
        this.flaps.push({ o: one, up, y: one.position.y });
        this.roof.add(settle(world, one, outside));
      }
    this.roof.visible = false;
    scene.add(this.roof);
    // The can, open, with a trowel in it. While somebody works with the trowel it is a thing of its own.
    const body = new Shapes()
      .add(
        'metal-black',
        turned([
          [0, 0],
          [0.085, 0],
          [0.087, 0.004],
          [0.085, 0.008],
          [0.085, 0.176],
          [0.088, 0.18],
          [0.085, 0.184],
          [0.08, 0.18],
          [0.08, 0.13],
        ]),
      )
      .add(
        'lacquer-black-gloss',
        turned([
          [0.081, 0.146],
          [0.05, 0.15],
          [0, 0.148],
        ]),
      )
      .add(
        'metal-aluminum-satin',
        wire(
          Array.from({ length: 9 }, (_, i) => {
            const a = (Math.PI * i) / 8;
            return [Math.cos(a) * 0.087, 0.165 + Math.sin(a) * 0.115, 0];
          }),
          0.002,
        ),
      )
      .group('tar-body');
    const tool = (tilt = true) =>
      new Shapes()
        .add(
          'wood-tan-natural',
          turned(
            [
              [0, 0],
              [0.011, 0.004],
              [0.013, 0.05],
              [0.011, 0.1],
              [0.006, 0.112],
            ],
            12,
          ),
          at(0, 0.02, 0),
        )
        .add(
          'metal-aluminum-satin',
          wire(
            [
              [0, 0.02, 0],
              [0, -0.03, 0.004],
              [0, -0.055, 0.0],
            ],
            0.0035,
          ),
        )
        .add('metal-aluminum-satin', box(0.075, 0.12, 0.0016), at(0, -0.112, 0))
        .add('lacquer-black-gloss', box(0.07, 0.05, 0.005), at(0, -0.147, 0))
        .group(tilt ? 'tar-trowel' : 'trowel');
    const stuck = tool();
    stuck.position.set(-0.02, 0.27, 0.01);
    stuck.rotation.set(0.14, 0.4, 0.2);
    const home = TAR[0];
    this.can = carried(
      world,
      {
        item: 'roof-tar-can',
        kind: 'pail',
        say: 'roof tar',
        room: 'shed',
        at: home.slice(0, 3),
        turn: home[3],
        height: 0.2,
        show: { 'tar-trowel': { state: [0] } },
        grip: [0, 0, 0.278],
      },
      [body, stuck],
    );
    this.trowel = carried(
      world,
      {
        item: 'roof-tar-trowel',
        kind: 'trowel',
        say: 'trowel',
        room: 'shed',
        at: [home[0], home[1], -5],
        turn: 0,
        height: 0.13,
        grip: [0, 0, 0.07],
      },
      [tool(false)],
    );
    world.offers.push((_, p) => this.offer(p));
  }
  private get state() {
    return this.chores.tour ? null : this.chores.state('leak');
  }

  /** Finds the places of this leak: the ceiling, the floor below it, and the roof above it. */
  private find(room: number) {
    const { world } = this;
    const [x, y, z] = LEAKS[room].at;
    const floor = below(world, x, y, z + 1.2, 1.6);
    const top = world.picker.aim(new THREE.Ray(new THREE.Vector3(x, z + 1.4, -y), UP), 6);
    const roofs = world.ladder?.cfg.roofs;
    if (!floor || !top || !roofs) return;
    let best: { r: (typeof roofs)[0]; z: number } | null = null;
    for (const r of roofs) {
      const [x0, y0, x1, y1] = r.plan;
      if (x < x0 || x > x1 || y < y0 || y > y1) continue;
      const h = r.at[2] + r.fall[0] * (x - r.at[0]) + r.fall[1] * (y - r.at[1]);
      if (!best || h > best.z) best = { r, z: h };
    }
    if (!best) return;
    const roof = below(world, x, y, best.z + 0.5, 1, /shingle|roof/);
    const h = roof?.point.y ?? best.z;
    this.spot = { roof: new THREE.Vector3(x, h, -y), top: top.point, floor: floor.point };
    const n = new THREE.Vector3(-best.r.fall[0], 1, best.r.fall[1]).normalize();
    const down = new THREE.Vector3(
      best.r.fall[0] ? -Math.sign(best.r.fall[0]) : 0,
      0,
      Math.sign(best.r.fall[1]),
    ).addScaledVector(n, 0);
    const z0 = down.addScaledVector(n, -down.dot(n)).normalize();
    const x0 = n.clone().cross(z0);
    this.roof.position.copy(this.spot.roof);
    this.roof.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x0, n, z0));
    this.inside.position.copy(floor.point);
    const s = this.inside.getObjectByName('stain')!;
    const face = top.normal.y > 0 ? top.normal.clone().negate() : top.normal;
    s.position.copy(top.point).sub(floor.point).addScaledVector(face, 0.004);
    s.quaternion.setFromUnitVectors(UP, face);
    const light = world.plan.roomOf(LEAKS[room].room);
    for (const m of this.bucket.children as THREE.Mesh[])
      void world.materials.get(m.userData.material, { atlas: null, room: light }).then(q => {
        m.material = q;
      });
    this.drop.material = wet(light, float(0.5));
    this.pool.material = wet(light, float(0.12));
    this.inside.updateMatrixWorld(true);
    this.roof.updateMatrixWorld(true);
  }

  private offer(p: THREE.Vector3): Usable | null {
    const s = this.state;
    const { spot, world } = this;
    if (
      !s ||
      s[1] === FINISHED ||
      !spot ||
      world.doing.eye.y < spot.roof.y ||
      !world.fairly() ||
      world.carry.busy ||
      p.distanceTo(spot.roof) > NEAR ||
      world.ladder?.busyHere
    )
      return null;
    const has = world.carry.held === this.can;
    return {
      label: () => (has ? 'Spread roof tar on the leak' : 'Here is the leak. It takes roof tar'),
      reach: 2.6,
      use: () => {
        if (has) this.mend();
      },
    };
  }
  /** Takes the trowel out of the can and spreads the tar. */
  private mend() {
    const { world, spot, can, trowel, roof } = this;
    const hands = world.doing;
    const { carry } = world;
    if (!spot) return;
    const n = UP.clone().applyQuaternion(roof.quaternion);
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(hands.level);
    const away = n.clone().cross(right).normalize();
    const self = this;
    const stand = spot.roof.clone().addScaledVector(right, 0.46).addScaledVector(away, -0.12).addScaledVector(n, 0.012);
    this.busy = true;
    const turn = (a: number) => hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.95, a, 0)));
    const blade = new THREE.Vector3(0, -0.225, 0);
    const hold = (x: number, z: number, up: number, a: number, k = 1) => {
      const q = turn(a);
      hands.hold(
        spot.roof
          .clone()
          .addScaledVector(right, x)
          .addScaledVector(away, z)
          .addScaledVector(n, 0.012 + up)
          .sub(blade.clone().applyQuaternion(q)),
        q,
        k,
      );
    };
    const steps = function* (): Steps {
      yield* hands.over(0.6, k =>
        hands.hold(stand.clone().addScaledVector(n, 0.3 + 0.12 * (1 - smooth(k))), hands.level, smooth(k)),
      );
      carry.put({ point: stand, yaw: 0, parent: world.scene });
      can.root.quaternion.setFromUnitVectors(UP, n);
      can.root.updateMatrixWorld(true);
      can.state = 1;
      carry.look(can);
      carry.pose = null;
      trowel.state = 1;
      carry.look(trowel);
      hands.fetch(trowel);
      hold(0.2, 0, 0.16, 0, 0);
      yield* hands.over(0.4, k => hold(0.2 * (1 - smooth(k)), 0, 0.16 * (1 - smooth(k)), 0, smooth(k)));
      let beat = -1;
      yield* hands.over(SPREAD, k => {
        const a = k * Math.PI * 2 * 4.5;
        const r = 0.05 + 0.15 * k;
        const b = Math.floor(k * 9);
        hold(
          Math.sin(a) * r,
          Math.sin(a * 0.5 + 1) * r * 0.8,
          0.012 * Math.max(0, Math.sin(a * 2)),
          Math.cos(a) * 0.35,
        );
        self.k = smooth(k);
        if (b !== beat) {
          beat = b;
          world.sounds.play('lather', spot.roof, 0.6 + 0.1 * Math.random(), 1.4);
        }
      });
      yield* hands.over(0.35, k => hold(0.1 * k, 0, 0.2 * smooth(k), 0, 1 - 0.5 * smooth(k)));
      carry.put(null);
      carry.pose = null;
      can.state = 0;
      carry.look(can);
      carry.take(can);
      self.busy = false;
      const s = self.chores.state('leak')!;
      self.chores.work('leak', 1 - s[0]);
      world.sounds.play('chime', spot.roof, 1.5, 0.35);
    };
    hands.run(steps(), spot.roof, () => {
      this.busy = false;
      can.state = 0;
      carry.look(can);
    });
  }

  tick(dt: number, eye: { x: number; y: number; z: number }) {
    const { world, can } = this;
    const s = this.state;
    if (!s || !world.ladder) {
      show(world, this.inside, false);
      show(world, this.roof, false);
      this.wall.reach = -1e9;
      this.known = '';
      return;
    }
    const [, stage, room, tar] = s;
    const fixed = stage === FINISHED;
    const key = `${room}`;
    if (this.known !== key) {
      this.spot = null;
      this.find(room);
      if (!this.spot) return;
      this.known = key;
      this.k = +fixed;
      show(world, this.inside, false);
    }
    const home = TAR[tar];
    if (home && this.shelf !== tar) {
      this.shelf = tar;
      const on = below(world, home[0], home[1], home[2] + 0.12, 0.4);
      can.home.at.set(home[0], on?.point.y ?? home[2], -home[1]);
      can.home.turn.setFromAxisAngle(UP, THREE.MathUtils.degToRad(home[3]));
      if (!can.put && can.holder < 0 && can !== world.carry.held) world.carry.home(can);
    }
    if (!this.busy) this.k += (+fixed - this.k) * (1 - Math.exp(-dt * 4));
    const { k, spot } = this;
    const far = Math.hypot(eye.x - spot!.floor.x, eye.y - spot!.floor.y, eye.z - spot!.floor.z);
    const here = Math.hypot(eye.x - spot!.roof.x, eye.z - spot!.roof.z) < 45;
    show(world, this.roof, here && eye.y > 1);
    this.tar.scale.set(0.12 + 0.88 * k, 1, 0.12 + 0.88 * k);
    this.tar.visible = k > 0.01;
    this.patch.value = 0.62 * (1 - k);
    for (const { o, up, y } of this.flaps) {
      o.rotation.x = -up * (1 - Math.min(1, k * 1.6));
      o.position.y = y - 0.012 * Math.min(1, k * 1.6);
    }
    // The bucket goes when nobody looks, and comes the same way.
    const wants = !fixed;
    if (
      wants !== this.inside.visible &&
      (far > 7 || world.where !== (world.cfg.zone_of?.[LEAKS[room].room] ?? LEAKS[room].room))
    ) {
      show(world, this.inside, wants);
      this.wall.reach = wants ? 0.4 : -1e9;
    }
    this.stain.value = 0.34 * (fixed ? Math.max(0, 1 - this.dry) : 1);
    this.dry = fixed ? Math.min(1, this.dry + dt / 20) : 0;
    if (!this.inside.visible) return;
    const high = spot!.top.y - spot!.floor.y - 0.01;
    const last = Math.sqrt((2 * (high - LEVEL)) / G);
    this.drip += dt;
    const t = this.drip - EVERY;
    this.drop.visible = !fixed && (t >= 0 || this.drip > EVERY - 0.9);
    this.drop.scale.setScalar(t < 0 ? Math.max(0.05, (this.drip - EVERY + 0.9) / 0.9) : 1);
    this.drop.position.y = high - (t > 0 ? (G * t * t) / 2 : 0);

    if (t >= last) {
      this.drip = 0;
      if (!fixed && far < 16) world.sounds.play('plink', spot!.floor, 0.92 + Math.random() * 0.16, 1);
    }
  }
  private dry = 0;
  private shelf = -1;
}
