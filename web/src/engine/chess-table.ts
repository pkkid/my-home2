// The chess board on the coffee table, as long as nobody plays: what the prompt offers, and how the game stands. The rest is in chess.ts, which is loaded when somebody begins.
// The service keeps the game (web/server/table.ts). Without it, the same table runs in this page.
import * as THREE from 'three/webgpu';
import type { ChessTold } from '../../server/table';
import { toThree } from './coords';
import type { Taker } from './controls';
import type { Player } from './player';
import type { Usable, World } from './world';
import type { Chess } from './chess';

const NEAR = 0.36;
const COMPUTER = 9;
const SURE = 3;
const SHOWS = 5; // how far from the middle of the board one can look and still mean it, and for how many seconds the clock shows what it is set to
const TIMES = [0, 3, 5, 10, 15];
const STRONG = [600, 800, 1000, 1200, 1500];
const after = (all: number[], now: number) => all[(all.indexOf(now) + 1) % all.length]; // the same as CLOCKS and LEVELS in web/server/table.ts, which is loaded only with the game
/** The arrow of the mouse, for whatever has a pointer of its own. */
export const TIP =
  '<svg viewBox="0 0 22 26"><path d="M2 1v19l5-4.5 3.5 8 3.5-1.5-3.5-7.7H17z" fill="#fff" stroke="#111" stroke-width="1.6"/></svg>';
const EMPTY: ChessTold = {
  players: [-1, -1],
  moves: [],
  clock: 0,
  left: [0, 0],
  runs: -1,
  away: [false, false],
  draw: -1,
  over: null,
};

export class ChessTable implements Taker {
  told = EMPTY;
  /** When that was, by the clock of this page. */
  heard = 0;
  game: Chess | null = null;
  /** Talks to the service. Null while there is none. */
  link: ((...m: unknown[]) => void) | null = null;
  readonly center: THREE.Vector3;
  private coming: Promise<Chess | null> | null = null;
  private sure = 0;
  constructor(
    readonly world: World,
    readonly at: number[],
    /** The part of the house it stands in. */
    readonly chunk: string,
  ) {
    this.center = new THREE.Vector3(at[0], at[2], -at[1]);
    const c = world.cfg.placed?.['chess-clock'];
    const a = c && THREE.MathUtils.degToRad(c[3]);
    const [w, d] =
      a === undefined
        ? [0, 0]
        : [
            0.09 * Math.abs(Math.cos(a)) + 0.045 * Math.abs(Math.sin(a)),
            0.09 * Math.abs(Math.sin(a)) + 0.045 * Math.abs(Math.cos(a)),
          ];
    this.clock = c
      ? new THREE.Box3().setFromCenterAndSize(
          toThree([c[0], c[1], c[2] + 0.03]),
          new THREE.Vector3(2 * w + 0.02, 0.09, 2 * d + 0.02),
        )
      : null;
  }

  /** The clock beside the board. Its time and the strength of the computer can be set until the first move. */
  readonly clock: THREE.Box3 | null;
  /** Until when it shows that. */
  showing = 0;
  get level() {
    return this.told.level ?? 1000;
  }
  get settable() {
    const { told: t } = this;
    return t.players[0] === -1 || !!t.over || (this.side >= 0 && !t.moves.length);
  }
  setTime() {
    this.tick_();
    this.ask('clock', after(TIMES, this.told.clock));
  }
  setLevel() {
    this.tick_();
    this.ask('level', after(STRONG, this.level));
  }
  private tick_() {
    this.showing = performance.now() + SHOWS * 1000;
    if (this.clock) this.world.sounds.play('click', this.clock.getCenter(new THREE.Vector3()), 1.5, 0.5);
  }
  /** What there is to set, in words. Against another visitor the strength means nothing. */
  get settings(): { time: string; level: string | null } {
    const { told: t } = this;
    const i = this.side;
    const c = t.clock;
    return {
      time: c ? `Clock: ${c} minutes each` : 'Clock: off',
      level: i >= 0 && !t.over && t.players[1 - i] !== COMPUTER ? null : `Computer: ${this.level} Elo`,
    };
  }

  private load() {
    return (this.coming ??= import('./chess')
      .then(({ Chess }) => (this.game = new Chess(this)))
      .catch(e => {
        this.coming = null;
        console.warn('The chess game did not start:', (e as Error).message);
        return null;
      }));
  }
  /** News from the service, or from the table in this page. */
  hear(told: ChessTold) {
    this.told = told;
    this.heard = performance.now();
    if (this.game) this.game.hear();
    else if (told.players[0] !== -1) void this.load().then(g => g?.hear(true));
  }
  /** Something this visitor wants. sit: once the rest is loaded, because the table in this page is part of it. */
  ask(...m: unknown[]) {
    if (this.link) this.link(...m);
    else void this.load().then(g => g?.alone(m));
  }
  /** The service is gone. */
  lost() {
    const had = this.link;
    this.link = null;
    if (had && this.told.players[0] !== -1) void this.load().then(g => g?.alone(null));
  }

