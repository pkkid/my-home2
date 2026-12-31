// The yearly service of the boiler: switch it off, take the cover plate off with a wrench, brush out the soot, and put everything back. One number says how far it is, so somebody else can go on.
// How often it comes back is in web/server/housework.ts. The boiler only sounds a little rough while it waits.
import * as THREE from 'three/webgpu';
import { FINISHED, WAITS } from '../../server/chores.ts';
import type { Chores } from '../chores';
import type { DoesConfig } from './scene';
import { calm, touch } from './controls';
import { toThree } from './coords';
import { Held } from './held';
import { moved } from './still';
import type { Usable, World } from './world';
import type { Work } from '../housework';
import { Scrub } from '../upkeep/scrub';

/** Steps: switched off, four nuts loose, cover open, soot gone, cover shut, four nuts tight, switched on. */
const OFF = 1;
const LOOSE = 5;
const OPENED = 6;
const CLEAN = 7;
const SHUT = 8;
const TIGHT = 12;
const RUNS = 13;
const NUT = 1.1;
const TURN = Math.PI / 3;
const PULLS = 3;
const SWING = 2.1;
const SOOT = 0.85;
const COLS = 20;
const ROWS = 16;
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const q0 = new THREE.Quaternion();
const q1 = new THREE.Quaternion(); // seconds for a nut, how far one pull of the wrench turns it and how many pulls a second, how far the cover opens, in radians, how much of the brushing counts before all of it is done, and into how many squares the soot is divided
interface Part {
  o: THREE.Object3D;
  rest: THREE.Quaternion;
  at: THREE.Vector3;
}

