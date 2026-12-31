// Rock, paper, scissors with another visitor who is near, as this visitor sees it: asking, choosing, counting down, and who has won. The service keeps the rules and the secret (web/server/signs.ts).
import * as THREE from 'three/webgpu';
import { type Duel, FAR, NEAR } from '../server/signs';
import { calm, touch } from './engine/controls';
import type { Player } from './engine/player';
import { BEAT, BEATS, NAMES, type Sign, signOf } from './engine/sign-pose';
import type { SignHand } from './engine/sign-hand';
import type { Together } from './engine/together';
import type { World } from './engine/world';

const SAID = 3;
const WINS = ['Rock breaks scissors', 'Paper covers rock', 'Scissors cut paper'];
const COUNTS = ['Rock', 'Paper', 'Scissors', 'Show'];
const big = (s: string) => s[0].toUpperCase() + s.slice(1);
type Offer = { label: () => string; use: () => void; also?: () => { label: string; use: () => void } | null };

export class Signs {
  private all: Duel[] = [];
  private began = 0;
  private hand: SignHand | null = null;
  private wait: Promise<void> | null = null;
  private note = '';
  private noted = 0;
  private box = document.createElement('div');
  private ray = new THREE.Ray();
  private beat = -1;
  private shown = '';
  constructor(
    private world: World,
    private player: Player,
    private link: Together | null,
    /** Nothing else keeps the hands or the eyes busy. */
    private free: () => boolean,
  ) {
    this.box.id = 'signs';
    this.box.hidden = true;
    if (touch) {
      [...NAMES, 'stop'].forEach((n, i) => {
        const b = document.createElement('button');
        b.textContent = big(n);
        b.onpointerdown = e => {
          e.preventDefault();
          if (i < 3) this.pick(i);
          else this.stop();
        };
        this.box.append(b);
      });
      document.getElementById('words')!.append(this.box);
    }
  }
  private get me() {
    return this.link?.who ?? -1;
  }
  private get mine() {
    return this.all.find(d => d.two.includes(this.me)) ?? null;
  }
  /** Nobody was asked, and nobody asks. */
  get out() {
    const d = this.mine;
    return !d || d.phase === 'over';
  }
  private side(d: Duel) {
    return d.two.indexOf(this.me);
  }
  private get now() {
    return performance.now() - this.began;
  }
  private ask(...m: unknown[]) {
    this.link?.ask('rps', ...m);
  }

  /** News from the service. */
  hear(told: Duel[] | null) {
    const was = this.mine;
    const had = new Map(this.starts);
    this.all = told ?? [];
    this.starts.clear();
    for (const d of this.all) {
      const k = `${d.two}:${d.phase}:${d.try}`;
      this.starts.set(k, had.get(k) ?? performance.now() - d.since);
    }
    const d = this.mine;
    if (d) this.began = this.starts.get(`${d.two}:${d.phase}:${d.try}`)!;
    if (d && d.phase !== 'over') {
      this.wait ??= import('./engine/sign-hand')
        .then(m => m.SignHand.make(this.world.carry))
        .then(h => {
          this.hand = h;
          this.world.scene.add(h.root);
          this.world.arms.watch(h.root);
        })
        .catch(e => {
          this.wait = null;
          console.error(e);
        });
    }
    if (was?.phase === 'ask' && !d) this.say(this.side(was) ? '' : 'No answer');
    if (d?.phase !== 'over' || was?.phase === 'over') return;
    const i = this.side(d);
    const won = d.won === i;
    this.say(
      d.how === 'won'
        ? `${won ? 'You win' : 'They win'}. You ${d.wins[i]}, they ${d.wins[1 - i]}`
        : d.how === 'no'
          ? i
            ? ''
            : 'Not right now'
          : d.how === 'late'
            ? 'Nobody waits that long'
            : 'The game is over',
    );
  }
  private starts = new Map<string, number>();
  lost() {
    this.all = [];
    this.starts.clear();
  }
  private say(text: string) {
    this.note = text;
    this.noted = SAID;
  }

  private pick(n: number) {
    const d = this.mine;
    if (d?.phase === 'choose' && !d.ready[this.side(d)]) {
      this.clear();
      this.ask('pick', n, d.try);
      this.world.sounds.play('click', this.player.camera.position, 1.1, 0.4);
      this.chosen = n;
    }
  }
  private chosen = -1;
  private clear() {
    if (this.world.carry.held) this.world.putting.aside();
  }
  private stop() {
    this.ask(this.mine?.phase === 'ask' ? 'no' : 'stop');
  }
  /** Keys that count here before anything else. */
  key(code: string) {
    const d = this.mine;
    if (d?.phase !== 'choose') return false;
    const n = ['Digit1', 'Digit2', 'Digit3', 'Numpad1', 'Numpad2', 'Numpad3'].indexOf(code);
    if (n >= 0) {
      this.pick(n % 3);
      return true;
    }
    if (code === 'KeyQ') {
      this.stop();
      return true;
    }
    return false;
  }

