// Block Party without the house: a shelf with the headset, putting it on, and the game. ?game skips the shelf, ?auto=0.03 plays by itself.
import { Party } from '../src/vr/party';
const el = (id: string) => document.getElementById(id)!;
const room = el('room') as HTMLCanvasElement;
const hint = el('hint');
const dark = el('dark');
const ask = new URLSearchParams(location.search);
const touch = matchMedia('(pointer: coarse)').matches;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
let canvas = el('game') as HTMLCanvasElement;
let ctx: AudioContext | null = null;
let out: GainNode;
let party: Party | null = null;
let shelf: import('./shelf').Shelf | null = null;
let paused = false;
const wake = () => {
  if (!ctx) {
    ctx = new AudioContext();
    out = ctx.createGain();
    out.connect(ctx.destination);
  }
  void ctx.resume();
};
const SAY = touch ? 'Tap the headset to put it on' : 'E or a click: put the headset on';
const keep = {
  get: (k: string) => {
    try {
      return localStorage.getItem(`block-party:${k}`);
    } catch {
      return null;
    }
  },
  set: (k: string, v: string) => {
    try {
      localStorage.setItem(`block-party:${k}`, v);
    } catch {
      /* private window */
    }
  },
};
function enter() {
  canvas.style.visibility = 'visible';
  hint.textContent = '';
  party = new Party(canvas, {
    audio: () => (ctx ? { ctx, out } : null),
    calm,
    touch,
    lite: ask.has('lite'),
    keep,
    leave,
  });
  if (ask.has('auto')) party.auto = Number(ask.get('auto'));
  (window as any).party = party;
}
function leave() {
  if (!shelf) return;
  party?.end();
  party = null;
  const fresh = canvas.cloneNode() as HTMLCanvasElement;
  fresh.style.visibility = 'hidden';
  canvas.replaceWith(fresh);
  canvas = fresh; // a canvas gives only one context
  void shelf
    .takeOff(calm, k => {
      dark.style.opacity = String(k);
    })
    .then(() => {
      hint.textContent = SAY;
    });
}
const start = () => {
  wake();
  if (party || !shelf || shelf.busy) return;
  hint.textContent = '';
  shelf
    .wear(calm, k => {
      dark.style.opacity = String(k);
    })
    .then(enter);
};
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  wake();
  if (party) {
    if (e.code === 'KeyP' && !e.repeat) {
      paused = !paused;
      party.pause(paused);
      hint.textContent = paused ? 'Paused. P or a click goes on' : '';
    } else if (party.key(e.code, true, e.timeStamp, e.repeat)) e.preventDefault();
  } else if (e.code === 'KeyE') start();
});
addEventListener('blur', () => {
  if (party?.state === 'playing' && !paused && !ask.has('auto')) {
    paused = true;
    party.pause(true);
    hint.textContent = 'Paused. P or a click goes on';
  }
});
addEventListener('pointerdown', e => {
  wake();
  if (party && paused) {
    paused = false;
    party.pause(false);
    hint.textContent = '';
  } else if (party) party.touch(e.clientX / innerWidth, e.clientY / innerHeight, e.timeStamp);
  else start();
});
const frame = (t: number) => {
  party?.frame(t);
  if (!party) shelf?.frame(t);
  requestAnimationFrame(frame);
};
requestAnimationFrame(frame);
if (ask.has('game')) enter();
else
  import('./shelf')
    .then(async ({ Shelf }) => {
      shelf = await Shelf.make(room);
      hint.textContent = SAY;
    })
    .catch(e => {
      console.warn('No shelf:', (e as Error).message);
      enter();
    });
