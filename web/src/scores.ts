// The lists of the best at the games on the PCs, as this page knows them, and the card where somebody writes their name. The service keeps them (web/server/scores.ts). Without it there are none,
// and nobody is asked for anything.
import { LONG } from '../server/ranks';
import type { ScoresTold } from '../server/scores';

export type Mine = NonNullable<ScoresTold['mine']>;
const NO: Record<string, string> = {
  name: 'Not that one. Pick another name.',
  soon: 'One moment. Try again in a few seconds.',
  odd: 'This result does not add up, so it stays off the list.',
  low: 'Somebody was better just now.',
};

class Scores {
  lists: ScoresTold['lists'] = {};
  /** Talks to the service. Null while there is none. */
  link: ((...m: unknown[]) => void) | null = null;
  /** What the visitor wrote last, also in the log book. */
  name = '';
  private card: HTMLFormElement | null = null;
  private answered: ((m: Mine) => void) | null = null;
  hear(told: ScoresTold) {
    Object.assign(this.lists, told.lists);
    if (told.mine) this.answered?.(told.mine);
  }
  lost() {
    this.link = null;
    this.shut();
  }
  start(game: string) {
    this.link?.('start', game);
  }

  /** Whether somebody writes their name right now. */
  get asks() {
    return !!this.card;
  }
  focus() {
    this.card?.querySelector('input')?.focus({ preventScroll: true });
  }
  /** Asks for a name. says: what was reached. then: where it went on the list, or -1. */
  ask(game: string, value: number, says: string, then: (place: number) => void) {
    this.shut();
    const f = (this.card = document.createElement('form'));
    const done = (place: number) => {
      if (this.card !== f) return;
      this.shut();
      then(place);
    };
    f.id = 'myname';
    f.autocomplete = 'off';
    f.noValidate = true;
    f.innerHTML = `<b></b><label for="nameline">Your name for the list</label><input id="nameline" type="text" maxlength="${LONG}" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="done" placeholder="First name or nickname"><p>Everybody who visits can read it. A first name or a nickname is best.</p><p class="no" role="alert"></p><div><button type="submit">Save</button><button type="button">Skip</button></div>`;
    const line = f.querySelector('input')!;
    const no = f.querySelector<HTMLElement>('.no')!;
    const [save, skip] = f.querySelectorAll('button');
    f.querySelector('b')!.textContent = says;
    line.value = this.name;
    f.onsubmit = e => {
      e.preventDefault();
      if (save.disabled) return;
      const name = line.value.trim();
      if (!name || !this.link) {
        done(-1);
        return;
      }
      this.name = name;
      save.disabled = true;
      no.textContent = '';
      this.answered = m => {
        if (m.game !== game) return;
        save.disabled = false;
        if (m.place >= 0 || m.why === 'low') done(m.place);
        else {
          no.textContent = NO[m.why ?? 'odd'];
          if (m.why === 'name') this.name = '';
          line.select();
        }
      };
      this.link('add', game, value, name);
    };
    skip.onclick = () => done(-1);
    for (const k of ['keydown', 'keyup'] as const)
      f.addEventListener(k, e => {
        if (e.key !== 'Escape') e.stopPropagation();
      }); // letters are for the name and not for the house
    document.body.append(f);
    setTimeout(() => this.focus(), 30);
  }
  shut() {
    if (!this.card) return;
    this.card.remove();
    this.card = null;
    this.answered = null;
    document.getElementById('view')?.focus({ preventScroll: true });
  }
}
export const scores = new Scores();
