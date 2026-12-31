// The games at the dart board: which one is played, who plays, what the prompts say, and what the other visitors see. match.ts has the rules, darts.ts the throwing.
import * as THREE from 'three/webgpu';
import { Chalk, type Slate } from './chalk';
import { RADIUS, REACH, type DartSpot, type Darts } from './darts';
import { CLOCK, CRICKET, DOWN, GAMES, HIGH, LAST, Match, PRACTICE, ROUNDS } from './match';
import type { Shared } from './cooking';

const HINTS = [
  'Free practice',
  'From 301 down to exactly zero',
  'Hit 1 to 20 in order',
  `The most points in ${ROUNDS} rounds`,
  'Hit 15 to 20 and the bull three times each',
];
const HEADS: [string, string][] = [
  ['', ''],
  ['301', 'GAME'],
  ['AROUND', 'THE CLOCK'],
  ['HIGH', 'SCORE'],
  ['CRICKET', ''],
];
const LOST = 3;
const AWAY = 12; // seconds without a sign of a player before the game ends, and how long they may leave the room
const NOBODY = [0, 0, 0, 0, 0, 0, 0, 0];
const FLIGHT = 0.32;

/** What this game has to know about the house. */
interface House {
  me: () => number;
  shared: Map<string, Shared>;
  /** Where another visitor stands, and whether they have darts in their hand. null: not here any more. */
  other: (who: number) => { at: THREE.Vector3; darts: boolean } | null;
  /** Whether somebody stands in the room of the board. */
  inside: (at: THREE.Vector3) => boolean;
  isOpen: () => boolean;
  stuck: (at: THREE.Vector3) => void;
  /** The first thing in the way, for darts beside the board. */
  hit: (ray: THREE.Ray, far: number) => { distance: number } | null;
}

export class Contest {
  /** The game that goes on, or the last one until another begins. null: free practice. */
  match: Match | null = null;
  chosen = PRACTICE;
  /** Which other visitor has the darts, or -1. */
  holder = -1;
  /** Asks to join, the last word heard about that, and how long ago the question was. */
  private asked = -1;
  private word = -1;
  private since = 0;
  private lefts = 3;
  private spots = [0, 0, 0];
  private flying: { dart: THREE.Object3D; from: THREE.Vector3; to: THREE.Vector3; t: number; way: THREE.Vector3 }[] =
    [];
  private seen = 0;
  private lost = 0;
  private away = [0, 0];
  private history: [string[], string[]] = [[], []];
  private key = '';

  constructor(
    private darts: Darts,
    private chalk: Chalk,
    private house: House,
  ) {
    house.shared.set('darts', {
      start: '-1,3,0,0,0',
      news: () =>
        this.mine
          ? [this.me, darts.left, ...this.spots]
          : this.holder < 0
            ? [-1, 3, 0, 0, 0]
            : [this.holder, this.lefts, ...this.spots],
      hear: v => this.hear(v),
    });
    house.shared.set('darts:game', {
      start: NOBODY.join(),
      news: () => this.match?.state ?? [0, this.chosen, 0, 0, 0, 0, 0, 0],
      hear: v => {
        if (v[0]) this.match = Match.from(v) ?? this.match;
        else {
          this.match = null;
          this.chosen = GAMES[v[1]] ? v[1] : PRACTICE;
        }
        if (this.match) this.chosen = this.match.game;
        if (this.asked >= 0 && this.match?.side(this.asked) === 1) this.asked = this.word = -1;
      },
    });
    house.shared.set('darts:second', {
      start: '-1',
      news: () => [this.asked >= 0 ? this.asked : this.word],
      hear: ([who]) => {
        this.word = who;
        this.join(who);
      },
    });
    darts.contest = this;
  }

  private get me() {
    return this.house.me();
  }
  /** Nobody plays, so the slate is free. */
  get idle() {
    return !this.mine && this.holder < 0 && this.asked < 0 && (!this.match || this.match.over);
  }
  /** Takes an old score off the slate. */
  wipe() {
    if (this.idle && (this.match || this.chosen !== PRACTICE)) {
      this.match = null;
      this.chosen = PRACTICE;
      this.score();
    }
  }
  /** This visitor plays, or has asked to. */
  get busy() {
    return (
      this.mine || (this.asked >= 0 && this.asked === this.me) || (!!this.match && !this.match.over && this.side >= 0)
    );
  }
  private get mine() {
    return this.darts.state === 'out';
  }
  private get side() {
    return this.match?.side(this.me) ?? -1;
  }

  // ---------------------------------------------- what the visitor does

