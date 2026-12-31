// Cleaning the windows and mirrors, and wiping the kitchen counters. Each press is one pass with the cloth, and one pass is always enough (owner).
// The panes of one window are cleaned together. A room with several windows has one number for all of them, so everybody sees about the same, whichever was cleaned.
import * as THREE from 'three/webgpu';
import { COUNTERS, LEFT, MIRRORS, WINDOWS } from '../../server/housework.ts';
import type { Chores } from '../chores';
import type { Usable, World } from '../engine/world';
import { Cloth, Film, type Kind } from './film';
import type { Work } from './index';
import { Several } from './task';

const FAR = 2.35;
const EVERY = 0.7;
const FRAME = 0.1; // from how far one can wipe, in meters, seconds between two looks at the light, and how far apart two panes of the same window are at most, in meters
/** The panes that can be reached from inside, by the beginning of their names, in the order of WINDOWS. */
const PANES = [
  /^dining-window\/pane/,
  /^nook-casements\/pane/,
  /^living:living-window-.*-pane/,
  /^family-slider\/pane-right/,
  /^office-window\/pane/,
  /^primary-window\/pane/,
  /^bedroom-a-window\/pane/,
  /^bedroom-b-window\/pane/,
];
/** The counters, in the axes of the house: x and y from and to. */
const STONE = [
  [1.86, 5.575, 3.62, 6.16],
  [3.62, 5.575, 5.58, 6.16],
  [2.77, 3.5, 3.43, 4.055],
];
const TOP = 0.914;

/** Puts a pane to the others of its window. */
function together(all: THREE.Mesh[][], m: THREE.Mesh | null) {
  const box = new THREE.Box3().setFromObject(m!).expandByScalar(FRAME);
  const near = all.find(w => w.some(q => box.intersectsBox(new THREE.Box3().setFromObject(q))));
  if (near) near.push(m!);
  else all.push([m!]);
  return all;
}

