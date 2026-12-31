// What the page shows around the board of the train game: the players with their points, the own tickets, the open cards and the own hand at the bottom, tickets to choose from, and how to play. It looks like the
// note on the fridge (panel.css). The game keeps the mouse, so its own pointer clicks here through click().
import type * as THREE from 'three/webgpu';
import { ANY, CITIES, joined, LONGEST, NAME, POINTS, reached, ROUTES, TICKETS, ways } from '../../server/rails';
import { COMPUTER } from '../../server/seats';
import { touch } from '../engine/controls';
import type { Game } from './game';
import { back, CARD, card, LOADS, ticket, WORDS } from './paint';
import { COLORS as COLOR, NAMES } from './pieces';
import './panel.css';

const CAR =
  '<svg class="car" viewBox="0 0 28 14"><path d="M2 2h24v7H2z"/><circle cx="8" cy="11" r="2.4"/><circle cx="20" cy="11" r="2.4"/></svg>';
const LEVEL = ['', 'Easy', 'Medium', 'Hard'];
const HELP = `<h2>How to play</h2><p>Build railroad lines across the country and join the towns on your secret tickets.</p>
<h3>Your turn: one of these three</h3><ol><li><b>Take two cards</b>, open ones or from the pile. An open engine counts as both.</li><li><b>Build a line</b> between two towns that are next to each other. Pay as many cards of its color as it has fields. A gray line takes any one color. Engines go with every color. Lines that you can pay for glow.</li><li><b>Draw three tickets</b> and keep at least one.</li></ol>
<h3>Points</h3><table><tr><th>Fields of the line</th>${[1, 2, 3, 4, 5, 6].map(n => `<td>${n}</td>`).join('')}</tr><tr><th>Points</th>${[1, 2, 3, 4, 5, 6].map(n => `<td>${POINTS[n]}</td>`).join('')}</tr></table>
<p><b>Tickets</b> are counted at the end. If their two towns are joined by your lines, you get the points. If not, you lose them. The others cannot see your tickets.</p><p><b>The longest line</b> without riding anything twice gets ${LONGEST} points more.</p><p><b>Double lines:</b> nobody builds both. With two or three players, only one of them can be built.</p><p>Everybody has 45 train cars. When somebody has two or fewer left, everybody has one more turn.</p>`;

/** Pictures of the cards for the page: 0 to 8 the colors, 9 the back, 10 the back of a ticket. */
const pictures = new Map<string, string>();
const picture = (key: string, draw: (g: CanvasRenderingContext2D, w: number) => void) => {
  let p = pictures.get(key);
  if (!p) {
    const c = document.createElement('canvas');
    const w = 340;
    c.width = w;
    c.height = Math.round(w / CARD);
    draw(c.getContext('2d')!, w);
    pictures.set(key, (p = c.toDataURL('image/webp', 0.92)));
  }
  return p;
};
const cardOf = (k: number) =>
  picture(`card${k}`, (g, w) => (k <= ANY ? card(g, k, 0, 0, w) : back(g, 0, 0, w, k === 10)));
const ticketOf = (t: number) => picture(`ticket${t}`, (g, w) => ticket(g, t, 0, 0, w));

