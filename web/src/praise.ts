// What happens when a chore is finished: a strip of paper with its name in the middle of the picture, crossed out by a pen, and a word from the neighbor. What somebody else finished shows
// smaller at the edge. After the last one of all, the note comes to the middle and gets a stamp, there are fireworks over the backyard, and a sign stands on the front lawn until everything
// starts over. When that is, web/server/round.ts decides.
import type { Chores, Finished } from './chores';
import { FINISHED } from '../server/chores';
import { calm, touch } from './engine/controls';
import { Fireworks, SHOW } from './engine/fireworks';
import type { World } from './engine/world';
import { another } from './lines';
import { stage } from './party';
import type { Panel } from './panel';
import { Award } from './yard/award';
import NOTE from './paper/note.webp';
import './praise.css';

const STAYS = 2.5;
const LEAVES = 0.3;
const MANY = 3;
const SCRAPS = 16; // seconds a strip stays and takes to go, how many wait at most, and how many bits of paper fall
const DUSK = 1;
const BEGINS = 5;
const STAMP = 1.05;
const READ = 7.5;
const LAST = 7; // seconds after the last chore until it gets dark and until the first rocket. Then for the note in the middle: until the stamp, and until it goes back. How many of the chores it lists
/** What the neighbor has to say about this one in particular. */
const OWN: Record<string, string> = {
  lawn: "Well, I'll be. It looks like a lawn again.",
  bulb: 'Let there be light. Finally.',
  hinge: 'Quiet. I almost miss it. Almost.',
  breaker: 'And the clocks are blinking again.',
  leak: 'Good. Now it only rains outside.',
  ball: "So that's where it went.",
};
const plain = (s: string) => s.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
const r = (a: number, b: number) => a + Math.random() * (b - a);
/** Where the ink of a stamp did not take. */
const WORN = `url("data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="460" height="300"><filter id="f" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".05 .07" numOctaves="4" seed="8"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  7 0 0 0 -1.5"/></filter><filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".7" numOctaves="2" seed="3"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 6 0 0 -1.2"/><feComposite operator="in" in2="SourceGraphic"/></filter><g filter="url(#g)"><rect width="460" height="300" filter="url(#f)"/></g></svg>')}")`;

