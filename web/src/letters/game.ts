// Playing Sealed with Wax at the dining table: the eyes over the table, where every card and cube lies, and how they get there. table.ts loads this when the pouch is emptied,
// web/server/letters-table.ts says how the game stands, and panel.ts shows the own cards, the names, and the help. What the others hold is not known here: the service never sends it.
import * as THREE from 'three/webgpu';
import { BARON, CARDS, type Event, GUARD, HANDMAID, KING, playable, PRIEST, PRINCE, SPARE } from '../../server/letters';
import { LettersTable, type LettersTold } from '../../server/letters-table';
import { calm, touch } from '../engine/controls';
import { Board, ease, type Gaze, UP } from '../dining/board';
import { COMPUTER } from '../../server/seats';
import { Panel } from './panel';
import { CARD, COLORS, CROSS, CUBE, cut, MANY, NAMES, Pieces, THICK } from './pieces';
import type { CardTable } from './table';

const MIDDLE = 0.17;
const FOV = 42;
/** Where the players sit, in quarter turns to the left of the first one, by how many there are. */
const ROUND = [[], [0], [0, 2], [0, 1, 3], [0, 1, 2, 3]];
const HAND = 0.327;
const OPEN = 0.212;
/** Something on its way to the place where it belongs. */
interface Way {
  from: THREE.Vector3;
  t: number;
  long: number;
  wait: number;
  high: number;
}
interface Spot {
  at: THREE.Vector3;
  turn: number;
}
const m4 = new THREE.Matrix4();
const q4 = new THREE.Quaternion();
const e3 = new THREE.Euler();
const s3 = new THREE.Vector3(1, 1, 1);
/** Nobody puts a card down perfectly straight. */
const askew = (k: number) => {
  const v = Math.sin(k * 127.1) * 43758.5;
  return (v - Math.floor(v) - 0.5) * 2;
};

export class Game extends Board<LettersTold, CardTable, Pieces> {
  readonly panel: Panel;
  /** The card this visitor wants to play, and on whom. */
  pick = 0;
  whom = -1;
  private ways = new Map<string, Way>();
  private sent = -1;
  private side = 0;

  constructor(at: CardTable) {
    super(at, new Pieces(at.world, at.center, at.turn), {
      css: 'letters',
      names: NAMES,
      slant: 0.84,
      zoom: [0.8, 3.6],
      fov: FOV,
      from: LettersTable.from,
    });
    this.panel = new Panel(this);
  }
  get hand() {
    return this.told.mine?.hand ?? [];
  }
  get mine() {
    const t = this.told;
    return t.phase === 'on' && t.turn === this.me && this.me >= 0 && this.sent !== t.n;
  }
  play(guess = -1) {
    if (!this.mine || !this.pick) return;
    const { n } = this.told;
    this.sent = n;
    this.at.ask('play', n, this.pick, this.whom, guess);
    this.panel.draw();
  }

  // ---------------------------------------------- what every board needs, see board.ts

