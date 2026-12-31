// The wardrobe of the character: opening their own closet shows the outfits hanging there. Everybody in the house sees what is worn.
import * as THREE from 'three/webgpu';
import { touch } from './engine/controls';
import type { Player } from './engine/player';
import type { Together } from './engine/together';
import type { World } from './engine/world';
import { PEOPLE } from './engine/people';

/** Whose closet is which, by the number of the character. All others can be opened too, but offer nothing. */
const CLOSETS = ['closet-primary-front', 'closet-primary-back', 'closet-bedroom-a', 'closet-bedroom-b'];
const NEAR = 1.5; // how close to the closet, in meters

export class Closet {
  private box = document.createElement('div');
  private name = document.createElement('p');
  private row = document.createElement('div');
  private who = -1;
  private open = false;
  private names: string[] = [];
  private marked = -1;
  private way = new THREE.Vector3();
  constructor(
    private world: World,
    private player: Player,
    private link: Together | null,
  ) {
    this.box.id = 'closet';
    this.box.hidden = true;
    this.box.append(this.row, this.name);
    document.getElementById('words')!.append(this.box);
  }

  private get me() {
    return this.link?.on && this.link.who >= 0 ? this.link.who : this.world.who;
  }
  /** Whether the visitor stands in front of an open closet of their own, and looks at it. */
  private get here() {
    const { player, world } = this;
    const own = CLOSETS[this.me];
    if (!own || player.seated || player.posture) return false;
    const p = player.camera.position;
    const x = p.x;
    const y = -p.z;
    const z = p.y;
    const w = player.camera.getWorldDirection(this.way);
    return world.openings.some(o => {
      if (o.cfg.into !== own || o.t < 0.5) return false;
      const b = world.cfg.zones[own]?.bounds;
      if (!b || z < b[0][2] || z > b[1][2]) return false;
      const dx = Math.max(b[0][0] - x, 0, x - b[1][0]);
      const dy = Math.max(b[0][1] - y, 0, y - b[1][1]);
      const to = [(b[0][0] + b[1][0]) / 2 - x, (b[0][1] + b[1][1]) / 2 - y];
      return (
        Math.hypot(dx, dy) < NEAR && to[0] * w.x - to[1] * w.z > 0.5 * Math.hypot(to[0], to[1]) * Math.hypot(w.x, w.z)
      );
    });
  }

  /** What the second key does here. */
  get action() {
    return this.open && this.names.length
      ? {
          label: 'Next outfit',
          use: () => {
            this.wear((this.world.crowd.wears[this.me] + 1) % this.names.length);
          },
        }
      : null;
  }
  /** The keys 1 to 8. Returns whether it was one for the closet. */
  key(code: string) {
    const n = /^Digit([1-9])$/.exec(code);
    if (!n || !this.open || !this.names[+n[1] - 1]) return false;
    this.wear(+n[1] - 1);
    return true;
  }
  private wear(n: number) {
    this.world.crowd.change(this.me, n);
  }

  /** able: false while something else has the keys. */
  tick(able: boolean) {
    const open = able && this.here;
    const { me } = this;
    if (open && me !== this.who) this.hang(me);
    if (open !== this.open) {
      this.open = open;
      this.box.hidden = !open || !this.names.length;
    }
    const n = this.world.crowd.wears[me];
    if (open && n !== this.marked && this.names.length) {
      this.marked = n;
      [...this.row.children].forEach((b, i) => b.classList.toggle('on', i === n));
      this.name.textContent = this.names[n] ?? '';
    }
  }
  /** Loads the pictures when somebody needs them for the first time. */
  private hang(who: number) {
    this.who = who;
    this.names = [];
    this.marked = -1;
    this.box.hidden = true;
    this.world.crowd.outfits(who).then(
      every => {
        const all = every.filter(o => !o.for);
        if (this.who !== who) return;
        this.names = all.map(o => o.name);
        this.box.hidden = !this.open;
        this.row.replaceChildren(
          ...all.map((o, i) => {
            const b = document.createElement('button');
            const face = new Image();
            const num = document.createElement('span');
            face.src = `data/people/outfits/${PEOPLE[who]}-${i}.webp`;
            face.alt = o.name;
            num.textContent = touch ? '' : `${i + 1}`;
            b.append(face, num);
            b.tabIndex = -1;
            b.onpointerdown = e => {
              e.preventDefault();
              this.wear(i);
            };
            return b;
          }),
        );
      },
      e => {
        console.error(e);
        this.who = -1;
      },
    );
  }
}
