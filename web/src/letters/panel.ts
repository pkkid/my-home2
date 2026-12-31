// What the page shows beside the dining table: the own cards, large enough to read, what can be done with them, who plays, what happened, and how to play. Paper like the note on the fridge.
// The game keeps the mouse, so its own pointer clicks here through click().
import { LEVEL } from '../dining/board';
import { CARDS, GUARD, NAME, playable, PRIEST } from '../../server/letters';
import { COMPUTER } from '../../server/seats';
import { touch } from '../engine/controls';
import type { Game } from './game';
import { face, H, W } from './paint';
import { COLORS } from './pieces';
import './panel.css';

const OUT =
  '<svg class="gone" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 4.2 16.6 17M16.8 2.8 3.6 16.4"/></svg>';
const CUBE = '<i class="cube"></i>';
const HELP = `<h2>How to play</h2><p>Everybody at court wants their letter to reach the princess. Keep the highest card until the end, find out what the others hold, and do not get caught.</p>
<h3>Your turn</h3><p>You hold one card and draw a second one. Play one of the two and do what it says. Keep the other one to yourself.</p>
<h3>The end of a round</h3><p>When the pile is empty, the highest card wins. If only one player is left, they win at once. If two hold the same card, the one whose played cards add up to more wins. The winner gets a red cube and begins the next round.</p>
<h3>The end of the game</h3><p>With two players, seven cubes win the game, with three players five, and with four players four.</p>
<h3>The cards</h3><table>${CARDS.slice(1)
  .map(
    (c, i) =>
      `<tr><td><b>${i + 1}</b></td><td><b>${c.name}</b>${c.count > 1 ? ` &times;${c.count}` : ''}<br>${c.text}</td></tr>`,
  )
  .join('')}</table>
<p>One card is put aside before each round, and nobody sees it. With two players, three more lie open on the table.</p>`;

export class Panel {
  private list = document.createElement('section');
  private helpEl = document.createElement('section');
  private own = document.createElement('div');
  helping = false;
  private html = '';
  private low = '';
  private pictures = new Map<number, string>();
  private over: Element | null = null;
  constructor(private game: Game) {
    this.list.id = 'letters';
    this.helpEl.id = 'lettershelp';
    this.own.id = 'lettersown';
    for (const e of this.all0) {
      e.hidden = true;
      document.body.append(e);
      e.addEventListener('pointerdown', q => q.stopPropagation());
      e.addEventListener('click', q => {
        if (!game.paused) this.act((q.target as HTMLElement).closest('button'));
      });
    }
    this.helpEl.innerHTML = `${HELP}<button data-do="help" class="main">Got it</button>`;
    this.own.setAttribute('aria-live', 'polite');
  }
  private get all0() {
    return [this.helpEl, this.own, this.list];
  }
  private get all() {
    return this.all0.filter(e => !e.hidden);
  }
  private at(x: number, y: number) {
    for (const e of this.all) {
      const r = e.getBoundingClientRect();
      if (e !== this.own && (x < r.left || x > r.right || y < r.top || y > r.bottom)) continue;
      for (const b of e.querySelectorAll('button')) {
        const q = b.getBoundingClientRect();
        if (x >= q.left && x <= q.right && y >= q.top && y <= q.bottom) return b;
      }
      if (e === this.helpEl) return null;
    }
    return null;
  }
  /** The own pointer of the game was pressed there. */
  click(x: number, y: number) {
    const b = this.at(x, y);
    this.act(b);
    return !!b;
  }
  hover(x: number, y: number) {
    const b = this.at(x, y);
    if (b === this.over) return;
    this.over?.classList.remove('over');
    this.over = b;
    b?.classList.add('over');
  }
  roll(_x: number, _y: number, dy: number) {
    if (!this.helping) return false;
    this.helpEl.scrollTop += dy;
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
    for (const e of [this.own, this.list]) {
      const b = e.hidden ? null : e.querySelector<HTMLButtonElement>('button.main:not([disabled])');
      if (b) {
        this.act(b);
        return true;
      }
    }
    return false;
  }
  /** A number: the first or second card, and once a card is chosen, one of the answers. */
  digit(k: number) {
    const all = [...this.own.querySelectorAll<HTMLButtonElement>(this.game.pick ? '.ask button' : '.card')];
    if (!this.helping && all[k]) this.act(all[k]);
  }
  private act(b: HTMLButtonElement | null) {
    if (!b || b.disabled) return;
    const { game: g } = this;
    const { at } = g;
    const [what, n, v] = (b.dataset.do ?? '').split(' ');
    if (what !== 'card') at.world.sounds.play('click', at.center, 1.5, 0.3);
    if (what === 'help') this.toggleHelp();
    else if (what === 'card') g.choose(+n);
    else if (what === 'whom') g.aimAt(+n);
    else if (what === 'guess') g.play(+n);
    else if (what === 'put') g.play();
    else if (what === 'leave') g.leave();
    else if (what === 'hurry') at.ask('help');
    else at.ask(what, ...[n, v].filter(q => q !== undefined).map(Number));
  }
  /** The face of a card, as a picture for the page. */
  picture(card: number) {
    let p = this.pictures.get(card);
    if (!p) {
      const c = document.createElement('canvas');
      const k = 1;
      c.width = W * k;
      c.height = H * k;
      const g = c.getContext('2d')!;
      g.scale(k, k);
      face(g, card);
      this.pictures.set(card, (p = c.toDataURL('image/jpeg', 0.9)));
    }
    return p;
  }

