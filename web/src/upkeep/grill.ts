// The grates of the grill get a crust from cooking. The wire brush that hangs at the front of the grill takes it off where the visitor moves it (scrub.ts).
import * as THREE from 'three/webgpu';
import { BEGUN, FINISHED } from '../../server/chores.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import type { Steps } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { Scrub } from './scrub';
import { at, box, carried, dice, settle, Shapes, show, turned, wire } from '../yard/shapes';

const LID = 'grill/grill';
const HALF = 0.3;
const DEEP = [-0.24, 0.24];
const STRIPS = 6;
const BARS = 38;
const COLS = 20;
const ROWS = 16; // half the width of the grates, how deep they are, into how many shapes the crust is divided, how many bars there are, and into how many squares
/** One crumb or a short piece of crust on a bar: its points, its middle, and the square it lies in. */
interface Bit {
  from: number;
  to: number;
  x: number;
  z: number;
  cell: number;
  now: number;
}

export class Grill implements Work {
  private crust = new THREE.Group();
  private strips: { mesh: THREE.Mesh; was: Float32Array; bits: Bit[] }[] = [];
  private pad: Scrub | null = null;
  private brush!: Thing;
  private at: THREE.Vector3 | null = null;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const home = world.cfg.placed?.grill;
    const patty = world.cfg.does?.find((d: any) => d.points?.patty)?.points.patty;
    if (!home || !patty) return;
    const { crust } = this;
    const room = world.plan.outside;
    const rnd = dice(71);
    crust.position.copy(toThree([home[0], home[1], patty[2]]));
    crust.rotation.y = THREE.MathUtils.degToRad(home[3]);
    this.at = crust.position.clone();
    for (let i = 0; i < STRIPS; i++) {
      const s = new Shapes();
      const bits: Bit[] = [];
      const x0 = -HALF + (i * 2 * HALF) / STRIPS;
      const wide = (2 * HALF) / STRIPS;
      const put = (g: THREE.BufferGeometry, x: number, y: number, z: number, turn = 0) => {
        if (g.index) g = g.toNonIndexed();
        const from = bits.at(-1)?.to ?? 0;
        const inside = (v: number, n: number) => Math.min(n - 1, Math.max(0, Math.floor(v * n)));
        s.add('soot-black', g, at(x, y, z, 0, turn, 0));
        bits.push({
          from,
          to: from + g.getAttribute('position').count,
          x,
          z,
          cell: inside((z - DEEP[0]) / (DEEP[1] - DEEP[0]), ROWS) * COLS + inside((x + HALF) / (2 * HALF), COLS),
          now: 1,
        });
      };
      for (let n = 0; n < 44; n++) {
        const r = 0.003 + 0.008 * rnd() ** 2;
        const bar = (Math.round(((x0 + rnd() * wide + HALF) / (2 * HALF)) * (BARS - 1)) / (BARS - 1)) * 2 * HALF - HALF;
        const z = -(DEEP[0] + 0.02 + rnd() * (DEEP[1] - DEEP[0] - 0.04));
        const g = new THREE.IcosahedronGeometry(r, 1);
        const p = g.getAttribute('position');
        for (let v = 0; v < p.count; v++) {
          const q = 0.75 + 0.5 * Math.abs(Math.sin(p.getX(v) * 900 + n) * Math.cos(p.getZ(v) * 700 + n));
          p.setXYZ(v, p.getX(v) * q * 0.8, p.getY(v) * 0.55 * q, p.getZ(v) * q * 1.7);
        }
        g.computeVertexNormals();
        put(g, bar, r * 0.2, z, rnd() * 0.5);
      }
      for (let n = 0; n < BARS; n++) {
        const x = -HALF + (2 * HALF * n) / (BARS - 1);
        if (x < x0 || x >= x0 + wide) continue;
        for (let z = DEEP[0]; z < DEEP[1]; ) {
          const long = 0.018 + rnd() * 0.022;
          const stop = Math.min(DEEP[1], z + long);
          if (rnd() < 0.8) put(box(0.0095, 0.0032, stop - z), x, -0.0004, -(z + stop) / 2);
          z = stop + (rnd() < 0.2 ? rnd() * 0.02 : 0);
        }
      }
      const g = s.group(`grill-crust-${i}`);
      const mesh = g.children[0] as THREE.Mesh;
      this.strips.push({ mesh, was: (mesh.geometry.getAttribute('position').array as Float32Array).slice(), bits });
      crust.add(g);
    }
    settle(world, crust, room);
    // A wooden handle with a loop, and a block of steel wire. Its face looks to the visitor when it hangs, and down when it scrubs.
    const b = new Shapes()
      .add(
        'wood-tan-natural',
        turned(
          [
            [0, -0.095],
            [0.008, -0.093],
            [0.0105, -0.06],
            [0.0125, 0],
            [0.0135, 0.07],
            [0.0115, 0.125],
            [0.007, 0.137],
            [0, 0.139],
          ],
          16,
        ),
      )
      .add('wood-tan-natural', box(0.062, 0.1, 0.014), at(0, -0.138, 0.004))
      .add(
        'leather-black',
        wire(
          [
            [-0.004, 0.13, 0],
            [-0.011, 0.152, 0],
            [0, 0.17, 0],
            [0.011, 0.152, 0],
            [0.004, 0.13, 0],
          ],
          0.0016,
          6,
        ),
      );
    const r2 = dice(3);
    for (let x = -4; x <= 4; x++)
      for (let y = -7; y <= 7; y++)
        b.add(
          'metal-zinc-gray',
          new THREE.CylinderGeometry(0.0011, 0.0016, 0.019, 4),
          at(
            x * 0.0064 + (r2() - 0.5) * 0.002,
            -0.138 + y * 0.0062,
            0.02,
            Math.PI / 2 + (r2() - 0.5) * 0.2,
            0,
            (r2() - 0.5) * 0.2,
          ),
        );
    const hook = [home[0] - 0.257, home[1] + 0.4415, home[2] + 0.834 - 0.168];
    this.brush = carried(
      world,
      {
        item: 'grill-brush',
        kind: 'scraper',
        say: 'grill brush',
        room: 'deck',
        at: hook,
        turn: home[3],
        height: 0.3,
        grip: [-0.016, 0, 0.02],
      },
      [b.group('grill-brush')],
    );
    this.pad = this.surface();
    world.offers.push((o, p) => this.offer(o, p));
    world.carry.hints.set('scraper', () => (this.due && !world.carry.busy ? 'Scrub the grate of the grill' : ''));
  }
  private get due() {
    const s = this.chores.state('grill');
    return !!s && !this.chores.tour && s[1] !== FINISHED;
  }
  private get lid() {
    return this.world.openings.find(o => o.cfg.id === LID);
  }

  private offer(_: THREE.Object3D | null, p: THREE.Vector3): Usable | null {
    const { world, brush, at: mid } = this;
    const { carry } = world;
    if (
      !mid ||
      carry.held !== brush ||
      carry.busy ||
      Math.hypot(p.x - mid.x, p.z - mid.z) > 0.5 ||
      Math.abs(p.y - mid.y) > 0.6
    )
      return null;
    if (!this.due) return { label: () => 'The grate is clean', use: () => {} };
    return world.cook.cooking
      ? { label: () => 'Not while something is on the grill', use: () => {} }
      : { label: () => 'Scrub the grate', reach: 2.2, use: () => this.scrub() };
  }
  /** The eyes go over the grate, and the visitor moves the brush. */
  private scrub() {
    const { world, lid } = this;
    const self = this;
    const open = () => self.pad?.open();
    if (!lid || lid.t > 0.9) {
      open();
      return;
    }
    lid.target = 1;
    world.doing.run(
      (function* (): Steps {
        yield* world.doing.over(0.85);
        open();
      })(),
      this.at!,
      () => {},
    );
  }
  private surface(): Scrub {
    const { world, crust, chores } = this;
    const mid = this.at!;
    const axis = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).applyQuaternion(crust.quaternion);
    const up = axis(0, 0, -1);
    const face = new THREE.Vector3(0, -0.138, 0.03);
    const yaw = Math.atan2(-up.x, -up.z);
    const turn = new THREE.Quaternion().setFromEuler(new THREE.Euler(1.18, yaw, 0, 'YXZ'));
    return new Scrub(world, {
      mid,
      right: axis(1, 0, 0),
      up,
      out: new THREE.Vector3(0, 1, 0),
      wide: 2 * HALF,
      high: DEEP[1] - DEEP[0],
      cols: COLS,
      rows: ROWS,
      pad: [0.05, 0.065],
      eye: mid
        .clone()
        .addScaledVector(up, -0.3)
        .setY(mid.y + 0.62),
      kind: 'scraper',
      seed: 4,
      does: 'Scrub the grate',
      done: 'As good as new',
      sound: 'brushing',
      beat: 'scrape',
      hold: (p, _, k) =>
        world.doing.hold(
          p
            .clone()
            .setY(p.y + 0.006)
            .sub(face.clone().sub(this.brush.grip).applyQuaternion(turn)),
          turn,
          k,
        ),
      wear: left => this.wear(left),
      told: (left, all) => {
        const s = chores.state('grill');
        if (s) chores.work('grill', all ? 1 - s[0] : Math.max(0, Math.min(0.97, 1 - left) - s[0]));
        if (all) world.sounds.play('clink', mid, 0.7, 0.5);
      },
    });
  }
  /** Every bit of the crust gets smaller with what is left in its square, until it is gone. */
  private wear(left: Float32Array) {
    for (const { mesh, was, bits } of this.strips) {
      const at = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
      const a = at.array as Float32Array;
      let any = false;
      for (const b of bits) {
        const v = left[b.cell];
        if (v === b.now) continue;
        b.now = v;
        any = true;
        const k = v ** 0.6;
        for (let i = b.from * 3; i < b.to * 3; i += 3) {
          a[i] = b.x + (was[i] - b.x) * k;
          a[i + 1] = -0.002 + (was[i + 1] + 0.002) * k;
          a[i + 2] = b.z + (was[i + 2] - b.z) * k;
        }
      }
      if (any) at.needsUpdate = true;
    }
  }
  tick(dt: number) {
    if (!this.at) return;
    const { due, lid, pad } = this;
    const s = this.chores.state('grill');
    const busy = !!pad?.busy;
    pad?.hear(!s || !due ? 0 : s[1] === BEGUN ? 1 - s[0] : 1);
    pad?.tick(dt);
    show(this.world, this.crust, (due || busy) && !!lid && lid.t > 0);
  }
}