  protected packed() {
    this.ways.clear();
  }
  protected heard(t: LettersTold, was: LettersTold | null, quick: boolean) {
    const fresh = quick || calm || !was?.up;
    const more =
      !quick && was?.up && was.phase !== 'set' && was.round === t.round && t.log.length > was.log.length
        ? t.log.slice(was.log.length)
        : [];
    if (t.phase !== 'set' && t.players.length && !fresh) {
      if (was.round !== t.round || was.phase === 'set') this.dealt();
      else for (const e of more) this.happened(e, was);
    }
    if (this.busy && more.length) {
      for (const e of more) this.story.tell(this.words(e), COLORS[e.who], this.panel.picture(e.card));
      if (t.phase === 'show' || t.phase === 'over') this.story.tell(`${this.panel.winner}.`, COLORS[t.won[0]]);
      else if (this.mine && was!.turn !== t.turn) this.story.tell('Your turn', COLORS[this.me]);
    }
    if (fresh) this.ways.clear();
    if (was?.n !== t.n || was.round !== t.round || was.phase !== t.phase) {
      this.pick = 0;
      this.whom = -1;
      this.sent = -1;
    }
    if (this.busy && this.mine && was?.turn !== t.turn) this.sound('rug', 1.7, 0.5);
    if (this.busy && was?.phase === 'on' && (t.phase === 'show' || t.phase === 'over'))
      setTimeout(() => this.sound('click', 0.8, 0.7), 900);
  }
  protected arrive(from: THREE.Vector3) {
    this.side = Math.round(Math.atan2(from.x, from.z) / (Math.PI / 2));
    this.ways.clear();
  }
  protected drop() {
    this.pick = 0;
    this.whom = -1;
    if (this.panel.helping) this.panel.toggleHelp();
  }
  protected special(code: string) {
    const digit = /^(?:Digit|Numpad)([1-9])$/.exec(code)?.[1];
    if (digit) this.panel.digit(+digit - 1);
    return !!digit;
  }
  protected undoes() {
    if (!this.pick) return false;
    this.choose(this.pick);
    return true;
  }
  slide(dx: number, dy: number) {
    super.slide(dx, dy);
    this.panel.hover(this.cursor.x, this.cursor.y);
  }
  /** Seen from the side where this visitor sits. */
  protected ground() {
    return super.ground()?.applyAxisAngle(UP, (-this.side * Math.PI) / 2) ?? null;
  }
  protected seen(p: THREE.Vector3) {
    return { x: p.x, y: p.z - MIDDLE };
  }
  protected gaze(_camera: THREE.PerspectiveCamera, slim: boolean, dt: number): Gaze {
    const a = THREE.MathUtils.degToRad(slim ? 66 : 56);
    const far = (this.far = (slim ? 1.22 : 1.05) / this.reach.zoom);
    const q = (this.side * Math.PI) / 2;
    if (this.busy && !touch && this.reach.zoom > 1.05) this.reach.push(this.cursor, far * 0.6 * dt);
    this.reach.within(0.42, 0.5);
    const { pan } = this.reach;
    const z = (slim ? 0.13 : MIDDLE) + pan.y;
    return {
      aim: this.from(q, pan.x, z),
      eye: this.from(q, pan.x, z + Math.cos(a) * far, Math.sin(a) * far),
      fov: slim ? 56 : FOV,
    };
  }
  protected move(dt: number) {
    const any = this.ways.size > 0;
    for (const [key, w] of this.ways) {
      if (w.wait > 0) {
        w.wait -= dt;
        continue;
      }
      w.t += dt / w.long;
      if (w.t < 1) continue;
      this.ways.delete(key);
      if (this.near) this.sound(key[0] === 'c' ? 'click' : 'rug', key[0] === 'c' ? 1.3 : 2.1, 0.25);
    }
    return any;
  }

  /** Whom a card can be played on, as letters.ts sees it. */
  targets(card: number) {
    const { needs } = CARDS[card];
    return !needs
      ? []
      : this.told.players.flatMap((p, i) => (!p.out && (i === this.me ? needs === 'any' : !p.safe) ? [i] : []));
  }
  choose(card: number) {
    if (!this.mine || !this.hand.includes(card) || !playable(card, this.hand)) return;
    this.pick = this.pick === card ? 0 : card;
    const all = this.pick ? this.targets(card) : [];
    this.whom = all.length === 1 ? all[0] : -1;
    this.sound('rug', 2, 0.35);
    this.panel.draw();
  }
  aimAt(i: number) {
    if (!this.targets(this.pick).includes(i)) return;
    this.whom = i;
    if (this.pick === GUARD) this.panel.draw();
    else this.play();
  }

