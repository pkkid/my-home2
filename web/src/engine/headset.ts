// The VR headset on the shelf of the TV console. Whoever takes it sees it come to their eyes, and is then in Block Party (src/vr), which is loaded only now.
// The game draws on a sheet of its own in front of the house, and the house rests until the headset is off.
import * as THREE from 'three/webgpu';
import type { Party } from '../vr/party';
import { gripping, WEAR, wearing, type Lying } from '../vr/wear';
import { calm, touch } from './controls';
import type { Player, Seat } from './player';
import { eyesOf } from './stature';
import { moved } from './still';
import type { Usable, World } from './world';

const ID = 'vr-headset';
const THINGS: [string, number][] = [
  [ID, 0],
  ['vr-controller-right', 1],
  ['vr-controller-left', -1],
]; // the second number: which hand
interface Thing {
  id: string;
  side: number;
  o: THREE.Object3D;
  meshes: THREE.Object3D[];
  from: Lying;
}

export class Headset {
  /** Somebody has it on, or is about to. */
  on = false;
  private things: Thing[] = [];
  private seat: Seat | null = null;
  private floor = 0;
  private k = 0;
  private way = 1;
  private missed = 0;
  private pressed = 0;
  private party: Party | null = null;
  private sheet: HTMLCanvasElement | null = null;
  private kind: typeof Party | null = null;
  private failed = false;
  private cover = document.createElement('div');

