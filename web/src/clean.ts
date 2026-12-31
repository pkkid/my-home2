// How clean the floors, the driveway, and the deck are: works out which parts of them a tool can reach, tells the list of chores, and shows a number in the corner to whoever cleans.
import * as THREE from 'three/webgpu';
import { AREAS, flat, inside, JOBS, type Area, type Job } from '../server/floors';
import type { Chores } from './chores';
import { around, FAR, free, headFits, lean, NEAR, SIDE, way } from './engine/sweep';
import { tsl } from './engine/tsl';
import type { Vacuum } from './engine/tools';
import type { Washer } from './engine/washer';
import type { World } from './engine/world';
const { length, positionGeometry, smoothstep, uniform, vec3 } = tsl;

const SLICE = 0.6;
const BUSY = 2.5;
const TALL = 1.7;
const BODY = 0.18;
const STAND = 0.1;
const WIDE = 1.3;
const FINE = 0.025;
const TURNS = 16; // milliseconds of every frame for the search, and more while somebody cleans. The size of a visitor, the raster of the spots to stand on, how far around a room they are looked for, the raster for the way of the head, and how many directions are tried

const MANY = 1500;
const GLOW = 0.3;
const FAINT = 0.3;
const SPOT = 0.075;
const SUNNY = 0.009; // the dust that is left glows for whoever holds the vacuum: in how many spots at most, how brightly, how much of that at the beginning, when it is everywhere, how large a spot is, in meters, and how bright the outline is by day

/** Soft spots of light just above the floor. */
function glints(bright: any, much: any) {
  const m: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  m.colorNode = vec3(1, 0.86, 0.62).mul(bright);
  m.opacityNode = smoothstep(1, 0, length(positionGeometry.xz.div(SPOT)))
    .pow(1.6)
    .mul(much);
  const o = new THREE.InstancedMesh(new THREE.PlaneGeometry(2 * SPOT, 2 * SPOT).rotateX(-Math.PI / 2), m, MANY);
  o.renderOrder = 1;
  o.count = 0;
  return o;
}

