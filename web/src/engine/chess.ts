// Playing chess at the coffee table: the eyes go over the board, the mouse or a finger chooses pieces and squares, and the computer thinks when nobody else plays.
// chess-table.ts loads this when somebody begins, and web/server/table.ts says how the game stands.
import * as THREE from 'three/webgpu';
import { from, move, Position, QUEEN, to } from '../../server/chess';
import { type ChessTold, COMPUTER, NOBODY, Table } from '../../server/table';
import { clockTime, ChessSet } from './chess-set';
import { TIP, type ChessTable } from './chess-table';
import { Choices } from './choices';
import { calm, touch } from './controls';
import type { Player } from './player';

const FOV = 46;
const LEAN = 58;
const NEAR = 3.2;
const WALKS = /^Key[WASD]$/; // how much is in view while playing, how steep the eyes look down, how far a player may walk away before it counts
const PIECES: [number, string][] = [
  [5, 'Queen'],
  [4, 'Rook'],
  [3, 'Bishop'],
  [2, 'Knight'],
];

export class Chess {
  /** The visitor looks at the board, and the keys and the mouse belong to it. */
  busy = false;
  readonly set: ChessSet;
  private p = new Position();
  private table: Table | null = null;
  private near = 0;
  /** The pointer, in pixels of the page, and what it is on. */
  private cursor = new THREE.Vector2();
  private over = -1;
  private atClock = false;
  private tip = document.createElement('div');
  private pointed = !touch;
  private chosen = -1;
  private goals: number[] = [];
  private pawn = -1;
  private shown: ChessTold | null = null;
  private mind: Worker | null = null;
  private asked = -1;
  private since = 0;
  private camera: THREE.PerspectiveCamera | null = null;
  private here = true;
  private checked = 0;
  private note = '';
  private noted = 0;
  private beaten = 0;
  private side = 0;
  private view = new THREE.Quaternion();
  private spot = new THREE.Vector3();
  private readonly choices = new Choices();
  private bar = document.createElement('div');
  private drawn = '';

  constructor(private at: ChessTable) {
    this.set = new ChessSet(at.world, at.at, at.chunk);
    this.bar.id = 'board';
    this.bar.hidden = true;
    this.tip.id = 'chesstip';
    this.tip.hidden = true;
    this.tip.innerHTML = TIP;
    this.tip.setAttribute('aria-hidden', 'true');
    document.body.append(this.bar, this.tip);
  }
  private get told() {
    return this.at.told;
  }
  private get me() {
    return this.at.side;
  }
  private get on() {
    return this.told.players[0] !== NOBODY && !this.told.over;
  }
  private get turn() {
    return this.told.moves.length % 2;
  }
  private get mine() {
    return this.on && this.me >= 0 && this.turn === this.me;
  }
  private get alone_() {
    return this.on && this.me >= 0 && this.told.players[1 - this.me] === COMPUTER;
  }

  // ---------------------------------------------- how the game stands

  /** quick: the first news, about a game that has been going on. */
  hear(quick = false) {
    const t = this.told;
    const was = this.shown;
    const idle = t.players[0] === NOBODY;
    this.shown = t;
    if (this.table && this.at.link) this.table = null;
    const fresh =
      !was ||
      was.moves.length > t.moves.length ||
      was.moves.some((m, i) => m !== t.moves[i]) ||
      !!was.turned !== !!t.turned;
    if (!fresh && was.moves.length === t.moves.length && idle === (was.players[0] === NOBODY)) {
      this.told_(was);
      return;
    }
    if (fresh) {
      this.p = new Position();
      for (const m of t.moves) this.p.play(m);
    } else for (const m of t.moves.slice(was!.moves.length)) this.p.play(m);
    this.set.show(idle ? null : t.moves, !idle && !!t.turned, quick || (!was && t.moves.length > 1));
    if (idle && this.set.still) this.set.join();
    this.drop();
    this.asked = -1;
    if (idle && this.busy) this.leave();
    this.told_(was);
    this.mark();
  }
  /** Says in a few words what the other one did, if it cannot be seen on the board. */
  private told_(was: ChessTold | null) {
    const t = this.told;
    const i = this.me;
    if (!was || i < 0) return;
    const o = 1 - i;
    if (was.draw === i && t.draw < 0 && this.on && t.moves.length === was.moves.length)
      this.say(t.players[o] === COMPUTER ? 'The computer wants to play on' : 'They want to play on');
    if (t.players[o] !== COMPUTER && was.players[o] === COMPUTER && this.on) this.say('Somebody plays against you now');
    if (t.away[o] !== was.away[o] && this.on) this.say(t.away[o] ? 'They went away for a moment' : 'They are back');
    if (!was.over && t.over) this.beaten = 0;
  }
  private say(text: string) {
    this.note = text;
    this.noted = 4;
  }

