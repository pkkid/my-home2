// How much the picture may cost: one choice on the first screen. It starts at Balanced, or Fast on a weak computer, and the page remembers what a visitor picks.
import { touch } from './engine/controls';

export type Level = 'best' | 'balanced' | 'fast';
const LEVELS: { id: Level; name: string; say: string }[] = [
  { id: 'best', name: 'Best', say: 'Everything on. For a computer with a good graphics card.' },
  { id: 'balanced', name: 'Balanced', say: 'Nearly the same, and easier on the computer.' },
  { id: 'fast', name: 'Fast', say: 'Simpler shadows and grass, less sharp up close. Loads the least.' },
];
const PICKED = 'quality';
const GUESS = 'quality-guess';
const PLACE = 'quality-place';
const read = (k: string) => {
  try {
    return localStorage.getItem(k) as Level | null;
  } catch {
    return null;
  }
};
const write = (k: string, v: string) => {
  try {
    localStorage.setItem(k, v);
  } catch {
    /* private windows may refuse */
  }
};

/** What a visitor gets who never picked a level: Balanced (owner), or Fast where the graphics card is too weak for that. */
function guess(card: string): Level {
  if (/swiftshader|llvmpipe|softpipe|software|basic render/i.test(card)) return 'fast';
  if (touch)
    return (navigator.hardwareConcurrency || 8) <= 4 || /adreno.{0,8} [3-6]\d\d|mali-[gt][3-7]\d\b/i.test(card)
      ? 'fast'
      : 'balanced';
  return /intel.*\bhd graphics|gt ?[67]\d\dm?\b|radeon (hd|r[2-5])/i.test(card) ? 'fast' : 'balanced';
}
function cardOf(backend: any): string {
  const { gl, device } = backend;
  const more = gl?.getExtension('WEBGL_debug_renderer_info');
  const i = device?.adapterInfo;
  return gl
    ? String(gl.getParameter(more ? more.UNMASKED_RENDERER_WEBGL : gl.RENDERER))
    : i
      ? `${i.vendor} ${i.architecture} ${i.description}`
      : '';
}
export function level(backend: any, asked: string | null): Level {
  return LEVELS.find(l => l.id === asked)?.id ?? read(PICKED) ?? read(GUESS) ?? guess(cardOf(backend));
}

/** plants: from how far away they keep their detail. shadow: size of the sun's maps. soft: shadows that soften with distance. probe: size of the reflection pictures. edges: whether the finished picture is smoothed once more. gloss: polished surfaces mirror what stands on them. scale: pixels drawn per pixel of the page. textures: bytes of graphics memory for sharp surface pictures. */
export function settings(level: Level, webgl: boolean) {
  const at = <T>(best: T, balanced: T, fast: T) => ({ best, balanced, fast })[level];
  const sharp = devicePixelRatio;
  if (touch)
    return {
      shadow: 1024,
      soft: false,
      grass: at(0.6, 0.35, 0.2),
      plants: at(0.8, 0.6, 0.45),
      probe: 128,
      gloss: false,
      samples: 4,
      edges: at('best', 'fast', 'fast') as 'best' | 'fast',
      scale: Math.min(sharp, at(2, 1.5, 1.1)),
      textures: at(250e6, 150e6, 50e6),
    };
  return {
    shadow: at(2048, 2048, 1024),
    soft: at(!webgl, false, false),
    grass: at(1, 0.6, 0.3),
    plants: at(1, 0.8, 0.55),
    probe: at(256, 128, 128),
    gloss: at(true, true, false),
    samples: 4,
    edges: at('best', 'best', 'fast') as 'best' | 'fast',
    scale: at(Math.min(sharp, 2), Math.min(sharp, 1.25), Math.min(sharp, 1) * 0.8),
    textures: at(webgl ? 400e6 : 600e6, 250e6, 50e6),
  };
}
/** The walk is slow although the picture got smaller: the next visit starts one step lower, unless the visitor picked a level. Returns the name of that step. */
export function lower(now: Level) {
  const next = LEVELS[LEVELS.findIndex(l => l.id === now) + 1];
  if (!next) return null;
  if (!read(PICKED)) write(GUESS, next.id);
  return next.name;
}

/** The row on the first screen. Another level needs other shaders and pictures, so the page starts again, and the visitor goes on where they were. */
export function row(now: Level, where: () => unknown) {
  const box = document.createElement('div');
  const label = document.createElement('span');
  box.id = 'quality';
  box.setAttribute('role', 'group');
  box.setAttribute('aria-label', 'Quality');
  label.textContent = 'Quality';
  box.append(label);
  for (const l of LEVELS) {
    const b = document.createElement('button');
    b.textContent = l.name;
    b.title = l.say;
    b.setAttribute('aria-pressed', String(l.id === now));
    b.onclick = () => {
      if (l.id === now) return;
      write(PICKED, l.id);
      try {
        sessionStorage.setItem(PLACE, JSON.stringify({ at: Date.now(), where: where() }));
      } catch {
        /* starts at the front then */
      }
      const u = new URL(location.href);
      if (u.searchParams.has('quality')) u.searchParams.set('quality', l.id);
      location.replace(u);
      if (u.href === location.href) location.reload();
    };
    box.append(b);
  }
  document.getElementById('foot')!.prepend(box);
}
/** Where the visitor was when they chose another level. */
export function back<T>(): T | null {
  try {
    const q = JSON.parse(sessionStorage.getItem(PLACE) ?? 'null');
    sessionStorage.removeItem(PLACE);
    return q && Date.now() - q.at < 60000 ? q.where : null;
  } catch {
    return null;
  }
}