interface Group {
  task: Several;
  i: number;
  films: Film[];
  say: string;
}
export class Wiping implements Work {
  private groups: Group[] = [];
  private cloth: Cloth;
  private since = 0;
  private todo: (() => void)[] = [];
  private busy: Film | null = null;
  constructor(
    private world: World,
    chores: Chores,
  ) {
    this.cloth = new Cloth(world);
    const task = {
      windows: new Several(chores, 'windows'),
      mirrors: new Several(chores, 'mirrors'),
      counters: new Several(chores, 'counters'),
    };
    const mesh = (n: string) => {
      const o = world.objects.get(n);
      let m: THREE.Mesh | null = null;
      o?.traverse(q => {
        if (!m && (q as any).isMesh) m = q as THREE.Mesh;
      });
      return m as THREE.Mesh | null;
    };
    const add = (t: Several, i: number, say: string, kind: Kind, list: () => Film[]) => {
      const g: Group = { task: t, i, films: [], say };
      this.groups.push(g);
      this.todo.push(() => {
        g.films = list().filter(f => f.there);
        if (kind !== 'counter')
          for (const f of g.films) {
            world.aimAt(f.mesh, () => null);
            world.picker.skip.add(f.mesh);
          }
      });
    };
    WINDOWS.forEach((zone, i) =>
      add(task.windows, i, 'window', 'window', () =>
        [...world.objects.keys()]
          .filter(n => PANES[i].test(n))
          .sort()
          .map(mesh)
          .filter(m => m)
          .reduce<THREE.Mesh[][]>(together, [])
          .map((panes, k) => new Film(world, panes, 'window', zone, i * 5 + k)),
      ),
    );
    MIRRORS.forEach((item, i) =>
      add(task.mirrors, i, 'mirror', 'mirror', () => {
        const m = mesh(`${item}/mirror`);
        const at = m && new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3());
        const zone = at && this.beside(m!, at);
        return m && zone ? [new Film(world, m, 'mirror', zone, 40 + i)] : [];
      }),
    );
    STONE.slice(0, COUNTERS).forEach(([x0, y0, x1, y1], i) =>
      add(task.counters, i, 'counter', 'counter', () =>
        (world.kept.get('kitchen')?.meshes ?? [])
          .filter(m => (m.material as THREE.Material).userData?.id === 'granite-gold-speck')
          .map(
            m =>
              new Film(
                world,
                m,
                'counter',
                'kitchen',
                60 + i,
                new THREE.Box3(new THREE.Vector3(x0, TOP - 0.004, -y1), new THREE.Vector3(x1, TOP + 0.004, -y0)),
              ),
          ),
      ),
    );
    world.offers.push((o, at) => this.offer(o, at));
  }
  /** The room that a mirror hangs in. It is flat on the wall, so its middle may already count as the next room. */
  private beside(m: THREE.Mesh, at: THREE.Vector3) {
    const out = new THREE.Vector3()
      .fromBufferAttribute(m.geometry.getAttribute('normal') as any, 0)
      .transformDirection(m.matrixWorld);
    return this.world.plan.zoneAt(at.clone().addScaledVector(out, 0.3));
  }

  private offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry, doing } = world;
    if (carry.busy || !o) return null;
    const stone = Math.abs(at.y - TOP) < 0.01;
    for (const g of this.groups)
      for (const f of g.films) {
        if (f.level <= LEFT || !(f.mesh === o || (stone && f.kind === 'counter' && f.holds(at)))) continue;
        const { eye } = doing;
        if (eye.clone().sub(at).dot(f.out) < 0.05 || eye.distanceTo(at) > FAR) return null;
        if (carry.held) return null;
        return {
          reach: FAR,
          label: () => (f.kind === 'counter' ? 'Wipe the counter' : `Clean the ${g.say}`),
          use: () => this.wipe(g, f, at),
        };
      }
    return null;
  }
  private wipe(g: Group, f: Film, at: THREE.Vector3) {
    this.busy = f;
    const end = () => {
      this.busy = null;
      this.cloth.show(false);
      f.show(f.level);
    };
    const self = this;
    this.world.doing.run(
      (function* () {
        yield* f.wipe(self.cloth, 0, () => {
          const mean = g.films.reduce((s, q) => s + q.level, 0) / g.films.length;
          if (g.films.every(q => q.level <= LEFT)) {
            for (const q of g.films) q.show(0);
            g.task.done(g.i);
          } else g.task.part(g.i, mean);
        });
        end();
      })(),
      at.clone(),
      end,
    );
  }

  tick(dt: number, eye: { x: number; y: number; z: number }) {
    this.todo.shift()?.();
    this.since += dt;
    const look = this.since > EVERY;
    if (look) {
      this.since = 0;
      for (const g of this.groups) if (g.i === 0) g.task.settle();
    }
    for (const g of this.groups) {
      const { films } = g;
      if (!films.length || films.includes(this.busy!)) continue;
      const much = g.task.much(g.i);
      const mean = films.reduce((s, f) => s + f.level, 0) / films.length;
      if (much > mean + 0.002) for (const f of films) f.show(Math.min(1, f.level + much - mean));
      else if (much < mean - 0.01) {
        let over = (mean - much) * films.length;
        for (const f of films) {
          const by = Math.min(f.level, over);
          if (by) {
            f.show(f.level - by);
            over -= by;
          }
        }
      }
      for (const f of films)
        if (f.kind !== 'counter') {
          if (f.level > LEFT) this.world.picker.skip.delete(f.mesh);
          else this.world.picker.skip.add(f.mesh);
        }
      if (look)
        for (const f of films)
          if (
            f.mesh.visible &&
            Math.hypot(f.mesh.userData.spot.box.min.x - eye.x, f.mesh.userData.spot.box.min.z - eye.z) < 9
          )
            f.lit();
    }
  }
}
