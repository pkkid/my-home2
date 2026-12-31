// Shapes of rooms and plants, unpacked by a few helpers beside the picture, see shapes.worker.ts.
import { MissingFile } from './files';
import type { List } from './plantcodec';

let pool: Worker[] = [];
let next = 0;
const waiting = new Map<number, { ok: (v: any) => void; no: (e: Error) => void }>();
const busy: number[] = [];
function ask(url: string, plant: boolean): Promise<any> {
  if (!pool.length)
    pool = Array.from({ length: Math.min(4, Math.max(2, (navigator.hardwareConcurrency || 4) >> 1)) }, (_, k) => {
      busy[k] = 0;
      const w = new Worker(new URL('./shapes.worker.ts', import.meta.url), { type: 'module' });
      w.onmessage = ({ data: { id, got, error } }) => {
        const p = waiting.get(id)!;
        waiting.delete(id);
        busy[k]--;
        if (error) p.no(new MissingFile(error));
        else p.ok(got);
      };
      w.onerror = e => {
        for (const p of waiting.values()) p.no(new Error('shapes worker: ' + e.message));
        waiting.clear();
      };
      return w;
    });
  const id = next++;
  const k = busy.indexOf(Math.min(...busy));
  busy[k]++;
  return new Promise((ok, no) => {
    waiting.set(id, { ok, no });
    pool[k].postMessage({ id, url: new URL(url, location.href).href, plant });
  });
}
/** A room, as an ordinary glTF file. */
export const readRoom = (url: string): Promise<ArrayBuffer> => ask(url, false);
/** All lists of numbers of a plant, by name. */
export const readPlant = (url: string): Promise<Record<string, List>> => ask(url, true);