export class Clean {
  private corner = document.createElement('div');
  private said = '';
  private work: Record<Job, Generator<void, Uint8Array> | null> = { floors: null, drive: null, deck: null };
  private last = new Map<string, number>();
  private told: Record<Job, number> = { floors: -1, drive: -1, deck: -1 };
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.corner.id = 'cleaned';
    this.corner.hidden = true;
    document.body.append(this.corner);
    this.glints.name = 'dust-left';
    this.glints.visible = false;
    this.glints.frustumCulled = false;
    this.glints.userData.lively = true;
    world.scene.add(this.glints);
    for (const a of AREAS) chores.measure(a.id, () => this.share(a));
  }
  private share(a: Area) {
    const c = this.world.grime?.cuts[a.job];
    return c?.known ? c.part(a.label) : null;
  }

  /** What is left on a floor glows softly for whoever holds the vacuum, more so toward the end. Easy to see by day, and gentler at night. */
  private readonly shimmer: any = uniform(0);
  private readonly light: any = uniform(1);
  private glints = glints(this.light, this.shimmer);
  private due = 0;
  private beat = 0;
  private point(a: Area | null, dt: number, done = 0) {
    if (!a) {
      this.glints.visible = false;
      this.due = 0;
      return;
    }
    this.beat += dt;
    const l = this.world.putting.outline.light.value;
    this.light.value = 1.4 * l * Math.min(1, l / SUNNY) ** 0.3;
    this.shimmer.value =
      GLOW *
      THREE.MathUtils.lerp(FAINT, 1, done) *
      (matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 1 + 0.3 * Math.sin(this.beat * 2.2));
    if ((this.due -= dt) > 0) return;
    this.due = 0.4;
    const all = this.world.grime!.cuts.floors.missing(a.label, MANY);
    const m = new THREE.Matrix4();
    const [aside] = flat(0, 0, a.floor);
    all.forEach(([x, y], i) => {
      const wild = Math.abs(Math.sin(x * 127.1 + y * 311.7) * 43758.5) % 1;
      const s = 0.5 + 0.8 * wild * wild;
      this.glints.setMatrixAt(
        i,
        m.makeScale(s, 1, s).setPosition(x - aside + (wild - 0.5) * 0.06, a.floor + 0.022, -y),
      );
    });
    this.glints.count = all.length;
    this.glints.instanceMatrix.needsUpdate = true;
    this.glints.visible = !!all.length;
  }

  /** Areas this visitor cleaned a part of. They may finish one from the next room, through a doorway, or put the tool away in the same moment. */
  private helped = new Set<string>();
  tick(dt: number) {
    const { world } = this;
    const { grime, tool } = world;
    if (!grime) return;
    const t0 = performance.now();
    const most = tool ? BUSY : SLICE;
    for (const job of JOBS) {
      const cut = grime.cuts[job];
      if (cut.known || !world.tools.some(t => t.jobs.includes(job))) continue;
      const w = (this.work[job] ??= this.search(job));
      while (performance.now() - t0 < most) {
        const r = w.next();
        if (r.done) {
          cut.counts(r.value);
          this.work[job] = null;
          break;
        }
      }
      break;
    }
    let text = '';
    for (const a of AREAS) {
      const share = this.share(a);
      const cut = grime.cuts[a.job];
      if (share === null) continue;
      const was = this.last.get(a.id) ?? share;
      const mine = tool?.job === a.job && cut.told === this.told[a.job];
      this.last.set(a.id, share);
      if (mine && share > was) {
        this.helped.add(a.id);
        this.chores.work(a.id, share - was);
        if (was < 1 && share >= 1)
          world.sounds.play('chime', tool!.meshes[0].getWorldPosition(new THREE.Vector3()), 1.5, 0.35);
      }
      if (
        share >= 1 &&
        !cut.finished(a.label) &&
        (this.helped.has(a.id) || (mine && (!a.zone || a.zone === world.where) && tool!.works && tool!.done > 0))
      ) {
        this.helped.delete(a.id);
        cut.finish(a.label);
        world.finished(a.job, a.label);
      } // what was missed fades away, too, for everybody
    }
    for (const job of JOBS) this.told[job] = grime.cuts[job].told;
    const a = tool && AREAS.find(a => a.job === tool.job && (!a.zone || a.zone === world.where));
    const s = a ? this.share(a) : null;
    if (a && s !== null)
      text = `${s < 1 ? Math.floor(s * 100) : 100}% ${a.job === 'drive' ? 'washed' : a.job === 'deck' ? 'of the deck washed' : 'vacuumed'}`;
    this.point(a && a.job === 'floors' && s !== null && s < 1 ? a : null, dt, s ?? 0);
    if (text !== this.said) {
      this.said = text;
      this.corner.hidden = !text;
      if (text) this.corner.textContent = text;
    }
  }

  /** Marks every small square that a tool can get to with the number of its area, a few squares at a time. On a floor that is where the head of the vacuum really gets to
   *  from a spot where a visitor can stand, by the same rule that moves it in their hand (sweep.ts). */
  private *search(job: Job): Generator<void, Uint8Array> {
    const { world } = this;
    const cut = world.grime!.cuts[job];
    const { nx, ny, cell } = cut.raster;
    const out = new Uint8Array(nx * ny);
    const [x0, y0] = cut.area;
    const vacuum = world.tools.find((t): t is Vacuum => t.job === 'floors' && 'long' in t);
    for (const a of AREAS.filter(a => a.job === job)) {
      const [ax, ay, bx, by] = a.box;
      const squares: [number, number, number][] = [];
      for (let y = Math.floor((ay - y0) / cell) * cell + y0 + cell / 2; y < by; y += cell)
        for (let x = Math.floor((ax - x0) / cell) * cell + x0 + cell / 2; x < bx; x += cell)
          if (!a.plan || inside(a.plan, x, y)) {
            const [u, v] = flat(x, y, a.floor);
            squares.push([x, y, Math.floor((v - y0) / cell) * nx + Math.floor((u - x0) / cell)]);
          }
      if (job === 'deck') {
        const washer = world.tools.find((t): t is Washer => 'wets' in t);
        for (const [x, y, q] of squares) {
          if (!washer || washer.wets(x, y)) out[q] = a.label;
          yield;
        }
        continue;
      }
      if (job === 'drive' || !vacuum) {
        for (const [, , q] of squares) out[q] = a.label;
        yield;
        continue;
      }
      const y = a.floor;
      const solids = around(
        world.solids.filter(s => !s.object || s.reach < 1.6),
        new THREE.Box3(
          new THREE.Vector3(ax - WIDE, y + 0.03, -by - WIDE),
          new THREE.Vector3(bx + WIDE, y + TALL, -ay + WIDE),
        ),
        vacuum.own,
      );
      // Where a visitor can stand, and of that only the largest part, because nobody gets into a gap behind the furniture or out through a wall
      const w = Math.ceil((bx - ax + 2 * WIDE) / STAND);
      const h = Math.ceil((by - ay + 2 * WIDE) / STAND);
      const px = (i: number) => ax - WIDE + (i % w) * STAND;
      const pz = (i: number) => -(ay - WIDE + Math.floor(i / w) * STAND);
      const part = new Int32Array(w * h).fill(-1);
      for (let i = 0; i < w * h; i++) {
        if (free(solids, px(i), y, pz(i), BODY, 0.3, TALL)) part[i] = 0;
        if (i % 4 === 0) yield;
      }
      let parts = 0;
      let best = 0;
      let most = 0;
      for (let i = 0; i < w * h; i++) {
        if (part[i]) continue;
        const all = [i];
        part[i] = ++parts;
        for (let k = 0; k < all.length; k++) {
          const j = all[k];
          const x = j % w;
          for (const n of [x ? j - 1 : -1, x < w - 1 ? j + 1 : -1, j - w, j + w])
            if (n >= 0 && n < w * h && !part[n]) {
              part[n] = parts;
              all.push(n);
            }
        }
        const inner = all.filter(j => px(j) > ax && px(j) < bx && -pz(j) > ay && -pz(j) < by).length;
        if (inner > most) {
          most = inner;
          best = parts;
        }
      }
      yield;
      const fit = new Map<number, boolean>();
      const fits = (x: number, z: number) => {
        const k = Math.round((x - ax + 2) / FINE) * 4096 + Math.round((z + by + 2) / FINE);
        let ok = fit.get(k);
        if (ok === undefined) fit.set(k, (ok = headFits(solids, x, y, z)));
        return ok;
      };
      const feet = new THREE.Vector3();
      const head = new THREE.Vector3();
      for (const [x, sy, q] of squares) {
        yield;
        const z = -sy;
        if (!headFits(solids, x, y, z)) continue;
        head.set(x, y, z);
        search: for (const reach of [0.95, FAR, NEAR])
          for (let k = 0; k < TURNS; k++) {
            // The spot from which the head is right here when it points this way
            const yaw = (k / TURNS) * 2 * Math.PI;
            const s = Math.sin(yaw);
            const c = Math.cos(yaw);
            feet.set(x + s * reach - c * SIDE, y, z + c * reach + s * SIDE);
            const i = Math.round((feet.x - ax + WIDE) / STAND);
            const j = Math.round((-feet.z - ay + WIDE) / STAND);
            if (i < 0 || j < 0 || i >= w || j >= h || part[j * w + i] !== best) continue;
            yield;
            if (!way(feet, yaw, reach, fits)) continue;
            yield;
            if (lean(solids, feet, yaw, reach, head, vacuum.long)) {
              out[q] = a.label;
              break search;
            }
          }
      }
    }
    return out;
  }
}
