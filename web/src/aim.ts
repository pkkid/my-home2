// What the visitor looks at, what E, F, and Q do with it, and the line at the bottom of the screen that says so.
import * as THREE from 'three/webgpu';
import type { Closet } from './closet';
import type { Furniture } from './dev/furniture';
import type { Chase } from './engine/chase';
import { calm, touch, type Controls } from './engine/controls';
import type { Player } from './engine/player';
import { USUAL } from './engine/stature';
import type { Usable, World } from './engine/world';
import type { Hide } from './hide';
import type { LogBook } from './logbook';
import type { Race } from './race';
import type { Signs } from './signs';
import type { Throwing } from './throwing';
import { training } from './upkeep/elliptical';

/** For looking at nothing: whatever is in the hand has no place to go then. */
const NOWHERE = new THREE.Ray(undefined, new THREE.Vector3());
/** Thin things, like the back of a folding chair, need no perfect aim: just beside the middle counts too. */
const NEARBY = [
  [0.025, 0],
  [-0.025, 0],
  [0, 0.025],
  [0, -0.025],
  [0.045, 0],
  [-0.045, 0],
  [0, 0.045],
  [0, -0.045],
];
/** How far an arm reaches, in meters, for whatever does not say it itself. */
const REACH = 1.9;

const $ = (id: string) => document.getElementById(id)!;
/** A key and what it does. On phones F has a button of its own, and everything else is a tap. */
const key = (k: string, what: string) => (touch && k === 'F' ? '' : `${touch ? '' : `<kbd>${k}</kbd>`}${what}`);
const line = (s?: string | null | false) => (s ? `<span>${s}</span>` : '');

export interface Parts {
  world: World;
  player: Player;
  camera: THREE.PerspectiveCamera;
  controls: Controls;
  chase: Chase;
  hide: Hide | null;
  signs: Signs | null;
  closet: Closet | null;
  race: Race | null;
  book: LogBook | null;
  throwing: Throwing | null;
  mover: () => Furniture | null;
}

export class Aim {
  readonly ray = new THREE.Ray();
  private side = new THREE.Ray();
  /** What E does, with what is looked at. */
  target: Usable | null = null;
  /** What F does. Phones have a button for it. */
  second: { label: string; use: () => void } | null = null;
  /** The darts, while the visitor looks at them or plays. */
  game: ReturnType<World['dartroom']['dart']> = null;
  /** The view leans in a little to aim better. */
  lean = false;
  /** Seconds during which others still see that this visitor's hand is busy with something. */
  acted = 0;
  /** Seconds during which the prompt still says that there is no room beside the mower. */
  private cramped = 0;
  /** A hint for slow computers, and for how many seconds it shows. */
  private tip = { say: '', left: 0 };
  private said = '';
  private put = document.createElement('button');
  private more = document.createElement('button');

  constructor(private parts: Parts) {
    const { put, more } = this;
    put.id = 'putdown';
    more.id = 'more';
    put.hidden = more.hidden = true;
    put.onpointerdown = e => {
      e.preventDefault();
      this.down();
    };
    more.onpointerdown = e => {
      e.preventDefault();
      this.also();
    };
    if (touch) document.body.append(put, more);
  }

  /** Whether the visitor walks around freely and could use something. */
  private get free() {
    return this.parts.controls.entered && !this.parts.mover()?.busy;
  }
  private get sits() {
    return this.parts.player.seated && !this.parts.world.mower?.riding;
  }

  // ------------------------------------------------ what the keys do

  /** E, a click, or a tap. What a visitor holds is used when nothing else is in reach, so doors and switches always come first. */
  use() {
    const { target } = this;
    const own = target ? null : this.own();
    if (!this.game && target?.take) this.parts.world.dartroom.putDartsBack();
    (target ?? own)?.use();
    if (target) this.acted = 0.3;
  }

  /** F. False if there is nothing to do. */
  also() {
    if (!this.second) return false;
    this.second.use();
    this.acted = 0.3;
    return true;
  }