  /** Which side this visitor plays, or -1. */
  /** This visitor is in the middle of a game, also while looking up from it. */
  get playing() {
    return this.told.players[0] !== -1 && !this.told.over && this.side >= 0;
  }
  get side() {
    return this.told.players.indexOf(this.world.who);
  }
  private watch() {
    void this.load().then(g => g?.open());
  }
  /** What can be done while looking at this spot. */
  offer(at: THREE.Vector3): Usable | null {
    if (this.clock?.containsPoint(at)) {
      if (!this.settable) return null;
      void this.load();
      this.showing = performance.now() + SHOWS * 1000;
      const { time, level } = this.settings;
      return {
        label: () => time,
        use: () => this.setTime(),
        also: () => (level ? { label: level, use: () => this.setLevel() } : null),
      };
    }
    if (Math.hypot(at.x - this.center.x, at.z - this.center.z) > NEAR || Math.abs(at.y - this.center.y - 0.05) > 0.1)
      return null;
    const { told: t, side } = this;
    const on = t.players[0] !== -1 && !t.over;
    const free = t.players.some((w, i) => w === COMPUTER || t.away[i]);
    const clear = { label: 'Put the pieces back', use: () => this.ask('clear') };
    if (!on && !(t.over && side >= 0))
      return {
        label: () => 'Play chess',
        use: () => {
          this.ask('sit', 0, this.white(0));
          this.watch();
        },
        also: () => ({ label: this.settings.time, use: () => this.setTime() }),
      };
    if (t.over) return { label: () => 'Play again', use: () => this.again(), also: () => clear };
    if (side >= 0)
      return {
        label: () => 'Back to the game',
        use: () => this.watch(),
        also: () =>
          performance.now() < this.sure
            ? {
                label: 'Yes, give up',
                use: () => {
                  this.sure = 0;
                  this.ask('give');
                },
              }
            : {
                label: 'Give up',
                use: () => {
                  this.sure = performance.now() + SURE * 1000;
                },
              },
      };
    const look = { label: 'Watch the game', use: () => this.watch() };
    return free
      ? {
          label: () => 'Join the game',
          use: () => {
            this.ask('sit', 1);
            this.watch();
          },
          also: () => look,
        }
      : { label: () => look.label, use: look.use };
  }
  /** Both change colors and stay where they are. */
  again() {
    const side = this.side ? 0 : 1;
    this.ask('sit', side, !this.told.turned);
    this.watch();
  }
  /** Whether the board has to be turned so that this color is on the visitor's side of it. White is on the side of the TV when it is not. */
  private white(side: number) {
    const { position: p } = this.world.eyes;
    const a = THREE.MathUtils.degToRad(this.at[3]);
    const far = (p.x - this.center.x) * Math.sin(a) + (p.z - this.center.z) * Math.cos(a);
    return far < 0 === (side === 0);
  }

  // ---------------------------------------------- while somebody plays, see Taker in controls.ts
  get busy() {
    return this.game?.busy ? this.game : null;
  }
  get paused() {
    return this.stopped;
  }
  set paused(v) {
    this.stopped = v;
  }
  private stopped = false;
  key(code: string, down: boolean, again = false) {
    return this.stopped ? false : this.game!.key(code, down, again);
  }
  release() {}
  stick(x: number, y: number) {
    if (Math.hypot(x, y) > 0.5) this.game?.leave();
  }
  slide(dx: number, dy: number) {
    this.game?.slide(dx, dy);
  }
  press(down: boolean) {
    if (down && !this.stopped) this.game?.press();
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (!this.stopped) this.game?.point(x, y, what);
  }
  leave() {
    this.game?.leave();
  }
  /** The line at the bottom. */
  get line() {
    return this.game?.line ?? '';
  }
  aim(player: Player, dt: number) {
    this.game?.aim(player, dt);
  }
  look(player: Player, camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    return this.game?.look(player, camera, usual, dt) ?? null;
  }
  /** Close to the dark wood the eye opens a little more. */
  glow = 1;
  tick(dt: number, eye: THREE.Vector3) {
    this.game?.tick(dt, eye);
    this.glow = THREE.MathUtils.damp(this.glow, this.busy ? 1.4 : 1, 2.5, dt);
  }
}