export class Praise {
  private strip = document.createElement('div');
  /** line: something other than a chore, which is not crossed out. */
  private queue: (Finished & { line?: string })[] = [];
  private left = 0;
  private lately: string[] = [];
  private asked = false;
  /** Seconds since the last chore of all, or -1, and since the note is in the middle. */
  private party = -1;
  private note = -1;
  private before = '';
  private html = '';
  readonly works: Fireworks;
  readonly award: Award;
  constructor(
    private world: World,
    private chores: Chores,
    private panel: Panel,
    /** Whether something needs the light as it is. */
    private busy: () => boolean,
  ) {
    const { strip } = this;
    strip.id = 'praise';
    strip.hidden = true;
    strip.setAttribute('role', 'status');
    document.body.append(strip);
    document.documentElement.style.setProperty('--sheet', `url("${NOTE}")`);
    document.documentElement.style.setProperty('--worn', WORN);
    this.works = new Fireworks(world.scene, world.sounds, touch);
    this.award = new Award(world);
    chores.finished = c => this.add(c);
    chores.party = () => this.celebrate();
    stage.show = (name, line) => {
      this.queue.unshift({ id: '', name, mine: true, line });
      if (this.strip.hidden) this.next();
    };
  }
  private add(c: Finished) {
    this.lately = [c.name, ...this.lately.filter(n => n !== c.name)].slice(0, LAST);
    if (c.mine) this.queue.unshift(c);
    else this.queue.push(c);
    if (this.queue.length > MANY) this.queue.pop();
    if (this.strip.hidden) this.next();
  }
  private next() {
    const c = this.queue.shift();
    const { strip, world } = this;
    if (!c) return;
    strip.hidden = true;
    strip.className = c.mine ? '' : 'theirs';
    const y = [r(9, 13), r(6, 10), r(10, 14)];
    strip.innerHTML = `<b>${plain(c.name)}${c.line ? '' : `<svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><path d="M1 ${y[0]}C22 ${y[1]} 36 ${y[2]} 55 ${y[1] + 2}S88 ${y[0]} 99 ${y[1]}"/></svg>`}</b>${c.mine ? `<small>${plain(c.line ?? OWN[c.id] ?? another('done'))}</small>` : ''}`;
    strip.hidden = false;
    this.left = STAYS + LEAVES + (c.line ? 3 : 0);
    if (!c.mine || c.line) return;
    const at = world.eyes.position;
    if (Math.min(world.sounds.since('chime'), world.sounds.since('cheer')) > 700)
      world.sounds.play('chime', at, 1.5, 0.35);
    setTimeout(() => world.sounds.play('pen', at), calm ? 0 : 500);
    if (!calm) setTimeout(() => this.scraps(), 80);
  }
  /** Bits of the paper that was torn off fall down beside the strip. */
  private scraps() {
    const b = this.strip.getBoundingClientRect();
    if (!b.width) return;
    for (let i = 0; i < SCRAPS; i++) {
      const e = document.createElement('i');
      const s = i % 2 ? 1 : -1;
      const x = s > 0 ? b.right : b.left;
      const y = r(b.top, b.bottom);
      const side = s * r(10, 90);
      const far = r(90, 230);
      const turn = r(-300, 300);
      const big = r(0.5, 1.2);
      const t = r(1100, 1900);
      e.className = 'scrap';
      document.body.append(e);
      const at = (k: number, drop: number, o = 1) => ({
        transform: `translate(${x + side * k}px, ${y + drop}px) rotate(${turn * k}deg) rotateX(${turn * 1.7 * k}deg) scale(${big})`,
        opacity: o,
      });
      const go = e.animate(
        [at(0, 0), { ...at(0.45, -r(8, 34)), easing: 'ease-in' }, at(0.8, far * 0.55), at(1, far, 0)],
        { duration: t, easing: 'ease-out' },
      );
      go.onfinish = go.oncancel = () => e.remove();
    }
  }
  /** Whether nothing is celebrated right now. */
  get quiet() {
    return this.strip.hidden && !this.queue.length && this.party < 0;
  }
  private celebrate() {
    this.party = 0;
    this.note = -1;
    this.html = '';
    this.before = '';
  }
  private paper() {
    const all = [
      ...new Set([
        ...this.lately,
        ...this.chores
          .lines()
          .filter(l => l.stage === FINISHED)
          .map(l => l.name),
      ]),
    ].slice(0, LAST);
    return `${all.map(n => `<div class="chore done"><span class="w">${plain(n)}</span></div>`).join('')}<div class="says">${plain(another('all'))}</div><div class="stamp">ALL DONE</div>`;
  }

  tick(dt: number) {
    if (!this.asked) {
      this.asked = true;
      void document.fonts.load('18px "Suburbia Hand"');
      void document.fonts.load('600 18px "Suburbia Text"');
    }
    if (this.left > 0) {
      this.left -= dt;
      if (this.left <= LEAVES) this.strip.classList.add('goes');
      if (this.left <= 0) {
        this.strip.hidden = true;
        this.next();
      }
    }
    const { world, chores } = this;
    this.award.show(chores.left !== null);
    this.works.tick(dt, world.light.moon);
    if (this.party < 0) return;
    const was = this.party;
    const t = (this.party += dt);
    const past = (s: number) => was < s && t >= s;
    // The note, once the strip of the last chore is gone
    if (this.note < 0 && this.html !== 'done' && this.strip.hidden) {
      this.html ||= this.paper();
      if (this.panel.feature(this.html)) this.note = 0;
      else if (t > 20) this.html = 'done';
    } else if (this.note >= 0) {
      const n = this.note;
      const m = (this.note += dt);
      if (n < STAMP && m >= STAMP) {
        this.panel.stamp();
        world.sounds.play('stamp', world.eyes.position);
      }
      if (m > READ) {
        this.note = -1;
        this.html = 'done';
        this.panel.feature(null);
      }
    }
    // Night comes for the show, and goes again if nobody wanted another time meanwhile
    if (!calm) {
      if (past(DUSK) && !world.day.night && !this.busy()) {
        this.before = world.day.timeName;
        world.day.setTime('night');
      }
      if (past(BEGINS)) this.works.start();
      if (past(BEGINS + SHOW + 1.5) && this.before && world.day.night) world.day.setTime(this.before);
    }
    if (t > BEGINS + SHOW + 4 && this.note < 0) this.party = -1;
  }
}
