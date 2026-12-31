// The shapes of the house and its plants in small files, without losing anything: tools/squeeze.mjs and squeeze-plant.mjs write them, and shapes.worker.ts reads them.
// Points, normals, and picture coordinates are whole numbers on a grid. Each is guessed from what is known already, and only the mistake is stored:
//   A point continues the neighboring triangle, or lies exactly where an earlier one does (surfaces are cut along seams, so many points come two or three times).
//   A normal follows from the shape. Of four guesses the best one is chosen, and the third number follows from the other two.
//   Picture coordinates follow from two corners that are known, because pictures lie on surfaces without being stretched.
// Both directions run the same code, so that they can never guess differently. It uses only + - * / and square roots, because browsers disagree about the last digit of everything else.
// The mistakes are sorted by kind into streams, which are packed with LZMA (lzma.ts).
// Nothing is imported here: node runs this file as it is.

/** size: numbers per point. bits: a whole step is 1 / 2^bits. */
export interface Part {
  size: number;
  bits: number;
  data: Int32Array;
}
/** One surface of one material. */
export interface Surface {
  index: Uint32Array;
  points: number;
  parts: Record<string, Part>;
}

const MAGIC = 0x3148534d;
const R = Math.round;
const sqrt = Math.sqrt; // MSH1
/** The kinds of mistakes. Three numbers of a point apart, and apart by how much was known. */
const SAME = 0;
const AT = 4;
const PICK = 16;
const NORMAL = 17;
const SIDE = 20;
const UV = 22;
const REST = 38;
const KINDS = 42;

/** The numbers of every kind, one after another. */
class Notes {
  readonly of: Int32Array[];
  readonly at = new Uint32Array(KINDS);
  readonly writes: boolean;
  constructor(of?: Int32Array[]) {
    this.writes = !of;
    this.of = of ?? Array.from({ length: KINDS }, () => new Int32Array(1024));
  }
  put(k: number, v: number) {
    let a = this.of[k];
    const i = this.at[k]++;
    if (i === a.length) {
      this.of[k] = new Int32Array(i * 2);
      this.of[k].set(a);
      a = this.of[k];
    }
    a[i] = v;
  }
  /** What comes next. Writes it down first, if this is for writing. */
  next(k: number, v: number) {
    if (this.writes) {
      this.put(k, v);
      return v;
    }
    return this.of[k][this.at[k]++];
  }
}

/** Working space, kept for all surfaces of a file. */
class Space {
  first = new Int32Array(0);
  same = new Int32Array(0);
  order = new Int32Array(0);
  via = new Int32Array(0);
  last = new Int32Array(0);
  seen = new Int32Array(0);
  next = new Int32Array(0);
  own = new Float64Array(0);
  all = new Float64Array(0);
  big = new Float64Array(0);
  most = new Float64Array(0);
  readonly near = new Int32Array(64);
  found = 0;
  stamp = 0;
  fit(n: number, corners: number) {
    if (this.first.length < n) {
      const m = n * 2;
      for (const k of ['first', 'same', 'order', 'via', 'last', 'seen'] as const) this[k] = new Int32Array(m);
      for (const k of ['own', 'all', 'big'] as const) this[k] = new Float64Array(m * 3);
      this.most = new Float64Array(m);
      this.stamp = 0;
    }
    if (this.next.length < corners) this.next = new Int32Array(corners * 2);
  }
}

