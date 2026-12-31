// A game for the dining table as long as nobody looks at it closely: its box in the foyer closet, and what the prompt offers at the table, which all of them share (guests.ts).
// The game itself is a Board (board.ts), which is loaded when it comes out of its box. The service keeps the game (web/server/seats.ts). Without it, the same table runs in this page.
import * as THREE from 'three/webgpu';
import { COMPUTER, MOST, type SeatTold } from '../../server/seats';
import { toThree } from '../engine/coords';
import type { Usable, World } from '../engine/world';
import { brought, DEEP, dress, type Guest, HIGH, join, setUp, SURE, TABLE, taken, tell, WIDE } from './guests';

/** What the service says about every game. */
export interface Told {
  up: boolean;
  seats: SeatTold[];
  phase: string;
}
/** What the box needs of its game. */
interface Opened {
  build(): Promise<void>;
  hear(quick?: boolean): void;
  alone(m: unknown[] | null): void;
  open(): void;
  tick(dt: number, eye: THREE.Vector3): void;
}
const UP = new THREE.Vector3(0, 1, 0);

export abstract class Box<T extends Told, G extends Opened> implements Guest {
  told: T;
  game: G | null = null;
  /** Talks to the service. Null while there is none. */
  link: ((...m: unknown[]) => void) | null = null;
  readonly center: THREE.Vector3;
  readonly turn: number;
  private coming: Promise<G | null> | null = null;
  private sure = 0;
  private setting = { at: 0 };
  private wanted = -Infinity;

  /** item: the box in the closet. grip: how it lies in the hand (KINDS in carry.ts). empty: how things stand while it is packed up. */
  constructor(
    readonly world: World,
    readonly name: string,
    private item: string,
    grip: string,
    private empty: T,
  ) {
    this.told = empty;
    const at = world.cfg.placed?.[TABLE] ?? [3.37, 1.55, 0, 0];
    this.center = toThree([at[0], at[1], at[2] + HIGH]);
    this.turn = THREE.MathUtils.degToRad(at[3] ?? 0);
    world.offers.push((_, p) => this.offer(p));
    join(world, this, item);
    tell(world, item, grip, 'It is played at the dining table');
  }
  protected abstract make(): Promise<G>;
  /** Whether anybody has done anything yet that would be lost. */
  abstract get begun(): boolean;

  /** Which place this visitor has, or -1. */
  get place() {
    return this.told.seats.findIndex(s => s.who === this.world.who && s.who >= 0);
  }
  private get going() {
    return this.told.phase !== 'set' && this.told.phase !== 'over';
  }
  /** Whether this visitor is in the middle of a game. */
  get on() {
    return this.going && this.place >= 0;
  }
  private load() {
    return (this.coming ??= this.make()
      .then(async g => {
        await g.build();
        return (this.game = g);
      })
      .catch(e => {
        this.coming = null;
        console.warn(`${this.name} did not start:`, (e as Error).message);
        return null;
      }));
  }
  hear(told: T) {
    this.told = told;
    if (this.game) {
      this.game.hear();
      this.enter();
    } else if (told.up) void this.load().then(g => g?.hear(true));
  }
  ask(...m: unknown[]) {
    if (this.link) this.link(...m);
    else void this.load().then(g => g?.alone(m));
  }
  /** The service is gone. */
  lost() {
    const had = this.link;
    this.link = null;
    if (had && this.told.up) void this.load().then(g => g?.alone(null));
  }
  /** For a walk alone through the clean house: the game is in its box. */
  tidy() {
    this.link = null;
    this.hear(this.empty);
  }
  /** The service may take a moment to say that the game is out, so this waits for it. */
  open() {
    this.wanted = performance.now();
    void this.load().then(() => this.enter());
  }
  private enter() {
    if (!this.game || !this.told.up || performance.now() - this.wanted > 15000) return;
    this.wanted = -Infinity;
    this.game.open();
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world, told: t } = this;
    const q = p.clone().sub(this.center).applyAxisAngle(UP, -this.turn);
    const box = t.up ? null : brought(world, this.item, q, this.center, this.turn, WIDE, DEEP);
    if (box) return setUp(world, this, box, () => this.open(), this.setting);
    if (Math.abs(q.x) > WIDE / 2 + 0.02 || Math.abs(q.z) > DEEP / 2 + 0.02 || q.y < -0.06 || q.y > 0.3) return null;
    if (!t.up || world.carry.held) return null;
    const look = { label: 'Watch the game', use: () => this.open() };
    const away = this.away();
    if (this.place >= 0)
      return {
        label: () => (this.on ? 'Back to the game' : `Play ${this.name}`),
        use: () => this.open(),
        also: () => away,
      };
    const free =
      t.phase !== 'over' &&
      (t.phase === 'set' ? t.seats.length < MOST : t.seats.some(s => s.who === COMPUTER || (s.away && s.stand)));
    if (!free) return { label: () => look.label, use: look.use, also: () => away };
    return {
      label: () => 'Join the game',
      use: () => {
        this.ask('sit');
        this.open();
      },
      also: () => look,
    };
  }
  /** Packing up, unless somebody else plays. A game that has begun asks again. */
  private away() {
    if (taken(this, this.world.who)) return null;
    const asks = this.going && this.begun;
    if (asks && performance.now() > this.sure)
      return {
        label: 'Pack up the game',
        use: () => {
          this.sure = performance.now() + SURE;
        },
      };
    return {
      label: asks ? 'Yes, pack it up' : 'Pack up the game',
      use: () => {
        this.sure = 0;
        this.ask('down');
      },
    };
  }
  tick(dt: number, eye: THREE.Vector3) {
    dress(this.world);
    this.game?.tick(dt, eye);
  }
}
