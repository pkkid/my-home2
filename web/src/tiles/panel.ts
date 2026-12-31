// What the page shows beside the board of the tile game: who plays, the score, the last count, what just scored, and how to play. It looks like the note on the fridge (panel.css).
// The game keeps the mouse, so its own pointer clicks here through click().
import type * as THREE from 'three/webgpu';
import { NAME, type Score } from '../../server/steeple';
import { replay } from '../../server/steeple-table';
import { COMPUTER } from '../../server/seats';
import { touch } from '../engine/controls';
import { LEVEL } from '../dining/board';
import { type Game, WORDS } from './game';
import { BODY, COLORS as COLOR } from './pieces';
import './panel.css';

const MAN = `<svg class="man" viewBox="-0.52 -1.04 1.04 1.08"><path d="M${[
  ...BODY,
  ...BODY.slice(1, -1)
    .reverse()
    .map(([x, y]) => [-x, y]),
]
  .map(([x, y]) => `${x} ${-y}`)
  .join('L')}z"/></svg>`;
const HELP = `<h2>How to play</h2><p>Together you build one stretch of countryside, tile by tile. Whoever has their meeples in the right places collects the points.</p>
<h3>Your turn</h3><ol><li><b>Lay the tile</b> beside another one. Every edge has to go on: road to road, city to city, field to field. Pale frames show where it fits. A tile that would hang over the edge of the table cannot be laid there.</li><li><b>Place a meeple</b>, if you like, on the tile you just laid: on a road, in a city, in a monastery, or lying down in a field as a farmer. Not where the road, city, or field already has a meeple somewhere. Two can still end up in the same one when a later tile connects them.</li><li><b>Score</b> everything this tile finished. Those meeples come back to their players.</li></ol>
<h3>Points</h3><table><tr><th></th><th>Finished</th><th>At the end</th></tr><tr><td><b>Road</b>, each tile</td><td>1</td><td>1</td></tr><tr><td><b>City</b>, each tile</td><td>2</td><td>1</td></tr><tr><td><b>Shield</b> in a city</td><td>2 more</td><td>1 more</td></tr><tr><td><b>Monastery</b>, itself and each tile around it</td><td>9 in all</td><td>1 each</td></tr><tr><td><b>Farm</b>, each finished city it touches</td><td></td><td>3</td></tr></table>
<p>Whoever has the most meeples there takes all the points. With a tie, each of them gets all the points.</p><p><b>Farms</b> end at roads and city walls. A farmer stays until the end of the game, so place them with care. They often decide it.</p><p>Everybody has seven meeples, and an eighth one keeps the score. A tile that fits nowhere is set aside, and another one is drawn. The game ends with the last tile.</p>`;