  /** Q: the hand first, then the seat. */
  down() {
    const { world, player } = this.parts;
    if (world.mower?.riding && !world.putting.cupped) this.alight();
    else if (world.tool) world.tool.quit();
    else if (world.ladder?.mine) world.ladder.drop();
    else if (!world.carry.busy && !world.dartroom.putDartsBack()) {
      if (!world.carry.held && this.sits) player.leave();
      else world.putting.drop(this.ray, player.yaw);
    }
  }

  /** Off the mower, if there is room beside it. */
  alight() {
    const { player } = this.parts;
    const { mower } = this.parts.world;
    if (!mower?.riding || !player.settled) return;
    const at = mower.exit(p => player.room(p));
    if (!at) {
      this.cramped = 2.5;
      return;
    }
    mower.seat.stand.copy(at);
    mower.dismount();
    player.leave();
  }

  /** What can be done without looking at anything: with the thing in the hand, or from this seat. */
  private own() {
    const { world } = this.parts;
    if (world.tool) return world.tool.action;
    const a = world.corn?.action ?? world.carry.action ?? world.ladder?.action ?? null;
    const s = a ? null : world.fromSeat();
    return s ? { label: s.label(), use: s.use } : a;
  }

  // ------------------------------------------------ what is looked at

  tick(dt: number) {
    this.tip.left -= dt;
    this.cramped -= dt;
    const { world } = this.parts;
    this.put.hidden =
      !world.carry.held && !world.tool && !world.ladder?.mine && world.dartroom.darts?.state !== 'out' && !this.sits;
    this.more.hidden = !this.second;
  }

  hint(say: string) {
    this.tip = { say, left: 12 };
  }

  look() {
    const says = this.screen();
    if (says !== null) {
      this.away();
      this.prompt(says);
      return;
    }
    const { world, player, throwing } = this.parts;
    this.find();
    const pc = this.game || world.tool || !this.free ? null : world.desks.offer();
    if (pc && !this.target && !world.carry.action) this.target = pc;
    if (world.ladder?.mine && world.ladder.action && !this.game) this.target = null; // with the ladder in the hands, leaning it comes before the door behind it
    const { target, game } = this;
    $('dot').classList.toggle('on', !!target && !target.silent?.());
    const own = target ? null : this.own();
    const places = world.carry.held && !throwing?.on && !world.carry.busy && !game && this.free;
    const lands = places ? world.putting.land(this.ray, player.yaw, true) : world.putting.land(NOWHERE, 0);
    this.sight();
    this.lean = (!!game?.lean || !!world.corn?.game?.leans) && !calm;
    this.second = this.other(pc);
    if (touch) this.label(lands);
    const say = this.now(own) + (throwing?.on ? '' : this.puts(own, lands)) + this.throws();
    this.prompt((say || this.rest()) + this.score(own));
  }

  /** What the prompt says while something has a screen of its own or the eyes are close to it. Null: the visitor looks around freely. */
  private screen(): string | null {
    const { signs, book } = this.parts;
    const { desks, headset, chess, boards, closeup, lock, scope } = this.parts.world;
    if (desks.busy) return touch ? '' : desks.keys.map(([k, what]) => `<kbd>${k}</kbd>${what}`).join(''); // at a PC, only its own keys count
    if (headset.on) return '';
    if (signs?.line) return signs.line;
    if (chess?.busy) return chess.line;
    if (boards.busy) return boards.line;
    if (closeup?.busy) return closeup.line;
    if (book?.busy) return '';
    if (lock.busy) return lock.line;
    if (!scope.on || scope.action.silent!()) return scope.on ? '' : null;
    return touch ? 'Pinch to look closer' : `<kbd>E</kbd>${scope.action.label()}<kbd>Wheel</kbd>look closer`;
  }

  /** Nothing in the room can be used now. At the eyepiece of the telescope there is one thing to do. */
  private away() {
    const { world } = this.parts;
    this.target = this.second = this.game = null;
    this.lean = false;
    world.putting.land(NOWHERE, 0);
    $('dot').classList.remove('on');
    if (!world.scope.on) return;
    const { action } = world.scope;
    this.target = action;
    this.second = touch ? { label: action.label(), use: action.use } : null;
    if (touch) this.more.textContent = action.label();
  }

