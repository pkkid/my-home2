// Hide and seek, as this visitor sees it: a small line at the top, the dark while the seeker counts, and finding somebody. The service keeps the rules (web/server/game.ts).
// Who does not play sees one line for a moment when somebody asks, and nothing else.
import * as THREE from 'three/webgpu';
import type { Round } from '../server/game';
import { touch } from './engine/controls';
import type { Player } from './engine/player';
import type { Together } from './engine/together';
import type { World } from './engine/world';
import { PEOPLE } from './entrance';

const REACH = 2.2;
const SURE = 3;
const NOTE = 3.5; // how near the seeker has to be, in meters, how long a second press of H has to stop playing, and how long a note stays
const make = (tag: string, id: string) => {
  const e = document.createElement(tag);
  e.id = id;
  e.hidden = true;
  document.body.append(e);
  return e;
};

export class Hide {
  private round: Round | null = null;
  private ends = 0;
  private box = make('div', 'game');
  private dark = make('div', 'dark');
  private text = document.createElement('span');
  private faces = document.createElement('span');
  private button = document.createElement('button');
  private note = '';
  private noted = 0;
  private sure = 0;
  private said = '';
  private drawn = '';
  private ray = new THREE.Ray();
  constructor(
    private world: World,
    private player: Player,
    private link: Together | null,
  ) {
    this.box.append(this.faces, this.text, this.button);
    this.button.hidden = !touch;
    this.button.onpointerdown = e => {
      e.preventDefault();
      this.press();
    };
  }

  /** News from the service. */
  hear(r: Round | null) {
    const was = this.round;
    const me = this.link?.who ?? -1;
    this.round = r;
    this.ends = performance.now() + (r?.left ?? 0);
    if (r && was && r.found.length > was.found.length && r.found.at(-1) === me && r.phase === 'seek')
      this.say('You were found');
    if (was && r?.phase !== was.phase) this.sure = 0;
  }
  /** The connection is gone, and the round with it. */
  alone() {
    this.round = null;
    this.player.frozen = false;
    this.player.count(false);
  }

  private get me() {
    return this.link?.who ?? -1;
  }
  private get plays() {
    return !!this.round?.players.includes(this.me);
  }
  private get seeks() {
    return this.plays && this.round!.seeker === this.me;
  }
  private get on() {
    return this.round?.phase === 'hide' || this.round?.phase === 'seek';
  }
  /** The seeker counts and sees nothing. */
  get blind() {
    return this.seeks && this.round!.phase === 'hide';
  }

  /** Not even waiting for a round to begin. */
  get out() {
    return !this.plays || this.round!.phase === 'over';
  }
  /** No round that this visitor plays in. */
  get idle() {
    return !(this.plays && this.on);
  }

  say(text: string) {
    this.note = text;
    this.noted = NOTE;
  }
  /** H, or the button on a phone: asks who plays, joins, or stops. */
  press() {
    const { link, round } = this;
    if (!link?.on || !link.others.size) {
      this.say('Nobody else is here');
      return;
    }
    if (this.on) {
      if (!this.plays) this.say('You can join the next round');
      else if (this.sure > 0) {
        this.sure = 0;
        link.play(false);
      } else {
        this.sure = SURE;
      }
      return;
    }
    if (round?.phase === 'call' && this.plays) {
      link.play(false);
      return;
    }
    link.play(true);
    this.asked = 1;
  }
  private asked = 0;

  /** The hidden player in the middle of the seeker's view, if nothing is in front of them. */
  target(ray: THREE.Ray) {
    const r = this.round;
    if (!this.seeks || r?.phase !== 'seek') return null;
    const seen = this.world.crowd.aim(ray, REACH, w => r.players.includes(w) && !r.found.includes(w));
    if (!seen) return null;
    this.ray.copy(ray);
    const front = this.world.picker.aim(this.ray, seen.distance);
    return front && front.distance < seen.distance - 0.03
      ? null
      : { label: () => 'Found you', use: () => this.link!.tag(seen.who) };
  }

  tick(dt: number) {
    const r = this.round;
    const left = Math.max(0, Math.ceil((this.ends - performance.now()) / 1000));
    const key = (what: string) => (touch ? '' : ` <kbd>H</kbd>${what}`);
    this.noted -= dt;
    this.sure -= dt;
    this.player.frozen = this.blind;
    this.player.count(this.blind);
    if (this.asked > 0) {
      if (r) this.asked = 0;
      else if ((this.asked -= dt) <= 0) this.say('Nobody came last time. Ask again in a minute');
    }
    let text = '';
    let act = '';
    const mine = r?.won.includes(this.me);
    const hidden = r ? r.players.filter(w => w !== r.seeker && !r.found.includes(w)).length : 0;
    const won = r?.won.length ? (mine ? 'You win' : r.won.length > 1 ? 'They win' : 'The winner') : '';
    if (r?.phase === 'call') {
      text = this.plays
        ? `Waiting for players ${left}`
        : `${r.won.length ? 'Another round of hide and seek?' : 'Hide and seek?'}${key('join')} ${left}`;
      act = this.plays ? 'Never mind' : 'Join';
    } else if (r && this.plays && r.phase === 'hide') {
      text = `Hide! ${left}`;
      act = 'Stop';
    } else if (r && this.plays && r.phase === 'seek') {
      const time = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`;
      text = this.seeks
        ? `${hidden} to find ${time}`
        : r.found.includes(this.me)
          ? `Found. ${hidden} still hidden ${time}`
          : `Stay hidden ${time}`;
      act = 'Stop';
    } else if (r?.phase === 'over' && this.plays) {
      text = `${won || 'The round is over'}${key('again')}`;
      act = 'Again';
    } else if (!r || r.phase === 'over') act = 'Hide and seek';
    if (this.sure > 0 && this.on) {
      text = touch ? 'Stop playing?' : 'Press <kbd>H</kbd>again to stop playing';
      act = 'Yes, stop';
    }
    if (this.noted > 0) text = this.note;
    const faces =
      r && r.phase !== 'call' && this.plays
        ? (r.phase === 'over' ? r.won : r.players)
            .map(w => `${w}${w === r.seeker ? 's' : ''}${r.found.includes(w) && r.phase === 'seek' ? 'f' : ''}`)
            .join(' ')
        : '';
    const button = touch && !!this.link?.on && (this.link.others.size > 0 || !!r) ? act : '';
    const all = `${text}|${button}|${faces}`;
    if (all !== this.said) {
      this.said = all;
      this.box.hidden = !text && !button;
      this.text.innerHTML = text;
      this.button.hidden = !button;
      if (this.button.textContent !== button) this.button.textContent = button;
    }
    if (faces !== this.drawn) {
      this.drawn = faces;
      this.faces.replaceChildren(
        ...faces
          .split(' ')
          .filter(Boolean)
          .map(f => {
            const i = new Image();
            const seeker = f.includes('s');
            const found = f.includes('f');
            i.src = `data/people/${PEOPLE[Number(f[0])]}.webp`;
            i.alt = `Character ${Number(f[0]) + 1}${seeker ? ', seeking' : found ? ', found' : ''}`;
            i.className = seeker ? 'seeks' : found ? 'found' : '';
            return i;
          }),
      );
    }
    const dark = this.blind ? `${left}` : '';
    if (this.dark.hidden === !!dark) this.dark.hidden = !dark;
    if (dark && this.dark.dataset.left !== dark) {
      this.dark.dataset.left = dark;
      this.dark.innerHTML = `<b>${left}</b>You seek. The others are hiding`;
    }
  }
}
