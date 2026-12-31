// A game at the dining table while the eyes are over it: the pointer, moving the table below it, the eyes on their way there and back, the buttons in the corner, and running without a service.
// tiles/game.ts, letters/game.ts, and rails/game.ts add what lies on the table and what a click does.
import * as THREE from 'three/webgpu';
import { COMPUTER } from '../../server/seats';
import { type Choice, Choices } from '../engine/choices';
import { calm, type Closeup, touch } from '../engine/controls';
import type { Player } from '../engine/player';
import type { Box, Told } from './box';
import { packs } from './guests';
import { Reach, Story } from './reach';

const NEAR = 3.4; // meters. Whoever is farther from the table walked away
const WALKS = /^Key[WASD]$/;
const LEAVES = /^(Escape|Key[MNT]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/;
const ARROWS: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
};
const TIP =
  '<svg viewBox="0 0 22 26"><path d="M2 1v19l5-4.5 3.5 8 3.5-1.5-3.5-7.7H17z" fill="#fff" stroke="#111" stroke-width="1.6"/></svg>';
export const LEVEL = ['', 'easy', 'medium', 'hard'];
export const UP = new THREE.Vector3(0, 1, 0);
export const ease = (t: number) => t * t * (3 - 2 * t);

/** The table of the service, running in this page. */
interface Table {
  ask(who: number, key: string, m: unknown[], t: number): boolean;
  tick(t: number): boolean;
  told(t: number): object;
  secret?(who: number): unknown;
}
/** What the page shows beside the board. */
interface Sheet {
  readonly helping: boolean;
  toggleHelp(): void;
  draw(): void;
  /** The one button that goes on. Returns whether there was one. */
  main(): boolean;
  click(x: number, y: number): boolean;
  roll(x: number, y: number, dy: number): boolean;
  tick?(dt: number): void;
}
/** Where the eyes are and what they look at, in meters from the middle of the board, and how wide they see. */
export interface Gaze {
  eye: THREE.Vector3;
  aim: THREE.Vector3;
  fov: number;
}
interface Kind<T extends Told> {
  /** The class on the page while the eyes are over this game. */
  css: string;
  /** What the players are called. */
  names: readonly string[];
  /** How far the eyes are from looking straight down, as the sine of their angle, and how close and far the wheel goes. */
  slant: number;
  zoom: [number, number];
  fov: number;
  /** Goes on without the service. */
  from(told: T, me: number, t: number): Table;
}

export abstract class Board<
  T extends Told,
  B extends Box<T, any>,
  P extends { root: THREE.Object3D; build(): Promise<void>; stir(all?: boolean): void },