  /** Sets target and game. */
  private find() {
    const { world, player, camera, hide, signs } = this.parts;
    const { ray } = this;
    camera.updateMatrixWorld();
    ray.origin.setFromMatrixPosition(camera.matrixWorld);
    ray.direction.set(0, 0, -1).transformDirection(camera.matrixWorld);
    const seen = this.free ? world.picker.aim(ray, 6) : null;
    const game = (this.game = world.tool ? null : world.dartroom.dart(seen));
    const person = hide?.target(ray) ?? signs?.target(ray) ?? null;
    this.target = null;
    if (person) this.target = person;
    else if (game) {
      if (game.action)
        this.target = {
          label: () => game.action!,
          use: () => this.barehanded(game.use!),
          also: () => game.also ?? null,
        };
    } else if (seen) {
      const it = world.usable(seen.object, seen.point, seen.vertex);
      if (it && seen.distance <= (it.reach ?? REACH) + Math.max(0, player.high - USUAL)) this.target = it;
    }
    if (world.carry.busy) this.target = null;
    if (!game && !this.target && this.free && !world.carry.busy && !world.seated()) this.target = this.beside();
    const { piano } = world.recital;
    if (piano?.mine && !game && !this.target && !world.carry.action) {
      const a = piano.action;
      this.target = { ...a, use: () => this.barehanded(a.use) };
    }
  }

  private beside(): Usable | null {
    const { world, camera } = this.parts;
    for (const [x, y] of NEARBY) {
      this.side.copy(this.ray).direction.set(x, y, -1).normalize().transformDirection(camera.matrixWorld);
      const s = world.picker.aim(this.side, REACH);
      const t = s && world.usable(s.object, s.point);
      if (t && s.distance <= (t.reach ?? REACH)) return t;
    }
    return null;
  }

  /** For what takes both hands. */
  private barehanded(use: () => void) {
    if (this.parts.world.carry.held) this.parts.world.putting.aside();
    use();
  }

  /** The dot shows where a dart or a bag would go. */
  private sight() {
    const { world, camera } = this.parts;
    const { darts } = world.dartroom;
    const [x, y] =
      this.game?.lean && darts!.holding ? darts!.sight() : world.corn?.game?.holding ? world.corn.game.sight() : [0, 0];
    const px = innerHeight / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    $('dot').style.translate = x || y ? `${(Math.tan(x) * px).toFixed(1)}px ${(-Math.tan(y) * px).toFixed(1)}px` : ''; // not transform: the dot grows over things that can be used, and that would multiply the way, too
  }

  /** What F does now. */
  private other(pc: Usable | null) {
    const { world, closet, race } = this.parts;
    const { target } = this;
    const { take } = target ?? {};
    if (take && take !== world.carry.held)
      return { label: `Take the ${take.cfg.say}`, use: () => void world.carry.take(take) };
    if (closet?.action) return closet.action;
    const also = target ? target.also?.() : world.tool ? null : (world.corn?.action ?? world.carry.action)?.also?.();
    if (also) return also;
    if (pc && target !== pc) return { label: pc.label(), use: pc.use };
    if (world.mower?.riding && world.mower.stuck)
      return { label: 'Pull the mower free', use: () => void world.mower!.pull() };
    return race?.offer ?? null;
  }

  // ------------------------------------------------ what the prompt says

  /** The line at the bottom of the screen. Nothing hides it. */
  private prompt(html: string) {
    $('prompt').classList.toggle('on', !!html);
    if (html === this.said) return;
    this.said = html;
    if (html) $('prompt').innerHTML = html;
  }

