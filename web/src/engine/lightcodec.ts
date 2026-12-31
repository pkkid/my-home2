// Reads the files written by pipeline/lightcodec.py. Unpacking runs in a worker, and the last
// step, from logarithm back to light, runs on the graphics card.
import * as THREE from 'three/webgpu';
import { MissingFile } from './files';
import { tsl } from './tsl';
const { exp2, float, screenUV, texture, uniform, vec3 } = tsl;

/** bare: made by the first version of the codec, where light is a plain logarithm. floor, steps, chromaScale: how to get from numbers to light, see LightReader. */
export interface LightImage {
  width: number;
  height: number;
  floor: number;
  steps: number;
  chromaScale: number;
  bare: boolean;
  light: Uint16Array;
  chroma: Uint8Array;
}

/** Runs in a worker, so it may use nothing from outside. */
const work = () => {
  // Steps to the 16-bit numbers a graphics card reads. Rounding can end a little below zero, which is the upper half of the table and stays 0.
  const half = new Uint16Array(65536);
  const f = new Float32Array(1);
  const u = new Uint32Array(f.buffer);
  for (let i = 1; i < 32768; i++) {
    f[0] = i;
    half[i] = ((((u[0] >> 23) & 255) - 112) << 10) | ((u[0] >> 13) & 1023);
  }
  type Planes = { id: number; floor: number; of: Int16Array[] };
  const CONTEXTS = 11;
  const bounds = [1, 2, 3, 4, 6, 8, 11, 15, 21, 30];
  const where = Uint8Array.from({ length: 91 }, (_, v) => bounds.filter(b => v >= b).length);
  const table = new Int32Array(CONTEXTS * 4096);
  const flags = new Int32Array(3 * 4096);
  let spare = new Int16Array(0);

  /** Undoes one level of the wavelet: rows first, then columns. */
  const join = (a: Int16Array, line: number, w: number, h: number) => {
    const n = w >> 1;
    const m = h >> 1;
    if (spare.length < w * h) spare = new Int16Array(w * h);
    const t = spare;
    for (let y = 0; y < h; y++) {
      const lo = y * line;
      const hi = lo + n;
      const to = y * w;
      let d = a[hi];
      let e = a[lo] - ((d + d + 2) >> 2);
      t[to] = e;
      for (let x = 1; x < n; x++) {
        const next = a[hi + x];
        const g = a[lo + x] - ((d + next + 2) >> 2);
        t[to + 2 * x - 1] = d + ((e + g) >> 1);
        t[to + 2 * x] = g;
        d = next;
        e = g;
      }
      t[to + w - 1] = d + e;
    }
    for (let y = 0; y < m; y++) {
      const to = 2 * y * line;
      const from = y * w;
      const d = (m + y) * w;
      const c = y ? d - w : d;
      for (let x = 0; x < w; x++) a[to + x] = t[from + x] - ((t[c + x] + t[d + x] + 2) >> 2);
    }
    for (let y = 0; y < m; y++) {
      const d = (m + y) * w;
      const above = 2 * y * line;
      const to = above + line;
      const below = y < m - 1 ? to + line : above;
      for (let x = 0; x < w; x++) a[to + x] = t[d + x] + ((a[above + x] + a[below + x]) >> 1);
    }
  };

  /** One picture: whole numbers packed by how likely they are next to their neighbors. */
  const plane = (view: DataView, bytes: Uint8Array, at: number, w: number, h: number) => {
    const L = view.getUint32(at, true);
    const size = view.getUint32(at + 4, true);
    const more = view.getUint32(at + 8, true);
    const steps = at + 12;
    const tables = steps + ((L * 3 + 3) & ~3);
    const lists: number[] = [];
    const a = new Int16Array(w * h);
    let p = tables;
    for (let t = 0; t < 3 + (L + 1) * CONTEXTS; t++) {
      lists.push(p);
      let mask = view.getUint32(p, true);
      p += 4;
      for (; mask; mask &= mask - 1) p += 2;
    }
    p += -(p - tables) & 3;
    const code = new Uint16Array(view.buffer, p, size >> 1);
    const large = p + ((size + 3) & ~3);
    let bit = 0;
    let k = 2;
    let x = code[0] | (code[1] << 16);
    const fill = (to: Int32Array, i: number, list: number) => {
      const mask = view.getUint32(list, true);
      let q = list + 4;
      let slot = i * 4096;
      for (let s = 0; s < 32; s++)
        if ((mask >>> s) & 1) {
          const n = view.getUint16(q, true) + 1;
          q += 2;
          for (let j = 0; j < n; j++) to[slot++] = (s << 25) | ((n - 1) << 12) | j;
        }
    };
    for (let t = 0; t < 3; t++) fill(flags, t, lists[t]);
    for (let l = L; l >= 0; l--) {
      for (let c = 0; c < CONTEXTS; c++) fill(table, c, lists[3 + l * CONTEXTS + c]);
      for (let band = l < L ? 1 : 0; band < (l < L ? 4 : 1); band++) {
        const s = l < L ? l + 1 : L;
        const bw = w >> s;
        const bh = h >> s;
        const y0 = band & 2 ? bh : 0;
        const x0 = band & 1 ? bw : 0;
        const q = l < L ? bytes[steps + l * 3 + band - 1] : 1;
        const nx = (bw + 7) >> 3;
        const ny = (bh + 7) >> 3;
        const some = new Uint8Array((nx + 1) * (ny + 1));
        for (let y = 0; y < ny; y++)
          for (let i = 0; i < nx; i++) {
            const o = (y + 1) * (nx + 1) + i + 1;
            const e = flags[((some[o - nx - 1] + some[o - 1]) << 12) | (x & 4095)];
            x = Math.imul(((e >> 12) & 4095) + 1, x >>> 12) + (e & 4095);
            if (x < 32768) x = (x << 16) | code[k++];
            some[o] = e >>> 25;
          }
        let up = new Uint8Array(bw + 2);
        let now = new Uint8Array(bw + 2);
        for (let y = 0; y < bh; y++) {
          const row = (y0 + y) * w + x0;
          const block = ((y >> 3) + 1) * (nx + 1) + 1;
          for (let g = 0; g < nx; g++) {
            const end = Math.min(bw, g * 8 + 8);
            let i = g * 8;
            if (!some[block + g]) {
              while (i < end) now[++i] = 0;
              continue;
            }
            for (; i < end; i++) {
              const e = table[(where[2 * (up[i + 1] + now[i]) + up[i] + up[i + 2]] << 12) | (x & 4095)];
              x = Math.imul(((e >> 12) & 4095) + 1, x >>> 12) + (e & 4095);
              if (x < 32768) x = (x << 16) | code[k++];
              let z = e >>> 25;
              if (!z) {
                now[i + 1] = 0;
                continue;
              }
              if (z >= 20) {
                const b = z - 20;
                let v = 0;
                for (let j = 0; j < b; j++, bit++) v |= ((bytes[large + (bit >> 3)] >> (bit & 7)) & 1) << j;
                z = 19 + (1 << b) + v;
              }
              const v = (z + 1) >> 1;
              now[i + 1] = v > 15 ? 15 : v;
              a[row + i] = (z & 1 ? -v : v) * q;
            }
          }
          const was = up;
          up = now;
          now = was;
        }
      }
      if (l === L) {
        const bw = w >> L;
        const bh = h >> L;
        for (let y = 0; y < bh; y++)
          for (let i = 0; i < bw; i++) a[y * w + i] += i ? a[y * w + i - 1] : y ? a[(y - 1) * w] : 0;
      }
    }
    for (let l = L - 1; l >= 0; l--) join(a, w, w >> l, h >> l);
    return { a, end: large + ((more + 3) & ~3) };
  };

  // Light that is stored as a difference needs the light it differs from. That one arrives at about the same time, so its numbers are kept for a little while.
  type Light = { planes: Planes; from?: Planes | null; head: number[] };
  const lately = new Map<string, Promise<Light>>();
  const open = (url: string, base: string | null, keep: boolean): Promise<Light> => {
    const old = lately.get(url);
    if (old) return old;
    const p = read(url, base);
    if (keep) {
      lately.set(url, p);
      const gone = () => setTimeout(() => lately.delete(url), 4000);
      p.then(gone, () => lately.delete(url));
    }
    return p;
  };
  const read = async (url: string, base: string | null): Promise<Light> => {
    const got = await fetch(url);
    if (!got.ok) throw new Error(got.status + ' ' + url);
    const buf = await got.arrayBuffer();
    const view = new DataView(buf);
    const bytes = new Uint8Array(buf);
    const head = [0, 1, 2, 3, 4, 5].map(i => view.getFloat32(i * 4, true));
    const [magic, w, h] = head;
    if (magic === 7101) return { planes: await first(buf), head };
    if (magic !== 7102) throw new Error('not a light file: ' + url);
    const id = view.getUint32(24, true);
    const other = view.getUint32(28, true);
    const from = other && base ? (await open(base, null, true)).planes : null;
    if (other && from?.id !== other) throw new Error('this light belongs to another map: ' + url);
    const of: Int16Array[] = [];
    let at = 32;
    for (let i = 0; i < 3; i++) {
      const { a, end } = plane(view, bytes, at, i ? w / 2 : w, i ? h / 2 : h);
      at = end;
      of.push(a);
    }
    return { planes: { id, floor: head[3], of }, from, head };
  };
  /** The first version: every number predicted from its left and upper neighbors, then deflate. */
  const first = async (buf: ArrayBuffer): Promise<Planes> => {
    const [, w, h, floor, , , tol] = new Float32Array(buf, 0, 9);
    const raw = new Uint8Array(
      await new Response(
        new Blob([buf.slice(36)]).stream().pipeThrough(new DecompressionStream('deflate-raw')),
      ).arrayBuffer(),
    );
    let at = 0;
    const plane = (pw: number, ph: number, q: number) => {
      const n = new DataView(raw.buffer).getUint32(at, true);
      const wide = new Int16Array(raw.slice(at + 4, at + 4 + n * 2).buffer);
      const out = new Int16Array(pw * ph);
      const prev = new Int32Array(pw);
      at += 4 + n * 2 + ((4 - ((n * 2) % 4)) % 4);
      let k = 0;
      for (let y = 0; y < ph; y++) {
        let ul = 0;
        let left = prev[0];
        for (let x = 0; x < pw; x++) {
          const up = prev[x];
          const z = raw[at++];
          let p;
          if (y === 0) p = left;
          else if (x === 0) p = up;
          else {
            const hi = left > up ? left : up;
            const lo = left > up ? up : left;
            p = ul >= hi ? lo : ul <= lo ? hi : left + up - ul;
          }
          let r = p + (z === 255 ? wide[k++] : z & 1 ? -((z + 1) >> 1) : z >> 1) * q;
          if (r < 0) r = 0;
          out[y * pw + x] = r;
          ul = up;
          prev[x] = r;
          left = r;
        }
      }
      return out;
    };
    return { id: 0, floor, of: [plane(w, h, 2 * tol + 1), plane(w / 2, h / 2, 1), plane(w / 2, h / 2, 1)] };
  };
  self.onmessage = async e => {
    const { id, url, base } = e.data;
    try {
      const {
        planes,
        from,
        head: [magic, width, height, floor, steps, chromaScale],
      } = await open(url, base, !base && url.includes('-day-'));
      const [y, r, b] = planes.of;
      const light = new Uint16Array(y.length);
      const chroma = new Uint8ClampedArray(r.length * 2);
      if (from) {
        const [y0, r0, b0] = from.of;
        for (let i = 0; i < y.length; i++) light[i] = half[(y[i] + y0[i]) & 65535];
        for (let i = 0; i < r.length; i++) {
          chroma[i * 2] = r[i] + r0[i];
          chroma[i * 2 + 1] = b[i] + b0[i];
        }
      } else {
        for (let i = 0; i < y.length; i++) light[i] = half[y[i] & 65535];
        for (let i = 0; i < r.length; i++) {
          chroma[i * 2] = r[i];
          chroma[i * 2 + 1] = b[i];
        }
      }
      (self as any).postMessage(
        {
          id,
          image: {
            width,
            height,
            floor,
            steps,
            chromaScale,
            bare: magic === 7101,
            light,
            chroma: new Uint8Array(chroma.buffer),
          },
        },
        [light.buffer, chroma.buffer],
      );
    } catch (err) {
      (self as any).postMessage({ id, error: String(err) });
    }
  };
};