  constructor(private world: World) {
    this.cover.id = 'visor';
    this.cover.hidden = true;
    document.getElementById('dot')?.before(this.cover);
    const at = (e: Event) => {
      this.pressed = e.timeStamp;
    };
    for (const n of ['keydown', 'pointerdown']) addEventListener(n, at, true); // the exact moment counts, not the one when the game hears of it
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) this.party?.pause(true);
    });
  }

  /** Finds the headset in the living room, when that is loaded. */
  furnish(
    own: Map<string, THREE.Object3D>,
    uses: Map<THREE.Object3D, (at: THREE.Vector3) => Usable | null>,
    floor: number,
  ) {
    for (const [id, side] of THINGS)
      for (const [n, o] of own) {
        if (!n.startsWith(`${id}/`)) continue;
        const meshes: THREE.Object3D[] = [];
        o.traverse(m => {
          if ((m as THREE.Mesh).isMesh) meshes.push(m);
        });
        this.things.push({ id, side, o, meshes, from: { at: o.position.clone(), turn: o.quaternion.clone() } });
        uses.set(o, () =>
          this.on || this.world.tool || this.world.taken(ID)
            ? null
            : {
                label: () => 'Put on the VR headset',
                use: () => {
                  if (this.world.power.try(this.world.where)) this.wear();
                },
              },
        );
      }
    this.floor = floor;
    this.world.holds.set(ID, on => {
      if (!this.on)
        for (const t of this.things) {
          t.o.visible = !on;
          this.patch(t, !on);
        }
    }); // while another visitor wears it, it is not on the shelf
  }
  private patch(t: Thing, lies: boolean) {
    this.world.contacts.move(t.id, lies ? new THREE.Matrix4() : null);
  }

  private wear() {
    const { world, things } = this;
    const eye = world.eyes.position;
    if (this.on || !things.length) return;
    if (world.carry.held) world.putting.aside();
    this.on = true;
    this.k = this.missed = 0;
    this.way = 1;
    this.failed = false;
    for (const t of things) this.patch(t, false);
    const way = things[0].from.at.clone().sub(eye).setY(0).normalize();
    this.seat = {
      id: ID,
      eye: new THREE.Vector3(eye.x, this.floor + eyesOf(world.who), eye.z),
      way,
      stand: new THREE.Vector3(eye.x, this.floor, eye.z),
      lying: false,
      stands: true,
      drives: true,
    };
    if (!this.kind)
      import('../vr/party').then(
        m => {
          this.kind = m.Party;
        },
        e => {
          console.warn('Block Party did not load:', (e as Error).message);
          this.failed = true;
        },
      );
    const { seat } = this;
    world.sit(seat, () => {
      if (this.seat === seat) this.drop();
    });
  }
  private open() {
    const sheet = (this.sheet = document.createElement('canvas'));
    sheet.id = 'party';
    this.cover.after(sheet);
    const name = (k: string) => `block-party:${k}`;
    const keep = {
      get: (k: string) => {
        try {
          return localStorage.getItem(name(k));
        } catch {
          return null;
        }
      },
      set: (k: string, v: string) => {
        try {
          localStorage.setItem(name(k), v);
        } catch {
          /* a private window */
        }
      },
    };
    try {
      this.party = new this.kind!(sheet, {
        audio: () => this.world.sounds.music,
        calm,
        touch,
        lite: this.world.quality.shadow < 2048,
        keep,
        leave: () => this.takeOff(),
      });
    } catch (e) {
      console.warn('Block Party did not start:', (e as Error).message);
      this.takeOff();
    }
  }
  private shut() {
    this.party?.end();
    this.party = null;
    this.sheet?.remove();
    this.sheet = null;
  }
  /** The power is gone. */
  cut() {
    if (this.on && this.way > 0) this.takeOff();
  }
  private takeOff() {
    this.shut();
    this.way = -1;
    if (this.missed) this.world.clock?.tick(this.missed);
    this.missed = 0;
  }
  /** Everything is back on the shelf, also when somebody else was faster or the visitor was taken away. */
  private drop() {
    if (!this.on) return;
    if (this.party || this.sheet) this.takeOff();
    this.on = false;
    this.cover.hidden = true;
    for (const t of this.things) {
      t.o.position.copy(t.from.at);
      t.o.quaternion.copy(t.from.turn);
      this.patch(t, true);
      this.stir(t);
    }
    document.body.classList.remove('vr');
  }
  private stir(t: Thing) {
    t.o.updateMatrixWorld(true);
    for (const m of t.meshes) moved(m);
  }

  /** The headset and its controllers, right and left, for whoever else has them. */
  get set() {
    return this.things.length === THINGS.length ? THINGS.map(([id]) => this.things.find(t => t.id === id)!.o) : null;
  }
  /** Nothing of the house has to be drawn now. */
  get dark() {
    return !!this.party;
  }
  /** A song is being played. For the needs of the visitor. */
  get playing() {
    return this.party?.state === 'playing' && !this.party.paused;
  }

  // The keys, the mouse, and fingers belong to the headset while it is on, see Taker in controls.ts
  get busy() {
    return this.on;
  }
  key(code: string, down: boolean, again = false) {
    if (/^(Escape|KeyM|F\d+)$/.test(code)) return false;
    if (this.party && !this.party.key(code, down, this.pressed, again) && down && !again && code === 'KeyG')
      this.takeOff();
    return true;
  }
  release() {
    /* no key is held for long here */
  }
  slide() {
    /* the view stays where it is */
  }
  press() {
    /* the game has no pointer */
  }
  stick() {
    /* nor a stick */
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (what === 'down') this.party?.touch(x / innerWidth, y / innerHeight, this.pressed);
  }

  /** After the player moved. paused: the first page or a list is open. */
  tick(dt: number, player: Player, camera: THREE.Camera, paused: boolean) {
    if (!this.on) return;
    if (player.seatNow !== this.seat) {
      this.drop();
      return;
    }
    document.body.classList.add('vr');
    if (this.party) {
      this.missed += dt;
      this.party.pause(paused || document.hidden);
      return;
    }
    const ready = !!this.kind && player.settled;
    const most = this.way > 0 && !ready ? 0.97 : 1;
    this.k = THREE.MathUtils.clamp(this.k + (this.way * dt) / (calm ? 0.5 : WEAR), 0, most);
    if (this.failed) this.way = -1;
    let dark = calm ? this.k / most : 0;
    if (!calm)
      for (const t of this.things) {
        if (t.side) gripping(this.k, t.o, t.from, camera, t.side);
        else dark = wearing(this.k, t.o, t.from, camera);
        this.stir(t);
      }
    this.cover.hidden = dark <= 0;
    this.cover.style.opacity = dark.toFixed(3);
    if (this.k >= 1 && this.way > 0) this.open();
    else if (this.k <= 0 && this.way < 0) {
      if (player.settled) player.leave();
    }
  }
  /** Instead of the house. */
  draw() {
    this.party?.frame(performance.now());
  }
}