  private take() {
    this.home();
    this.darts.take();
    this.seen = 0;
    this.spots = [0, 0, 0];
  }
  /** Begins the chosen game. Whoever played the last one together plays again. */
  private begin() {
    const old = this.match;
    const { me } = this;
    const other =
      old?.over && old.ending === 'won' && old.two && old.side(me) >= 0 ? old.players[old.side(me) ? 0 : 1] : -1;
    const together = other >= 0 && !!this.house.other(other);
    this.match =
      this.chosen === PRACTICE
        ? null
        : together
          ? new Match(this.chosen, old!.players[0], old!.players[1])
          : new Match(this.chosen, me);
    if (together) this.match!.turn = this.match!.side(me) as 0 | 1;
    this.history = [[], []];
    this.key = '';
    this.away = [0, 0];
    this.take();
  }
  /** The darts come out of the board: the next turn begins, here or for the other one. */
  private collect() {
    const m = this.match!;
    m.next();
    if (m.now === this.me) this.take();
    else this.back();
  }
  private back() {
    this.darts.rest();
    this.spots = [0, 0, 0];
    this.seen = 0;
  }
  /** Puts the darts into the rack. In the middle of a turn that ends the game. */
  put() {
    const m = this.match;
    this.back();
    if (!m || m.over) return;
    if (!m.two) this.match = null;
    else if (m.done) m.next();
    else m.quit();
  }
  private change() {
    if (this.mine) this.back();
    this.match = null;
    this.chosen = (this.chosen + 1) % GAMES.length;
  }
  /** Somebody at the board wants to play along. Only the one with the darts answers. */
  private join(who: number) {
    const m = this.match;
    if (who < 0 || who === this.me || !m || m.two || m.players[0] !== this.me) return;
    this.match = m.over ? new Match(m.game, m.players[0], who) : m.join(who, this.darts.landed);
    this.history = [[], []];
    this.key = '';
    this.away = [0, 0];
  }

  /** What can be done at the board. undefined: as in free practice. */
  aim(item: string, distance: number, board: boolean, lean: boolean, flies: boolean): DartSpot | null | undefined {
    const { match: m, me, side } = this;
    const near = distance < REACH;
    const same = { name: 'Dart board', item, distance };
    const F = { label: 'Another game', use: () => this.change() };
    const over = !!m?.over;
    if (this.mine) {
      if (!m) return undefined;
      if (flies) return { ...same, lean };
      const last = this.darts.landed.at(-1);
      const left = this.darts.left;
      if (over)
        return near
          ? { ...same, action: 'Play again', use: () => this.begin(), also: F, note: this.result() }
          : { ...same, name: this.result(), note: 'Walk up to collect the darts', lean: lean && !!last };
      if (m.done || !left) {
        const what = m.done ? this.turn() : 'A new game for two';
        return near
          ? {
              ...same,
              action: 'Pick up the darts',
              use: () => (m.done ? this.collect() : this.take()),
              note: m.two && m.done ? `${what}. Now it is their turn` : what,
            }
          : { ...same, name: what, note: 'Walk up to collect the darts', lean };
      }
      if (near)
        return board
          ? {
              ...same,
              action: 'Put the darts back',
              use: () => this.put(),
              note: 'That ends the game. Or step back to the line to throw',
            }
          : { ...same, name: 'Step back to the line' };
      const said = last && m.thrown ? `${last.name}. ` : '';
      if (!lean) return { ...same, name: 'Step back to the line', note: m.aim() };
      return {
        ...same,
        action: 'Throw',
        far: true,
        lean,
        use: () => this.darts.throw(),
        note: `${said}${m.aim()}. ${left} ${left === 1 ? 'dart' : 'darts'} left`,
      };
    }
    if (!this.house.isOpen()) return null;
    const yours = !!m && !over && side >= 0 && (this.holder < 0 ? m.now === me : m.done && m.now !== me);
    if (!near) return yours ? { ...same, name: 'Your turn', note: 'Walk up and take the darts' } : null;
    if (!board) return null;
    if (yours)
      return {
        ...same,
        action: 'Take the darts',
        use: () => {
          if (this.holder >= 0) m!.next();
          this.take();
        },
        note: `Your turn. ${m!.done ? '' : m!.aim()}`,
      };
    if (m && !over)
      return side < 0 && !m.two && this.holder >= 0
        ? {
            ...same,
            action: 'Join in',
            use: () => {
              this.asked = me;
              this.since = 0;
            },
            note: this.asked >= 0 ? 'One moment' : `${GAMES[m.game]}. It starts over for two`,
          }
        : { ...same, name: side < 0 ? 'Somebody is playing' : 'It is their turn', note: m.aim() };
    if (this.holder >= 0 && !(over && side >= 0))
      return m && !m.two
        ? {
            ...same,
            action: 'Join in',
            use: () => {
              this.asked = me;
              this.since = 0;
            },
            note: `${GAMES[m.game]}, for two`,
          }
        : { ...same, name: 'Somebody is playing' };
    return {
      ...same,
      action: over && side >= 0 ? 'Play again' : 'Take the darts',
      use: () => this.begin(),
      also: F,
      note:
        over && side >= 0
          ? this.result()
          : `${this.chosen === PRACTICE ? '' : `${GAMES[this.chosen]}: `}${HINTS[this.chosen]}`,
    };
  }
  /** How this turn went. */
  private turn() {
    const m = this.match!;
    const s = m.scores[m.turn];
    return m.bust
      ? 'Too many. That turn does not count'
      : m.game === CLOCK
        ? `Next is ${s}`
        : m.game === CRICKET
          ? m.two
            ? `You ${s}, they ${m.scores[m.turn ? 0 : 1]}. ${m.aim()}`
            : m.aim()
          : m.game === DOWN
            ? `You scored ${this.darts.total}, ${s} to go`
            : `You scored ${this.darts.total}, ${s} in all`;
  }
  private result() {
    const m = this.match!;
    const i = this.side;
    if (m.ending === 'left') return i < 0 ? 'The game is over' : 'The other one left. The game is over';
    if (!m.two)
      return m.game === HIGH
        ? `${m.scores[0]} points in ${ROUNDS} rounds`
        : m.game === CRICKET
          ? `All closed with ${m.darts} darts`
          : `Done in ${m.visits + 1} rounds`;
    return m.winner === 2 ? 'A draw' : m.winner === i ? 'You won' : i < 0 ? 'The game is over' : 'They won';
  }