/** What an open outside door changes is stored as a difference from the light of the same room with that door closed: hall-day-early-front-doors.light belongs to hall-day-early.light. */
const closed = (url: string) => {
  const m = /^(.*?-day-[a-z]+)-[a-z0-9-]+(\.light)$/.exec(url);
  return m && m[1] + m[2];
};
let pool: Worker[] = [];
let next = 0;
const waiting = new Map<number, { ok: (v: LightImage) => void; no: (e: Error) => void }>();
const homes = new Map<string, number>();
let home = 0;
export function readLight(url: string): Promise<LightImage> {
  if (!pool.length) {
    const src = URL.createObjectURL(new Blob([`(${work.toString()})()`], { type: 'text/javascript' }));
    pool = Array.from({ length: Math.min(4, Math.max(2, (navigator.hardwareConcurrency || 4) >> 1)) }, () => {
      const w = new Worker(src);
      w.onmessage = e => {
        const p = waiting.get(e.data.id)!;
        waiting.delete(e.data.id);
        e.data.error ? p.no(new MissingFile(e.data.error)) : p.ok(e.data.image);
      };
      w.onerror = e => {
        for (const p of waiting.values()) p.no(new Error('light worker: ' + e.message));
        waiting.clear();
      };
      return w;
    });
  }
  const full = new URL(url, location.href).href;
  const base = closed(full);
  const key = base ?? full;
  let w = homes.get(key);
  if (w === undefined) homes.set(key, (w = home++ % pool.length)); // both are decoded by the same worker
  const id = next++;
  return new Promise((ok, no) => {
    waiting.set(id, { ok, no });
    pool[w].postMessage({ id, url: full, base });
  });
}

