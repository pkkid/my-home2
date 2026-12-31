// What the yard sounds like, and what of it gets into the house: a bird now and then, crickets at night, and a very light breeze in the leaves.
// Nothing here repeats in a way that anybody could notice: birds and crickets are single calls that come when they like.
import * as THREE from 'three/webgpu';
import type { Heard } from './hearing';
import type { SoundName, Sounds } from './sound';

/** How often each bird is heard, early and by day, and how many calls it makes from one branch. */
const BIRDS: [SoundName, number, number, number][] = [
  ['robin', 5, 2, 3],
  ['cardinal', 3, 2, 2],
  ['sparrow', 2, 2, 2],
  ['whitethroat', 2, 1, 2],
  ['chickadee', 1.5, 2, 2],
  ['dove', 2, 1, 1],
  ['jay', 0.3, 1, 3],
];
const between = (a: number, b: number) => a + Math.random() * (b - a);
interface Singer {
  name: SoundName;
  at: THREE.Vector3;
  left: number;
  next: number;
  rate: number;
}

export class Outdoors {
  private wait = between(3, 7);
  private singer: Singer | null = null;
  private before = '';
  private crickets: { at: THREE.Vector3; next: number; rate: number }[] = [];
  private clock = 0;
  private swell = 1;
  private to = 1;
  private turn = 0;
  /** trunks: where trees stand, as x, y, ground, and radius in house coordinates. */
  constructor(
    private sounds: Sounds,
    private trunks: number[][],
    private inside: (p: THREE.Vector3) => boolean,
  ) {}

  /** A few times a second. from: what arrives here from outdoors. when: the time of day. ground: the height of the ground. */
  tick(dt: number, ear: THREE.Vector3, from: Heard, when: 'early' | 'day' | 'night', still: boolean) {
    const { sounds } = this;
    if (!sounds.awake) return;
    const shown = !document.hidden;
    const near = 1 / (1 + from.far / 6);
    const veil = { loud: from.loud * near, clear: from.clear * near ** 0.3 };
    const night = when === 'night';
    if ((this.turn -= dt) < 0) {
      this.turn = between(3, 8);
      this.to = still ? 0.6 : between(0.35, 1.25);
    }
    this.swell += (this.to - this.swell) * Math.min(1, dt * 0.5);
    const bed = (id: string, name: SoundName, loud: number) => {
      const on = shown && loud * veil.loud > 0.02;
      sounds.hold(id, name, null, on, veil);
      if (on) {
        sounds.tune(id, null, 1, loud, 1.2);
        sounds.cover(id, veil);
      }
    };
    bed('breeze', 'breeze', this.swell * (night ? 0.6 : 1));
    bed('crickets', 'crickets', night ? 0.85 + 0.2 * this.swell : 0);
    if (!shown || veil.loud < 0.02) return;
    this.clock += dt;
    if (night) {
      this.singer = null;
      this.chirp(ear, veil);
    } else this.sing(dt, ear, veil, when);
  }
  private sing(dt: number, ear: THREE.Vector3, veil: { loud: number; clear: number }, when: 'early' | 'day') {
    const s = this.singer;
    if (s) {
      if ((s.next -= dt) > 0) return;
      this.sounds.play(s.name, s.at, s.rate * between(0.985, 1.015), between(0.75, 1.1), veil);
      s.next = between(5, 10);
      if (!--s.left) {
        this.singer = null;
        this.wait = when === 'early' ? between(5, 17) : between(14, 45);
      }
      return;
    }
    if ((this.wait -= dt) > 0) return;
    const k = when === 'early' ? 1 : 2;
    const all = BIRDS.filter(b => b[0] !== this.before);
    let r = Math.random() * all.reduce((n, b) => n + (b[k] as number), 0);
    const bird = all.find(b => (r -= b[k] as number) < 0) ?? all[0];
    this.before = bird[0];
    // From a real tree, not too close
    const trees = this.trunks.filter(([x, y]) => {
      const d = Math.hypot(x - ear.x, y + ear.z);
      return d > 9 && d < 38;
    });
    const t = trees[Math.floor(Math.random() * trees.length)];
    const a = Math.random() * 2 * Math.PI;
    const at = t
      ? new THREE.Vector3(t[0], t[2] + between(5, 9), -t[1])
      : new THREE.Vector3(ear.x + Math.cos(a) * 20, ear.y + 6, ear.z + Math.sin(a) * 20);
    this.singer = {
      name: bird[0],
      at,
      left: 1 + Math.floor(Math.random() * bird[3]),
      next: 0,
      rate: between(0.96, 1.04),
    };
  }
  /** A few crickets close by. Each one falls silent when somebody comes near. */
  private chirp(ear: THREE.Vector3, veil: { loud: number; clear: number }) {
    this.crickets = this.crickets.filter(c => Math.hypot(c.at.x - ear.x, c.at.z - ear.z) < 26);
    for (let k = 0; k < 6 && this.crickets.length < 3; k++) {
      const a = Math.random() * 2 * Math.PI;
      const d = between(8, 20);
      const at = new THREE.Vector3(ear.x + Math.cos(a) * d, ear.y - 1.5, ear.z + Math.sin(a) * d);
      if (!this.inside(at)) this.crickets.push({ at, next: this.clock + between(0.5, 6), rate: between(0.93, 1.12) });
    }
    for (const c of this.crickets) {
      if (this.clock < c.next) continue;
      if (Math.hypot(c.at.x - ear.x, c.at.z - ear.z) < 3.5) {
        c.next = this.clock + between(6, 12);
        continue;
      }
      this.sounds.play('cricket', c.at, c.rate * between(0.99, 1.01), between(0.7, 1.1), veil);
      c.next = this.clock + (Math.random() < 0.2 ? between(5, 11) : between(1.5, 3.2));
    }
  }
}