/** Writes the mistakes of one surface down, or fills in its numbers from them. */
function run(s: Surface, notes: Notes, w: Space) {
  const { index: ix, points: n } = s;
  const T = ix.length;
  const E = notes.writes;
  w.fit(n, T);
  const { first, same, order, via, last, seen, next, near } = w;
  const P = s.parts.POSITION.data;
  let m = 0;
  for (let i = 0; i < n; i++) {
    first[i] = same[i] = -1;
  }
  /** Adds the points connected with p, latest first. */
  const around = (p: number, no1: number, no2: number) => {
    for (let h = first[p], steps = 0; h >= 0 && steps < 24 && w.found < 24; h = next[h], steps++) {
      const b = h - (h % 3);
      for (let k = 1; k < 3; k++) {
        const q = same[ix[b + ((h + k) % 3)]];
        if (q === no1 || q === no2) continue;
        let j = 0;
        while (j < w.found && near[j] !== q) j++;
        if (j === w.found) near[w.found++] = q;
      }
    }
  };
  /** The third corner of a triangle that shares this edge. */
  const across = (p: number, q: number) => {
    for (let h = first[p], steps = 0; h >= 0 && steps < 32; h = next[h], steps++) {
      const b = h - (h % 3);
      const x = same[ix[b + ((h + 1) % 3)]];
      const y = same[ix[b + ((h + 2) % 3)]];
      if (x === q) return y;
      if (y === q) return x;
    }
    return -1;
  };
  const point = (v: number, x: number, y: number) => {
    const hx = x >= 0 && same[x] >= 0;
    const hy = y >= 0 && same[y] >= 0;
    const known = (hx ? 1 : 0) + (hy ? 1 : 0);
    const one = hx ? x : y;
    let pick = 0;
    w.found = 0;
    const list = () => {
      if (known === 2) {
        around(same[x], same[x], same[y]);
        around(same[y], same[x], same[y]);
      } else if (known) around(same[one], same[one], -1);
      else
        for (let j = m - 1; j >= 0 && j >= m - 24; j--) {
          const q = same[order[j]];
          let i = 0;
          while (i < w.found && near[i] !== q) i++;
          if (i === w.found) near[w.found++] = q;
        }
    };
    if (E) {
      list();
      for (let i = 0; i < w.found; i++) {
        const q = near[i] * 3;
        if (P[q] === P[v * 3] && P[q + 1] === P[v * 3 + 1] && P[q + 2] === P[v * 3 + 2]) {
          pick = i + 1;
          break;
        }
      }
    }
    pick = notes.next(SAME + known, pick);
    if (pick) {
      if (!E) list();
      const q = near[pick - 1];
      same[v] = q;
      for (let c = 0; c < 3; c++) P[v * 3 + c] = P[q * 3 + c];
      return;
    }
    same[v] = v;
    let o = -1;
    if (known === 2) o = across(same[x], same[y]);
    const kind = AT + (o >= 0 ? 3 : known) * 3;
    const from = known === 2 ? y : known ? one : m ? order[m - 1] : -1;
    for (let c = 0; c < 3; c++) {
      const g = o >= 0 ? P[x * 3 + c] + P[y * 3 + c] - P[o * 3 + c] : from >= 0 ? P[from * 3 + c] : 0;
      P[v * 3 + c] = notes.next(kind + c, P[v * 3 + c] - g) + g;
    }
  };
  for (let t = 0; t < T; t += 3) {
    for (let k = 0; k < 3; k++) {
      const v = ix[t + k];
      if (same[v] >= 0) continue;
      point(v, ix[t + ((k + 1) % 3)], ix[t + ((k + 2) % 3)]);
      order[m] = v;
      via[m++] = t + k;
    }
    for (let k = 0; k < 3; k++) {
      const p = same[ix[t + k]];
      next[t + k] = first[p];
      first[p] = t + k;
    }
  }
  for (let v = 0; v < n; v++)
    if (same[v] < 0) {
      point(v, -1, -1);
      order[m] = v;
      via[m++] = -1;
    } // no triangle uses it

  const normal = s.parts.NORMAL;
  if (normal) {
    const N = normal.data;
    const G = 2 ** normal.bits;
    const { own, all, big, most } = w;
    for (let i = 0; i < n * 3; i++) own[i] = all[i] = big[i] = 0;
    for (let i = 0; i < n; i++) {
      most[i] = 0;
      last[i] = -1;
    }
    const now = ++w.stamp;
    for (let t = 0; t < T; t += 3) {
      const p = ix[t] * 3;
      const q = ix[t + 1] * 3;
      const r = ix[t + 2] * 3;
      const ux = P[q] - P[p];
      const uy = P[q + 1] - P[p + 1];
      const uz = P[q + 2] - P[p + 2];
      const wx = P[r] - P[p];
      const wy = P[r + 1] - P[p + 1];
      const wz = P[r + 2] - P[p + 2];
      const x = uy * wz - uz * wy;
      const y = uz * wx - ux * wz;
      const z = ux * wy - uy * wx;
      const l = x * x + y * y + z * z;
      for (let k = 0; k < 3; k++) {
        const v = ix[t + k];
        const o = same[v];
        own[v * 3] += x;
        own[v * 3 + 1] += y;
        own[v * 3 + 2] += z;
        all[o * 3] += x;
        all[o * 3 + 1] += y;
        all[o * 3 + 2] += z;
        if (l > most[o] * 1.0001) {
          most[o] = l;
          big[o * 3] = x;
          big[o * 3 + 1] = y;
          big[o * 3 + 2] = z;
        }
      }
    }
    const g = new Float64Array(3);
    let mx = 0;
    let my = 0;
    let mz = 0;
    const unit = (a: Float64Array, i: number) => {
      const x = a[i];
      const y = a[i + 1];
      const z = a[i + 2];
      const l = sqrt(x * x + y * y + z * z) || 1;
      g[0] = (x / l) * G;
      g[1] = (y / l) * G;
      g[2] = (z / l) * G;
    };
    const like = (v: number) => {
      g[0] = N[v * 3];
      g[1] = N[v * 3 + 1];
      g[2] = N[v * 3 + 2];
    };
    for (let j = 0; j < m; j++) {
      const v = order[j];
      const o = same[v];
      const h = via[j];
      let beside = -1;
      if (h >= 0) {
        const b = h - (h % 3);
        for (let k = 1; k < 3 && beside < 0; k++) {
          const u = ix[b + ((h + k) % 3)];
          if (seen[u] === now) beside = u;
        }
      }
      const guess = (i: number) => {
        if (i === 0) unit(own, v * 3);
        else if (i === 1) {
          if (last[o] >= 0) like(last[o]);
          else unit(big, o * 3);
        } else if (i === 2) unit(all, o * 3);
        else if (beside >= 0) like(beside);
        else unit(big, o * 3);
      };
      const third = (x: number, y: number) => {
        const f = G * G - x * x - y * y;
        const z = f > 0 ? sqrt(f) : 0;
        return R(g[2] < 0 ? -z : z);
      };
      let pick = 0;
      if (E) {
        let least = Infinity;
        const x = N[v * 3];
        const y = N[v * 3 + 1];
        const z = N[v * 3 + 2];
        for (let i = 0; i < 4; i++) {
          guess(i);
          const cost =
            Math.log2(1 + 2 * Math.abs(x - R(g[0]))) +
            Math.log2(1 + 2 * Math.abs(y - R(g[1]))) +
            Math.log2(1 + 2 * Math.abs(z - third(x, y))) +
            (i ? 1.5 : 0);
          if (cost < least) {
            least = cost;
            pick = i;
          }
        }
      }
      pick = notes.next(PICK, pick);
      guess(pick);
      mx = R(g[0]);
      my = R(g[1]);
      mx = N[v * 3] = notes.next(NORMAL, N[v * 3] - mx) + mx;
      my = N[v * 3 + 1] = notes.next(NORMAL + 1, N[v * 3 + 1] - my) + my;
      mz = third(mx, my);
      N[v * 3 + 2] = notes.next(NORMAL + 2, N[v * 3 + 2] - mz) + mz;
      last[o] = v;
      seen[v] = now;
    }
  }

  for (let layer = 0; layer < 2; layer++) {
    const part = s.parts[`TEXCOORD_${layer}`];
    if (!part) continue;
    const U = part.data;
    const now = ++w.stamp;
    const base = UV + layer * 8;
    let side = 1;
    let before = -1;
    for (let i = 0; i < n; i++) last[i] = -1;
    for (let j = 0; j < m; j++) {
      const v = order[j];
      const h = via[j];
      const t = h - (h % 3);
      const b = h < 0 ? v : ix[t + ((h + 1) % 3)];
      const c = h < 0 ? v : ix[t + ((h + 2) % 3)];
      const hb = seen[b] === now;
      const hc = seen[c] === now;
      let x = 0;
      let y = 0;
      let kind = 0;
      if (hb && hc) {
        kind = 2;
        x = U[b * 2];
        y = U[b * 2 + 1];
        const ex = P[c * 3] - P[b * 3];
        const ey = P[c * 3 + 1] - P[b * 3 + 1];
        const ez = P[c * 3 + 2] - P[b * 3 + 2];
        const dx = P[v * 3] - P[b * 3];
        const dy = P[v * 3 + 1] - P[b * 3 + 1];
        const dz = P[v * 3 + 2] - P[b * 3 + 2];
        const ee = ex * ex + ey * ey + ez * ez;
        if (ee > 0) {
          const du = U[c * 2] - x;
          const dv = U[c * 2 + 1] - y;
          const l = (ex * dx + ey * dy + ez * dz) / ee;
          const f = (dx * dx + dy * dy + dz * dz) / ee - l * l;
          const up = f > 0 ? sqrt(f) : 0;
          const mu = x + du * l;
          const mv = y + dv * l;
          const wu = dv * up;
          const wv = du * up;
          let flip = 0;
          if (E) {
            const off = (q: number) => Math.abs(U[v * 2] - R(mu - q * wu)) + Math.abs(U[v * 2 + 1] - R(mv + q * wv));
            const a = off(side);
            if (a > 1 && off(-side) < a * 0.7) flip = 1;
          }
          if (notes.next(SIDE + layer, flip)) side = -side;
          x = R(mu - side * wu);
          y = R(mv + side * wv);
        }
      } else if (hb || hc) {
        const q = hb ? b : c;
        kind = 1;
        x = U[q * 2];
        y = U[q * 2 + 1];
      } else {
        const q = last[same[v]] >= 0 ? last[same[v]] : before;
        kind = last[same[v]] >= 0 ? 3 : 0;
        if (q >= 0) {
          x = U[q * 2];
          y = U[q * 2 + 1];
        }
      }
      U[v * 2] = notes.next(base + kind * 2, U[v * 2] - x) + x;
      U[v * 2 + 1] = notes.next(base + kind * 2 + 1, U[v * 2 + 1] - y) + y;
      seen[v] = now;
      before = last[same[v]] = v;
    }
  }

  for (const [name, { data: A, size }] of Object.entries(s.parts)) {
    // everything else: like a point beside it
    if (name === 'POSITION' || name === 'NORMAL' || /^TEXCOORD_[01]$/.test(name)) continue;
    const now = ++w.stamp;
    for (let j = 0; j < m; j++) {
      const v = order[j];
      const h = via[j];
      const t = h - (h % 3);
      let q = j ? order[j - 1] : -1;
      if (h >= 0)
        for (let k = 1; k < 3; k++) {
          const u = ix[t + ((h + k) % 3)];
          if (seen[u] === now) {
            q = u;
            break;
          }
        }
      for (let c = 0; c < size; c++) {
        const g = q >= 0 ? A[q * size + c] : 0;
        A[v * size + c] = notes.next(REST + (c < 3 ? c : 3), A[v * size + c] - g) + g;
      }
      seen[v] = now;
    }
  }
}