/** Light probes from a file: nine colors for each, as numbers. Files from before are plain numbers already. See probes() in lightcodec.py. */
export async function readProbes(buf: ArrayBuffer): Promise<Float32Array> {
  const [magic, n, lo, fine] = new Float32Array(buf, 0, 4);
  if (magic !== 7103) return new Float32Array(buf);
  const raw = new Uint8Array(
    await new Response(
      new Blob([buf.slice(16)]).stream().pipeThrough(new DecompressionStream('deflate-raw')),
    ).arrayBuffer(),
  );
  const out = new Float32Array(n * 27);
  for (let c = 0; c < 3; c++) {
    let v = 0;
    for (let i = 0; i < n; i++) {
      v = (v + raw[c * n + i] + raw[(c + 3) * n + i] * 256) & 65535;
      out[i * 27 + c] = v ? 2 ** (v / 256 + lo) : 0;
    }
    for (let k = 1; k < 9; k++) {
      let s = 0;
      const at = (6 + (k - 1) * 3 + c) * n;
      for (let i = 0; i < n; i++) {
        s = ((s + raw[at + i]) << 24) >> 24;
        out[i * 27 + k * 3 + c] = (s / fine) * out[i * 27 + c];
      }
    }
  }
  return out;
}

/** A light image on the graphics card. */
export class LightTexture {
  readonly light: THREE.DataTexture;
  readonly chroma: THREE.DataTexture;
  readonly params: THREE.Vector4;
  constructor(i: LightImage) {
    const make = (d: any, w: number, h: number, f: any, t: any, filter: any) => {
      const x = new THREE.DataTexture(d, w, h, f, t);
      x.minFilter = x.magFilter = filter;
      x.unpackAlignment = 1;
      x.needsUpdate = true;
      return x;
    };
    this.light = make(i.light, i.width, i.height, THREE.RedFormat, THREE.HalfFloatType, THREE.LinearFilter);
    this.chroma = make(i.chroma, i.width / 2, i.height / 2, THREE.RGFormat, THREE.UnsignedByteType, THREE.LinearFilter);
    this.params = new THREE.Vector4(2 ** i.floor, i.steps, i.chromaScale, i.bare ? 0 : 1);
  }
  dispose() {
    this.light.dispose();
    this.chroma.dispose();
  }
}

/** Shader side: swap the texture with set(). */
export class LightReader {
  private light: any;
  private chroma: any;
  private params = uniform(new THREE.Vector4(1, 1, 1, 0));
  readonly rgb: any;
  constructor(at: any = screenUV) {
    const blank = () => {
      const t = new THREE.DataTexture(new Uint8Array(4), 1, 1);
      t.needsUpdate = true;
      return t;
    };
    this.light = texture(blank(), at);
    this.chroma = texture(blank(), at);
    const y = exp2(this.light.r.div(this.params.y)).sub(this.params.w).mul(this.params.x);
    const c = exp2(this.chroma.rg.mul(255).sub(128).div(this.params.z));
    const r = c.x.mul(y);
    const b = c.y.mul(y);
    const g = y.sub(r.mul(0.2126)).sub(b.mul(0.0722)).div(0.7152).max(0);
    this.rgb = this.light.r.lessThan(0.5).select(vec3(0), vec3(r, g, b));
    void float;
  }
  set(t: LightTexture) {
    this.light.value = t.light;
    this.chroma.value = t.chroma;
    this.params.value.copy(t.params);
  }
}
