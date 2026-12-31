// The faces of the cards of Sealed with Wax: a painting, the name on a ribbon, and what the card does. The pictures in art/ were painted for this game by an image model (GPT Image 2.6 through OpenRouter)
// after our own descriptions, in the manner of Renaissance portraits: the people stand out, and what is behind them stays dim. Nothing is taken from a published game.
// Everything is drawn on a card of 500 x 700. painted() has to be done before the first card is drawn.
import { CARDS } from '../../server/letters.ts';

type G = CanvasRenderingContext2D;
export const W = 500,
  H = 700;
const TINT = ['#6d1420', '#3d4c5c', '#52376b', '#5f3a1c', '#24513a', '#213f77', '#7c5a14', '#73304f', '#8c1a28'];
const PAPER = '#efe2c4';
const INK = '#33241a';
const GOLD = '#b88a35';
const PALE = '#ecd08a';
const KEYS = ['back', 'guard', 'priest', 'baron', 'handmaid', 'prince', 'king', 'countess', 'princess'];
const FILES = import.meta.glob<string>('./art/*.webp', { eager: true, query: '?url', import: 'default' });
const art: (HTMLImageElement | undefined)[] = [];
/** Where the painting lies. The heads are close to its top, so what does not fit is cut off below. */
const TOP = 22;
const SIDE = 22;
const TALL = 474;
const font = (s: number) => `${s}px "Suburbia Title", Georgia, serif`;
const dice = (seed: number) => {
  let s = seed * 7919 + 13;
  return () => (s = (s * 48271) % 2147483647) / 2147483647;
};

let coming: Promise<unknown> | null = null;
/** Loads the paintings and the letters. A painting that does not arrive leaves its place in one color. */
export const painted = () =>
  (coming ??= Promise.all([
    document.fonts.load(font(60)).catch(() => null),
    ...KEYS.map(async (key, k) => {
      const i = new Image();
      i.src = FILES[`./art/${key}.webp`];
      await i.decode().then(
        () => {
          art[k] = i;
        },
        () => {
          coming = null;
        },
      );
    }),
  ]));

/** Old paper: fibers, and darker toward the rim. */
function paper(g: G, seed: number) {
  g.fillStyle = PAPER;
  g.fillRect(0, 0, W, H);
  const r = dice(seed + 40);
  for (let i = 0; i < 900; i++) {
    g.fillStyle = r() < 0.5 ? 'rgb(120 90 50 / 9%)' : 'rgb(255 255 255 / 16%)';
    g.fillRect(r() * W, r() * H, 2 + r() * 7, 1.4);
  }
  const s = g.createRadialGradient(W / 2, H / 2, 260, W / 2, H / 2, 440);
  s.addColorStop(0, 'rgb(120 80 30 / 0%)');
  s.addColorStop(1, 'rgb(120 80 30 / 30%)');
  g.fillStyle = s;
  g.fillRect(0, 0, W, H);
}
/** Words in lines that fit. */
function lines(g: G, text: string, wide: number) {
  const all: string[] = [];
  for (const word of text.split(' ')) {
    const last = all.at(-1);
    const next = `${last} ${word}`;
    if (last !== undefined && g.measureText(next).width <= wide) all[all.length - 1] = next;
    else all.push(word);
  }
  return all;
}
const frame = (g: G, color: string, w: number, x: number, y: number, wide: number, high: number) => {
  g.strokeStyle = color;
  g.lineWidth = w;
  g.strokeRect(x, y, wide, high);
};

/** One card, at 0, 0. */
export function face(g: G, card: number) {
  const tint = TINT[card];
  const { name, text, count } = CARDS[card];
  const pic = art[card];
  const wide = W - SIDE * 2;
  g.save();
  g.beginPath();
  g.rect(0, 0, W, H);
  g.clip();
  paper(g, card);
  g.fillStyle = tint;
  g.fillRect(SIDE, TOP, wide, TALL);
  if (pic) {
    const w = pic.naturalWidth;
    const h = (w * TALL) / wide;
    g.drawImage(pic, 0, 0, w, h, SIDE, TOP, wide, TALL);
  }
  frame(g, GOLD, 6, SIDE, TOP, wide, TALL);
  frame(g, INK, 1.5, SIDE - 4, TOP - 4, wide + 8, TALL + 8);
  frame(g, PALE, 1.5, SIDE + 1, TOP + 1, wide - 2, TALL - 2);
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  // The ribbon with the name.
  g.fillStyle = 'rgb(20 10 5 / 35%)';
  g.fillRect(12, 474, 476, 66);
  g.fillStyle = tint;
  g.fillRect(10, 468, 480, 66);
  frame(g, PALE, 2, 15.5, 473.5, 469, 55);
  g.fillStyle = '#f8edd2';
  g.font = font(46);
  g.fillText(name, W / 2, 503);
  g.fillStyle = INK;
  let size = 33;
  let all: string[];
  do {
    g.font = font(size);
    all = lines(g, text, 446);
  } while (all.length > 3 && --size > 20);
  for (let w = 440; w > 150; w -= 6) {
    const next = lines(g, text, w);
    if (next.length > all.length) break;
    all = next;
  }
  const step = size * 1.24;
  all.forEach((l, i) => g.fillText(l, W / 2, 616 + (i - (all.length - 1) / 2) * step));
  // The number: a seal of dark enamel with a golden rim. Below it hangs a small diamond for each card of this kind
  for (let i = 0; i < count; i++) {
    const y = 131 + i * 20;
    g.beginPath();
    g.moveTo(67, y - 9);
    g.lineTo(74, y);
    g.lineTo(67, y + 9);
    g.lineTo(60, y);
    g.closePath();
    g.strokeStyle = 'rgb(20 10 5 / 75%)';
    g.lineWidth = 4;
    g.stroke();
    g.fillStyle = PALE;
    g.fill();
  }
  g.fillStyle = 'rgb(0 0 0 / 40%)';
  g.beginPath();
  g.arc(69, 72, 47, 0, 7);
  g.fill();
  g.fillStyle = tint;
  g.beginPath();
  g.arc(67, 67, 46, 0, 7);
  g.fill();
  g.strokeStyle = GOLD;
  g.lineWidth = 6;
  g.beginPath();
  g.arc(67, 67, 44, 0, 7);
  g.stroke();
  g.strokeStyle = PALE;
  g.lineWidth = 1.5;
  g.beginPath();
  g.arc(67, 67, 38, 0, 7);
  g.stroke();
  g.fillStyle = '#f8edd2';
  g.font = font(60);
  g.fillText(String(card), 67, 71);
  g.restore();
}
/** The back of all cards: a letter that nobody may open, on red leather with gold. */
export function back(g: G) {
  g.save();
  g.fillStyle = TINT[0];
  g.fillRect(0, 0, W, H);
  if (art[0]) g.drawImage(art[0], 0, 0, W, H);
  g.restore();
}