  // ---------------------------------------------- what the others do

  private hear(v: number[]) {
    const { me } = this;
    const [who, left, ...spots] = v;
    if (who === me && !this.mine) {
      this.home();
      return;
    } // my own darts from before a reload
    if (who < 0) {
      if (!this.mine) this.home();
      return;
    }
    if (who === me) return;
    if (this.mine) this.back();
    if (this.holder !== who) {
      this.home();
      this.holder = who;
      this.lost = 0;
      for (const d of this.darts.darts) {
        this.darts.free(d);
        d.visible = false;
      }
    }
    this.lefts = left;
    spots.forEach((n, i) => {
      const d = this.darts.darts[i];
      if (!d || n === this.spots[i]) return;
      this.spots[i] = n;
      this.flying = this.flying.filter(f => f.dart !== d);
      if (!n) {
        d.visible = false;
        return;
      }
      const { at, way } = this.place(n);
      const from = this.house.other(who)?.at;
      d.visible = true;
      if (from && from.distanceTo(at) < 8)
        this.flying.push({ dart: d, from: from.clone().setY(from.y + 1.5), to: at, t: 0, way });
      else this.set(d, at, way);
    });
  }
  /** Nobody else has the darts any more. */
  private home() {
    this.flying = [];
    if (this.holder >= 0) {
      this.holder = -1;
      this.darts.rest();
    }
    this.spots = [0, 0, 0];
    this.lefts = 3;
  }
  private set(d: THREE.Object3D, at: THREE.Vector3, way: THREE.Vector3) {
    d.position.copy(at);
    d.lookAt(at.clone().add(way));
  }

  /** Where a dart is, as one number: seen from the front of the board, in millimeters. Below zero on the floor, with how far in front. */
  private spot(d: THREE.Object3D) {
    const p = d.getWorldPosition(new THREE.Vector3()).applyMatrix4(this.darts.toBoard);
    const low = d.getWorldPosition(new THREE.Vector3()).y < this.darts.ground + 0.05;
    const two = (v: number) => Math.min(4998, Math.max(0, Math.round(v * 1000) + 2500));
    const n = (two(p.x) * 5000 + two(low ? p.z - 2.5 : p.y) + 1) / 1000;
    return low ? -n : n;
  }
  private place(n: number) {
    const k = Math.round(Math.abs(n) * 1000) - 1;
    const x = (Math.floor(k / 5000) - 2500) / 1000;
    const y = ((k % 5000) - 2500) / 1000;
    const { fromBoard, ground } = this.darts;
    const out = new THREE.Vector3(0, 0, 1).transformDirection(fromBoard);
    if (n < 0) {
      const at = new THREE.Vector3(x, 0, y + 2.5).applyMatrix4(fromBoard).setY(ground + 0.012);
      return {
        at,
        way: out
          .clone()
          .negate()
          .applyAxisAngle(new THREE.Vector3(0, 1, 0), x * 9),
      };
    }
    const at = new THREE.Vector3(x, y, 0).applyMatrix4(fromBoard);
    const way = out.clone().negate().setY(-0.12).normalize();
    if (Math.hypot(x, y) >= RADIUS) {
      const from = at.clone().addScaledVector(out, 0.6);
      const h = this.house.hit(new THREE.Ray(from, out.clone().negate()), 1);
      if (h) at.copy(from).addScaledVector(out, -h.distance);
    }
    return { at: at.addScaledVector(out, -0.01), way };
  }

