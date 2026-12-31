// What the first screen says below the title, one line at a time. `done` and `all` belong to the chores and are heard only with them.
import { calm } from './engine/controls';

const HOLD = 20000;
const FADE = calm ? 0 : 1000; // how long a line stays, and the fade to the next one (also in menu.css), in milliseconds
/** The first of each is always the first one to be seen. */
const LINES = {
  in: [
    'The door is open.',
    'Look around. Touch things.',
    'Doors open. Lights switch. That is about it.',
    'Shoes are fine. Nobody is checking.',
    'Upstairs, downstairs, and out the back.',
    'Take a seat. There are plenty.',
    'The pool is open. The water is staying where it is.',
    'It is always spring here.',
    'Try the light switches. Everybody does.',
    'Nobody is home. Come in anyway.',
  ],
  done: [
    'Well. That took a while.',
    "I've seen it done worse.",
    'Huh. You actually did it.',
    "Don't let it go to your head.",
    'That one was starting to smell.',
    'Good. Now nobody touch it.',
    "I'd have done it myself, eventually.",
    'Not bad. My knees thank you.',
    'One less thing to complain about.',
    "It'll need doing again. They all do.",
    'See? That was not so hard.',
    'Took you long enough. Looks good, though.',
    "I'll pretend I didn't check.",
    'Somebody raised you right.',
    'I was going to say something about that.',
    "That's how we used to do it.",
    'Fine work. Tell no one I said so.',
    'You missed a spot. Kidding. Mostly.',
    'There. Was that so terrible?',
    'Write it down. Nobody will believe it.',
    'Check that off before it changes its mind.',
    "Now that's more like it.",
  ],
  all: [
    "All of it? Well, now I've got nothing to say.",
    "I walked around twice. Couldn't find a thing wrong.",
    "Forty years I've lived next door. Never seen that.",
    'Sit down. Have a soda. You earned one.',
    "Don't get used to it. It all comes back.",
    "Fireworks. For chores. I'll allow it.",
  ],
  rest: [
    'Taking five? The house will wait.',
    'Everything stays where you left it.',
    'Take your time.',
    'Pick a chair. Any chair.',
  ],
};
type Kind = keyof typeof LINES;
const last: Partial<Record<Kind, string>> = {};
/** What is still to come of each kind, the next one last. */
const left: Record<Kind, string[]> = { in: [LINES.in[0]], rest: [LINES.rest[0]], done: [], all: [] };
let kind: Kind = 'in';
let turn = 0;
let front = 0;
let now = '';

/** The next line of a kind, none twice until all were heard. */
export function another(kind: Kind) {
  if (!left[kind].length) {
    const all = LINES[kind].filter(l => l !== last[kind]);
    for (let i = all.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [all[i], all[j]] = [all[j], all[i]];
    }
    left[kind] = all;
  }
  return (last[kind] = left[kind].pop()!);
}
function show(soft: boolean) {
  now = another(kind);
  if (soft) front = 1 - front;
  [...document.getElementById('hello')!.children].forEach((e, i) => {
    const on = i === front;
    if (on) e.textContent = now;
    e.classList.toggle('on', on);
    e.setAttribute('aria-hidden', String(!on));
  });
}
const later = () => {
  clearTimeout(turn);
  turn = window.setTimeout(() => {
    if (!document.hidden && !document.getElementById('start')!.classList.contains('gone')) show(true);
    later();
  }, HOLD + FADE);
};
/** Starts with the next line of this kind: on the way in, or while resting. */
export function talk(about: Kind) {
  kind = about;
  show(false);
  later();
}

/** What the house is up to while it loads. */
const JOBS = [
  'Opening the curtains',
  'Squaring the chairs',
  'Unlocking the front door',
  'Filling the pool',
  'Waiting for the grass to grow',
];
export function progress(share: number) {
  const box = document.getElementById('progress')!;
  const [job, number] = box.querySelectorAll('span');
  const percent = Math.floor(share * 100);
  job.textContent = JOBS[Math.min(JOBS.length - 1, Math.floor(share * JOBS.length))];
  number.textContent = `${percent}%`;
  box.setAttribute('aria-valuenow', String(percent));
  box.style.setProperty('--share', String(share));
}