  /** Without a service: this page keeps the table. Null: goes on with the game as it was. */
  alone(m: unknown[] | null) {
    const t = Date.now();
    const { who } = this.at.world;
    if (!this.table) {
      this.table = Table.from(this.told, who, t);
    }
    if (m && !this.table.ask(who, '', m, t)) return;
    this.at.hear(this.table.told(t));
    if (!this.told.moves.length || !this.on) return;
    this.mark();
  }

  // ---------------------------------------------- looking at the board

  open() {
    if (this.busy) return;
    const { world } = this.at;
    if (world.carry.held) world.putting.aside();
    this.busy = true;
    this.near = Math.min(this.near, 1);
    this.cursor.set(innerWidth / 2, innerHeight * 0.62);
    this.pointed = !touch;
    this.aside();
    this.mark();
  }
  leave() {
    if (!this.busy) return;
    this.busy = false;
    this.drop();
    this.mark();
  }
  /** Whether the visitor looks from the side of black. Who only watches looks from where they are. */
  private aside() {
    const t = this.told;
    if (this.me >= 0) {
      this.side = (this.me === 1) !== !!t.turned ? 1 : 0;
      return;
    }
    const { position: p } = this.at.world.eyes;
    const q = this.set.root.worldToLocal(p.clone());
    this.side = q.z < 0 ? 1 : 0;
  }