const zig = (v: number) => (v >= 0 ? 2 * v : -2 * v - 1);
/** Whole numbers as bytes: how many lists there are, then for every list how many numbers, the low bytes of all of them, and the higher ones, as far as there are any. That way they pack well. */
export function planes(lists: Int32Array[]): Uint8Array {
  const word = (v: number) => new Uint8Array(new Uint32Array([v]).buffer);
  const out: Uint8Array[] = [word(lists.length)];
  for (const a of lists) {
    const n = a.length;
    let top = 0;
    for (let i = 0; i < n; i++) top = Math.max(top, zig(a[i]));
    const wide = top < 256 ? 1 : top < 65536 ? 2 : top < 2 ** 24 ? 3 : 4;
    out.push(word(n), word(wide));
    for (let b = 0; b < wide; b++) {
      const p = new Uint8Array(n);
      const by = 2 ** (8 * b);
      for (let i = 0; i < n; i++) p[i] = Math.floor(zig(a[i]) / by) & 255;
      out.push(p);
    }
  }
  return join(out);
}
export function lists(raw: Uint8Array): Int32Array[] {
  const v = new DataView(raw.buffer, raw.byteOffset);
  const out: Int32Array[] = [];
  let at = 4;
  for (let k = v.getUint32(0, true); k > 0; k--) {
    const n = v.getUint32(at, true);
    const wide = v.getUint32(at + 4, true);
    const a = new Int32Array(n);
    at += 8;
    if (wide === 1) for (let i = 0; i < n; i++) a[i] = raw[at + i];
    else if (wide === 2) for (let i = 0, h = at + n; i < n; i++) a[i] = raw[at + i] | (raw[h + i] << 8);
    else for (let b = 0; b < wide; b++) for (let i = 0, h = at + b * n; i < n; i++) a[i] |= raw[h + i] << (8 * b);
    for (let i = 0; i < n; i++) {
      const z = a[i];
      a[i] = (z >>> 1) ^ -(z & 1);
    }
    at += wide * n;
    out.push(a);
  }
  return out;
}
const join = (all: Uint8Array[]) => {
  const out = new Uint8Array(all.reduce((s, a) => s + a.length, 0));
  let at = 0;
  for (const a of all) {
    out.set(a, at);
    at += a.length;
  }
  return out;
};

