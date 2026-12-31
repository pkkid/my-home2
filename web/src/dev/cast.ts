// The four characters on the first screen while developing. A click writes ?person= into the address and loads the page again, so a character is one address that can be shared and kept.
// With `?together`, and on the real site, web/src/entrance.ts does this job instead.
import { PEOPLE } from '../engine/people';

export function cast(who: number) {
  const cards = document.createElement('div');
  cards.id = 'people';
  cards.setAttribute('role', 'group');
  cards.setAttribute('aria-label', 'Who do you want to be?');
  PEOPLE.forEach((id, i) => {
    const b = document.createElement('button');
    const face = new Image();
    b.setAttribute('aria-label', `Character ${i + 1}`);
    b.setAttribute('aria-pressed', String(i === who));
    face.alt = '';
    face.src = `data/people/${id}.webp`;
    b.append(face);
    b.onclick = () => {
      if (i === who) return;
      const to = new URL(location.href);
      to.searchParams.set('person', String(i));
      location.assign(to);
    };
    cards.append(b);
  });
  document.getElementById('who')!.prepend(cards);
  document.getElementById('start')!.classList.add('choose'); // 'choose' keeps all four there after Esc too
}