  /** What E and F do. */
  private now(own: Aiming) {
    const { world } = this.parts;
    const { target, second, game } = this;
    const f = second ? key('F', second.label) : '';
    const told = line(world.power.say) + line(world.tool?.hint);
    if (game)
      return (
        told + (target ? key('E', target.label()) + f : game.name) + (game.note ? `<small>${game.note}</small>` : '')
      );
    if (target)
      return told + (target.silent?.() ? '' : target.note ? line(target.label()) : key('E', target.label())) + f;
    if (own) {
      const gets = this.rides && !touch ? key('Q', 'Get off') : '';
      return told + key('E', own.label) + (world.mower?.riding ? '' : f) + gets;
    }
    return told + this.idle(f);
  }

  /** On the mower, unless Q first puts a drink into its cup holder. */
  private get rides() {
    return !!this.parts.world.mower?.riding && !this.parts.world.putting.cupped;
  }

  /** The prompt while nothing is looked at and nothing in the hand can be used. */
  private idle(f: string) {
    const { world, chase } = this.parts;
    if (world.mower?.riding) {
      if (this.cramped > 0) return 'There is no room to get off here';
      const view = touch ? '' : key('C', chase.wanted ? 'View from the seat' : 'View from behind');
      return (this.rides ? key('Q', touch ? '' : 'Get off') : '') + f + view;
    }
    if (world.swings.on) return world.swings.hint;
    if (world.carry.held) return line(world.carry.empty);
    if (world.ladder?.busyHere && world.ladder.climbing)
      return touch ? 'Push the stick up or down to climb' : '<kbd>W</kbd>up<kbd>S</kbd>down';
    return '';
  }

  /** What Q does. While something is in the hand, this always says where it goes, whatever else can be done here. */
  private puts(own: Aiming, lands: Lands) {
    const { world, throwing } = this.parts;
    const { carry, putting, tool } = world;
    const q = (what: string) => key('Q', touch ? '' : what);
    if (this.rides) return '';
    if (tool) return q(`Put the ${tool.name} ${tool.near ? 'back' : 'down'}`);
    if (world.ladder?.mine) return q('Lay it down');
    if (!carry.held || this.game || carry.busy) {
      const stands = this.sits && !this.game && !carry.busy && !(this.target ?? (own as Usable | null))?.silent?.();
      return stands ? q(training.on || world.swings.on ? 'Get off' : 'Get up') : '';
    }
    if (!lands) return putting.looking || throwing?.on ? '' : line('There is no room for it here');
    return q(lands.home ? 'Put it back' : putting.cupped ? 'Put it in the cup holder' : 'Put it down here');
  }

  private throws() {
    const { world, throwing } = this.parts;
    if (world.carry.held && !this.game) return throwing?.hint || world.recital.ukulele?.hint || '';
    return line(world.putting.back && 'Nobody could reach it there, so it is back beside you');
  }

  /** When there is nothing else to say. */
  private rest() {
    const { world } = this.parts;
    return (
      world.ladder?.hint ||
      world.tools.find(t => t.hint)?.hint ||
      world.corn?.hint ||
      (this.tip.left > 0 ? this.tip.say : '')
    );
  }

  /** The small line under it. */
  private score(own: Aiming) {
    const { world, signs, race, book } = this.parts;
    const s =
      own && world.corn?.action ? world.corn.game!.note : signs?.small || training.note || race?.note || book?.hint;
    return s ? `<small>${s}</small>` : '';
  }

  /** What the two buttons on phones say. */
  private label(lands: Lands) {
    const { world } = this.parts;
    const say = (b: HTMLButtonElement, s: string) => {
      if (b.textContent !== s) b.textContent = s;
    };
    if (this.second) say(this.more, this.second.label);
    if (world.ladder?.mine) say(this.put, 'Lay it down');
    else if (world.tool) say(this.put, world.tool.near ? 'Put it back' : 'Put it down');
    else if (world.carry.held) say(this.put, !lands ? 'No room here' : lands.home ? 'Put it back' : 'Put it here');
    else if (world.dartroom.darts?.state === 'out') say(this.put, 'Put the darts back');
    else if (this.sits) say(this.put, world.swings.on ? 'Get off' : 'Get up');
  }
}
type Aiming = { label: string; use: () => void } | null;
type Lands = ReturnType<World['putting']['land']>;
