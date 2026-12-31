// Epoch 95 alone, without the house. `node tools/epoch-page.mjs` packs this page into one file that opens anywhere.
import { Chip, type Pad } from '../src/pc/kit';
import { start } from '../src/pc/epoch';
import type { Sounds } from '../src/engine/sound';
const canvas = document.querySelector('canvas')!;
const g = canvas.getContext('2d')!;
const touch = matchMedia('(pointer: coarse)').matches;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const KEEP = 'epoch-95-best';
let ctx: AudioContext | null = null;
let out: GainNode;
let mute = false;
const wake = () => {
  if (!ctx) {
    ctx = new AudioContext();
    out = ctx.createGain();
    out.connect(ctx.destination);
  }
  void ctx.resume();
};
/** The part of the house's sound that a PC uses. */
const sounds = {
  get awake() {
    return ctx?.state === 'running';
  },
  get music() {
    return ctx ? { ctx, out } : null;
  },
} as unknown as Sounds;
let best: number | null = null;
try {
  best = Number(localStorage.getItem(KEEP)) || null;
} catch {
  /* private window */
}
const game = start({
  w: canvas.width,
  h: canvas.height,
  touch,
  calm,
  chip: new Chip(sounds),
  list: () => {},
  best: {
    get: () => best,
    set: v => {
      if (v > (best ?? 0)) {
        best = v;
        try {
          localStorage.setItem(KEEP, String(v));
        } catch {
          /* private window */
        }
      }
    },
  },
});
const WAYS: Record<string, string> = {
  ArrowLeft: 'left',
  KeyA: 'left',
  ArrowRight: 'right',
  KeyD: 'right',
  ArrowUp: 'up',
  KeyW: 'up',
  ArrowDown: 'down',
  KeyS: 'down',
};
const held = new Set<string>();
let push = { x: 0, y: 0 };
let from: { id: number; x: number; y: number } | null = null;
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  wake();
  if (WAYS[e.code]) held.add(e.code);
  else if (/^(KeyE|Space|Enter)$/.test(e.code)) {
    if (!e.repeat) game.press!('go');
  } else if (e.code === 'KeyM') {
    if (!e.repeat) {
      mute = !mute;
      out.gain.value = mute ? 0 : 1;
    }
  } else return;
  e.preventDefault();
});
addEventListener('keyup', e => held.delete(e.code));
addEventListener('blur', () => held.clear());
// A finger, or the mouse with its button down, is a stick that begins where it touches. A tap launches
addEventListener('pointerdown', e => {
  wake();
  from = { id: e.pointerId, x: e.clientX, y: e.clientY };
  game.press!('go');
});
addEventListener('pointermove', e => {
  if (from?.id !== e.pointerId) return;
  const x = (e.clientX - from.x) / 45;
  const y = (from.y - e.clientY) / 45;
  const k = Math.max(1, Math.hypot(x, y));
  push = { x: x / k, y: y / k };
});
for (const end of ['pointerup', 'pointercancel'] as const)
  addEventListener(end, e => {
    if (from?.id === e.pointerId) {
      from = null;
      push = { x: 0, y: 0 };
    }
  });
if (touch) document.getElementById('help')!.textContent = 'Tap to launch, drag to fly';
let last = 0;
const frame = (t: number) => {
  const is = (w: string) => [...held].some(c => WAYS[c] === w);
  const [left, right, up, down] = ['left', 'right', 'up', 'down'].map(is);
  let x = +right - +left || push.x;
  let y = +up - +down || push.y;
  const k = Math.max(1, Math.hypot(x, y));
  x /= k;
  y /= k;
  const pad: Pad = { left, right, up, down, go: false, x, y };
  if (last && document.hasFocus()) game.tick(Math.min(0.05, (t - last) / 1000), pad);
  last = t;
  game.draw(g);
  requestAnimationFrame(frame);
};
requestAnimationFrame(frame);