const hold = (what: string) => (touch ? what[0].toUpperCase() + what.slice(1) : `Hold to ${what}`); // a finger taps once
export class Boiler implements Work {
  private p: Record<string, Part> = {};
  private points: Record<string, THREE.Vector3> = {};
  private hold = new Held();
  private doing: { nut: number; t: number } | null = null;
  private swing = 0;
  private heat = 1;
  private flip = 0;
  private lately = 0;
  private on = true;
  private noise = 0;
  private pad: Scrub | null = null;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const got = world.boiler;
    if (!got) return;
    const { cfg, find } = got;
    for (const n of cfg.parts) {
      const o = find(n);
      this.p[n.split('/').pop()!] = { o, rest: o.quaternion.clone(), at: o.position.clone() };
    }
    for (const [n, v] of Object.entries((cfg as DoesConfig).points)) this.points[n] = toThree(v);
    if (this.p.soot) this.pad = this.soot(this.p.soot.o);
    world.offers.push((o, at) => this.offer(o, at));
    world.carry.hints.set('wrench', () => this.hint('wrench'));
    world.carry.hints.set('brush', () => this.hint('brush'));
  }
  /** The soot on the four vanes, and brushing it out with the eyes close to it. */
  private soot(o: THREE.Object3D) {
    o.updateWorldMatrix(true, true);
    const { world } = this;
    const size = new THREE.Box3().setFromObject(o, true);
    const mid = size.getCenter(new THREE.Vector3()).setX(size.min.x + 0.01);
    const wide = size.max.z - size.min.z + 0.01;
    const high = size.max.y - size.min.y;
    const p = new THREE.Vector3();
    const back = new THREE.Matrix4();
    const into = new THREE.Vector3(1, 0.22, -0.34).normalize();
    const turn = new THREE.Quaternion().setFromUnitVectors(X, into).multiply(q0.setFromAxisAngle(Z, Math.PI / 2)); // the hand stays to the lower right, out of the view
    const all: {
      mesh: THREE.Mesh;
      at: THREE.BufferAttribute;
      full: Float32Array;
      bare: Float32Array;
      cell: Uint16Array;
    }[] = [];
    o.traverse(q => {
      const mesh = q as THREE.Mesh;
      if (!mesh.isMesh) return;
      const old = mesh.geometry.getAttribute('position');
      const full = new Float32Array(old.count * 3);
      const bare = new Float32Array(old.count * 3);
      const cell = new Uint16Array(old.count);
      back.copy(mesh.matrixWorld).invert();
      for (let i = 0; i < old.count; i++) {
        // bare iron: the soot has drawn back into the vane it hangs on
        p.fromBufferAttribute(old, i).toArray(full, i * 3);
        p.applyMatrix4(mesh.matrixWorld);
        const x = THREE.MathUtils.clamp((p.z - mid.z) / wide + 0.5, 0, 0.999);
        const y = THREE.MathUtils.clamp(0.5 - (p.y - mid.y) / high, 0, 0.999);
        const vane = mid.z + (Math.round((p.z - mid.z) / 0.052 - 0.5) + 0.5) * 0.052;
        cell[i] = Math.floor(y * ROWS) * COLS + Math.floor(x * COLS);
        p.z = vane + (p.z - vane) * 0.2;
        p.x = Math.max(p.x, size.min.x + 0.0165);
        p.y = Math.max(p.y, size.min.y + 0.004);
        p.applyMatrix4(back).toArray(bare, i * 3);
      }
      const at = new THREE.BufferAttribute(full.slice(), 3);
      mesh.geometry.setAttribute('position', at);
      all.push({ mesh, at, full, bare, cell });
    });
    return new Scrub(world, {
      mid,
      right: new THREE.Vector3(0, 0, 1),
      up: Y,
      out: new THREE.Vector3(-1, 0, 0),
      wide,
      high,
      cols: COLS,
      rows: ROWS,
      pad: [0.022, 0.03],
      eye: mid.clone().add(new THREE.Vector3(-0.82, 0.24, -0.06)),
      kind: 'brush',
      seed: 9,
      does: 'Brush out the soot',
      done: 'Clean down to the iron',
      sound: 'brushing',
      hold: (at, gone, k) => {
        world.carry.pose = { at: at.clone().addScaledVector(into, 0.018 * Math.sin(gone * 45) - 0.21), turn, k };
      },
      wear: left => {
        for (const { mesh, at, full, bare, cell } of all) {
          const a = at.array as Float32Array;
          for (let i = 0; i < cell.length; i++) {
            const v = left[cell[i]];
            for (let k = i * 3; k < i * 3 + 3; k++) a[k] = bare[k] + (full[k] - bare[k]) * v;
          }
          at.needsUpdate = true;
          moved(mesh);
        }
      },
      told: (left, done) => this.go(done ? CLEAN : OPENED + (1 - left) * SOOT),
    });
  }
  /** How far the service is, as one of the steps above and the share of the next one, or -1. */
  private get far() {
    const s = this.chores.state('boiler');
    return !s
      ? -1
      : s[1] === FINISHED
        ? RUNS
        : s[1] === WAITS && s[0] < 0.01
          ? 0
          : THREE.MathUtils.clamp((1 - s[2]) * RUNS, 0, RUNS - 0.5);
  }
  private get step() {
    return Math.floor(this.far + 0.12);
  }
  private go(k: number) {
    const s = this.chores.state('boiler');
    if (s)
      this.chores.work('boiler', k >= RUNS ? 1 - s[0] : Math.min(0.97 - s[0], k / RUNS - s[0]), [[0, 1 - k / RUNS]]);
  }
  private hint(kind: string) {
    const { step } = this;
    if (step < 0 || step >= RUNS) return '';
    if (!step) return 'Switch the boiler off first';
    if (step < LOOSE) return kind === 'wrench' ? 'Loosen the four nuts of the cover' : '';
    if (step === LOOSE) return 'Open the cover of the boiler';
    if (step === OPENED)
      return kind === 'brush' ? 'Brush the soot out of the boiler' : 'Put it down. The brush hangs beside the boiler';
    if (step === CLEAN) return 'Close the cover of the boiler';
    if (step < TIGHT) return kind === 'wrench' ? 'Tighten the four nuts' : 'The nuts need the wrench';
    return 'Switch the boiler on';
  }

  private offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const {
      step,
      world,
      points: { plate, switch: knob },
    } = this;
    const { carry } = world;
    if (step < 0 || step >= RUNS || !plate || carry.busy) return null;
    const only = (text: string): Usable => ({ label: () => text, use: () => {} });
    const held = carry.held?.cfg.kind;
    if (at.distanceTo(knob) < 0.1) {
      if (step === 0)
        return {
          quick: true,
          label: () => 'Switch the boiler off',
          use: () => {
            this.click();
            this.go(OFF);
          },
        };
      if (step === OFF)
        return {
          quick: true,
          label: () => 'Switch the boiler on',
          use: () => {
            this.click();
            this.go(0);
          },
        };
      return step === TIGHT
        ? {
            quick: true,
            label: () => 'Switch the boiler on',
            use: () => {
              this.click();
              this.go(RUNS);
            },
          }
        : only('Not while the cover is loose');
    }
    const on = (n: string) => {
      for (let q = o; q; q = q.parent) if (q === this.p[n]?.o) return true;
      return false;
    };
    if (
      !on('cover') &&
      !on('soot') &&
      !on('ash') &&
      ![1, 2, 3, 4].some(k => on(`nut-${k}`)) &&
      !(at.distanceTo(plate) < 0.22 && at.x < plate.x + 0.26)
    )
      return null;
    if (!step) return only('Switch the boiler off first');
    const nuts = step < LOOSE || (step >= SHUT && step < TIGHT);
    if (nuts)
      return held === 'wrench'
        ? {
            label: () => (step < LOOSE ? hold('loosen the nut') : hold('tighten the nut')),
            use: () => {
              this.hold.begin();
              this.doing = { nut: step < LOOSE ? step : step - SHUT + 1, t: 0 };
            },
          }
        : only('This needs a wrench. One hangs in the garage, and more are in the red tray on the workbench');
    if (step === LOOSE)
      return {
        quick: true,
        label: () => 'Open the cover',
        use: () => {
          world.sounds.play('unlatch', plate, 0.8, 2);
          this.go(OPENED);
        },
      };
    if (step === OPENED)
      return held === 'brush'
        ? { label: () => 'Brush out the soot', use: () => this.pad?.open() }
        : only('Full of soot. The brush hangs beside the boiler');
    return step === CLEAN
      ? {
          quick: true,
          label: () => 'Close the cover',
          use: () => {
            world.sounds.play('latch', plate, 0.8, 2);
            this.go(SHUT);
          },
        }
      : only('Now switch it on');
  }
  private click() {
    this.world.sounds.play('breaker', this.points.switch, 1.5, 0.6);
  }

  /** The wrench on a nut, for as long as the visitor holds on. It turns the nut with every pull, left to loosen and right to tighten, and goes back for the next one. */
  private work(dt: number) {
    const {
      doing: d,
      world: { carry, sounds, eyes },
      points: { plate },
    } = this;
    if (!d) return;
    const { step } = this;
    const nut = this.p[`nut-${d.nut}`];
    const loosens = step < LOOSE;
    const still = loosens ? step === d.nut : step - SHUT + 1 === d.nut && step < TIGHT;
    const rest = () => {
      this.doing = null;
      carry.pose = null;
      nut.o.quaternion.copy(nut.rest);
      nut.o.position.copy(nut.at);
      nut.o.updateMatrixWorld(true);
    };
    if (!this.hold.on || carry.held?.cfg.kind !== 'wrench' || !still || eyes.position.distanceTo(plate) > 2.2) {
      rest();
      return;
    }
    d.t += dt;
    const come = Math.min(1, d.t / 0.25);
    // Around the way the visitor looks, more is to the right.
    const way = loosens ? -1 : 1;
    const pull = Math.floor(d.t * PULLS);
    const t = (d.t * PULLS) % 1;
    const k = THREE.MathUtils.smoothstep(t, 0, 0.68);
    const back = THREE.MathUtils.smoothstep(t, 0.72, 1);
    const out = Math.min(1, d.t / NUT);
    q1.setFromAxisAngle(X, way * TURN * (k - back - 0.5)).multiply(q0.setFromAxisAngle(Y, Math.PI / 2));
    nut.o.quaternion.copy(nut.rest).multiply(q0.setFromAxisAngle(X, way * TURN * (pull + k)));
    nut.o.position.copy(nut.at).x -= 0.006 * (loosens ? out : 1 - out);
    nut.o.updateMatrixWorld(true);
    const at = nut.o
      .getWorldPosition(new THREE.Vector3())
      .add(new THREE.Vector3(-0.012, 0, 0))
      .add(new THREE.Vector3(0, -0.12, 0).applyQuaternion(q1));
    carry.pose = { at, turn: q1.clone(), k: come };
    if (Math.floor(d.t * PULLS) !== Math.floor((d.t - dt) * PULLS)) sounds.play('ratchet', plate, 1);
    if (d.t > NUT) {
      rest();
      this.go(step + 1);
    }
  }

  tick(dt: number) {
    const {
      p,
      far,
      step,
      world,
      points: { plate, burner },
    } = this;
    if (step < 0 || !p.cover) return;
    this.work(dt);
    this.pad?.hear(step < OPENED ? 1 : step === OPENED ? THREE.MathUtils.clamp(1 - (far - OPENED) / SOOT, 0, 1) : 0);
    this.pad?.tick(dt);
    const off = step >= OFF && step < RUNS;
    const power = world.power.has('basement');
    const on = !off && power;
    const near = world.eyes.position.distanceTo(plate) < 12;
    if (on !== this.on) {
      this.on = on;
      if (on && near) {
        world.sounds.play('ignite', burner, 0.7, 0.9);
      }
    }
    const rough = step === 0;
    this.noise += dt;
    world.sounds.hold('boiler', 'burner', burner, on && near);
    if (on && near)
      world.sounds.tune(
        'boiler',
        burner,
        rough && !calm ? 0.93 + 0.05 * Math.sin(this.noise * 5) * Math.sin(this.noise * 1.7) : 1,
        rough ? 0.8 + 0.35 * Math.sin(this.noise * 9) * Math.sin(this.noise * 2.3) : 0.8,
      );
    const open = step >= OPENED && step < SHUT ? 1 : 0;
    const key = `${open}${step}${far.toFixed(3)}${on}${this.pad?.busy ? this.pad.mean.toFixed(2) : ''}`;
    this.swing += Math.sign(open - this.swing) * Math.min(Math.abs(open - this.swing), dt / 0.8);
    this.heat += ((on ? 1 : 0.12) - this.heat) * (1 - Math.exp(-dt * 0.7));
    this.flip += ((off ? 1 : 0) - this.flip) * Math.min(1, dt * 18);
    if (!near || (this.lately = key === this.seen ? this.lately - dt : 6) <= 0) return;
    this.seen = key;
    const put = (n: string, axis: THREE.Vector3, a: number) => {
      const q = p[n];
      q.o.quaternion.copy(q.rest).multiply(q0.setFromAxisAngle(axis, a));
      q.o.updateMatrixWorld(true);
    };
    const k = this.swing * this.swing * (3 - 2 * this.swing);
    put('cover', Y, SWING * k);
    put('switch', X, this.flip * 0.98);
    put('needle', Z, 1.9 - 2.5 * this.heat);
    const loose = step < OFF ? 0 : step < LOOSE ? step - 1 : step < SHUT ? 4 : step < TIGHT ? 4 : 0;
    const tight = step >= SHUT && step < TIGHT ? step - SHUT : 0;
    for (let i = 1; i <= 4; i++) p[`nut-${i}`].o.visible = !(i <= loose && i > tight) || this.doing?.nut === i;
    const left =
      step < OPENED
        ? 1
        : step === OPENED
          ? this.pad?.busy
            ? this.pad.mean
            : THREE.MathUtils.clamp(1 - (far - OPENED) / SOOT, 0, 1)
          : 0;
    for (const [n, v] of [
      ['soot', left],
      ['ash', step >= OPENED && step < SHUT ? 1 - left : 0],
    ] as const) {
      const { o } = p[n];
      o.visible = v > 0.02;
      if (n === 'ash') o.scale.set(1, Math.max(0.02, v), 1);
      o.updateMatrixWorld(true);
    }
  }
  private seen = '';
}