> implements Closeup
{
  busy = false;
  paused = false;
  abstract readonly panel: Sheet;
  protected readonly choices = new Choices();
  protected readonly story = new Story();
  protected readonly cursor = new THREE.Vector2();
  protected readonly reach = new Reach(
    () => this.busy && !this.paused,
    by => this.closer(by),
    dy => this.panel.roll(this.cursor.x, this.cursor.y, dy),
  );
  /** Something changed, so everything on the table is written again. */
  protected dirty = true;
  /** From 0 to 1 while the eyes go to the table, and how far above it they are. */
  protected near = 0;
  protected far = 1;
  protected camera: THREE.PerspectiveCamera | null = null;
  protected ready = false;
  private table: Table | null = null;
  private shown: T | null = null;
  private readonly tip = document.createElement('div');
  private readonly spot = new THREE.Vector3();
  private readonly view = new THREE.Quaternion();
  private here = true;
  private checked = 0;

  constructor(
    readonly at: B,
    readonly pieces: P,
    private kind: Kind<T>,
  ) {
    this.tip.className = 'tabletip';
    this.tip.hidden = true;
    this.tip.innerHTML = TIP;
    this.tip.setAttribute('aria-hidden', 'true');
    document.body.append(this.tip);
  }

  // ---------------------------------------------- what each game says

  /** The table tells how the game stands. was: what it told before. quick: the first news, about a game that has been going on. */
  protected abstract heard(t: T, was: T | null, quick: boolean): void;
  /** The game went back into its box. */
  protected abstract packed(): void;
  protected abstract click(): void;
  /** Puts everything on the table where it belongs. */
  protected abstract write(): void;
  /** Moves what is on its way. Returns whether anything moved. */
  protected abstract move(dt: number): boolean;
  protected abstract gaze(camera: THREE.PerspectiveCamera, slim: boolean, dt: number): Gaze;
  /** What the prompt says about the game. */
  abstract get status(): string;
  /** The eyes come to the table from here, seen from its middle. */
  protected arrive(_from: THREE.Vector3) {}
  /** The eyes leave: whatever was chosen is chosen no more. */
  protected drop() {}
  /** A key that only this game knows. */
  protected special(_code: string) {
    return false;
  }
  /** Q takes back what was chosen. False: there was nothing. */
  protected undoes() {
    return false;
  }
  /** Where that spot on the table is, seen from where the eyes look when nothing was moved. */
  protected seen(p: THREE.Vector3) {
    return { x: p.x, y: p.z };
  }
  /** The buttons that come before those of every game. */
  protected get extras(): Choice[] {
    return [];
  }
  protected get tips() {
    return 'Wheel: closer. Hold and drag: move';
  }
  /** Something else has to be read now, so what the others did waits. */
  protected get hushed() {
    return this.panel.helping;
  }

  // ---------------------------------------------- how the game stands

  async build() {
    await this.pieces.build();
    this.ready = true;
    this.panel.draw();
  }
  get told() {
    return this.at.told;
  }
  get me() {
    return this.at.place;
  }
  hear(quick = false) {
    const t = this.told;
    const was = this.shown;
    const { root } = this.pieces;
    this.shown = t;
    this.dirty = true;
    if (this.at.link) this.table = null;
    if (root.visible !== t.up) {
      root.visible = t.up;
      this.pieces.stir(true);
    }
    if (t.up) this.heard(t, was, quick);
    else {
      this.packed();
      this.leave();
    }
    this.panel.draw();
  }
  /** Without a service: this page keeps the table. Null: goes on with the game as it was. */
  alone(m: unknown[] | null) {
    const t = Date.now();
    const { who } = this.at.world;
    this.table ??= this.kind.from(this.told, who, t);
    if (m && !this.table.ask(who, '', m, t)) return;
    this.tell(t);
  }
  private tell(t: number) {
    const table = this.table!;
    this.at.hear({ ...table.told(t), ...(table.secret && { mine: table.secret(this.at.world.who) }) } as T);
  }
  name(i: number, short = false) {
    const s = this.told.seats[i];
    if (!s) return '';
    if (i === this.me) return 'You';
    const more = short ? '' : s.who === COMPUTER ? `, ${LEVEL[s.level]} computer` : s.away ? ', away' : '';
    return this.kind.names[i] + more;
  }
  get line() {
    return `<span>${this.panel.helping ? 'How to play' : this.status}</span>`;
  }
  protected sound(name: 'rug' | 'thud' | 'click', rate: number, loud: number) {
    this.at.world.sounds.play(name, this.at.center, rate, loud);
  }

  // ---------------------------------------------- the pointer and the keys

  open() {
    const { world, center, turn } = this.at;
    if (this.busy || !this.told.up) return;
    if (world.carry.held) world.putting.aside();
    if (!this.near) {
      this.arrive(world.eyes.position.clone().sub(center).applyAxisAngle(UP, -turn));
      this.reach.home();
    }
    world.closeup = this;
    this.busy = true;
    this.cursor.set(innerWidth / 2, innerHeight * 0.55);
    this.dirty = true;
    document.body.classList.add('board', this.kind.css);
    this.panel.draw();
  }
  leave() {
    if (!this.busy) return;
    this.busy = false;
    this.dirty = true;
    this.drop();
    this.reach.stop();
    this.story.clear();
    document.body.classList.remove('board', this.kind.css);
    this.panel.draw();
  }
  release() {
    this.reach.end();
  }
  stick(x: number, y: number) {
    if (Math.hypot(x, y) > 0.5) this.leave();
  }
  /** A button on paper reacts when the mouse goes down, and the table when it comes up again. */
  press(down: boolean) {
    const { x, y } = this.cursor;
    if (!down) {
      if (this.reach.end()) this.click();
    } else if (!this.choices.press(x, y) && !this.panel.click(x, y)) this.reach.start();
  }
  key(code: string, down: boolean, again = false) {
    if (this.paused) return false;
    if (!down) return true;
    if (LEAVES.test(code)) return false;
    if (WALKS.test(code)) {
      this.leave();
      return false;
    }
    const way = ARROWS[code];
    if (way) {
      this.reach.pan.x += way[0] * 0.03;
      this.reach.pan.y += way[1] * 0.03;
      return true;
    }
    if (again || this.special(code)) return true;
    if (code === 'KeyE' || code === 'Enter' || code === 'Space') {
      if (!this.panel.main()) this.click();
    } else if (code === 'KeyF') this.panel.toggleHelp();
    else if (code === 'KeyQ' || code === 'KeyG') {
      if (this.panel.helping) this.panel.toggleHelp();
      else if (!this.undoes()) this.leave();
    } else if (code === 'Equal' || code === 'NumpadAdd') this.closer(1.2);
    else if (code === 'Minus' || code === 'NumpadSubtract') this.closer(1 / 1.2);
    return true;
  }
  slide(dx: number, dy: number) {
    this.cursor.set(
      THREE.MathUtils.clamp(this.cursor.x + dx, 1, innerWidth - 4),
      THREE.MathUtils.clamp(this.cursor.y + dy, 1, innerHeight - 6),
    );
    this.choices.hover(this.cursor.x, this.cursor.y);
    this.drag(dx, dy);
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (this.paused) return;
    const dx = x - this.cursor.x;
    const dy = y - this.cursor.y;
    this.cursor.set(x, y);
    if (what === 'move') this.drag(dx, dy);
    else this.press(what === 'down');
  }
  private drag(dx: number, dy: number) {
    this.reach.drag(dx, dy, this.scale, this.kind.slant);
  }
  /** Meters on the table for one pixel. */
  protected get scale() {
    return (2 * this.far * Math.tan(((this.camera?.fov ?? this.kind.fov) * Math.PI) / 360)) / innerHeight;
  }
  closer(by: number) {
    const p = touch ? null : this.ground();
    this.reach.closer(by, p && this.seen(p), ...this.kind.zoom);
  }
  /** What is below the pointer, so many meters above the table. */
  protected ground(up = 0) {
    if (!this.camera) return null;
    const r = new THREE.Raycaster();
    this.camera.updateMatrixWorld();
    r.setFromCamera(
      new THREE.Vector2((this.cursor.x / innerWidth) * 2 - 1, 1 - (this.cursor.y / innerHeight) * 2),
      this.camera,
    );
    return r.ray
      .applyMatrix4(this.pieces.root.matrixWorld.clone().invert())
      .intersectPlane(new THREE.Plane(UP, -up), new THREE.Vector3());
  }
  /** Where a spot on the table is on the screen. */
  onScreen(at: THREE.Vector3): [number, number] | null {
    if (!this.camera) return null;
    const p = this.pieces.root.localToWorld(at.clone()).project(this.camera);
    return p.z > 1 ? null : [((p.x + 1) / 2) * innerWidth, ((1 - p.y) / 2) * innerHeight];
  }

  // ---------------------------------------------- the eyes

  aim(player: Player, dt: number) {
    if (!this.busy) return;
    const c = this.at.center;
    if (!this.near) this.spot.copy(player.camera.position);
    if (player.jumping) {
      this.leave();
      return;
    }
    const x = c.x - this.spot.x;
    const z = c.z - this.spot.z;
    if (Math.hypot(x, z) < 0.05) return;
    const yaw = Math.atan2(-x, -z);
    const pitch = Math.atan2(c.y - this.spot.y, Math.hypot(x, z));
    const k = calm ? 1 : 1 - Math.exp(-dt * 6);
    player.yaw += Math.atan2(Math.sin(yaw - player.yaw), Math.cos(yaw - player.yaw)) * k;
    player.pitch += (pitch - player.pitch) * k;
    player.tip = 0;
  }
  look(camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    this.spot.copy(camera.position);
    this.near = calm ? +this.busy : THREE.MathUtils.clamp(this.near + (this.busy ? dt : -dt) / 0.8, 0, 1);
    if (!this.near) return null;
    const { eye, aim, fov } = this.gaze(camera, camera.aspect < 1, dt);
    const k = ease(this.near);
    this.pieces.root.localToWorld(aim);
    this.pieces.root.localToWorld(eye);
    this.view.setFromRotationMatrix(new THREE.Matrix4().lookAt(eye, aim, UP));
    camera.position.lerp(eye, k);
    camera.quaternion.slerp(this.view, k);
    return THREE.MathUtils.lerp(usual, fov, k);
  }

  tick(dt: number, eye: THREE.Vector3) {
    if (!this.ready) return;
    const now = Date.now();
    if (this.table?.tick(now)) this.tell(now);
    const { up } = this.told;
    this.choices.show(this.busy && up ? this.offers : [], this.tips);
    if (!up) return;
    if (this.move(dt) || this.dirty) {
      this.dirty = false;
      this.write();
    }
    this.panel.tick?.(dt);
    this.story.tick(dt, this.busy && !this.hushed);
    const hide = !this.busy || touch || this.near < 0.6;
    if (this.tip.hidden !== hide) this.tip.hidden = hide;
    if (!hide) this.tip.style.transform = `translate(${this.cursor.x}px, ${this.cursor.y}px)`;
    this.report(dt, eye);
  }
  private get offers(): Choice[] {
    return [
      ...this.extras,
      ...packs(this.at, this.at.world.who),
      ...(this.told.phase === 'set'
        ? []
        : [[this.panel.helping ? 'Close the rules' : 'How to play', () => this.panel.toggleHelp()] as Choice]),
      ['Leave the table', () => this.leave()],
    ];
  }
  /** Tells the table, about once a second, whether this visitor is still there. */
  private report(dt: number, eye: THREE.Vector3) {
    if (this.me < 0 || (this.checked += dt) <= 1) return;
    this.checked = 0;
    const here = this.busy || eye.distanceTo(this.at.center) < NEAR;
    if (here === this.here && here !== this.told.seats[this.me].away) return;
    this.here = here;
    this.at.ask('near', +here);
  }
}
