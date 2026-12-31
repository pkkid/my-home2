// What the first screen says below the title, one line at a time, and what somebody hears who finished a chore.
import { calm } from './engine/controls';

const HOLD = 20000;
const FADE = calm ? 0 : 1000; // how long a line stays, and the fade to the next one (also in menu.css), in milliseconds
/** The first of each is always the first one to be seen. */
const LINES = {
  in: [
    "The mower's in the shed. The soda's in the fridge.",
    'Look around. Touch things. Maybe mow.',
    "Nothing much happens here. You'll love it.",
    'A nice house, a long lawn, and nowhere to be.',
    "There's a lawn to mow and a couch to avoid it from.",
    'Snoop around. Help out. Mow something.',
    "The dishes are soaking. They've been soaking since Tuesday.",
    'Vacuum first. Then everyone can walk on it.',
    "One sock is missing. It's always one sock.",
    'The laundry is folded. Nobody will admit to it.',
    "Make the bed. You'll only mess it up again.",
    "It's trash day. It's always trash day.",
    "The gutters are fine. Don't look at the gutters.",
    'Sweep the porch. The wind will take it from there.',
    'Water the plants. The fake one too, just in case.',
    "Feed the fish. They'll tell you nobody did.",
    'Change the air filter. Feel something.',
    "Not that towel. That one's for looking at.",
    'Somebody left a light on. Somebody always does.',
    "Close the fridge. You're not hungry, you're bored.",
    'The good remote is around here somewhere.',
    "Burgers are on you. The grill's out back.",
    "There's a ladder in the shed and nobody to stop you.",
    'If it keeps running, jiggle the handle.',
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
    "Taking five? Fine. The grass isn't getting any shorter.",
    'The lawn will wait. It has nowhere to be.',
    "Sit a minute. The chores aren't going anywhere.",
    'The dishes saw you leave.',
    'Take your time. The dust is.',
    "A short break. We've all said that.",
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
  'Fluffing the pillows',
  'Hiding the laundry',
  'Untangling the garden hose',
  'Looking for the good remote',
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
