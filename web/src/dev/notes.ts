// Developer notes. F1 takes a picture of the game and opens a small window to say what is wrong with it.
// The dev server saves both in .devnotes/ and passes them to T3 Code. Loaded only in development: see main.ts.
import * as THREE from 'three/webgpu';
import type { Controls } from '../engine/controls';
import type { Player } from '../engine/player';

export interface Host {
  scene: string;
  canvas: HTMLCanvasElement;
  renderer: THREE.WebGPURenderer;
  controls: Controls;
  player: Player;
  /** Draws the current frame again, without moving anything. */
  draw: () => void;
  pause: (on: boolean) => void;
  /** What helps to find the cause: room, time of day, what the visitor points at. */
  describe: () => object;
  /** Doors, time of day, and so on, to come back to after a reload. */
  keep: () => any;
  restore: (kept: any) => void;
}

const log: { at: string; kind: string; text: string }[] = [];
const hot = import.meta.hot!;
const heard = (kind: string, parts: unknown[]) => {
  log.push({
    at: new Date().toISOString(),
    kind,
    text: parts
      .map(p =>
        p instanceof Error
          ? (p.stack ?? p.message)
          : typeof p === 'object'
            ? (() => {
                try {
                  return JSON.stringify(p);
                } catch {
                  return String(p);
                }
              })()
            : String(p),
      )
      .join(' ')
      .slice(0, 600),
  });
  if (log.length > 20) log.shift();
};
for (const kind of ['error', 'warn'] as const) {
  const real = console[kind];
  console[kind] = (...a: unknown[]) => {
    heard(kind, a);
    real.apply(console, a);
  };
}
addEventListener('error', e => heard('uncaught', [e.error ?? e.message]));
addEventListener('unhandledrejection', e => heard('uncaught', [e.reason]));

const STYLE = `
#devnotes { position: fixed; inset: 0; z-index: 10; display: grid; align-items: end; justify-items: end; padding: 14px; }
#devnotes form { width: min(380px, 100%); display: grid; gap: 9px; padding: 12px; border-radius: 12px; background: rgb(30 31 33 / 95%); color: #f4f1ea; box-shadow: 0 8px 30px rgb(0 0 0 / 40%); font-size: 13.5px; }
#devnotes img { width: 100%; max-height: 190px; object-fit: contain; border-radius: 7px; background: #000; }
#devnotes textarea { font: inherit; color: inherit; background: rgb(255 255 255 / 10%); border: 1px solid rgb(255 255 255 / 22%); border-radius: 7px; padding: 8px 10px; min-height: 74px; resize: vertical; }
#devnotes textarea:focus-visible { outline: 2px solid #ffd9a0; }
#devnotes div { display: flex; align-items: center; gap: 8px; } #devnotes span { flex: 1; opacity: .75; font-size: 12.5px; }
#devnotes button { font: inherit; font-weight: 600; border: 0; border-radius: 7px; padding: 7px 15px; cursor: pointer; background: rgb(255 255 255 / 14%); color: inherit; } #devnotes button[type=submit] { background: #f4f1ea; color: #1c1c1a; } #devnotes button:disabled { opacity: .45; cursor: default; }
#devnotes-said { position: fixed; z-index: 11; left: 14px; bottom: 14px; max-width: 340px; padding: 8px 13px; border-radius: 9px; background: rgb(30 31 33 / 92%); color: #f4f1ea; font-size: 13px; pointer-events: none; }`;