  /** Runs in every picture. */
  update(dt: number) {
    const { match: m, darts, house, me } = this;
    if (this.mine)
      while (this.seen < darts.landed.length) {
        const i = this.seen++;
        m?.land(darts.landed[i]);
        this.spots[i] = this.spot(darts.darts[i]);
      }
    darts.stopped = this.mine && !!m && m.done;
    if (this.asked >= 0 && (this.since += dt) > LOST) this.asked = this.word = -1;
    this.flying = this.flying.filter(f => {
      f.t += dt;
      const k = Math.min(1, f.t / FLIGHT);
      const at = f.from.clone().lerp(f.to, k);
      at.y += 0.5 * k * (1 - k);
      this.set(f.dart, at, f.way);
      if (k === 1) house.stuck(f.to);
      return k < 1;
    });
    if (this.holder >= 0) {
      const o = house.other(this.holder);
      this.lost = o?.darts ? 0 : this.lost + dt;
      if (this.lost > LOST) this.home();
    }
    // A game ends when a player is gone
    if (m && !m.over) {
      let all = true;
      m.players.forEach((who, i) => {
        if (who < 0) return;
        const at = who === me ? darts.camera.position : house.other(who)?.at.setY(darts.ground + 1);
        this.away[i] = at && house.inside(at) ? 0 : this.away[i] + dt * (at ? LOST / AWAY : 1);
        if (this.away[i] <= LOST) all = false;
        else if (m.two) m.quit();
      });
      if (all) {
        if (this.mine) this.back();
        this.match = null;
      }
    }
    this.score();
  }
  private score() {
    const m = this.match;
    const key = `${m?.state.join() ?? ''}|${this.chosen}|${this.me}|${this.mine ? darts(this.darts) : ''}`;
    if (key === this.key) return;
    this.key = key;
    if (!m && this.chosen === PRACTICE) {
      this.history = [[], []];
      this.chalk.show(null);
      return;
    }
    if ((m?.game ?? this.chosen) === CRICKET) {
      this.history = [[], []];
      this.chalk.show(this.cricket(m));
      return;
    }
    const game = m?.game ?? this.chosen;
    const i = this.side;
    const fresh = !m || (!m.visits && !m.thrown);
    if (fresh) this.history = [[], []];
    const start = game === DOWN ? '301' : game === CLOCK ? '1' : '0';
    const columns = (m?.two ? [0, 1] : [0]).map(k => {
      const list = this.history[k];
      const value = m ? (game === CLOCK && m.scores[k] > 20 ? '20' : String(m.scores[k])) : start;
      if (!list.length) {
        if (!m?.visits) list.push(start);
        if (list[0] !== value && (m?.visits || m?.done)) list.push(value);
      } // a new line when the turn is over, not for every dart
      else if (m && (m.done || m.turn !== k || m.over) && list.at(-1) !== value) list.push(value);
      return {
        name: m?.two ? (i < 0 ? ['ONE', 'TWO'][k] : k === i ? 'YOU' : 'THEM') : '',
        scores: [...list],
        turn: !!m && !m.over && m.turn === k,
        won: !!m && m.ending === 'won' && (m.winner === k || m.winner === 2),
      };
    });
    this.chalk.show({
      head: HEADS[game],
      columns,
      darts:
        m && !m.two && this.mine
          ? this.darts.landed.map(d =>
              game === CLOCK
                ? (/\d+$/.exec(d.name)?.[0] ?? (d.points ? String(d.points) : '-'))
                : d.points
                  ? String(d.points)
                  : '-',
            )
          : [],
    } satisfies Slate);
  }
  /** Cricket is written its own way: the numbers in the middle, the marks beside them, and the points below. */
  private cricket(m: Match | null): Slate {
    const i = this.side;
    const two = !!m?.two;
    const round = m ? Math.min(m.round, two ? LAST : 99) : 1;
    const column = (k: number) => ({
      name: !two ? (k ? 'DARTS' : '') : i < 0 ? ['ONE', 'TWO'][k] : k === i ? 'YOU' : 'THEM',
      scores: two ? [String(m!.scores[k])] : k ? [String(m?.darts ?? 0)] : [],
      turn: two && !m!.over && m!.turn === k,
      won: !!m && m.ending === 'won' && (two ? m.winner === k || m.winner === 2 : k === 1),
    });
    return {
      head: [HEADS[CRICKET][0], two ? `ROUND ${round}` : ''],
      columns: [column(0), column(1)],
      darts: [],
      marks: m?.marks ?? new Match(CRICKET, -1).marks,
      two,
    };
  }
}
const darts = (d: Darts) => d.landed.map(l => l.name).join('/');