  /** Who won the round, or the game. */
  get winner() {
    const { game: g } = this;
    const { won, phase } = g.told;
    const names = won.map(i => g.name(i, true));
    const mine = won.includes(g.me);
    const end = phase === 'over' ? 'the game' : 'the round';
    if (won.length > 1) return `${names.join(' and ')} share ${end}`;
    return mine ? `You win ${end}` : `${names[0] ?? 'Nobody'} wins ${end}`;
  }

  draw() {
    const { game: g } = this;
    const t = g.told;
    const on = g.busy && t.up;
    const { me } = g;
    this.list.hidden = !on;
    this.helpEl.hidden = !on || !this.helping;
    if (!on) {
      this.own.hidden = true;
      return;
    }
    const button = (what: string, text: string, more = '') => `<button data-do="${what}" ${more}>${text}</button>`;
    let html = '';
    if (t.phase === 'set') {
      html = `<h2>${NAME}</h2><ul>${t.seats.map((s, i) => `<li style="--c:${COLORS[i]}"><i class="seal"></i><span>${i === me ? 'You' : s.who === COMPUTER ? 'Computer' : s.away ? 'Away' : 'A visitor'}</span>${s.who === COMPUTER && me >= 0 ? `${button(`drop ${i}`, '&times;', 'class="x" aria-label="Remove"')}<em>${[1, 2, 3].map(l => button(`level ${i} ${l}`, LEVEL[l], s.level === l ? 'class="on"' : '')).join('')}</em>` : ''}</li>`).join('')}</ul>`;
      html +=
        me < 0
          ? t.seats.length < 4
            ? button('sit', 'Take a place', 'class="main"')
            : '<p>All four places are taken.</p>'
          : `${t.seats.length < 4 ? button('add 2', 'Add a computer') : ''}${button('start', 'Begin', `class="main" ${t.seats.length < 2 ? 'disabled' : ''}`)}`;
      html += button('help', 'How to play');
    } else {
      const known = t.mine?.known ?? [];
      const over = t.phase === 'over';
      html = `<h2>${over || t.phase === 'show' ? this.winner : `Round ${t.round}`}</h2><ul>${t.seats
        .map((s, i) => {
          const p = t.players[i];
          const sees =
            t.phase === 'on' && known[i] && p.cards
              ? `You know: ${known[i]}, ${CARDS[known[i]].name}`
              : p.open
                ? `Held the ${CARDS[p.open].name}, ${p.open}`
                : p.out
                  ? 'Out of this round'
                  : p.safe
                    ? 'Nobody can pick them'
                    : '';
          return `<li class="${t.turn === i ? 'now' : ''}${p.out ? ' out' : ''}" style="--c:${COLORS[i]}"><span>${p.out ? OUT : ''}${g.name(i)}${sees ? `<small>${sees}</small>` : ''}</span><u aria-label="${s.cubes} of ${t.goal} cubes">${CUBE.repeat(s.cubes)}${'<i class="cube no"></i>'.repeat(Math.max(0, t.goal - s.cubes))}</u></li>`;
        })
        .join('')}</ul>`;
      if (t.log.length)
        html += `<ol>${t.log
          .slice(-3)
          .map(e => `<li>${g.words(e)}</li>`)
          .join('')}</ol>`;
      if (t.phase === 'on') html += `<p>${t.left} ${t.left === 1 ? 'card' : 'cards'} in the pile</p>`;
      if (t.slow && me >= 0 && t.turn !== me && !t.seats[t.turn].stand)
        html += button('hurry', 'Let the computer play this card');
      if (me < 0 && !over && t.seats.some(s => s.who === COMPUTER || s.stand))
        html += button('sit', 'Take over a place');
      if (me >= 0 && over) html += button('again', 'Play again', 'class="main"');
      if (me >= 0 && t.phase === 'show') html += button('next', 'Next round', 'class="main"');
    }
    if (touch)
      html += `<div class="row">${t.phase === 'set' ? '' : button('help', 'Help')}${button('leave', 'Look up')}</div>`;
    if (html !== this.html) {
      this.html = html;
      this.list.innerHTML = html;
    }
    // The own cards, and the question that belongs to the chosen one
    const { hand, mine, pick, whom } = g;
    const to = pick ? g.targets(pick) : [];
    let low = '';
    if (me >= 0 && t.phase === 'on') {
      if (pick)
        low += `<div class="ask"><p>${CARDS[pick].text}</p>${!to.length ? button('put', CARDS[pick].needs ? 'Nobody can be picked. Play it anyway' : 'Play it', 'class="main"') : pick === GUARD && whom >= 0 ? CARDS.map((c, k) => (k < PRIEST ? '' : button(`guess ${k}`, `${c.name}<small>${k}</small>`, 'class="few"'))).join('') : to.map(i => button(`whom ${i}`, i === me ? 'Yourself' : g.name(i, true), `style="--c:${COLORS[i]}"${to.length === 1 ? ' class="main"' : ''}`)).join('')}</div>`;
      if (!hand.length) low += '<div class="ask"><p>You are out until the next round.</p></div>';
      else
        low += `<div class="hand">${hand.map((c, k) => `<button class="card${pick === c && k === hand.indexOf(c) ? ' up' : ''}" data-do="card ${c}" aria-label="${c}, ${CARDS[c].name}. ${CARDS[c].text}" ${mine && playable(c, hand) ? '' : 'disabled'}><img src="${this.picture(c)}" alt=""></button>`).join('')}</div>`;
    }
    this.own.hidden = !low || this.helping;
    if (low !== this.low) {
      this.low = low;
      this.own.innerHTML = low;
      this.over = null;
    }
  }
}
