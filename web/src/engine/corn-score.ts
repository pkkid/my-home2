// The score of cornhole on paper in the upper left corner, large enough to read while throwing, and the short cheer for a bag in the hole.
import { BAGS, bagOf, count, POINTS_OF, type CornTold } from '../../server/corn';
import { confetti } from '../party';
import { calm } from './controls';

const CHEER = 1.5;
const COLORS = ['#c5473a', '#3f6fa8'];
const SIDES = ['red', 'blue']; // seconds, and the cloth of the bags
const plural = (n: number, what: string) => `${n} ${what}${n === 1 ? '' : 's'}`;

export class CornScore {
  private board = document.createElement('div');
  private line = document.createElement('div');
  private rows = document.createElement('div');
  private said = '';
  private left = 0;
  /** What the board shows: the game as it was before the bag that flies now. */
  told: CornTold | null = null;
  private extra = [0, 0];
  constructor() {
    this.board.id = 'cornscore';
    this.board.hidden = true;
    this.board.setAttribute('role', 'status');
    this.board.innerHTML = '<i class="paper"></i>';
    this.board.append(this.rows);
    this.line.id = 'inthehole';
    this.line.hidden = true;
    document.body.append(this.board, this.line);
  }

  /** told: the game, or null while nothing is shown. side: which one this visitor plays, or -1. still: no bag flies. Until then the board keeps to what everybody has seen. */
  tick(dt: number, told: CornTold | null, side: number, still: boolean) {
    if (this.left > 0 && (this.left -= dt) <= 0) this.line.hidden = true;
    if (this.board.hidden !== !told) this.board.hidden = !told;
    if (!told) {
      this.told = null;
      this.said = '';
      return;
    }
    if (still || !this.told || told.up !== this.told.up) {
      this.told = told;
      this.extra = [0, 0];
    }
    const html = this.html(this.told, side);
    if (html !== this.said) {
      this.said = html;
      this.rows.innerHTML = html;
    }
  }
  /** A bag went into the hole. It counts at once, although the board waits for the others to lie still. */
  hole(side: number, was: number) {
    this.extra[side] += POINTS_OF.in - was;
    const { line } = this;
    line.className = calm ? 'quiet' : '';
    line.textContent = `In the hole! +${POINTS_OF.in}`;
    line.style.setProperty('--side', COLORS[side]);
    line.hidden = true;
    void line.offsetWidth;
    line.hidden = false;
    this.left = CHEER;
    if (!calm) confetti({ x: innerWidth / 2, y: innerHeight * 0.24, color: COLORS[side] });
  }

  private html(t: CornTold, side: number) {
    const live = count(t.lies).map((v, i) => v + this.extra[i]);
    const turn = t.thrown < BAGS && !t.over ? (t.alone ? 0 : (t.thrown + t.first) % 2) : -1;
    const left = [0, 0];
    for (let n = t.thrown; n < BAGS; n++) left[bagOf(n, t.alone ? 0 : t.first) >> 2]++;
    const sacks = (i: number) =>
      `<span class="sacks">${Array.from({ length: 4 }, (_, k) => `<i class="${SIDES[i]}${k < left[i] ? '' : ' gone'}"></i>`).join('')}</span>`;
    if (t.alone)
      return `<div class="side on"><span class="name">${side >= 0 ? 'You' : 'They'}</span><b>${live[0] + live[1]}</b></div>${sacks(0)}${sacks(1)}<p>${turn < 0 ? `${live[0] + live[1]} of 24 points` : plural(BAGS - t.thrown, 'bag') + ' left'}${t.best ? `, best ${t.best}` : ''}</p>`;
    const who = [0, 1].map(i => (side < 0 ? ['Red', 'Blue'][i] : i === side ? 'You' : 'They'));
    const now = t.won ?? live;
    const rows = [0, 1]
      .map(
        i =>
          `<div class="side ${SIDES[i]}${turn === i ? ' on' : ''}"><span class="name">${who[i]}</span><b>${t.scores[i]}</b><em>${now[i] ? `+${now[i]}` : ''}</em>${sacks(i)}</div>`,
      )
      .join('');
    const w = t.over ? t.over.won : -1;
    const says = t.over
      ? `${who[w]} ${side < 0 ? 'wins' : 'win'}!`
      : turn >= 0
        ? side < 0
          ? `${who[turn]} throws`
          : turn === side
            ? 'Your throw'
            : 'Their throw'
        : t.won?.some(v => v)
          ? `Round ${t.round + 1}: ${plural(Math.max(...t.won), 'point')} for ${side < 0 ? who[t.won[0] ? 0 : 1].toLowerCase() : t.won[side] ? 'you' : 'them'}`
          : `Round ${t.round + 1}: nobody scores`;
    return `${rows}<p${turn >= 0 ? ` class="${SIDES[turn]}"` : ''}>${says}</p>`;
  }
}