export class Panel {
  private el = document.createElement('section');
  private helpEl = document.createElement('section');
  private tray = document.createElement('div');
  private choice = document.createElement('section');
  private bar = document.createElement('div');
  private floats: { el: HTMLElement; at: THREE.Vector3; t: number }[] = [];
  private html = new Map<HTMLElement, string>();
  private hot: Element | null = null;
  private note = '';
  private noted = 0;
  helping = false;
  private ended = false;
  constructor(private game: Game) {
    for (const [e, id] of [
      [this.el, 'rails'],
      [this.helpEl, 'railshelp'],
      [this.tray, 'railstray'],
      [this.choice, 'railschoice'],
      [this.bar, 'railsbar'],
    ] as [HTMLElement, string][]) {
      e.id = id;
      e.hidden = true;
      document.body.append(e);
      e.addEventListener('pointerdown', q => q.stopPropagation());
      e.addEventListener('click', q => {
        if (!game.paused) this.act((q.target as HTMLElement).closest('button'));
      });
    }
    this.helpEl.innerHTML = `${HELP}<button data-do="help">Got it</button>`;
  }
  private get all() {
    return [this.helpEl, this.choice, this.el, this.tray, this.bar].filter(e => !e.hidden);
  }
  /** The strip with the cards is as wide as the picture, but only its cards count. */
  private parts(): Element[] {
    return this.all.flatMap(e => (e === this.tray ? [...e.children] : [e]));
  }
  private hits(e: Element, x: number, y: number) {
    const r = e.getBoundingClientRect();
    return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
  }
  covers(x: number, y: number) {
    return !touch && this.parts().some(e => this.hits(e, x, y));
  }
  private button(x: number, y: number) {
    for (const e of this.all) {
      const b = [...e.querySelectorAll('button, [data-ticket]')].reverse().find(q => this.hits(q, x, y));
      if (b) return b;
      if (e !== this.tray && this.hits(e, x, y)) return null;
    }
    return null;
  }
  /** The own pointer of the game was pressed there. */
  click(x: number, y: number) {
    if (!this.covers(x, y)) return false;
    const b = this.button(x, y);
    if (b instanceof HTMLButtonElement) this.act(b);
    return true;
  }
  /** Shows what the pointer is on. Returns the ticket below it, or -1. */
  hover(x: number, y: number) {
    const b = this.covers(x, y) ? this.button(x, y) : null;
    if (b !== this.hot) {
      this.hot?.classList.remove('hot');
      this.hot = b;
      b?.classList.add('hot');
    }
    return b instanceof HTMLElement && b.dataset.ticket ? +b.dataset.ticket : -1;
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
  /** E: the main button, if there is one. */
  main() {
    if (this.helping) {
      this.toggleHelp();
      return true;
    }
    for (const e of [this.choice, this.el]) {
      const b = e.hidden ? null : e.querySelector<HTMLButtonElement>('button.main:not([disabled])');
      if (b) {
        this.act(b);
        return true;
      }
    }
    return false;
  }
  private act(b: HTMLButtonElement | null) {
    if (!b || b.disabled) return;
    const { game: g } = this;
    const { at } = g;
    const [what, n, v] = (b.dataset.do ?? '').split(' ');
    if (what !== 'keeps') at.world.sounds.play('click', at.center, 1.5, 0.3);
    if (what === 'help') this.toggleHelp();
    else if (what === 'card') g.take(+n);
    else if (what === 'look') g.look3();
    else if (what === 'build') g.pay();
    else if (what === 'way') {
      g.way = +n;
      this.draw();
    } else if (what === 'not') g.pick(-1);
    else if (what === 'keeps') g.toggle(+n);
    else if (what === 'keep') g.keep();
    else if (what === 'show') {
      g.shows = g.shows === +n ? -1 : +n;
      g.pick(g.route);
    } else if (what === 'leave') g.leave();
    else if (what === 'hurry') at.ask('help');
    else at.ask(what, ...[n, v].filter(q => q !== undefined).map(Number));
  }
  fresh() {
    this.ended = false;
    for (const f of this.floats) f.el.remove();
    this.floats = [];
  }
  end() {
    for (const f of this.floats) f.el.remove();
    this.floats = [];
    this.ended = true;
  }
  /** A word about something that does not work. */
  say(text: string) {
    this.note = text;
    this.noted = 3;
    this.draw();
  }
  get winner() {
    const { won } = this.game.told;
    const { me } = this.game;
    if (won.length > 1) return won.includes(me) ? 'You share the win' : 'Nobody is ahead. They share the win';
    return won[0] === me ? 'You win' : `${NAMES[won[0]] ?? 'Nobody'} wins`;
  }

  private put(e: HTMLElement, html: string) {
    if (html === this.html.get(e)) return;
    this.html.set(e, html);
    e.innerHTML = html;
    this.hot = null;
  }
  draw() {
    const { game: g } = this;
    const t = g.told;
    const on = g.busy && t.up;
    this.helpEl.hidden = !on || !this.helping;
    this.el.hidden = !on;
    if (!on) {
      this.tray.hidden = this.choice.hidden = this.bar.hidden = true;
      return;
    }
    const button = (what: string, text: string, more = '') => `<button data-do="${what}" ${more}>${text}</button>`;
    const { me, own } = g;
    const playing = t.phase === 'on' || t.phase === 'pick';
    let html = '';
    if (t.phase === 'set') {
      html = `<h2>${NAME}</h2><ul>${t.seats.map((s, i) => `<li style="--c:${COLOR[i]}">${CAR}<span>${i === me ? 'You' : s.who === COMPUTER ? 'Computer' : s.away ? 'Away' : 'A visitor'}</span>${s.who === COMPUTER && me >= 0 ? `${button(`drop ${i}`, '&times;', 'class="x" aria-label="Remove"')}<i>${[1, 2, 3].map(l => button(`level ${i} ${l}`, LEVEL[l], s.level === l ? 'class="on"' : '')).join('')}</i>` : ''}</li>`).join('')}</ul>`;
      html +=
        (me < 0
          ? t.seats.length < 4
            ? button('sit', 'Take a place', 'class="main"')
            : '<p>All four places are taken.</p>'
          : `${t.seats.length < 4 ? button('add 2', 'Add a computer') : ''}${button('start', 'Begin', `class="main" ${t.seats.length < 2 ? 'disabled' : ''}`)}`) +
        button('help', 'How to play');
    } else if (t.phase === 'over' && t.end) {
      const row = (name: string, v: (string | number)[], c = '') =>
        `<tr class="${c}"><td>${name}</td>${v.map(s => `<td>${s}</td>`).join('')}</tr>`;
      html = `<h2>${this.winner}</h2><table><tr><th></th>${t.seats.map((_, i) => `<th style="--c:${COLOR[i]}">${CAR}</th>`).join('')}</tr>${row(
        'Lines',
        t.end.map(c => c.routes),
      )}${row(
        'Tickets',
        t.end.map(c => c.tickets),
      )}${row(
        'Reached',
        t.end.map(c => `${c.done.filter(d => d[1]).length} of ${c.done.length}`),
        'small',
      )}${row(
        'Longest line',
        t.end.map(c => c.bonus),
      )}${row(
        'Its cars',
        t.end.map(c => c.line),
        'small',
      )}${row(
        'Total',
        t.end.map(c => c.sum),
        'sum',
      )}</table>`;
      html +=
        t.end
          .map((c, i) =>
            c.done.length
              ? `<p class="who" style="--c:${COLOR[i]}">${CAR}${g.name(i)}</p><ul class="tickets">${c.done.map(([k, ok]) => this.line(k, ok, true)).join('')}</ul>`
              : '',
          )
          .join('') + (me >= 0 ? button('again', 'Play again', 'class="main"') : '');
    } else {
      html = `<ul>${t.seats.map((s, i) => `<li class="${t.turn === i || s.offer ? 'now' : ''}" style="--c:${COLOR[i]}">${CAR}<span>${g.name(i)}<small>${s.cars} cars, ${s.hand} ${s.hand === 1 ? 'card' : 'cards'}, ${s.tickets} ${s.tickets === 1 ? 'ticket' : 'tickets'}</small></span><b>${s.points}</b></li>`).join('')}</ul>`;
      if (t.did) html += `<p class="did">${g.last}</p>`;
      if (own.tickets.length) {
        const net = joined(me, t.owner);
        html += `<h3>Your tickets</h3><ul class="tickets">${own.tickets.map(k => this.line(k, reached(k, net))).join('')}</ul>`;
      }
      if (t.slow && me >= 0 && !g.mine && !g.picking) html += button('hurry', 'Let the computer take this turn');
      if (me < 0 && t.seats.some(s => s.who === COMPUTER || s.stand)) html += button('sit', 'Take over a place');
    }
    this.put(this.el, html);
    this.el.classList.toggle('over', t.phase === 'over' && this.ended);
    this.el.classList.toggle('set', t.phase === 'set');
    // The open cards, both piles, and the own hand
    this.tray.hidden = !playing || g.picking;
    if (!this.tray.hidden) {
      const can = g.mine;
      const face = (k: number, i: number) =>
        k < 0
          ? '<span class="gone"></span>'
          : button(
              `card ${i}`,
              `<img src="${cardOf(k)}" alt="${LOADS[k]}, ${WORDS[k]}">`,
              `class="card" ${can && !(k === ANY && t.drawn) ? '' : 'disabled'}`,
            );
      const market = `<div class="market">${t.row.map(face).join('')}${button('card -1', `<img src="${cardOf(9)}" alt="Pile of cards"><em>${t.deck}</em>`, `class="card" ${can && t.deck ? '' : 'disabled'}`)}${me >= 0 ? button('look', `<img src="${cardOf(10)}" alt="New tickets"><em>${t.pile}</em>`, `class="card" ${can && !t.drawn && t.pile ? '' : 'disabled'}`) : ''}</div>`;
      const uses = g.route >= 0 ? ways(g.route, own.hand)[g.way] : null;
      const hand =
        me >= 0
          ? `<div class="hand">${
              [...own.hand.keys()]
                .filter(c => own.hand[c])
                .map(c => {
                  const paid = !uses ? 0 : c === ANY ? uses[1] : c === uses[0] ? ROUTES[g.route][2] - uses[1] : 0;
                  return `<span class="held ${uses ? (paid ? 'pays' : 'rests') : ''}"><img src="${cardOf(c)}" alt="${own.hand[c]} ${LOADS[c]}"><b>${paid ? `${paid} of ${own.hand[c]}` : own.hand[c]}</b></span>`;
                })
                .join('') || '<span class="none">No cards</span>'
            }</div>`
          : '';
      this.put(this.tray, market + hand);
    }
    // What has to be decided now: tickets, or how to pay
    let ask = '';
    if (g.picking && !this.helping) {
      const least = Math.min(g.least, own.offer.length);
      const left = least - g.keeps.size;
      ask = `<h2>${t.phase === 'pick' ? 'Your first tickets' : 'New tickets'}</h2><p>${t.phase === 'pick' ? 'Keep two or three.' : 'Keep one, two, or three.'} Tickets you do not finish cost their points at the end.</p><div class="offer">${own.offer.map(k => button(`keeps ${k}`, `<img src="${ticketOf(k)}" alt="${this.named(k)}, ${TICKETS[k][2]} points">`, `class="card ${g.keeps.has(k) ? 'on' : ''}" data-ticket="${k}" aria-pressed="${g.keeps.has(k)}"`)).join('')}</div>${button('keep', left > 0 ? `Choose ${left} more` : `Keep ${g.keeps.size === own.offer.length ? 'all' : g.keeps.size}`, `class="main" ${left > 0 ? 'disabled' : ''}`)}`;
      if (t.phase === 'pick')
        ask += `<div class="start">${[...own.hand.keys()]
          .filter(c => own.hand[c])
          .map(
            c =>
              `<span class="held"><img src="${cardOf(c)}" alt="${own.hand[c]} ${LOADS[c]}"><b>${own.hand[c]}</b></span>`,
          )
          .join('')}</div>`;
    } else if (g.route >= 0 && !this.helping) {
      const [a, b, long] = ROUTES[g.route];
      const all = ways(g.route, own.hand);
      ask = `<h2>${CITIES[a][0]} to ${CITIES[b][0]}</h2><div class="ways">${all
        .slice(0, 8)
        .map(([c, e], i) =>
          button(
            `way ${i}`,
            `${long - e ? `<img src="${cardOf(c)}" alt="${LOADS[c]}">${long - e}` : ''}${e ? `<img src="${cardOf(ANY)}" alt="Engine">${e}` : ''}`,
            i === g.way ? 'class="on"' : '',
          ),
        )
        .join(
          '',
        )}</div>${button('build', `Build it for ${POINTS[long]} ${POINTS[long] === 1 ? 'point' : 'points'}`, 'class="main"')}${button('not', 'Not that one')}`;
    } else if (this.noted > 0) ask = `<p>${this.note}</p>`;
    this.choice.hidden = !ask;
    this.choice.classList.toggle('small', !g.picking);
    if (ask) this.put(this.choice, ask);
    this.bar.hidden = !touch || this.helping || g.picking;
    if (!this.bar.hidden) this.put(this.bar, button('help', 'Help') + button('leave', 'Look up'));
  }
  private named(k: number) {
    return `${CITIES[TICKETS[k][0]][0]} to ${CITIES[TICKETS[k][1]][0]}`;
  }
  private line(k: number, ok: boolean, over = false) {
    return `<li data-ticket="${k}" class="${ok ? 'ok' : over ? 'lost' : ''}"><button data-do="show ${k}" data-ticket="${k}"><u>${ok ? '✓' : over ? '×' : ''}</u><span>${this.named(k)}</span><b>${over && !ok ? '-' : ''}${TICKETS[k][2]}</b></button></li>`;
  }

  /** What somebody got, over the line they built. */
  praise(points: string, what: string, who: number, at: THREE.Vector3) {
    if (!this.game.busy) return;
    const el = document.createElement('div');
    el.className = 'railspoints';
    el.innerHTML = `<b><i style="--c:${COLOR[who]}">${CAR}</i>${points}</b>${what}`;
    el.hidden = true;
    document.body.append(el);
    this.floats.push({ el, at, t: -0.5 });
  }
  tick(dt: number) {
    if (this.noted > 0 && (this.noted -= dt) <= 0) this.draw();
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
          const half = f.el.offsetWidth / 2 + 6;
          f.el.style.transform = `translate(${Math.max(half, Math.min(innerWidth - half, p[0]))}px, ${p[1] - 18 - f.t * 9}px) translate(-50%, -100%)`;
          f.el.style.opacity = String(Math.min(1, f.t * 6, (2.8 - f.t) * 2));
        }
        return true;
      });
  }
}