  /** What happened, in words. */
  words(e: Event) {
    const own = e.who === this.me;
    const a = this.name(e.who, true);
    const to =
      e.target === e.who ? (own ? 'yourself' : 'themselves') : e.target === this.me ? 'you' : this.name(e.target, true);
    const whose = e.target === this.me ? 'your' : `${this.name(e.target, true)}'s`;
    const does = (you: string, they: string) => (own ? you : they);
    const card = CARDS[e.card].name;
    const out = e.out.map(i => (i === this.me ? 'You are out' : `${this.name(i, true)} is out`));
    const what = e.idle
      ? `${a} ${does('play', 'plays')} the ${card}, but nobody can be picked`
      : e.card === GUARD
        ? `${a} ${does('ask', 'asks')} ${to} for the ${CARDS[e.guess].name}. ${e.hit ? 'Right' : 'Wrong'}`
        : e.card === PRIEST
          ? `${a} ${does('look', 'looks')} at ${whose} card`
          : e.card === BARON
            ? `${a} ${does('compare', 'compares')} cards with ${to}${e.out.length ? '' : '. They are the same'}`
            : e.card === HANDMAID
              ? `${a} ${does('play', 'plays')} the Handmaid. Nobody can pick ${does('you', 'them')} for a round`
              : e.card === PRINCE
                ? `${a} ${does('play', 'plays')} the Prince on ${to}. The ${CARDS[e.thrown].name} is thrown away`
                : e.card === KING
                  ? `${a} ${does('swap', 'swaps')} cards with ${to}`
                  : `${a} ${does('play', 'plays')} the ${card}`;
    return [what, ...out].join('. ') + '.';
  }

  // ---------------------------------------------- where things are. Local: seen from the middle of the table

  /** Which way somebody sits. The visitor who plays sits where they stand, and the others follow to the left. */
  private angle(i: number) {
    const n = Math.max(1, this.told.seats.length);
    const k = (((i - Math.max(0, this.me)) % n) + n) % n;
    return ((this.side - ROUND[n][k]) * Math.PI) / 2;
  }
  private from(a: number, x: number, z: number, y = 0) {
    return new THREE.Vector3(x, y, z).applyAxisAngle(UP, a);
  }
  private get pile(): Spot {
    const a = (this.side * Math.PI) / 2;
    return { at: this.from(a, -0.052, -0.005), turn: a };
  }
  /** The k-th card in somebody's hand, face down in front of them. */
  private held(i: number, k = 0): Spot {
    const a = this.angle(i);
    const two = (this.told.players[i]?.cards ?? 1) > 1;
    return {
      at: this.from(a, two ? (k - 0.5) * 0.04 : 0, HAND, k * THICK * 1.5),
      turn: a + (two ? (0.5 - k) * 0.12 : askew(i + 3) * 0.05),
    };
  }
  private laid(i: number, k: number): Spot {
    const a = this.angle(i);
    const n = this.told.players[i].played.length;
    const step = Math.min(0.026, 0.13 / Math.max(1, n - 1));
    return {
      at: this.from(a, (k - (n - 1) / 2) * step, OPEN + askew(i * 9 + k) * 0.003, k * THICK * 1.2),
      turn: a + askew(i * 5 + k * 3) * 0.06,
    };
  }
  private send(key: string, from: THREE.Vector3, wait = 0, high = 0.05) {
    this.ways.set(key, { from: from.clone(), t: 0, long: 0.55, wait, high });
  }
  /** A new round: everybody gets a card, one after the other, and whoever begins a second one. */
  private dealt() {
    const t = this.told;
    const n = t.players.length;
    const top = this.pile.at;
    this.ways.clear();
    for (let k = 0; k < n; k++) this.send(`h${(t.first + k) % n}/0`, top, 0.25 + k * 0.22);
    if (t.turn >= 0) this.send(`h${t.turn}/1`, top, 0.5 + n * 0.22);
    this.sound('rug', 1.4, 0.6);
  }
  private happened(e: Event, was: LettersTold) {
    const t = this.told;
    const top = this.pile.at;
    const put = (i: number, back: number, wait: number) =>
      this.send(`p${i}/${t.players[i].played.length - back}`, this.held(i).at, wait);
    const thrown = e.thrown ? 1 : 0;
    const gone = (i: number) =>
      e.out.includes(i) &&
      t.players[i].played.length >
        (was.players[i]?.played.length ?? 0) + (i === e.who ? 1 : 0) + (i === e.target ? thrown : 0)
        ? 1
        : 0;
    const later = 0.75;
    put(e.who, 1 + gone(e.who) + (e.target === e.who ? thrown : 0), 0);
    if (thrown) {
      put(e.target, 1, later);
      this.send(`h${e.target}/0`, top, later + 0.35);
    }
    for (const i of e.out) if (!thrown) put(i, 1, later);
    if (e.card === KING && e.target >= 0) {
      this.send(`h${e.who}/0`, this.held(e.target).at, later, 0.07);
      this.send(`h${e.target}/0`, this.held(e.who).at, later, 0.03);
    }
    if (t.turn >= 0) this.send(`h${t.turn}/1`, top, later + (e.card === KING || thrown ? 0.7 : 0.1));
    if (t.won.length)
      for (const i of t.won)
        this.send(`c${i}/${t.seats[i].cubes - 1}`, this.from((this.side * Math.PI) / 2, 0.075, 0, 0.09), 1.2, 0.1);
    this.sound('rug', 1.8, 0.45);
  }
  private now(key: string, to: THREE.Vector3) {
    const w = this.ways.get(key);
    if (!w) return to;
    const k = ease(Math.min(1, w.t));
    const p = new THREE.Vector3().lerpVectors(w.from, to, k);
    p.y += w.high * 4 * k * (1 - k) + 0.002;
    return p;
  }