/** How the head of a file describes one surface: corners, points, and its parts as name:size:bits, with bits x for one that is all zeros. */
type Lean = [number, number, string];
/** What a file holds. head: anything that fits into JSON. more: bytes of any other kind. */
export interface Shapes {
  head: any;
  surfaces: Surface[];
  more: Uint8Array;
}

/** index: the corners of all surfaces, one after another, as meshoptimizer packs them. It may turn triangles, so the surfaces must have them the way they come out of it again. */
export function pack(
  head: any,
  surfaces: Surface[],
  index: Uint8Array,
  more: Uint8Array = new Uint8Array(0),
): Uint8Array {
  const n = new Notes();
  const space = new Space();
  const shapes = surfaces.map((s): Lean => {
    const parts = Object.entries(s.parts).map(([k, a]) => ({
      k,
      a,
      empty: k !== 'POSITION' && a.data.every(v => v === 0),
    }));
    run({ ...s, parts: Object.fromEntries(parts.filter(q => !q.empty).map(({ k, a }) => [k, a])) }, n, space);
    return [
      s.index.length,
      s.points,
      parts.map(({ k, a, empty }) => `${k}:${a.size}:${empty ? 'x' : a.bits}`).join(' '),
    ];
  });
  const text = new TextEncoder().encode(JSON.stringify({ head, shapes }));
  const all = [
    new Uint8Array(new Uint32Array([MAGIC, text.length, index.length, more.length]).buffer),
    text,
    index,
    more,
    planes(n.of.map((a, k) => a.subarray(0, n.at[k]))),
  ];
  return join(all);
}

