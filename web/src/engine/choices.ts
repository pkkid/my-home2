// The buttons in the lower left corner while the eyes are over a board. A game on a table is played with nothing but the mouse, so everything that a key does is here in words as well.
// The game keeps the mouse, so its own pointer clicks here. Fingers have buttons of their own.
import './choices.css';
import { touch } from './controls';

/** What it says, and what it does. main: what most would want next. */
export type Choice = [text: string, act: () => void, main?: boolean];

export class Choices {
  private el = document.createElement('div');
  private list: Choice[] = [];
  private said = '';
  private over = -1;
  constructor() {
    this.el.className = 'choices';
    this.el.hidden = true;
    document.body.append(this.el);
  }
  /** tip: what else the mouse can do. */
  show(list: Choice[], tip = '') {
    this.list = touch ? [] : list;
    const said = this.list.map(c => `${c[0]}${c[2] ? '!' : ''}`).join('|') + tip;
    if (said === this.said) return;
    this.said = said;
    this.over = -1;
    this.el.hidden = !this.list.length;
    this.el.replaceChildren(
      ...this.list.map(([text, , main]) => {
        const b = document.createElement('button');
        b.textContent = text;
        b.tabIndex = -1;
        if (main) b.className = 'main';
        return b;
      }),
    );
    if (tip && this.list.length) {
      const s = document.createElement('small');
      s.textContent = tip;
      this.el.append(s);
    }
  }
  private at(x: number, y: number) {
    return this.el.hidden
      ? -1
      : [...this.el.querySelectorAll('button')].findIndex(b => {
          const r = b.getBoundingClientRect();
          return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
        });
  }
  hover(x: number, y: number) {
    const i = this.at(x, y);
    if (i === this.over) return;
    this.over = i;
    this.el.querySelectorAll('button').forEach((b, k) => b.classList.toggle('over', k === i));
  }
  /** The own pointer of the game was pressed there. */
  press(x: number, y: number) {
    const c = this.list[this.at(x, y)];
    if (!c) return false;
    c[1]();
    return true;
  }
}