  /** Writes all shapes again. */
  protected write() {
    const { pieces: p } = this;
    const t = this.told;
    const open = t.phase === 'show' || t.phase === 'over';
    const pile = this.pile;
    const a = (this.side * Math.PI) / 2;
    let k = 0;
    let s = 0;
    const flat = (at: THREE.Vector3, turn: number, x: number, z: number, y = 0.0003) =>
      m4.compose(new THREE.Vector3(at.x, y, at.z), q4.setFromEuler(e3.set(0, turn, 0)), new THREE.Vector3(x, 1, z));
    const shade = (m: THREE.Matrix4 | null) => p.soft.set(s++, m);
    const card = (at: THREE.Vector3, turn: number, kind: number) => {
      if (k < MANY) p.cards.set(k++, m4.compose(at, q4.setFromEuler(e3.set(0, turn, 0)), s3.set(1, 1, 1)), cut(kind));
    };
    // The pile, and below it, crosswise, the card that was put aside. Before a game, all cards lie there
    const left = t.phase === 'set' ? 16 : t.left;
    if (t.phase === 'set' || t.aside || t.left) shade(flat(pile.at, a, CARD[0] * 1.3, CARD[1] * 1.22));
    if (t.aside) {
      card(this.from(a, -0.052, -0.005), a + Math.PI / 2, 0);
      shade(flat(pile.at, a + Math.PI / 2, CARD[0] * 1.3, CARD[1] * 1.22));
    }
    for (let i = 0; i < left; i++) card(pile.at.clone().setY((i + 1) * THICK * 1.15), a + askew(i + 1) * 0.018, 0);
    t.spare.forEach((c, i) =>
      card(
        this.from(a, -0.052 - 0.078 - (SPARE - 1 - i) * 0.045, -0.005 + askew(i + 7) * 0.003, i * THICK * 1.2),
        a + askew(i + 3) * 0.05,
        c,
      ),
    );
    if (t.spare.length)
      shade(flat(this.from(a, -0.052 - 0.078 - 0.045, -0.005), a, CARD[0] * 1.3 + 0.09, CARD[1] * 1.22));
    t.players.forEach((q, i) => {
      for (let j = 0; j < q.played.length; j++) {
        const l = this.laid(i, j);
        const at = this.now(`p${i}/${j}`, l.at);
        card(at, l.turn, q.played[j]);
        if (!j)
          shade(
            flat(
              this.laid(i, 0).at.lerp(this.laid(i, q.played.length - 1).at, 0.5),
              l.turn,
              CARD[0] * 1.3 + this.laid(i, 0).at.distanceTo(this.laid(i, q.played.length - 1).at),
              CARD[1] * 1.22,
            ),
          );
      }
      for (let j = 0; j < q.cards; j++) {
        const l = this.held(i, j);
        const at = this.now(`h${i}/${j}`, l.at);
        card(at, l.turn, open ? q.open : 0);
        if (at === l.at) shade(flat(at, l.turn, CARD[0] * 1.28, CARD[1] * 1.2));
      }
    });
    for (; k < MANY; k++) p.cards.set(k, null);
    // A red cross where the card of somebody lay who is out, once their last card has landed
    for (let i = 0; i < 4; i++) {
      const q = t.players[i];
      const out = t.phase !== 'set' && !!q?.out && ![...this.ways.keys()].some(w => w.startsWith(`p${i}/`));
      p.cross.set(
        i,
        out
          ? m4.compose(
              this.held(i).at.setY(0.0009),
              q4.setFromEuler(e3.set(0, this.angle(i) + askew(i + 11) * 0.12, 0)),
              s3.set(CROSS, 1, CROSS),
            )
          : null,
        (u, v) => [u, v],
      );
    }
    // The own seal to the left of the card, cubes to the right
    let c = 0;
    for (let i = 0; i < 4; i++) {
      const at = i < t.seats.length ? this.from(this.angle(i), -0.078, HAND - 0.008) : null;
      p.seals[i].set(0, at && m4.compose(at, q4.setFromEuler(e3.set(0, i * 2.1, 0)), s3.set(1, 1, 1)));
      if (at) shade(flat(at, 0, 0.034, 0.034));
    }
    t.seats.forEach((q, i) => {
      for (let j = 0; j < q.cubes && c < 24; j++) {
        const l = this.from(
          this.angle(i),
          0.078 + (j % 3) * 0.0172,
          HAND - 0.02 + Math.floor(j / 3) * 0.0175,
          CUBE / 2,
        );
        const at = this.now(`c${i}/${j}`, l);
        p.cubes.set(c++, m4.compose(at, q4.setFromEuler(e3.set(0, askew(i * 7 + j) * 0.35, 0)), s3.set(1, 1, 1)));
        if (at === l) shade(flat(l, 0, CUBE * 1.7, CUBE * 1.7));
      }
    });
    for (; c < 24; c++) p.cubes.set(c, null);
    p.pouch.position.copy(this.from(a, 0.068, -0.012));
    p.pouch.rotation.y = a;
    shade(flat(p.pouch.position, a, 0.15, 0.145));
    while (s < p.soft.most) p.soft.set(s++, null);
    p.root.updateMatrixWorld(true);
    p.stir();
  }
  protected click() {
    const { x, y } = this.cursor;
    if (!this.choices.press(x, y)) this.panel.click(x, y);
  }
  get status() {
    const t = this.told;
    if (t.phase === 'set')
      return this.me < 0
        ? 'Take a place to play'
        : t.seats.length < 2
          ? 'Add a computer, or wait for somebody to join'
          : 'Ready when you are';
    if (t.phase === 'over' || t.phase === 'show') return this.panel.winner;
    if (this.mine)
      return !this.pick
        ? 'Your turn. Play one of your two cards'
        : this.pick === GUARD && this.whom >= 0
          ? 'Which card do they hold?'
          : this.targets(this.pick).length
            ? 'Whom?'
            : 'Play it?';
    const s = t.seats[t.turn];
    return s?.who === COMPUTER
      ? `${NAMES[t.turn]} thinks`
      : s?.stand
        ? `The computer plays for ${NAMES[t.turn]}`
        : t.turn === this.me
          ? ''
          : `${NAMES[t.turn]}'s turn`;
  }
}
