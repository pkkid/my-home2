// Unpacks LZMA, which makes the shapes of the house an eighth smaller than gzip does. Browsers have no reader of their own for it.
// The files are written by tight() in pipeline/pack.py: "LZM0", the unpacked size (uint32), then one bare LZMA stream with lc = lp = pb = 0.
// Everything is in one function on purpose: the few lines that read a single bit are what takes the time, and calls would double it.

export const isLzma = (b: Uint8Array) =>
  b.length > 8 && b[0] === 0x4c && b[1] === 0x5a && b[2] === 0x4d && b[3] === 0x30;

// Where each group of chances lies in one long list.
const MATCH = 0;
const REP = 12;
const REP0 = 24;
const REP1 = 36;
const REP2 = 48;
const LONG0 = 60;
const SLOT = 72;
const NEAR = 328;
const ALIGN = 456;
const LEN = 472;
const RELEN = 986;
const LITERAL = 1500;
const ALL = LITERAL + 0x300;

export function unlzma(from: Uint8Array): Uint8Array {
  const size = new DataView(from.buffer, from.byteOffset).getUint32(4, true);
  const out = new Uint8Array(size);
  const p = new Uint16Array(ALL).fill(1024);
  let ip = 9;
  let code = ((from[9] << 24) | (from[10] << 16) | (from[11] << 8) | from[12]) >>> 0;
  let range = 0xffffffff;
  let at = 0;
  let state = 0;
  let r0 = 0;
  let r1 = 0;
  let r2 = 0;
  let r3 = 0;
  let b = 0;
  let i = 0;
  let c = 0;
  ip = 13;
  while (at < size) {
    i = MATCH + state;
    c = p[i];
    b = (range >>> 11) * c;
    if (code < b) {
      range = b;
      p[i] = c + ((2048 - c) >> 5);
      if (range < 16777216) {
        range = (range << 8) >>> 0;
        code = ((code << 8) | from[ip++]) >>> 0;
      }
      let s = 1;
      if (state >= 7) {
        // after a copy: the byte that would have come next in it is a good guess
        let like = out[at - r0 - 1];
        let off = 0x100;
        do {
          like <<= 1;
          const bit = like & off;
          i = LITERAL + off + bit + s;
          c = p[i];
          b = (range >>> 11) * c;
          if (code < b) {
            range = b;
            p[i] = c + ((2048 - c) >> 5);
            s <<= 1;
            off &= ~bit;
          } else {
            range -= b;
            code -= b;
            p[i] = c - (c >> 5);
            s = (s << 1) | 1;
            off &= bit;
          }
          if (range < 16777216) {
            range = (range << 8) >>> 0;
            code = ((code << 8) | from[ip++]) >>> 0;
          }
        } while (s < 0x100);
      } else
        do {
          i = LITERAL + s;
          c = p[i];
          b = (range >>> 11) * c;
          if (code < b) {
            range = b;
            p[i] = c + ((2048 - c) >> 5);
            s <<= 1;
          } else {
            range -= b;
            code -= b;
            p[i] = c - (c >> 5);
            s = (s << 1) | 1;
          }
          if (range < 16777216) {
            range = (range << 8) >>> 0;
            code = ((code << 8) | from[ip++]) >>> 0;
          }
        } while (s < 0x100);
      out[at++] = s;
      state = state < 4 ? 0 : state < 10 ? state - 3 : state - 6;
      continue;
    }
    range -= b;
    code -= b;
    p[i] = c - (c >> 5);
    if (range < 16777216) {
      range = (range << 8) >>> 0;
      code = ((code << 8) | from[ip++]) >>> 0;
    }
    // A copy of something earlier: how far back, and how long.
    let lens = LEN;
    i = REP + state;
    c = p[i];
    b = (range >>> 11) * c;
    const again = code >= b;
    if (again) {
      range -= b;
      code -= b;
      p[i] = c - (c >> 5);
    } else {
      range = b;
      p[i] = c + ((2048 - c) >> 5);
    }
    if (range < 16777216) {
      range = (range << 8) >>> 0;
      code = ((code << 8) | from[ip++]) >>> 0;
    }
    if (again) {
      lens = RELEN;
      i = REP0 + state;
      c = p[i];
      b = (range >>> 11) * c;
      if (code < b) {
        range = b;
        p[i] = c + ((2048 - c) >> 5);
        if (range < 16777216) {
          range = (range << 8) >>> 0;
          code = ((code << 8) | from[ip++]) >>> 0;
        }
        i = LONG0 + state;
        c = p[i];
        b = (range >>> 11) * c;
        if (code < b) {
          range = b;
          p[i] = c + ((2048 - c) >> 5);
          if (range < 16777216) {
            range = (range << 8) >>> 0;
            code = ((code << 8) | from[ip++]) >>> 0;
          }
          out[at] = out[at - r0 - 1];
          at++;
          state = state < 7 ? 9 : 11;
          continue;
        }
        range -= b;
        code -= b;
        p[i] = c - (c >> 5);
        if (range < 16777216) {
          range = (range << 8) >>> 0;
          code = ((code << 8) | from[ip++]) >>> 0;
        }
      } else {
        range -= b;
        code -= b;
        p[i] = c - (c >> 5);
        if (range < 16777216) {
          range = (range << 8) >>> 0;
          code = ((code << 8) | from[ip++]) >>> 0;
        }
        i = REP1 + state;
        c = p[i];
        b = (range >>> 11) * c;
        let d = 0;
        if (code < b) {
          range = b;
          p[i] = c + ((2048 - c) >> 5);
          d = r1;
        } else {
          range -= b;
          code -= b;
          p[i] = c - (c >> 5);
          if (range < 16777216) {
            range = (range << 8) >>> 0;
            code = ((code << 8) | from[ip++]) >>> 0;
          }
          i = REP2 + state;
          c = p[i];
          b = (range >>> 11) * c;
          if (code < b) {
            range = b;
            p[i] = c + ((2048 - c) >> 5);
            d = r2;
          } else {
            range -= b;
            code -= b;
            p[i] = c - (c >> 5);
            d = r3;
            r3 = r2;
          }
          r2 = r1;
        }
        r1 = r0;
        r0 = d;
        if (range < 16777216) {
          range = (range << 8) >>> 0;
          code = ((code << 8) | from[ip++]) >>> 0;
        }
      }
    }
    // How long: 3, 3, or 8 bits, behind one or two that say which.
    let base = lens + 2;
    let bits = 3;
    let len = 2;
    i = lens;
    c = p[i];
    b = (range >>> 11) * c;
    if (code < b) {
      range = b;
      p[i] = c + ((2048 - c) >> 5);
    } else {
      range -= b;
      code -= b;
      p[i] = c - (c >> 5);
      if (range < 16777216) {
        range = (range << 8) >>> 0;
        code = ((code << 8) | from[ip++]) >>> 0;
      }
      i = lens + 1;
      c = p[i];
      b = (range >>> 11) * c;
      if (code < b) {
        range = b;
        p[i] = c + ((2048 - c) >> 5);
        base = lens + 130;
        len = 10;
      } else {
        range -= b;
        code -= b;
        p[i] = c - (c >> 5);
        base = lens + 258;
        len = 18;
        bits = 8;
      }
    }
    if (range < 16777216) {
      range = (range << 8) >>> 0;
      code = ((code << 8) | from[ip++]) >>> 0;
    }
    let s = 1;
    for (let k = 0; k < bits; k++) {
      i = base + s;
      c = p[i];
      b = (range >>> 11) * c;
      if (code < b) {
        range = b;
        p[i] = c + ((2048 - c) >> 5);
        s <<= 1;
      } else {
        range -= b;
        code -= b;
        p[i] = c - (c >> 5);
        s = (s << 1) | 1;
      }
      if (range < 16777216) {
        range = (range << 8) >>> 0;
        code = ((code << 8) | from[ip++]) >>> 0;
      }
    }
    len += s - (1 << bits);
    if (again) state = state < 7 ? 8 : 11;
    else {
      state = state < 7 ? 7 : 10;
      r3 = r2;
      r2 = r1;
      r1 = r0;
      base = SLOT + Math.min(len - 2, 3) * 64;
      s = 1;
      for (let k = 0; k < 6; k++) {
        i = base + s;
        c = p[i];
        b = (range >>> 11) * c;
        if (code < b) {
          range = b;
          p[i] = c + ((2048 - c) >> 5);
          s <<= 1;
        } else {
          range -= b;
          code -= b;
          p[i] = c - (c >> 5);
          s = (s << 1) | 1;
        }
        if (range < 16777216) {
          range = (range << 8) >>> 0;
          code = ((code << 8) | from[ip++]) >>> 0;
        }
      }
      const slot = s - 64;
      if (slot < 4) r0 = slot;
      else {
        let many = (slot >> 1) - 1;
        let d = (2 | (slot & 1)) << many;
        if (slot < 14) base = NEAR + d - slot;
        else {
          let plain = 0;
          for (let k = many - 4; k > 0; k--) {
            range >>>= 1;
            plain <<= 1;
            if (code >= range) {
              code -= range;
              plain |= 1;
            }
            if (range < 16777216) {
              range = (range << 8) >>> 0;
              code = ((code << 8) | from[ip++]) >>> 0;
            }
          }
          d += plain << 4;
          base = ALIGN;
          many = 4;
        }
        s = 1;
        for (let k = 0; k < many; k++) {
          i = base + s;
          c = p[i];
          b = (range >>> 11) * c;
          if (code < b) {
            range = b;
            p[i] = c + ((2048 - c) >> 5);
            s <<= 1;
          } else {
            range -= b;
            code -= b;
            p[i] = c - (c >> 5);
            s = (s << 1) | 1;
            d += 1 << k;
          }
          if (range < 16777216) {
            range = (range << 8) >>> 0;
            code = ((code << 8) | from[ip++]) >>> 0;
          }
        }
        r0 = d;
      }
    }
    if (r0 >= at || at + len > size) throw new Error('this LZMA file is damaged');
    for (let k = at - r0 - 1, end = at + len; at < end; ) out[at++] = out[k++];
  }
  return out;
}
