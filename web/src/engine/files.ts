// Loads files, trying a few times, and says which one failed instead of reading an error page as data.
import { isLzma, unlzma } from './lzma';
export async function load(url: string): Promise<Response> {
  for (let tries = 0; ; tries++) {
    const last = tries === 3;
    try {
      const r = await fetch(url);
      if (r.ok) return r;
      if (last || r.status < 500) throw new MissingFile(`${r.status} ${url}`);
    } catch (e) {
      if (last || e instanceof MissingFile) throw e instanceof MissingFile ? e : new MissingFile(url);
    }
    await new Promise(r => setTimeout(r, 600 * 2 ** tries));
  }
}
/** A whole file. Most are packed once more with gzip or LZMA, without saying so in their name, so that no server unpacks them on its own. */
export async function bytes(url: string): Promise<ArrayBuffer> {
  const b = await (await load(url)).arrayBuffer();
  const h = new Uint8Array(b, 0, Math.min(9, b.byteLength));
  if (isLzma(h)) return unlzma(new Uint8Array(b)).buffer as ArrayBuffer;
  return h[0] === 0x1f && h[1] === 0x8b && h[2] === 8
    ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    : b;
}
export class MissingFile extends Error {}
/** Takes turns: a few at a time, so that what is fetched beside it, like the shapes of the house, does not have to share the line with hundreds of others. */
export function later<T>(job: () => Promise<T>): Promise<T> {
  return new Promise((ok, no) => {
    waiting.push(() => {
      running++;
      job()
        .then(ok, no)
        .finally(() => {
          running--;
          waiting.shift()?.();
        });
    });
    if (running < ATONCE) waiting.shift()!();
  });
}
const waiting: (() => void)[] = [];
const ATONCE = 6;
let running = 0;