  key(code: string, down: boolean, again: boolean) {
    if (!down) return true;
    if (/^(Escape|Key[MNH]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/.test(code)) return false;
    if (WALKS.test(code)) {
      this.leave();
      return false;
    }
    if (again && !code.startsWith('Arrow')) return true;
    if (this.pawn >= 0) {
      const n = /^(?:Digit|Numpad)([1-4])$/.exec(code);
      if (n) this.become(PIECES[+n[1] - 1][0]);
      else if (/^(KeyE|Enter|Space)$/.test(code)) this.become(QUEEN);
      else if (code === 'KeyQ') this.drop();
      this.mark();
      return true;
    }
    if (code === 'KeyQ' || code === 'KeyG') {
      if (this.chosen >= 0) {
        this.drop();
        this.mark();
      } else this.leave();
    } else if (code === 'KeyF') {
      if (this.sets) {
        if (this.at.settings.level) this.at.setLevel();
      } else this.offer();
    } else if (/^(KeyE|Enter|Space)$/.test(code)) this.press();
    else if (code.startsWith('Arrow')) {
      const [x, y] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[code] ?? [0, 0];
      const s = this.over < 0 ? (this.told.turned ? 63 - 28 : 28) : this.over;
      const k = (this.side ? -1 : 1) * (this.told.turned ? -1 : 1);
      const a = (s & 7) + x * k;
      const b = (s >> 3) + y * k;
      if (a >= 0 && a < 8 && b >= 0 && b < 8) this.aimAt(b * 8 + a);
      this.pointed = true;
      this.mark();
    }
    return true;
  }
  slide(dx: number, dy: number) {
    this.cursor.set(
      THREE.MathUtils.clamp(this.cursor.x + dx, 2, innerWidth - 6),
      THREE.MathUtils.clamp(this.cursor.y + dy, 2, innerHeight - 8),
    );
    this.pointed = true;
    this.choices.hover(this.cursor.x, this.cursor.y);
    this.pick();
    this.mark();
  }
  private rayAt(x: number, y: number) {
    const r = new THREE.Raycaster();
    this.camera!.updateMatrixWorld();
    r.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), this.camera!);
    return r.ray;
  }
  /** Puts the pointer on the middle of a square. */
  private aimAt(s: number) {
    if (!this.camera) return;
    const [x, z] = this.set.middle(s);
    this.camera.updateMatrixWorld();
    const p = this.set.root.localToWorld(new THREE.Vector3(x, 0.02, z)).project(this.camera);
    this.cursor.set(((p.x + 1) / 2) * innerWidth, ((1 - p.y) / 2) * innerHeight);
    this.over = s;
    this.atClock = false;
  }
  /** What is below the pointer: a square, or the clock. A chosen piece hangs there. */
  private pick() {
    if (!this.camera) return;
    const ray = this.rayAt(this.cursor.x, this.cursor.y);
    const { clock } = this.at;
    this.over = this.set.square(ray);
    this.atClock = !!clock && this.over < 0 && ray.intersectsBox(clock);
    if (this.chosen < 0 || touch || !this.pointed || this.pawn >= 0) {
      this.set.hang(null);
      return;
    }
    const r = ray.applyMatrix4(this.set.root.matrixWorld.clone().invert());
    const p = r.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.05), new THREE.Vector3());
    if (p) {
      p.x = THREE.MathUtils.clamp(p.x, -0.3, 0.3);
      p.z = THREE.MathUtils.clamp(p.z, -0.3, 0.3);
    }
    this.set.hang(p);
  }
  /** The pointer is on the clock, and it can still be set. */
  private get sets() {
    return this.atClock && this.pointed && !touch && this.at.settable;
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (!this.camera || (touch && what !== 'down')) return;
    this.cursor.set(x, y);
    this.pointed = !touch;
    this.pick();
    if (what === 'down') this.press();
    else this.mark();
  }

  /** Chooses the piece on the square below the cursor, or where the chosen one goes. */
  press() {
    if (this.choices.press(this.cursor.x, this.cursor.y)) return;
    const { told: t } = this;
    if (this.pawn < 0 && this.sets) {
      this.at.setTime();
      return;
    }
    if (t.over) {
      if (this.me >= 0 && this.beaten > 1.5) this.at.again();
      return;
    }
    if (this.pawn >= 0) {
      if (!touch) {
        this.become(QUEEN);
        this.mark();
      }
      return;
    }
    if (!this.mine) return;
    const s = this.over;
    if (s < 0) {
      this.drop();
      this.mark();
      return;
    }
    if (this.goals.includes(s)) {
      if (this.p.moves().some(m => from(m) === this.chosen && to(m) === s && m >> 12)) {
        this.pawn = s;
        this.goals = [s];
      } else this.go(move(this.chosen, s));
    } else if (s !== this.chosen && this.p.board[s] * (this.me ? -1 : 1) > 0) {
      this.chosen = s;
      this.goals = this.p
        .moves()
        .filter(m => from(m) === s)
        .map(to);
      this.set.lift(s);
      if (!this.goals.length) this.say('That piece cannot move now');
      else this.noted = 0;
    } else this.drop();
    this.mark();
  }
  private become(kind: number) {
    this.go(move(this.chosen, this.pawn, kind));
  }
  private go(m: number) {
    this.at.ask('move', m, this.told.moves.length);
    this.drop();
  }
  private drop() {
    this.chosen = this.pawn = -1;
    this.goals = [];
    this.set.lift(-1);
  }
  /** F: offers a draw, or takes the one that is offered. When the game is over, the pieces go back. */
  private offer() {
    const t = this.told;
    const i = this.me;
    if (i < 0) return;
    if (t.over) this.at.ask('clear');
    else if (t.moves.length && t.draw !== i) this.at.ask('draw');
  }

  private mark() {
    if (!this.busy) {
      this.set.look(null);
      return;
    }
    const t = this.told;
    const king = this.p.check ? this.p.king(this.p.turn) : -1;
    const near = this.over;
    const hot = this.pointed && !touch && this.me >= 0 && !t.over && this.pawn < 0;
    this.set.lift(
      this.chosen,
      hot && this.mine && this.chosen < 0 && near >= 0 && this.p.board[near] * (this.me ? -1 : 1) > 0 ? near : -1,
    );
    this.set.look({
      cursor: hot ? near : -1,
      chosen: this.chosen,
      goals: this.goals,
      last: t.moves.at(-1) ?? -1,
      check: king,
    });
  }

  // ---------------------------------------------- what the page says

  /** How the game stands, in a few words. */
  get status() {
    const t = this.told;
    const i = this.me;
    const o = t.over;
    const them = i >= 0 && t.players[1 - i] === COMPUTER ? 'The computer' : 'They';
    if (o) {
      const how = {
        mate: 'Checkmate',
        stalemate: 'Stalemate',
        repetition: 'Three times the same position',
        fifty: 'Fifty moves without progress',
        material: 'Nobody can win any more',
        time: 'Time is up',
        given: '',
        agreed: 'Agreed',
        left: '',
      }[o.how];
      const end =
        o.won < 0
          ? 'It is a draw'
          : i < 0
            ? `${o.won ? 'Black' : 'White'} wins`
            : o.won === i
              ? 'You win'
              : `${them} ${them === 'They' ? 'win' : 'wins'}`;
      return `${how ? `${how}. ` : o.how === 'given' ? (i < 0 ? 'The other side gave up. ' : o.won === i ? 'They gave up. ' : 'You gave up. ') : 'The other one left. '}${end}`;
    }
    if (this.noted > 0) return this.note;
    if (this.pawn < 0 && this.sets) return 'Chess clock';
    if (this.pawn >= 0) return 'What does the pawn become?';
    const check = this.p.check ? 'Check. ' : '';
    if (i < 0) return `${check}${this.turn ? 'Black' : 'White'} to move`;
    if (t.draw === 1 - i) return 'They offer a draw';
    if (t.draw === i && this.mine) return `${check}You offered a draw. Your move`;
    return `${check}${this.mine ? `Your move${t.moves.length < 2 ? `, you play ${i ? 'black' : 'white'}` : ''}` : them === 'They' ? 'Their move' : 'The computer thinks'}`;
  }
  private get actions(): [string, string, () => void][] {
    const t = this.told;
    const i = this.me;
    const all: [string, string, () => void][] = [];
    if (this.pawn >= 0)
      return PIECES.map(([k, name], n) => [
        `${n + 1}`,
        name,
        () => {
          this.become(k);
          this.mark();
        },
      ]);
    const { time, level } = this.at.settings;
    if (this.sets || (i >= 0 && !t.over && !t.moves.length)) {
      all.push(['E', time, () => this.at.setTime()]);
      if (level) all.push(['F', level, () => this.at.setLevel()]);
    } else if (i >= 0 && t.over) {
      if (this.beaten > 1.5) all.push(['E', 'Play again', () => this.at.again()]);
      all.push(['F', 'Put the pieces back', () => this.offer()]);
    } else if (i >= 0 && t.moves.length > 1 && t.draw !== i)
      all.push(['F', t.draw >= 0 ? 'Accept the draw' : 'Offer a draw', () => this.offer()]);
    all.push(['Q', touch ? 'Look up' : 'Leave the table', () => this.leave()]);
    return all;
  }
  /** The remaining time of both, for the line at the bottom. */
  private left(): [number, number] | null {
    const t = this.told;
    if (!t.clock || t.players[0] === NOBODY) return null;
    const gone = t.runs < 0 ? 0 : performance.now() - this.at.heard;
    return t.left.map((v, i) => Math.max(0, v - (i === t.runs ? gone : 0)) / 1000) as [number, number];
  }
  get line() {
    const time = this.left();
    const i = Math.max(0, this.me);
    const clocks = time
      ? `<small>${this.me < 0 ? `White ${clockTime(time[0])}, black ${clockTime(time[1])}` : `You ${clockTime(time[i])}, ${this.told.players[1 - i] === COMPUTER ? 'the computer' : 'they'} ${clockTime(time[1 - i])}`}</small>`
      : '';
    return `<span>${this.status}</span>${clocks}`;
  }

  // ---------------------------------------------- every frame

  aim(player: Player, dt: number) {
    if (!this.busy) return;
    const c = this.at.center;
    const p = player.camera.position;
    const x = c.x - this.spot.x;
    const z = c.z - this.spot.z;
    if (!this.near) this.spot.copy(p);
    if (player.jumping) {
      this.leave();
      return;
    }
    if (Math.hypot(x, z) < 0.05) return;
    const yaw = Math.atan2(-x, -z);
    const pitch = Math.atan2(c.y - this.spot.y, Math.hypot(x, z));
    const k = calm ? 1 : 1 - Math.exp(-dt * 6);
    player.yaw += Math.atan2(Math.sin(yaw - player.yaw), Math.cos(yaw - player.yaw)) * k;
    player.pitch += (pitch - player.pitch) * k;
    player.tip = 0;
  }
  /** Moves the eyes over the board. After the player moved. */
  look(_: Player, camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    this.spot.copy(camera.position);
    this.near = calm ? +this.busy : THREE.MathUtils.clamp(this.near + (this.busy ? dt : -dt) / 0.8, 0, 1);
    if (!this.near) return null;
    if (this.busy) this.aside();
    const slim = camera.aspect < 1;
    const fov = slim ? 60 : FOV;
    const half = Math.tan((fov * Math.PI) / 360);
    const k = this.near * this.near * (3 - 2 * this.near);
    const a = THREE.MathUtils.degToRad(slim ? 68 : LEAN);
    const far = Math.max(0.33 / (half * camera.aspect * 0.94), slim ? 0 : 0.29 / half);
    const out = new THREE.Vector3(0, Math.sin(a) * far, Math.cos(a) * far * (this.side ? -1 : 1));
    const aim = new THREE.Vector3(0, slim ? 0 : 0.012, slim ? 0 : (this.side ? -1 : 1) * 0.012);
    const eye = this.set.root.localToWorld(out.add(aim));
    this.set.root.localToWorld(aim);
    this.view.setFromRotationMatrix(new THREE.Matrix4().lookAt(eye, aim, new THREE.Vector3(0, 1, 0)));
    camera.position.lerp(eye, k);
    camera.quaternion.slerp(this.view, k);
    return THREE.MathUtils.lerp(usual, fov, k);
  }

  tick(dt: number, eye: THREE.Vector3) {
    const { world } = this.at;
    const t = this.told;
    this.noted -= dt;
    if (t.over) this.beaten += dt;
    if (this.table?.tick(Date.now())) this.at.hear(this.table.told(Date.now()));
    this.set.tick(dt, calm, (at, light) => world.sounds.play('thud', at, light ? 2.9 : 2.4, 0.22));
    if (t.players[0] === NOBODY && this.set.still) this.set.join();
    this.set.time(
      this.left(),
      t.runs,
      dt,
      performance.now() < this.at.showing || (this.busy && this.sets)
        ? [t.clock ? `${t.clock} min` : 'off', `${this.at.level}`]
        : null,
    );
    if (this.busy) {
      const was = `${this.over},${this.atClock}`;
      this.pick();
      if (`${this.over},${this.atClock}` !== was) this.mark();
    }
    const hide = !this.busy || touch || !this.pointed || this.me < 0 || this.near < 0.6;
    if (this.tip.hidden !== hide) this.tip.hidden = hide;
    if (!hide) this.tip.style.transform = `translate(${this.cursor.x}px, ${this.cursor.y}px)`;
    if (this.me >= 0) {
      if ((this.checked += dt) > 1) {
        this.checked = 0;
        const here = this.busy || eye.distanceTo(this.at.center) < NEAR;
        if (here !== this.here || here === t.away[this.me]) {
          this.here = here;
          this.at.ask('near', +here);
        }
      }
      if (this.alone_) this.think(dt);
    }
    this.draw();
  }
  /** The computer moves in the page of whoever plays against it. */
  private think(dt: number) {
    const t = this.told;
    const n = t.moves.length;
    const draw = t.draw === this.me;
    if (this.mine && !draw) return;
    this.since += dt;
    if (this.asked === n + (draw ? 0.5 : 0) && this.since < 4) return;
    this.asked = n + (draw ? 0.5 : 0);
    this.since = 0;
    const began = performance.now();
    const wait = 450 + Math.random() * 450;
    if (!this.mind) {
      this.mind = new Worker(new URL('./chess.worker.ts', import.meta.url), { type: 'module' });
      this.mind.onerror = () => {
        this.mind = null;
      };
    }
    this.mind.onmessage = ({ data: d }) => {
      setTimeout(
        () => {
          if (d.n !== this.told.moves.length || !this.alone_) return;
          if (d.draw) this.at.ask(d.yes ? 'agree' : 'no');
          else if (d.move !== null) this.at.ask('move', d.move, d.n);
        },
        Math.max(0, wait - (performance.now() - began)),
      );
    };
    this.mind.postMessage({ moves: t.moves, draw, level: this.at.level });
  }
  /** The buttons on a phone. */
  private draw() {
    document.body.classList.toggle('board', this.busy);
    if (!touch) {
      this.choices.show(
        this.busy && !this.at.paused
          ? this.actions.map(([k, what, act]) => [what, act, k === 'E' || this.pawn >= 0])
          : [],
      );
      return;
    }
    const acts = this.busy ? this.actions : [];
    const key = acts.map(a => a[1]).join();
    if (key === this.drawn) return;
    this.drawn = key;
    this.bar.hidden = !acts.length;
    this.bar.replaceChildren(
      ...acts.map(([, what], i) => {
        const b = document.createElement('button');
        b.textContent = what;
        b.onpointerdown = e => {
          e.preventDefault();
          if (!this.at.paused) this.actions[i]?.[2]();
        };
        return b;
      }),
    );
  }
}