export const isShapes = (raw: Uint8Array) =>
  raw.length > 16 && new DataView(raw.buffer, raw.byteOffset).getUint32(0, true) === MAGIC;
/** readIndex: decodeIndexBuffer from meshoptimizer. */
export function unpack(
  raw: Uint8Array,
  readIndex: (to: Uint8Array, count: number, size: number, from: Uint8Array) => void,
): Shapes {
  if (!isShapes(raw)) throw new Error('not a file of shapes');
  const v = new DataView(raw.buffer, raw.byteOffset);
  const [a, b, c] = [4, 8, 12].map(i => v.getUint32(i, true));
  const { head, shapes } = JSON.parse(new TextDecoder().decode(raw.subarray(16, 16 + a))) as {
    head: any;
    shapes: Lean[];
  };
  const n = new Notes(lists(raw.subarray(16 + a + b + c)));
  const space = new Space();
  const corners = shapes.reduce((s, l) => s + l[0], 0);
  const index = new Uint32Array(corners);
  if (corners) readIndex(new Uint8Array(index.buffer), corners, 4, raw.subarray(16 + a, 16 + a + b));
  let from = 0;
  const surfaces = shapes.map(([many, points, list]): Surface => {
    const parts: Record<string, Part> = {};
    const full: Record<string, Part> = {};
    for (const q of list.split(' ')) {
      const [k, size, bits] = q.split(':');
      const p = (parts[k] = { size: +size, bits: bits === 'x' ? 0 : +bits, data: new Int32Array(points * +size) });
      if (bits !== 'x') full[k] = p;
    }
    const s = { index: index.subarray(from, (from += many)), points, parts: full };
    run(s, n, space);
    return { ...s, parts };
  });
  return { head, surfaces, more: raw.slice(16 + a + b, 16 + a + b + c) };
}