export function start(host: Host) {
  const { canvas, controls, player } = host;
  const style = document.createElement('style');
  style.textContent = STYLE;
  document.head.append(style);
  let open: { png: string; seen: object; text: HTMLTextAreaElement; root: HTMLElement; locked: boolean } | null = null;
  let busy = false;
  let held = false; // held: the game was already stopped, by Esc

  const say = (what: string) => {
    document.getElementById('devnotes-said')?.remove();
    const p = document.createElement('p');
    p.id = 'devnotes-said';
    p.style.margin = '0';
    p.setAttribute('role', 'status');
    p.textContent = what;
    document.body.append(p);
    setTimeout(() => p.remove(), 5000);
  };
  /** Draws the frame once more into memory and reads it from there. Copying the canvas itself gives an empty picture with WebGPU on Linux. */
  const picture = async () => {
    const { renderer } = host;
    const w = canvas.width;
    const h = canvas.height;
    const frame = new THREE.RenderTarget(w, h, { type: THREE.UnsignedByteType, samples: 4 });
    try {
      renderer.setOutputRenderTarget(frame);
      host.draw();
    } finally {
      renderer.setOutputRenderTarget(null);
      renderer.setRenderTarget(null);
    } // Three.js leaves the second one set, and the game would stop drawing on the screen
    const data = (await renderer
      .readRenderTargetPixelsAsync(frame, 0, 0, w, h)
      .finally(() => frame.dispose())) as Uint8Array;
    const full = document.createElement('canvas');
    const image = new ImageData(w, h);
    const row = w * 4;
    const stride = data.length > row * h || data.length % row ? Math.ceil(row / 256) * 256 : row;
    const flip = !(renderer.backend as any).isWebGPUBackend;
    for (let y = 0; y < h; y++)
      image.data.set(data.subarray(y * stride, y * stride + row), (flip ? h - 1 - y : y) * row);
    for (let i = 3; i < image.data.length; i += 4) image.data[i] = 255;
    full.width = w;
    full.height = h;
    full.getContext('2d', { willReadFrequently: true })!.putImageData(image, 0, 0);
    if (w <= 1920) return full.toDataURL('image/png');
    const small = document.createElement('canvas');
    small.width = 1920;
    small.height = Math.round((h * 1920) / w);
    const g = small.getContext('2d', { willReadFrequently: true })!;
    g.imageSmoothingQuality = 'high';
    g.drawImage(full, 0, 0, small.width, small.height);
    return small.toDataURL('image/png');
  };
  const round = (v: number) => +v.toFixed(3);
  const seen = () => ({
    scene: host.scene,
    ...host.describe(),
    position: { x: round(player.feet.x), y: round(-player.feet.z), z: round(player.feet.y) },
    view: { turn: round((player.yaw * 180) / Math.PI), tilt: round((player.pitch * 180) / Math.PI) },
    page: location.pathname + location.search,
    window: [innerWidth, innerHeight],
    errors: [...log],
  });

  function show(png: string, what: object, note = '', locked = false) {
    host.pause(true);
    controls.hold(true);
    if (document.pointerLockElement) document.exitPointerLock();
    const root = document.createElement('div');
    root.id = 'devnotes';
    root.setAttribute('role', 'dialog');
    root.setAttribute('aria-label', 'Note to the developer');
    root.innerHTML =
      '<form><img alt="Screenshot that goes with the note"><textarea aria-label="Note" placeholder="What is wrong here?" maxlength="4000"></textarea><div><span>Enter sends, Esc closes</span><button type="button">Close</button><button type="submit">Send</button></div></form>';
    const form = root.querySelector('form')!;
    const text = root.querySelector('textarea')!;
    const [cancel, submit] = root.querySelectorAll('button');
    const hint = root.querySelector('span')!;
    root.querySelector('img')!.src = png;
    text.value = note;
    const ready = () => {
      submit.disabled = !text.value.trim();
    };
    ready();
    text.oninput = ready;
    cancel.onclick = () => close();
    // Nothing typed or clicked here may reach the game.
    for (const k of ['keydown', 'keyup', 'keypress', 'pointerdown', 'pointerup', 'pointermove', 'wheel'])
      root.addEventListener(k, e => e.stopPropagation());
    root.addEventListener('pointerdown', e => {
      if (e.target === root) {
        e.preventDefault();
        text.focus();
      }
    });
    root.addEventListener('keydown', e => {
      if (e.isComposing) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        close();
      } else if (e.key === 'F1') e.preventDefault();
      else if (e.key === 'Enter' && e.target === text && !e.shiftKey) {
        e.preventDefault();
        if (!submit.disabled) form.requestSubmit();
      } else if (e.key === 'Tab') {
        const stops = [text, cancel, submit].filter(b => !(b as HTMLButtonElement).disabled);
        const i = stops.indexOf(e.target as any);
        e.preventDefault();
        stops[(i + (e.shiftKey ? stops.length - 1 : 1)) % stops.length].focus();
      }
    });
    form.onsubmit = async e => {
      e.preventDefault();
      submit.disabled = true;
      hint.textContent = 'Saving';
      try {
        const r = await fetch(`${import.meta.env.BASE_URL}__devnotes`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ...what, note: text.value, png }),
        });
        if (!r.ok) throw new Error((await r.json().catch(() => null))?.error ?? `The dev server answered ${r.status}`);
        close();
        say('Note saved. Passing it to T3 Code.');
      } catch (err) {
        hint.textContent = `Not saved: ${(err as Error).message}`;
        submit.disabled = false;
        text.focus();
      } // the note stays in the window
    };
    document.body.append(root);
    open = { png, seen: what, text, root, locked };
    text.focus();
  }

  function close() {
    if (!open) return;
    const { root, locked } = open;
    open = null;
    root.remove();
    controls.hold(held);
    host.pause(false);
    canvas.focus();
    if (locked) controls.grab(); // browsers may refuse after Esc, then one click brings it back
  }

  addEventListener(
    'keydown',
    e => {
      if (e.key !== 'F1') return;
      e.preventDefault();
      e.stopImmediatePropagation();
      if (e.repeat || open || busy) return;
      busy = true;
      held = controls.held;
      host.pause(true);
      controls.hold(true);
      const what = seen();
      const locked = document.pointerLockElement === canvas;
      picture()
        .then(
          png => show(png, what, '', locked),
          err => {
            console.error(err);
            host.pause(false);
            controls.hold(held);
            say(`No screenshot: ${err.message}`);
          },
        )
        .finally(() => {
          busy = false;
        });
    },
    true,
  );
  addEventListener('resize', () => {
    if (open) host.draw();
  });

  hot.on('devnotes:state', ({ state }: { state: string }) =>
    say(
      state === 'sent'
        ? 'Sent to T3 Code.'
        : state === 'waiting'
          ? 'Note saved. The Dev notes thread is waiting for your answer first.'
          : 'Note saved, but T3 Code did not take it. Run: node web/tools/devnotes.mjs send',
    ),
  );

  // A fix reloads the page. Come back to the same spot, with the note that was being written.
  hot.on('vite:beforeFullReload', () => {
    const kept: any = {
      page: location.pathname,
      at: Date.now(),
      feet: player.feet.toArray(),
      yaw: player.yaw,
      pitch: player.pitch,
      entered: controls.entered,
      world: host.keep(),
      draft: open && { png: open.png, seen: open.seen, note: open.text.value },
    };
    try {
      sessionStorage.setItem('devnotes', JSON.stringify(kept));
    } catch {
      kept.draft = null;
      sessionStorage.setItem('devnotes', JSON.stringify(kept));
    }
  });
  const back = JSON.parse(sessionStorage.getItem('devnotes') ?? 'null');
  sessionStorage.removeItem('devnotes');
  if (back && back.page === location.pathname && Date.now() - back.at < 60000) {
    host.restore(back.world);
    player.arrive(back.feet, back.yaw, back.pitch);
    if (back.entered) {
      document.getElementById('start')!.style.transition = 'none';
      controls.resume();
    }
    if (back.draft) show(back.draft.png, back.draft.seen, back.draft.note);
  }
}