  /** Another visitor in the middle of the view, close enough, with nothing in front. Or the answer to somebody who asks, wherever they stand. */
  target(ray: THREE.Ray): Offer | null {
    const { link } = this;
    const d = this.mine;
    if (!link?.on || !this.free()) return null;
    if (d?.phase === 'ask' && this.side(d) === 1)
      return {
        label: () => 'Play rock, paper, scissors',
        use: () => {
          this.clear();
          this.ask('yes');
        },
        also: () => ({ label: 'Not now', use: () => this.ask('no') }),
      };
    if (d && d.phase !== 'over') return null;
    const idle = (w: number) => !this.all.some(x => x.phase !== 'over' && x.two.includes(w));
    this.ray.copy(ray);
    let seen = this.world.crowd.aim(ray, NEAR / 100 - 0.4, idle);
    if (!seen) {
      this.ray.direction.y -= 0.18;
      this.ray.direction.normalize();
      seen = this.world.crowd.aim(this.ray, NEAR / 100 - 0.4, idle);
    }
    if (!seen) return null; // a tall visitor looks just over the head of a small one
    const front = this.world.picker.aim(this.ray, seen.distance);
    if (front && front.distance < seen.distance - 0.03) return null;
    return {
      label: () => (d?.two.includes(seen.who) && d.how === 'won' ? 'Play again' : 'Play rock, paper, scissors'),
      use: () => {
        this.clear();
        this.ask('ask', seen.who);
      },
    };
  }
  /** While they play, only this is said, and nothing else can be used. */
  get line() {
    const d = this.mine;
    if (!d || !this.link?.on) return '';
    const i = this.side(d);
    const t = this.now;
    if (d.phase === 'choose') {
      const more =
        (d.try ? 'The same again. ' : '') +
        (d.ready[1 - i] ? 'They have chosen' : d.ready[i] ? 'They still think' : '');
      const small = more ? `<small>${more}</small>` : '';
      return d.ready[i]
        ? `<span>You take ${NAMES[Math.max(0, this.chosen)]}</span>${small}`
        : touch
          ? `<span>Choose. They cannot see it</span>${small}`
          : `${NAMES.map((n, k) => `<kbd>${k + 1}</kbd>${big(n)}`).join('')}<kbd>Q</kbd>Stop${small}`;
    }
    if (d.phase === 'show' && d.picks) {
      if (t < BEAT * BEATS) return `<span>${COUNTS[Math.floor(t / BEAT)]}</span>`;
      return `<span>${d.won < 0 ? `Both took ${NAMES[d.picks[0]]}. Once more` : `${WINS[d.picks[d.won]]}. ${d.won === i ? 'You win' : 'They win'}`}</span>`;
    }
    return '';
  }
  /** A small line for a moment, and while this visitor waits for an answer. */
  get small() {
    const d = this.mine;
    return d?.phase === 'ask' && !this.side(d) ? 'Waiting for an answer' : this.noted > 0 ? this.note : '';
  }

  /** What the hand of somebody does, for their character. */
  sign(who: number): Sign | null {
    const d = this.all.find(x => x.two.includes(who));
    return d ? signOf(d, who, performance.now() - this.starts.get(`${d.two}:${d.phase}:${d.try}`)!) : null;
  }
  tick(dt: number, eyes: THREE.PerspectiveCamera) {
    const d = this.mine;
    const i = d ? this.side(d) : 0;
    const { link } = this;
    this.noted -= dt;
    this.hand?.tick(dt, this.sign(this.me), eyes);
    if (d && link) {
      if (d.phase === 'ask' && i === 1 && !this.free() && this.shown !== 'busy') {
        this.shown = 'busy';
        this.ask('no');
      }
      if (d.phase !== 'ask') this.shown = ''; // somebody on the mower or at a computer has no hand free
      if (d.phase === 'choose') {
        const p = link.others.get(d.two[1 - i])?.now(performance.now() / 1000);
        const f = this.player.feet;
        if (p && Math.hypot(p.x - f.x, p.z - f.z) > FAR / 100 && this.shown !== 'far') {
          this.shown = 'far';
          this.ask('stop');
        }
      }
      const n = d.phase === 'show' ? Math.floor(this.now / BEAT) : -1;
      if (n !== this.beat) {
        this.beat = n;
        if (n >= 0 && n <= BEATS)
          this.world.sounds.play(
            n === BEATS ? 'thud' : 'swish',
            eyes.position,
            n === BEATS ? 1.3 : 1.1,
            calm ? 0.25 : 0.35,
          );
      }
    } else this.shown = '';
    if (touch) this.box.hidden = !(d?.phase === 'choose' && !d.ready[i]);
  }
}