const TYPE: Record<number, string> = { 1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4' };
/** An ordinary glTF file (.glb) with these surfaces. js: a glTF without its surfaces' numbers. They are listed in the same order. */
export function glb(js: any, surfaces: Surface[]): ArrayBuffer {
  const views: any[] = [];
  const accessors: any[] = [];
  const room = surfaces.reduce(
    (s, q) => s + q.index.length * 4 + q.points * 4 * Object.values(q.parts).reduce((a, p) => a + p.size, 0),
    0,
  );
  const bin = new ArrayBuffer(room);
  let at = 0;
  let i = 0;
  const add = (count: number, size: number, componentType: number, bytes: number, more = {}) => {
    views.push({ buffer: 0, byteOffset: at, byteLength: count * size * bytes });
    accessors.push({ bufferView: views.length - 1, componentType, count, type: TYPE[size], ...more });
    at += Math.ceil((count * size * bytes) / 4) * 4;
    return accessors.length - 1;
  };
  for (const m of js.meshes ?? [])
    for (const p of m.primitives) {
      const s = surfaces[i++];
      const n = s.index.length;
      const small = s.points < 65536;
      (small ? new Uint16Array(bin, at, n) : new Uint32Array(bin, at, n)).set(s.index);
      p.indices = add(n, 1, small ? 5123 : 5125, small ? 2 : 4);
      p.attributes = {};
      for (const [k, { size, bits, data }] of Object.entries(s.parts)) {
        const to = new Float32Array(bin, at, data.length);
        const by = 2 ** -bits;
        for (let j = 0; j < to.length; j++) to[j] = data[j] * by;
        let more = {};
        if (k === 'POSITION') {
          const min = [Infinity, Infinity, Infinity];
          const max = [-Infinity, -Infinity, -Infinity];
          for (let j = 0; j < to.length; j++) {
            const c = j % 3;
            const x = to[j];
            if (x < min[c]) min[c] = x;
            if (x > max[c]) max[c] = x;
          }
          more = { min, max };
        }
        p.attributes[k] = add(s.points, size, 5126, 4, more);
      }
    }
  if (i !== surfaces.length) throw new Error('not the surfaces of this glTF');
  if (i) Object.assign(js, { accessors, bufferViews: views, buffers: [{ byteLength: at }] });
  const text = new TextEncoder().encode(JSON.stringify(js));
  const long = Math.ceil(text.length / 4) * 4;
  const out = new Uint8Array(28 + long + at).fill(32, 20, 20 + long);
  const h = new DataView(out.buffer);
  [0x46546c67, 2, out.length, long, 0x4e4f534a].forEach((x, k) => h.setUint32(k * 4, x, true));
  out.set(text, 20);
  h.setUint32(20 + long, at, true);
  h.setUint32(24 + long, 0x4e4942, true);
  out.set(new Uint8Array(bin, 0, at), 28 + long);
  return out.buffer;
}