export class Panel {
  private el = document.createElement('section');
  private helpEl = document.createElement('section');
  private bar = document.createElement('div');
  private floats: { el: HTMLElement; at: THREE.Vector3; t: number }[] = [];
  helping = false;
  private html = '';
  private ended = false;
  private said = '';
  constructor(private game: Game) {
    this.el.id = 'tiles';
    this.helpEl.id = 'tileshelp';
    this.bar.id = 'tilesbar';
    this.el.hidden = this.helpEl.hidden = this.bar.hidden = true;
    this.helpEl.innerHTML = `${HELP}<button data-do="help">Got it</button>`;
    document.body.append(this.el, this.helpEl, this.bar);
    for (const e of [this.el, this.helpEl, this.bar]) {
      e.addEventListener('pointerdown', q => q.stopPropagation());
      e.addEventListener('click', q => {
        if (!game.paused) this.act((q.target as HTMLElement).closest('button'));
      });
    }
  }
  private get all() {
    return [this.helpEl, this.el, this.bar].filter(e => !e.hidden);
  }
  covers(x: number, y: number) {
    return (
      !touch &&
      this.all.some(e => {
        const r = e.getBoundingClientRect();
        return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
      })
    );
  }
  /** The own pointer of the game was pressed there. */
  click(x: number, y: number) {
    if (!this.covers(x, y)) return false;
    for (const e of this.all)
      for (const b of e.querySelectorAll('button')) {
        const r = b.getBoundingClientRect();
        if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) {
          this.act(b);
          return true;
        }
      }
    return true;
  }
  roll(x: number, y: number, dy: number) {
    if (!this.covers(x, y)) return false;
    (this.helping ? this.helpEl : this.el).scrollTop += dy;
    return true;
  }
  toggleHelp() {
    this.helping = !this.helping;
    this.draw();
  }
  /** E while no tile is laid: the main button, if there is one. */
  main() {
    if (this.helping) {
      this.toggleHelp();
      return true;
    }
    const b = this.el.hidden ? null : this.el.querySelector<HTMLButtonElement>('button.main:not([disabled])');
    if (b) this.act(b);
    return !!b;
  }
  private act(b: HTMLButtonElement | null) {
    if (!b || b.disabled) return;
    const { game: g } = this;
    const { at } = g;
    const [what, n, v] = (b.dataset.do ?? '').split(' ');
    g.at.world.sounds.play('click', at.center, 1.5, 0.3);
    if (what === 'help') this.toggleHelp();
    else if (what === 'hurry') at.ask('help');
    else if (what === 'done') g.done();
    else if (what === 'turn') g.rotate();
    else if (what === 'undo') g.undo();
    else if (what === 'leave') g.leave();
    else if (what === 'closer') g.closer(+n);
    else if (n !== undefined) at.ask(what, ...[n, v].filter(q => q !== undefined).map(Number));
    else at.ask(what);
  }
  fresh() {
    this.ended = false;
    for (const f of this.floats) f.el.remove();
    this.floats = [];
  }
  end() {
    this.ended = true;
  }

  /** What everybody got for what, with the last count. */
  private get sums() {
    const t = this.game.told;
    const n = t.seats.length;
    const m = replay(n, t.first, []);
    const by = t.seats.map(() => ({ road: 0, city: 0, monastery: 0, field: 0 }));
    const add = (all: Score[]) => {
      for (const s of all) for (const w of s.who) by[w][s.kind] += s.points;
    };
    t.laid.forEach(([kind, x, y, turn, part], i) => add(m.lay((t.first + i) % n, kind, { x, y, turn, part }) ?? []));
    if (t.phase === 'over') add(m.finish());
    return { by, score: m.score, left: t.seats.map((_, i) => m.left(i)) };
  }
  get winner() {
    const { score } = this.sums;
    const most = Math.max(...score);
    const all = score.flatMap((s, i) => (s === most ? [i] : []));
    const { me } = this.game;
    if (all.length > 1) return all.includes(me) ? 'You share the win' : 'Nobody is ahead. They share the win';
    return all[0] === me ? 'You win' : `${this.game.name(all[0]).split(',')[0]} wins`;
  }

  draw() {
    const { game: g } = this;
    const t = g.told;
    const on = g.busy && t.up;
    this.el.hidden = !on;
    this.helpEl.hidden = !on || !this.helping;
    if (!on) {
      this.bar.hidden = true;
      return;
    }
    const button = (what: string, text: string, more = '') => `<button data-do="${what}" ${more}>${text}</button>`;
    const me = g.me;
    let html = '';
    if (t.phase === 'set') {
      html = `<h2>${NAME}</h2><ul>${t.seats.map((s, i) => `<li style="--c:${COLOR[i]}">${MAN}<span>${i === me ? 'You' : s.who === COMPUTER ? 'Computer' : s.away ? 'Away' : 'A visitor'}</span>${s.who === COMPUTER && me >= 0 ? `<i>${[1, 2, 3].map(l => button(`level ${i} ${l}`, LEVEL[l], s.level === l ? 'class="on"' : '')).join('')}</i>${button(`drop ${i}`, '&times;', 'class="x" aria-label="Remove"')}` : ''}</li>`).join('')}</ul>`;
      html +=
        me < 0
          ? t.seats.length < 4
            ? button('sit', 'Take a place', 'class="main"')
            : '<p>All four places are taken.</p>'
          : `${t.seats.length < 4 ? button('add 2', 'Add a computer') : ''}${button('start', 'Begin', `class="main" ${t.seats.length < 2 ? 'disabled' : ''}`)}`;
      html += button('help', 'How to play');
    } else {
      const { by, score, left } = this.sums;
      const over = t.phase === 'over';
      html = over ? `<h2>${this.winner}</h2>` : `<h2>${t.left} ${t.left === 1 ? 'tile' : 'tiles'} left</h2>`;
      html += over
        ? `<table><tr><th></th>${t.seats.map((_, i) => `<th style="--c:${COLOR[i]}">${MAN}</th>`).join('')}</tr>${(['road', 'city', 'monastery', 'field'] as const).map(k => `<tr><td>${{ road: 'Roads', city: 'Cities', monastery: 'Monasteries', field: 'Farms' }[k]}</td>${by.map(b => `<td>${b[k]}</td>`).join('')}</tr>`).join('')}<tr class="sum"><td>Total</td>${score.map(s => `<td>${s}</td>`).join('')}</tr></table>`
        : `<ul>${t.seats.map((_, i) => `<li class="${t.turn === i ? 'now' : ''}" style="--c:${COLOR[i]}">${MAN}<span>${g.name(i)}<small>${left[i]} ${left[i] === 1 ? 'meeple' : 'meeples'} left</small></span><b>${score[i]}</b></li>`).join('')}</ul>`;
      if (over) html += me >= 0 ? button('again', 'Play again', 'class="main"') : '';
      else {
        if (t.aside.length)
          html += `<p>${t.aside.length} set aside, because ${t.aside.length === 1 ? 'it' : 'they'} fitted nowhere</p>`;
        if (t.slow && me >= 0 && t.turn !== me && !t.seats[t.turn].stand)
          html += button('hurry', 'Let the computer lay this one');
        if (me < 0 && t.seats.some(s => s.who === COMPUTER || s.stand)) html += button('sit', 'Take over a place');
      }
    }
    if (html !== this.html) {
      this.html = html;
      this.el.innerHTML = html;
      this.el.classList.toggle('over', t.phase === 'over' && this.ended);
    }
    const acts: [string, string][] = !touch
      ? []
      : g.waits
        ? [
            ['done', 'Done'],
            ['turn', 'Turn'],
            ['undo', 'Take back'],
          ]
        : [...(g.mine ? ([['turn', 'Turn']] as [string, string][]) : []), ['help', 'Help'], ['leave', 'Look up']];
    const bar = acts.map(([w, s]) => button(w, s, w === 'done' ? 'class="main"' : '')).join('');
    this.bar.hidden = !acts.length || this.helping;
    if (bar !== this.said) {
      this.said = bar;
      this.bar.innerHTML = bar;
    }
  }
  /** What scored, over the place where it happened. */
  praise(s: Score, at: THREE.Vector3, wait: number) {
    if (!this.game.busy) return;
    const el = document.createElement('div');
    el.className = 'tilespoints';
    el.innerHTML = `<b>${s.who.map(w => `<i style="--c:${COLOR[w]}">${MAN}</i>`).join('')}+${s.points}</b>${WORDS[s.kind]}`;
    el.hidden = true;
    document.body.append(el);
    this.floats.push({ el, at, t: -wait });
  }
  tick(dt: number) {
    const taken: [number, number][] = [];
    if (this.floats.length)
      this.floats = this.floats.filter(f => {
        f.t += dt;
        if (f.t > 2.8 || !this.game.busy) {
          f.el.remove();
          return false;
        }
        if (f.t < 0) return true;
        const p = this.game.onScreen(f.at);
        f.el.hidden = !p;
        if (p) {
          for (let i = 0; i < taken.length; i++)
            if (Math.abs(taken[i][0] - p[0]) < 90 && Math.abs(taken[i][1] - p[1]) < 56) {
              p[1] = taken[i][1] - 57;
              i = -1;
            }
          taken.push(p);
          f.el.style.transform = `translate(${p[0]}px, ${p[1] - 18 - f.t * 9}px) translate(-50%, -100%)`;
          f.el.style.opacity = String(Math.min(1, f.t * 6, (2.8 - f.t) * 2));
        }
        return true;
      });
  }
}
